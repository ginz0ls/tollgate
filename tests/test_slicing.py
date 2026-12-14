"""`tollgate_core.slicing`: il produttore delle fette (C5, Task 5; decisioni 4-8, 14-16, 18, 19, 21).

Il rischio da chiudere: un titolo della spec che esce fuori dal campo `title` difeso, un piano scritto a metà, una
fetta creata due volte o collegata prima del suo numero, la PR della fetta 1 che chiude la madre o resta bloccata per
sempre. Il token è `PROVA-123` (`board_token`), lo stato è sempre `TempState`; niente rete: le voci diventano `done`
a mano, con `ghqueue.mark_done`."""
import ast
import json
import os
import unittest
from unittest import mock

from tests.helpers import BIN, TempState, board_token
from tollgate_analysis import outbound, specdoc
from tollgate_analysis.specdoc import SliceEntry
from tollgate_core import boards, boardtoken, clock, config, db, events, ghqueue, phases, slicing

T0 = clock.parse("2026-12-10T10:00:00.000000Z")
REPO = "github.com/prova/flow"
TOML = 'schema_version = 1\n[gate]\nmode = "detect"\n'
CFG = config.load_config_text(TOML)
OFF_CFG = config.load_config_text(TOML + "[board]\nenabled = false\n")
N = 7


def entries(*titles, after=None) -> list[SliceEntry]:
    after = after or {}
    return [SliceEntry(k, t, after.get(k)) for k, t in enumerate(titles, start=1)]


class SliceCase(unittest.TestCase):
    def setUp(self):
        self.t = TempState()
        self.addCleanup(self.t.cleanup)
        self.conn = db.open_db(self.t.state)
        self.addCleanup(self.conn.close)
        self.token = board_token(self)
        self.state = self.t.state
        self.work = phases.create_work(self.conn, repo_key=REPO, issue=N, level="L2", now=T0)

    def row(self, work=None):
        return phases.get_work(self.conn, work or self.work)

    def plan(self, ents, *, work=None, cfg=CFG, spec="docs/spec.md"):
        return slicing.plan_slices(self.conn, self.state, cfg, self.row(work), spec_path=spec, entries=ents,
                                   now=T0, session="sessione-prova")

    def advance(self, cfg=CFG, repo=REPO):
        return slicing.advance(self.conn, self.state, cfg, repo, now=T0, session="sessione-prova")

    def meta(self, key):
        row = self.conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return None if row is None else json.loads(row["value"])

    def plan_meta(self, work=None):
        return self.meta(f"{slicing.PLAN_PREFIX}{work or self.work}")

    def set_meta(self, key, value):
        text = value if isinstance(value, str) else json.dumps(value)
        with db.tx(self.conn):
            self.conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (key, text))

    def rows(self, kind):
        return self.conn.execute("SELECT * FROM gh_queue WHERE kind = ? ORDER BY id", (kind,)).fetchall()

    def payloads(self, kind):
        return [json.loads(r["payload"]) for r in self.rows(kind)]

    def key(self, kind, payload, issue=N):
        return ghqueue.item_key(kind, REPO, issue, outbound.normalize(kind, payload))

    def issue_key(self, k, issue=N):
        return self.key("issue", {"slot": f"fetta {k}"}, issue)

    def link_key(self, child, parent=N):
        return self.key("sub_issue", {"parent": parent, "child": child}, parent)

    def done(self, key, result):
        row = self.conn.execute("SELECT id, rev FROM gh_queue WHERE key = ?", (key,)).fetchone()
        self.assertTrue(ghqueue.mark_done(self.conn, row["id"], row["rev"], result, now=T0))

    def created(self, k, number):
        self.done(self.issue_key(k), {"number": number, "id": 1000 + number, "node_id": f"I_{number}"})

    def abandon(self, key):
        row = self.conn.execute("SELECT id FROM gh_queue WHERE key = ?", (key,)).fetchone()
        self.assertTrue(ghqueue.abandon(self.conn, row["id"], now=T0))

    def syncs(self):
        return self.conn.execute("SELECT data FROM events WHERE type = 'sync' ORDER BY seq").fetchall()


class QueueOnTest(SliceCase):
    def test_queue_on_matches_submit(self):
        # D7: `queue_on` falso dove `submit` dà `off` o `skipped` (senza problemi); vero dove `submit` mette in coda.
        clean = {"title": "T", "body": "B", "slot": "s1"}

        def submit(cfg, repo):
            return ghqueue.submit(self.conn, self.state, cfg, "issue", repo, N, clean, work=self.work, now=T0)

        self.assertTrue(slicing.queue_on(self.conn, self.state, CFG, REPO))
        self.assertEqual(submit(CFG, REPO).outcome, "queued")
        cases = [("enabled = false", OFF_CFG, REPO, "off"), ("remoto locale", CFG, "/tmp/x/remote", "skipped"),
                 ("altro host", CFG, "gitlab.com/o/r", "skipped")]
        for label, cfg, repo, outcome in cases:
            with self.subTest(case=label):
                self.assertFalse(slicing.queue_on(self.conn, self.state, cfg, repo))
                result = submit(cfg, repo)
                self.assertEqual((result.outcome, result.problems), (outcome, ()))
        os.chmod(self.token, 0o644)
        self.assertEqual(boardtoken.status(self.state)[0], "unsafe")
        self.assertFalse(slicing.queue_on(self.conn, self.state, CFG, REPO))
        self.assertEqual(submit(CFG, REPO).outcome, "off")
        self.token.unlink()
        self.assertFalse(slicing.queue_on(self.conn, self.state, CFG, REPO))
        self.assertEqual(submit(CFG, REPO).outcome, "off")

    def test_queue_on_matches_board_on(self):
        # Rilievo 2 della revisione: `queue_on` e `boards.board_on` dicono lo stesso su ogni combinazione (finché il
        # Task 6 non fa chiamare a `board_on` la funzione di `slicing`).
        other = "github.com/prova/altro"
        ghqueue.set_foreign(self.conn, other, now=T0)
        repos = (REPO, other, "/tmp/x/remote", "gitlab.com/o/r", "github.com/o")

        def compare(label):
            for cfg in (CFG, OFF_CFG):
                for repo in repos:
                    with self.subTest(token=label, enabled=cfg is CFG, repo=repo):
                        self.assertEqual(slicing.queue_on(self.conn, self.state, cfg, repo),
                                         boards.board_on(self.conn, self.state, cfg, repo))

        compare("presente")
        self.assertTrue(slicing.queue_on(self.conn, self.state, CFG, REPO))      # controllo positivo
        os.chmod(self.token, 0o644)
        compare("non sicuro")
        self.token.unlink()
        compare("assente")

    def test_queue_on_false_for_foreign_repo(self):
        # D15: un repo di un altro account spegne le fette, anche se `submit` lo metterebbe in coda.
        ghqueue.set_foreign(self.conn, REPO, now=T0)
        self.assertFalse(slicing.queue_on(self.conn, self.state, CFG, REPO))
        self.assertTrue(slicing.queue_on(self.conn, self.state, CFG, "github.com/prova/altro"))

    def test_slicing_does_not_reach_the_network(self):
        # Sicurezza del Task 5: `slicing` non importa `ghops`, `ghcli`, `boards` né gli strati sopra.
        tree = ast.parse((BIN / "tollgate_core" / "slicing.py").read_text(encoding="utf-8"))
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names |= {a.name.split(".")[-1] for a in node.names}
                names |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                names |= {a.name for a in node.names}
                if node.module:
                    names |= set(node.module.split("."))
        self.assertIn("ghqueue", names)
        self.assertFalse(names & {"ghops", "ghcli", "boards", "ghdrain", "telegram", "subprocess", "socket",
                                  "urllib", "tollgate_flow", "tollgate_hooks", "tollgate_checks", "tollgate_gate"})


class PlanTest(SliceCase):
    def test_plan_queues_one_issue_per_slice(self):
        result = self.plan(entries("A", "B", "C"))
        self.assertEqual(result, slicing.PlanResult("queued", 3, (), ()))
        rows = self.rows("issue")
        self.assertEqual([(r["issue"], r["work"], r["repo_key"]) for r in rows], [(N, self.work, REPO)] * 3)
        payloads = self.payloads("issue")
        self.assertEqual([p["slot"] for p in payloads], ["fetta 1", "fetta 2", "fetta 3"])
        self.assertEqual([p["title"] for p in payloads], ["A (fetta 1/3)", "B (fetta 2/3)", "C (fetta 3/3)"])
        self.assertEqual(payloads[0]["body"], f"Fetta 1 di 3 del lavoro #{N}.\n\ntollgate: fetta 1/3 di #{N}")
        self.assertIn(f"tollgate: fetta 3/3 di #{N}", payloads[2]["body"])
        plan = self.plan_meta()
        self.assertEqual(plan, {"v": 1, "repo_key": REPO, "mother": N, "spec": "docs/spec.md", "n": 3,
                                "deps": {"1": [], "2": [1], "3": [1, 2]}, "fallback": [], "issues": {},
                                "failed": [], "linked": [], "blocked": [], "cards": [], "close_sent": False,
                                "complete": False})
        self.assertEqual(self.syncs(), [])

    def test_plan_keeps_written_dependencies(self):
        self.plan(entries("A", "B", "C", "D", after={3: (2,), 4: (1,)}))
        self.assertEqual(self.plan_meta()["deps"], {"1": [], "2": [1], "3": [1, 2], "4": [1]})

    def test_plan_off_without_token(self):
        ents = entries("A", "B", "C")
        off = slicing.PlanResult("off", 0, (), ())
        self.assertEqual(self.plan(ents, cfg=OFF_CFG), off)
        # D15: il repo segnato come di un altro account
        ghqueue.set_foreign(self.conn, REPO, now=T0)
        self.assertEqual(self.plan(ents), off)
        ghqueue.reopen_foreign(self.conn, REPO, now=T0)
        # un repo che non è di github.com
        other = phases.create_work(self.conn, repo_key="/tmp/x/remote", issue=8, level="L2", now=T0)
        self.assertEqual(self.plan(ents, work=other), off)
        self.token.unlink()
        self.assertEqual(self.plan(ents), off)
        self.assertEqual(self.conn.execute("SELECT count(*) FROM gh_queue").fetchone()[0], 0)
        self.assertEqual(self.conn.execute("SELECT count(*) FROM meta WHERE key LIKE 'slice_%'").fetchone()[0], 0)

    def test_off_wins_over_not_mother(self):
        # Decisione 16: con la coda spenta vince `off`; con meno di due voci e nessun piano anche.
        slicing.record_slice_of(self.conn, self.work, mother=None, k=None, n=None, deps=())
        self.assertEqual(self.plan(entries("A", "B"), cfg=OFF_CFG).outcome, "off")
        self.assertEqual(self.plan(entries("A")).outcome, "off")
        self.assertEqual(self.plan(entries("A", "B")), slicing.PlanResult("not_mother", 0, (), ()))
        slicing.record_slice_of(self.conn, self.work, mother=3, k=2, n=4, deps=(1,))
        self.assertEqual(self.plan(entries("A", "B")).outcome, "not_mother")
        self.assertEqual(self.conn.execute("SELECT count(*) FROM gh_queue").fetchone()[0], 0)
        self.assertIsNone(self.plan_meta())

    def test_plan_single_slice_without_plan_is_off(self):
        self.assertEqual(self.plan(entries("A")), slicing.PlanResult("off", 0, (), ()))
        self.assertEqual(self.plan([]), slicing.PlanResult("off", 0, (), ()))
        self.assertEqual(self.conn.execute("SELECT count(*) FROM gh_queue").fetchone()[0], 0)
        self.assertIsNone(self.plan_meta())

    def test_plan_slices_is_atomic(self):
        real = ghqueue.submit
        calls = []

        def third_fails(*args, **kw):
            calls.append(1)
            if len(calls) == 3:
                raise RuntimeError("guasto alla terza")
            return real(*args, **kw)

        with mock.patch.object(ghqueue, "submit", third_fails):
            with self.assertRaises(RuntimeError):
                self.plan(entries("A", "B", "C"))
        self.assertEqual(len(calls), 3)
        self.assertEqual(self.conn.execute("SELECT count(*) FROM gh_queue").fetchone()[0], 0)
        self.assertIsNone(self.plan_meta())
        self.assertFalse(self.conn.in_transaction)

    def test_plan_refuses_open_transaction(self):
        # Rilievo 4: dentro una transazione del chiamante `db.tx` si unirebbe senza punto di ripristino, e «o tutto o
        # niente» non varrebbe più.
        with self.assertRaises(ValueError) as caught:
            with db.tx(self.conn):
                self.plan(entries("A", "B"))
        self.assertIn("transazione", str(caught.exception))
        self.assertEqual(self.conn.execute("SELECT count(*) FROM gh_queue").fetchone()[0], 0)
        self.assertIsNone(self.plan_meta())
        self.assertEqual(self.plan(entries("A", "B")).outcome, "queued")       # fuori dalla transazione sì

    def test_fallback_title_also_rejected(self):
        # Rilievo 5: con anche il ripiego rifiutato (un nome della macchina uguale a «Fetta») nessuna voce, le fette
        # in `failed` e non in `PlanResult.fallback`.
        with mock.patch.object(ghqueue, "forbidden_now", lambda: outbound.Forbidden(home="", host="Fetta", user="")):
            result = self.plan(entries("A", "B"))
        self.assertEqual(result, slicing.PlanResult("queued", 0, (), ()))
        self.assertEqual(self.conn.execute("SELECT count(*) FROM gh_queue").fetchone()[0], 0)
        plan = self.plan_meta()
        self.assertEqual((plan["failed"], plan["fallback"], plan["complete"]), ([1, 2], [1, 2], False))
        self.assertEqual(len(self.syncs()), 4)

    def test_first_submit_off_writes_nothing(self):
        # Decisione 5: la prima `submit` che dà `off`, o `skipped` senza problemi, lascia tutto com'era.
        for outcome in ("off", "skipped"):
            with self.subTest(outcome=outcome):
                with mock.patch.object(ghqueue, "submit", lambda *a, o=outcome, **kw: ghqueue.SubmitResult(o, None)):
                    self.assertEqual(self.plan(entries("A", "B")), slicing.PlanResult("off", 0, (), ()))
                self.assertIsNone(self.plan_meta())

    def test_title_fallback_when_rejected(self):
        home = str(self.t.dir / "casa")
        secret = f"vedi {home}/note"
        with mock.patch.object(ghqueue, "forbidden_now", lambda: outbound.Forbidden(home=home, host="", user="")):
            result = self.plan(entries("A", secret, "C"))
            self.assertEqual(result, slicing.PlanResult("queued", 3, (), (2,)))
            self.assertEqual([p["title"] for p in self.payloads("issue")],
                             ["A (fetta 1/3)", "Fetta 2 di 3", "C (fetta 3/3)"])
            shown = "\n".join(r["payload"] + r["key"] for r in self.conn.execute("SELECT * FROM gh_queue"))
            shown += "\n".join(r["data"] for r in self.conn.execute("SELECT data FROM events"))
            shown += "\n".join(r["value"] for r in self.conn.execute("SELECT value FROM meta"))
            self.assertNotIn(home, shown)
            self.assertEqual(len(self.syncs()), 1)
            self.assertEqual(self.plan_meta()["fallback"], [2])
            # Una nuova approvazione, con una fetta in più: la fetta 2 non ripassa dal filtro.
            again = self.plan(entries("A", secret, "C", "D"))
            self.assertEqual(again, slicing.PlanResult("queued", 1, (), (2,)))
            self.assertEqual(len(self.syncs()), 1)
            self.assertEqual(self.payloads("issue")[-1]["title"], "D (fetta 4/4)")

    def test_title_truncated_to_256(self):
        self.plan(entries("A" * 300, "B"))
        title = self.payloads("issue")[0]["title"]
        self.assertEqual(len(title), outbound.TITLE_MAX)
        self.assertEqual(title, "A" * (256 - len(" (fetta 1/2)")) + " (fetta 1/2)")
        self.assertEqual(self.payloads("issue")[1]["title"], "B (fetta 2/2)")

    def test_reapprove_merge(self):
        self.plan(entries("A", "B", "C", "D"))
        for k in range(1, 5):
            self.created(k, 10 + k)
        self.advance()
        # da 4 a 3: la 4 è tolta, con il suo numero; nessuna voce nuova; le k note tengono la loro sotto-issue
        before = self.conn.execute("SELECT count(*) FROM gh_queue").fetchone()[0]
        result = self.plan(entries("A2", "B2", "C2", after={3: (2,)}))
        self.assertEqual(result, slicing.PlanResult("queued", 0, ((4, 14),), ()))
        self.assertEqual(self.conn.execute("SELECT count(*) FROM gh_queue").fetchone()[0], before)
        plan = self.plan_meta()
        self.assertEqual((plan["n"], plan["complete"]), (3, False))
        self.assertEqual(plan["issues"], {"1": 11, "2": 12, "3": 13, "4": 14})
        self.assertEqual(plan["deps"], {"1": [], "2": [1], "3": [1, 2]})
        self.assertEqual(self.payloads("issue")[0]["title"], "A (fetta 1/4)")
        # da 3 a 5: la fetta 4 torna con la sua sotto-issue, solo la fetta 5 è nuova
        result = self.plan(entries("A", "B", "C", "D", "E"))
        self.assertEqual(result, slicing.PlanResult("queued", 1, (), ()))
        self.assertEqual([p["slot"] for p in self.payloads("issue")], [f"fetta {k}" for k in range(1, 6)])
        self.assertEqual(self.plan_meta()["issues"], {"1": 11, "2": 12, "3": 13, "4": 14})

    def test_reapprove_adds_only_new_slice(self):
        self.plan(entries("A", "B", "C"))
        self.assertEqual(self.plan(entries("A", "B", "C", "D")), slicing.PlanResult("queued", 1, (), ()))
        self.assertEqual([p["slot"] for p in self.payloads("issue")], ["fetta 1", "fetta 2", "fetta 3", "fetta 4"])
        self.assertEqual(self.payloads("issue")[-1]["title"], "D (fetta 4/4)")

    def test_reapprove_unions_dependencies(self):
        self.plan(entries("A", "B", "C", after={3: (2,)}))
        self.plan(entries("A", "B", "C", "D", after={4: (3,)}))
        # le nuove si aggiungono, quelle tolte restano (decisione 14)
        self.assertEqual(self.plan_meta()["deps"], {"1": [], "2": [1], "3": [1, 2], "4": [1, 3]})

    def test_reapprove_down_to_zero_or_one_entry(self):
        self.plan(entries("A", "B", "C"))
        self.created(1, 11)
        self.created(2, 12)
        result = self.plan([])
        self.assertEqual(result, slicing.PlanResult("queued", 0, ((2, 12), (3, None)), ()))
        plan = self.plan_meta()
        self.assertEqual((plan["n"], plan["deps"]), (1, {"1": []}))
        self.assertEqual(self.plan(entries("A")), slicing.PlanResult("queued", 0, (), ()))


class AdvanceTest(SliceCase):
    def test_advance_links_and_blocks(self):
        self.plan(entries("A", "B", "C"))
        for k in (1, 2, 3):
            self.created(k, 10 + k)
        self.assertEqual(self.advance(), 4)
        self.assertEqual(self.payloads("sub_issue"),
                         [{"parent": N, "child": 11}, {"parent": N, "child": 12}, {"parent": N, "child": 13}])
        self.assertEqual(self.payloads("blocked_by"), [{"issue": 13, "blocking": 12}])
        for kind in ("sub_issue", "blocked_by"):
            self.assertEqual({(r["issue"], r["work"]) for r in self.rows(kind)}, {(N, self.work)})
        plan = self.plan_meta()
        self.assertEqual(plan["issues"], {"1": 11, "2": 12, "3": 13})
        self.assertEqual((plan["linked"], plan["blocked"], plan["complete"]), ([1, 2, 3], ["3:2"], True))

    def test_advance_blocks_written_dependencies(self):
        self.plan(entries("A", "B", "C", "D", after={3: (2,), 4: (2, 3)}))
        for k in (1, 2, 3, 4):
            self.created(k, 10 + k)
        self.advance()
        self.assertEqual(self.payloads("blocked_by"), [{"issue": 13, "blocking": 12}, {"issue": 14, "blocking": 12},
                                                       {"issue": 14, "blocking": 13}])

    def test_advance_waits_for_numbers(self):
        self.plan(entries("A", "B", "C"))
        self.created(1, 11)
        self.assertEqual(self.advance(), 1)
        self.assertEqual(self.payloads("sub_issue"), [{"parent": N, "child": 11}])
        self.assertEqual(self.rows("blocked_by"), [])
        self.created(3, 13)
        self.assertEqual(self.advance(), 1)
        self.assertEqual(self.rows("blocked_by"), [])       # 13 dopo 12, e 12 non c'è ancora
        self.created(2, 12)
        self.assertEqual(self.advance(), 2)
        self.assertEqual(self.payloads("blocked_by"), [{"issue": 13, "blocking": 12}])

    def test_advance_marks_failed_without_number(self):
        self.plan(entries("A", "B", "C"))
        self.done(self.issue_key(1), ghqueue.FOREIGN_RESULT)
        self.abandon(self.issue_key(2))
        self.created(3, 13)
        before = self.conn.execute("SELECT count(*) FROM gh_queue WHERE kind = 'issue'").fetchone()[0]
        self.advance()
        plan = self.plan_meta()
        self.assertEqual((plan["failed"], plan["issues"], plan["complete"]), ([1, 2], {"3": 13}, False))
        self.assertEqual(self.payloads("sub_issue"), [{"parent": N, "child": 13}])
        # nessuna riprova: le voci restano come sono
        self.assertEqual(self.conn.execute("SELECT count(*) FROM gh_queue WHERE kind = 'issue'").fetchone()[0],
                         before)
        self.assertEqual(ghqueue.peek(self.conn, self.issue_key(2)).state, "abandoned")
        self.assertEqual(self.advance(), 0)

    def test_failed_slice_recovers_after_retry(self):
        self.plan(entries("A", "B"))
        self.created(1, 11)
        self.abandon(self.issue_key(2))
        self.advance()
        self.assertEqual((self.plan_meta()["failed"], self.plan_meta()["complete"]), ([2], False))
        row = self.conn.execute("SELECT id FROM gh_queue WHERE key = ?", (self.issue_key(2),)).fetchone()
        self.assertEqual(ghqueue.retry(self.conn, row["id"], now=T0), 1)
        self.advance()
        self.assertEqual(self.plan_meta()["failed"], [])      # in coda di nuovo: non più finita senza numero
        self.created(2, 12)
        self.assertEqual(self.advance(), 1)
        plan = self.plan_meta()
        self.assertEqual((plan["issues"], plan["failed"], plan["linked"], plan["complete"]),
                         ({"1": 11, "2": 12}, [], [1, 2], True))

    def test_advance_is_quiet_when_nothing_changes(self):
        self.plan(entries("A", "B", "C"))
        self.created(1, 11)
        self.assertEqual(self.advance(), 1)
        statements = []
        self.conn.set_trace_callback(statements.append)
        self.addCleanup(self.conn.set_trace_callback, None)
        self.assertEqual(self.advance(), 0)
        writes = [s for s in statements if s.split()[0].upper() in ("INSERT", "UPDATE", "DELETE", "REPLACE")]
        self.assertEqual(writes, [])

    def test_complete_plan_not_reread(self):
        self.plan(entries("A", "B"))
        self.created(1, 11)
        self.created(2, 12)
        self.advance()
        self.assertTrue(self.plan_meta()["complete"])
        statements = []
        self.conn.set_trace_callback(statements.append)
        self.addCleanup(self.conn.set_trace_callback, None)
        self.assertEqual(self.advance(), 0)
        self.assertEqual([s for s in statements if "gh_queue" in s], [])
        self.assertTrue(any("meta" in s for s in statements))      # controllo positivo: il piano si è letto

    def test_advance_off_marks_nothing(self):
        self.plan(entries("A", "B", "C"))
        for k in (1, 2, 3):
            self.created(k, 10 + k)
        before = self.plan_meta()
        self.assertEqual(self.advance(cfg=OFF_CFG), 0)
        ghqueue.set_foreign(self.conn, REPO, now=T0)
        self.assertEqual(self.advance(), 0)
        ghqueue.reopen_foreign(self.conn, REPO, now=T0)
        self.token.unlink()
        self.assertEqual(self.advance(), 0)
        after = self.plan_meta()
        self.assertEqual(after, before)
        self.assertEqual((after["linked"], after["blocked"], after["issues"]), ([], [], {}))
        self.assertEqual(self.rows("sub_issue") + self.rows("blocked_by"), [])

    def test_advance_does_not_overwrite_concurrent_reapproval(self):
        # F1 della revisione finale: l'`advance` di un altro hook ha letto il piano a 2 fette prima che una
        # riapprovazione a 4 fette prendesse il lucchetto; dentro la transazione rilegge e calcola su ciò che trova.
        self.plan(entries("A", "B"))
        self.created(1, 11)
        self.created(2, 12)
        stale = slicing._plans(self.conn, REPO)
        self.assertEqual(self.plan(entries("A", "B", "C", "D")), slicing.PlanResult("queued", 2, (), ()))
        with mock.patch.object(slicing, "_plans", return_value=stale):
            self.advance()
        plan = self.plan_meta()
        self.assertEqual((plan["n"], plan["complete"]), (4, False))
        self.created(3, 13)
        self.created(4, 14)
        self.advance()
        self.assertEqual(self.payloads("sub_issue"), [{"parent": N, "child": 10 + k} for k in range(1, 5)])
        self.assertEqual((self.plan_meta()["n"], self.plan_meta()["complete"]), (4, True))

    def test_advance_only_plans_of_the_repo(self):
        other = phases.create_work(self.conn, repo_key="github.com/prova/altro", issue=9, level="L2", now=T0)
        self.plan(entries("A", "B"))
        self.set_meta(f"{slicing.PLAN_PREFIX}{other}", "{rotto")
        self.created(1, 11)
        self.assertEqual(self.advance(), 1)
        with self.assertRaises(db.DbError):
            self.advance(repo="github.com/prova/altro")


class OtherPlansTest(SliceCase):
    def test_bad_plan_does_not_stop_the_others(self):
        # Rilievo 3: `advance` e `pending_cards` vanno avanti con gli altri piani e sollevano alla fine. Il piano
        # guasto è del lavoro più vecchio, che si legge per primo.
        bad = f"{slicing.PLAN_PREFIX}{self.work}"
        self.set_meta(bad, "{rotto")
        later = phases.create_work(self.conn, repo_key=REPO, issue=9, level="L2", now=T0)
        self.plan(entries("A", "B", "C"), work=later)
        for k in (1, 2, 3):
            self.done(self.issue_key(k, issue=9), {"number": 10 + k, "id": 1010 + k, "node_id": f"I_{10 + k}"})
        with self.assertRaises(db.DbError) as caught:
            self.advance()
        self.assertIn(bad, str(caught.exception))
        self.assertEqual(len(self.rows("sub_issue")), 3)
        self.assertEqual(self.plan_meta(later)["linked"], [1, 2, 3])
        phases.create_work(self.conn, repo_key=REPO, issue=13, level="L1", now=T0)
        with self.assertRaises(db.DbError) as caught:
            slicing.pending_cards(self.conn, REPO)
        self.assertIn(bad, str(caught.exception))
        self.assertEqual(self.plan_meta(later)["cards"], [3])     # il piano buono ha fatto il suo passo (D11)
        self.conn.execute("DELETE FROM meta WHERE key = ?", (bad,))
        self.assertEqual(slicing.pending_cards(self.conn, REPO), [(later, 9, 2, 12)])


class ParentCloseTest(SliceCase):
    """Decisione 8: `advance` mette in coda la chiusura della madre dopo il merge di una fetta, dallo stato locale,
    una sola volta per lavoro; mai per un lavoro abbandonato né senza la sotto-issue della fetta."""

    def slice_work(self, issue=13, k=3, n=3, mother=N):
        work = phases.create_work(self.conn, repo_key=REPO, issue=issue, level="L2", now=T0)
        slicing.record_slice_of(self.conn, work, mother=mother, k=k, n=n, deps=tuple(range(1, k or 1)))
        return work

    def merged(self, work=None):
        work = work or self.work
        events.record_event(self.conn, "merge_detected", {"pr": 1, "merged_at": "2026-12-10T10:00:00Z"}, now=T0,
                            work=work)
        phases.set_phase(self.conn, self.state, work, "closed", "merged", now=T0)

    def closes(self):
        return [(r["issue"], r["work"], json.loads(r["payload"])) for r in self.rows("parent_close")]

    def test_merge_of_last_slice_queues_parent_close(self):
        work = self.slice_work()
        self.assertEqual(self.advance(), 0)                 # ancora aperta: niente
        self.merged(work)
        self.assertEqual(self.advance(), 1)
        self.assertEqual(self.closes(), [(13, work, {"issue": N, "child": 13, "n": 3})])
        (row,) = self.rows("parent_close")
        self.assertEqual(row["key"], ghqueue.item_key("parent_close", REPO, 13, {"issue": N, "child": 13}))
        self.assertTrue(self.meta(f"{slicing.OF_PREFIX}{work}")["close_sent"])
        self.assertEqual(self.advance(), 0)
        self.assertEqual(len(self.rows("parent_close")), 1)
        # Un altro repo non vede la fetta.
        self.assertEqual(self.advance(repo="github.com/prova/altro"), 0)

    def test_merge_of_mother_queues_parent_close(self):
        # Anche con il piano `complete`: la chiusura è un passo a parte.
        self.plan(entries("A", "B"))
        self.created(1, 11)
        self.created(2, 12)
        self.advance()
        self.assertTrue(self.plan_meta()["complete"])
        self.merged()
        self.assertEqual(self.advance(), 1)
        self.assertEqual(self.closes(), [(N, self.work, {"issue": N, "child": 11, "n": 2})])
        plan = self.plan_meta()
        self.assertEqual((plan["close_sent"], plan["complete"]), (True, True))
        self.assertEqual(self.advance(), 0)
        self.assertEqual(len(self.rows("parent_close")), 1)

    def test_parent_close_rereads_the_key_under_the_lock(self):
        # F1: la riga del lavoro chiuso letta prima di una riapprovazione a 4 fette non riscrive il piano a 2.
        self.plan(entries("A", "B"))
        self.created(1, 11)
        self.created(2, 12)
        self.advance()
        self.merged()
        stale = slicing._closed_slices(self.conn, REPO)
        self.plan(entries("A", "B", "C", "D"))
        with mock.patch.object(slicing, "_closed_slices", return_value=stale):
            self.assertEqual(self.advance(), 1)
        self.assertEqual(self.closes(), [(N, self.work, {"issue": N, "child": 11, "n": 4})])
        plan = self.plan_meta()
        self.assertEqual((plan["n"], plan["close_sent"], plan["complete"]), (4, True, False))

    def test_merge_of_slice_without_s1_queues_nothing(self):
        # S1 non ancora nota (voce in coda), poi finita senza numero: nessuna voce, `close_sent` resta falso.
        self.plan(entries("A", "B"))
        self.created(2, 12)
        self.merged()
        self.assertEqual(self.advance(), 1)                 # solo il collegamento di S2
        self.assertEqual(self.rows("parent_close"), [])
        self.abandon(self.issue_key(1))
        self.advance()
        plan = self.plan_meta()
        self.assertEqual((plan["failed"], plan["close_sent"]), ([1], False))
        self.assertEqual(self.rows("parent_close"), [])
        # Una fetta che GitHub non ha riconosciuto (madre nulla) non chiude niente.
        work = self.slice_work(issue=14, k=None, n=None, mother=None)
        self.merged(work)
        self.assertEqual(self.advance(), 0)
        self.assertEqual(self.rows("parent_close"), [])
        self.assertFalse(self.meta(f"{slicing.OF_PREFIX}{work}")["close_sent"])
        # S1 nota dopo il merge (`board retry` della fetta 1): la voce parte al primo `advance` dopo.
        row = self.conn.execute("SELECT id FROM gh_queue WHERE key = ?", (self.issue_key(1),)).fetchone()
        self.assertEqual(ghqueue.retry(self.conn, row["id"], now=T0), 1)
        self.created(1, 11)
        self.assertEqual(self.advance(), 2)                 # il collegamento di S1 e la chiusura
        self.assertEqual(self.closes(), [(N, self.work, {"issue": N, "child": 11, "n": 2})])
        self.assertTrue(self.plan_meta()["close_sent"])

    def test_abandoned_slice_queues_nothing(self):
        work = self.slice_work()
        phases.set_phase(self.conn, self.state, work, "closed", "abandoned", now=T0)
        self.plan(entries("A", "B"))
        self.created(1, 11)
        self.advance()
        phases.set_phase(self.conn, self.state, self.work, "closed", "closed_unmerged", now=T0)
        self.assertEqual(self.advance(), 0)
        self.assertEqual(self.rows("parent_close"), [])
        self.assertFalse(self.meta(f"{slicing.OF_PREFIX}{work}")["close_sent"])
        self.assertFalse(self.plan_meta()["close_sent"])

    def test_parent_close_queued_after_queue_was_off(self):
        work = self.slice_work()
        self.token.unlink()
        self.merged(work)
        self.assertEqual(self.advance(), 0)
        self.assertEqual(self.advance(cfg=OFF_CFG), 0)
        self.assertEqual(self.rows("parent_close"), [])
        self.assertFalse(self.meta(f"{slicing.OF_PREFIX}{work}")["close_sent"])
        self.token.write_text("PROVA-123\n")
        os.chmod(self.token, 0o600)
        self.assertEqual(self.advance(), 1)
        self.assertEqual(self.closes(), [(13, work, {"issue": N, "child": 13, "n": 3})])

    def test_parent_close_for_slice_without_local_plan_queued_once(self):
        # Solo `slice_of:`: la madre non ha un piano su questa macchina.
        work = self.slice_work(issue=12, k=2, n=2)
        self.merged(work)
        self.assertEqual(self.advance(), 1)
        statements = []
        self.conn.set_trace_callback(statements.append)
        self.addCleanup(self.conn.set_trace_callback, None)
        self.assertEqual(self.advance(), 0)
        self.assertEqual([s for s in statements if s.split()[0].upper() in ("INSERT", "UPDATE", "DELETE", "REPLACE")],
                         [])
        self.assertEqual(self.closes(), [(12, work, {"issue": N, "child": 12, "n": 2})])
        self.assertIsNone(self.plan_meta())

    def test_parent_close_reads_events_only_for_candidates(self):
        # Rilievo I1: a regime `advance` non legge `events` per i lavori chiusi senza chiave di fetta né per quelli
        # con `close_sent` già vero (la ricerca di `merge_detected` è solo per i candidati).
        plain = phases.create_work(self.conn, repo_key=REPO, issue=21, level="L2", now=T0)
        for _ in range(3):
            events.record_event(self.conn, "commit", {"sha": "0" * 40}, now=T0, work=plain)
        self.merged(plain)
        work = self.slice_work()
        self.merged(work)
        self.assertEqual(self.advance(), 1)
        statements = []
        self.conn.set_trace_callback(statements.append)
        self.addCleanup(self.conn.set_trace_callback, None)
        self.assertEqual(self.advance(), 0)
        self.assertEqual([s for s in statements if "events" in s], [])
        self.assertTrue(any(slicing.OF_PREFIX in s or "meta" in s for s in statements))   # le chiavi si leggono

    def test_bad_slice_key_does_not_stop_parent_close(self):
        # Una chiave di fetta illeggibile di un lavoro unito non ferma le altre: alla fine è un `DbError`.
        bad = self.slice_work(issue=12, k=2, n=3)
        self.merged(bad)
        self.set_meta(f"{slicing.OF_PREFIX}{bad}", "{rotto")
        work = self.slice_work()
        self.merged(work)
        with self.assertRaises(db.DbError) as caught:
            self.advance()
        self.assertIn(f"{slicing.OF_PREFIX}{bad}", str(caught.exception))
        self.assertEqual(self.closes(), [(13, work, {"issue": N, "child": 13, "n": 3})])


class PrTargetTest(SliceCase):
    def target(self, work=None, cfg=CFG):
        return slicing.pr_target(self.conn, self.state, cfg, self.row(work))

    def ready_plan(self):
        self.plan(entries("A", "B"))
        self.created(1, 11)
        self.advance()
        self.done(self.link_key(11), {"parent": N, "child": 11, "id": 1011})

    def test_pr_target_states(self):
        T = slicing.SliceTarget
        self.assertIsNone(self.target())                                     # nessuna chiave
        self.plan(entries("A", "B"))
        self.assertEqual(self.target(), T(N, N, 1, 2, "pending"))           # voce `issue` della fetta 1 in coda
        # lo spento vince sulle voci `pending`
        self.assertEqual(self.target(cfg=OFF_CFG), T(N, N, 1, 2, "fallback"))
        self.created(1, 11)
        self.advance()
        self.assertEqual(self.target(), T(N, N, 1, 2, "pending"))           # `sub_issue` (N, S1) in coda
        self.done(self.link_key(11), {"parent": N, "child": 11, "id": 1011})
        self.assertEqual(self.target(), T(11, N, 1, 2, "ready"))
        ghqueue.set_foreign(self.conn, REPO, now=T0)                        # repo di un altro account
        self.assertEqual(self.target(), T(N, N, 1, 2, "fallback"))
        ghqueue.reopen_foreign(self.conn, REPO, now=T0)
        self.token.unlink()                                                  # token assente
        self.assertEqual(self.target(), T(N, N, 1, 2, "fallback"))

    def test_pr_target_fallback_on_failed_issue(self):
        self.plan(entries("A", "B"))
        self.abandon(self.issue_key(1))
        self.advance()
        self.assertEqual(self.target(), slicing.SliceTarget(N, N, 1, 2, "fallback"))

    def test_pr_target_fallback_on_abandoned_link(self):
        self.plan(entries("A", "B"))
        self.created(1, 11)
        self.advance()
        self.abandon(self.link_key(11))
        self.assertEqual(self.target(), slicing.SliceTarget(N, N, 1, 2, "fallback"))

    def test_pr_target_fallback_on_unreadable_meta(self):
        self.set_meta(f"{slicing.PLAN_PREFIX}{self.work}", "{rotto")
        self.assertEqual(self.target(), slicing.SliceTarget(None, None, None, None, "fallback"))
        self.set_meta(f"{slicing.PLAN_PREFIX}{self.work}", {"v": 1, "n": "tre"})
        self.assertEqual(self.target(), slicing.SliceTarget(None, None, None, None, "fallback"))

    def test_deeply_nested_meta_is_unreadable(self):
        # Minore 41: un JSON annidato a fondo fa sollevare `RecursionError` a `json.loads`; chi legge soltanto non
        # solleva (decisione 4), chi scrive dà `DbError` con il nome della chiave.
        deep = "[" * 200000
        plan_key, of_key = f"{slicing.PLAN_PREFIX}{self.work}", f"{slicing.OF_PREFIX}{self.work}"
        self.set_meta(plan_key, deep)
        self.assertEqual(self.target(), slicing.SliceTarget(None, None, None, None, "fallback"))
        self.assertIsNone(slicing.slice_info(self.conn, self.row()))
        self.assertIsNone(slicing.first_issue(self.conn, self.row()))
        for call in (self.advance, lambda: slicing.pending_cards(self.conn, REPO),
                     lambda: slicing.mark_cards(self.conn, self.work, [2])):
            with self.assertRaises(db.DbError) as caught:
                call()
            self.assertIn(plan_key, str(caught.exception))
        self.conn.execute("DELETE FROM meta WHERE key = ?", (plan_key,))
        self.set_meta(of_key, deep)
        self.assertEqual(self.target(), slicing.SliceTarget(None, None, None, None, "fallback"))
        self.assertIsNone(slicing.slice_info(self.conn, self.row()))
        with self.assertRaises(db.DbError) as caught:
            slicing.record_slice_of(self.conn, self.work, mother=3, k=2, n=4, deps=(1,))
        self.assertIn(of_key, str(caught.exception))

    def test_odd_keys_are_unreadable(self):
        # Rilievo 1: cifre che `int()` rifiuta (`²`) o troppe cifre: chi legge non solleva, chi scrive dà `DbError`.
        key = f"{slicing.PLAN_PREFIX}{self.work}"
        self.plan(entries("A", "B"))
        good = self.plan_meta()
        for label, field, value in (("esponente in issues", "issues", {"²": 5}),
                                    ("chiave lunghissima in issues", "issues", {"1" * 5000: 5}),
                                    ("esponente in deps", "deps", {"1": [], "²": [1]}),
                                    ("coppia di blocked lunghissima", "blocked", ["1" * 5000 + ":1"]),
                                    ("esponente in blocked", "blocked", ["2:²"]),
                                    ("quattro cifre", "issues", {"1000": 5})):
            with self.subTest(case=label):
                self.set_meta(key, {**good, field: value})
                self.assertEqual(self.target(), slicing.SliceTarget(None, None, None, None, "fallback"))
                self.assertIsNone(slicing.slice_info(self.conn, self.row()))
                self.assertIsNone(slicing.first_issue(self.conn, self.row()))
                for call in (self.advance, lambda: slicing.pending_cards(self.conn, REPO)):
                    with self.assertRaises(db.DbError) as caught:
                        call()
                    self.assertIn(key, str(caught.exception))

    def test_pr_target_later_slice(self):
        slicing.record_slice_of(self.conn, self.work, mother=3, k=2, n=4, deps=(1,))
        self.assertEqual(self.target(), slicing.SliceTarget(N, 3, 2, 4, "ready"))
        self.assertEqual(self.target(cfg=OFF_CFG), slicing.SliceTarget(N, 3, 2, 4, "ready"))
        slicing.record_slice_of(self.conn, self.work, mother=None, k=None, n=None, deps=())
        self.assertIsNone(self.target())                                     # madre nulla: fuori dalle fette
        self.set_meta(f"{slicing.OF_PREFIX}{self.work}", "[]")
        self.assertEqual(self.target(), slicing.SliceTarget(None, None, None, None, "fallback"))

    def test_pr_target_rebuilt_plan(self):
        slicing.record_plan_from_github(self.conn, self.row(), n=2, issues={1: 11, 2: 12}, deps=None, spec=None)
        self.assertEqual(self.target(), slicing.SliceTarget(11, N, 1, 2, "ready"))
        # ricostruito senza la fetta 1: non pronta
        other = phases.create_work(self.conn, repo_key=REPO, issue=9, level="L2", now=T0)
        slicing.record_plan_from_github(self.conn, self.row(other), n=2, issues={2: 12}, deps=None, spec=None)
        self.assertEqual(self.target(other), slicing.SliceTarget(9, 9, 1, 2, "fallback"))


class CardsAndInfoTest(SliceCase):
    def test_pending_cards(self):
        self.plan(entries("A", "B", "C", "D"))
        self.assertEqual(slicing.pending_cards(self.conn, REPO), [])
        for k in (1, 2, 3, 4):
            self.created(k, 10 + k)
        self.advance()
        # D11: la fetta 3 ha già un lavoro locale nello stesso repo: la sua scheda la scrive quel lavoro
        phases.create_work(self.conn, repo_key=REPO, issue=13, level="L1", now=T0)
        phases.create_work(self.conn, repo_key="github.com/prova/altro", issue=14, level="L1", now=T0)
        self.assertEqual(slicing.pending_cards(self.conn, REPO), [(self.work, N, 2, 12), (self.work, N, 4, 14)])
        self.assertEqual(self.plan_meta()["cards"], [3])
        slicing.mark_cards(self.conn, self.work, [2])
        self.assertEqual(slicing.pending_cards(self.conn, REPO), [(self.work, N, 4, 14)])
        slicing.mark_cards(self.conn, self.work, [4])
        self.assertEqual(slicing.pending_cards(self.conn, REPO), [])
        self.assertEqual(self.plan_meta()["cards"], [2, 3, 4])
        self.assertEqual(slicing.pending_cards(self.conn, "github.com/prova/altro"), [])

    def test_pending_cards_keeps_concurrent_marks(self):
        # F1: le schede segnate da un altro giro tra la lettura e la scrittura restano in `cards`.
        self.plan(entries("A", "B", "C", "D"))
        for k in (1, 2, 3, 4):
            self.created(k, 10 + k)
        self.advance()
        phases.create_work(self.conn, repo_key=REPO, issue=13, level="L1", now=T0)
        stale = slicing._plans(self.conn, REPO)
        slicing.mark_cards(self.conn, self.work, [2])
        with mock.patch.object(slicing, "_plans", return_value=stale):
            slicing.pending_cards(self.conn, REPO)
        self.assertEqual(self.plan_meta()["cards"], [2, 3])

    def test_first_issue(self):
        self.assertIsNone(slicing.first_issue(self.conn, self.row()))
        self.plan(entries("A", "B"))
        self.assertIsNone(slicing.first_issue(self.conn, self.row()))
        self.created(1, 11)
        self.advance()
        self.assertEqual(slicing.first_issue(self.conn, self.row()), 11)
        self.set_meta(f"{slicing.PLAN_PREFIX}{self.work}", "{rotto")
        self.assertIsNone(slicing.first_issue(self.conn, self.row()))

    def test_slice_info(self):
        self.assertIsNone(slicing.slice_info(self.conn, self.row()))
        self.plan(entries("A", "B", "C", after={3: (2,)}))
        self.assertEqual(slicing.slice_info(self.conn, self.row()),
                         {"slice_of": {"mother": N, "k": 1, "n": 3, "plan": {"1": [], "2": [1], "3": [1, 2]}},
                          "depends_on": []})
        other = phases.create_work(self.conn, repo_key=REPO, issue=13, level="L2", now=T0)
        slicing.record_slice_of(self.conn, other, mother=N, k=3, n=3, deps=(2, 1))
        self.assertEqual(slicing.slice_info(self.conn, self.row(other)),
                         {"slice_of": {"mother": N, "k": 3, "n": 3}, "depends_on": [1, 2]})
        slicing.record_slice_of(self.conn, other, mother=None, k=None, n=None, deps=())
        self.assertEqual(slicing.slice_info(self.conn, self.row(other)),
                         {"slice_of": {"mother": None, "k": None, "n": None}, "depends_on": []})
        self.set_meta(f"{slicing.OF_PREFIX}{other}", "{rotto")
        self.assertIsNone(slicing.slice_info(self.conn, self.row(other)))
        self.set_meta(f"{slicing.PLAN_PREFIX}{self.work}", "{rotto")
        self.assertIsNone(slicing.slice_info(self.conn, self.row()))

    def test_record_slice_of(self):
        slicing.record_slice_of(self.conn, self.work, mother=3, k=2, n=4, deps=(1,))
        self.assertEqual(self.meta(f"{slicing.OF_PREFIX}{self.work}"),
                         {"v": 1, "mother": 3, "k": 2, "n": 4, "deps": [1], "close_sent": False})
        for bad in ({"mother": 3, "k": None, "n": 4}, {"mother": True, "k": 2, "n": 4}, {"mother": 3, "k": 5, "n": 4},
                    {"mother": 3, "k": 0, "n": 4}, {"mother": 3, "k": 2, "n": None}):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    slicing.record_slice_of(self.conn, self.work, deps=(), **bad)

    def test_record_plan_from_github(self):
        slicing.record_plan_from_github(self.conn, self.row(), n=4, issues={1: 11, 2: 12, 4: 14},
                                        deps={1: (), 2: (1,), 3: (1, 2), 4: (1, 3)}, spec="docs/spec.md")
        self.assertEqual(self.plan_meta(), {
            "v": 1, "repo_key": REPO, "mother": N, "spec": "docs/spec.md", "n": 4,
            "deps": {"1": [], "2": [1], "3": [1, 2], "4": [1, 3]}, "fallback": [],
            "issues": {"1": 11, "2": 12, "4": 14}, "failed": [3], "linked": [1, 2, 4],
            "blocked": ["2:1", "3:1", "3:2", "4:1", "4:3"], "cards": [1, 2, 4], "close_sent": False,
            "complete": True})
        # senza spec: dipendenze vuote; il piano complete non si rilegge e non si ricollega
        other = phases.create_work(self.conn, repo_key=REPO, issue=9, level="L2", now=T0)
        slicing.record_plan_from_github(self.conn, self.row(other), n=2, issues={1: 21, 2: 22}, deps=None,
                                        spec=None)
        plan = self.plan_meta(other)
        self.assertEqual((plan["deps"], plan["blocked"], plan["spec"], plan["failed"]), ({}, [], None, []))
        self.assertEqual(self.advance(), 0)
        self.assertEqual(self.rows("sub_issue"), [])
        # una nuova approvazione sulla madre ricostruita la rimette a non completa e crea solo la fetta mancante
        result = self.plan(entries("A", "B", "C", "D"))
        self.assertEqual(result, slicing.PlanResult("queued", 1, (), ()))
        body = f"Fetta 3 di 4 del lavoro #{N}.\n\ntollgate: fetta 3/4 di #{N}"
        self.assertEqual(self.payloads("issue"), [{"title": "C (fetta 3/4)", "slot": "fetta 3", "body": body}])
        plan = self.plan_meta()
        self.assertEqual((plan["complete"], plan["failed"], plan["issues"]), (False, [], {"1": 11, "2": 12, "4": 14}))
        # un piano locale già scritto non si sovrascrive (rilievo 8): perderebbe fallback, close_sent e cards
        before = self.plan_meta()
        with self.assertRaises(ValueError) as caught:
            slicing.record_plan_from_github(self.conn, self.row(), n=2, issues={1: 11}, deps=None, spec=None)
        self.assertIn("piano", str(caught.exception))
        self.assertEqual(self.plan_meta(), before)
        fresh = phases.create_work(self.conn, repo_key=REPO, issue=10, level="L2", now=T0)
        with self.assertRaises(ValueError):
            slicing.record_plan_from_github(self.conn, self.row(fresh), n=2, issues={3: 13}, deps=None, spec=None)
        # Minore 16: n oltre `MAX_SLICES` farebbe un piano che la lettura rifiuta per sempre: si rifiuta subito.
        with self.assertRaises(ValueError):
            slicing.record_plan_from_github(self.conn, self.row(fresh), n=specdoc.MAX_SLICES + 1, issues={1: 11},
                                            deps=None, spec=None)
        self.assertIsNone(self.plan_meta(fresh))
        slicing.record_plan_from_github(self.conn, self.row(fresh), n=specdoc.MAX_SLICES, issues={1: 11},
                                        deps=None, spec=None)
        self.assertEqual(self.plan_meta(fresh)["n"], specdoc.MAX_SLICES)

    def test_bad_meta_is_db_error_for_writers(self):
        key = f"{slicing.PLAN_PREFIX}{self.work}"
        for bad in ("{rotto", "[]", json.dumps({"v": 1, "n": "tre"}), json.dumps({"v": 2})):
            with self.subTest(bad=bad):
                self.set_meta(key, bad)
                for name, call in (("plan_slices", lambda: self.plan(entries("A", "B"))),
                                   ("advance", self.advance),
                                   ("pending_cards", lambda: slicing.pending_cards(self.conn, REPO)),
                                   ("mark_cards", lambda: slicing.mark_cards(self.conn, self.work, [2]))):
                    with self.assertRaises(db.DbError) as caught:
                        call()
                    self.assertIn(key, str(caught.exception), name)
                self.assertIsNone(slicing.slice_info(self.conn, self.row()))
                self.assertIsNone(slicing.first_issue(self.conn, self.row()))
        self.set_meta(key, {"v": 1, "n": 2})
        self.set_meta(f"{slicing.OF_PREFIX}{self.work}", "{rotto")
        with self.assertRaises(db.DbError) as caught:
            slicing.record_slice_of(self.conn, self.work, mother=3, k=2, n=4, deps=(1,))
        self.assertIn(f"{slicing.OF_PREFIX}{self.work}", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
