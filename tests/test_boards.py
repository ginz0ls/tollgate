"""Il produttore delle schede (C4b, Task 6; decisioni 4, 6, 9, 12, 13 e 18).

I banchi (`hookkit.Lab`, `flowkit.FlowLab`) danno al repo un `origin` locale con `insteadOf`: `git remote get-url`
lo espande, quindi la chiave del repo sarebbe un percorso e le bacheche resterebbero spente. `github` toglie
`insteadOf` (gli hook non fanno `fetch`) e porta il lavoro sulla chiave di github.com; `GIT_ALLOW_PROTOCOL=file`
impedisce comunque a `git` di andare in rete. Il token è `PROVA-123` (`board_token`), lo stato è sempre `TempState`."""
import getpass
import io
import json
import os
import re
import shutil
import sqlite3
import subprocess
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock

from tests.flowkit import SESSION as FLOW_SESSION, FlowLab
from tests.helpers import ROOT, board_token, git as run_git
from tests.hookkit import SESSION, T0, Lab, sample
from tests.test_check_effects import approve, mcp
from tests.test_check_stops import post as question_post, pre as question_pre
from tests.test_openpr import pr
from tests.test_sync import SyncCase
from tollgate_analysis import boardview, outbound
from tollgate_core import (acts, board_cli, boards, clock, config, db, events, ghdrain, ghqueue, paths, phases,
                           reviews, sizes, tasks)
from tollgate_hooks import runner

ORIGIN = "https://github.com/prova/flow.git"
REPO = "github.com/prova/flow"
TITLE = "flow · tollgate"
TOML = 'schema_version = 1\n[gate]\nmode = "protected"\n[commands]\nverify = "true"\ngate = ["verify"]\n'
CFG = config.load_config_text(TOML)
EFFECTS_TOML = TOML + '[external_effects]\nmcp_allow = ["mcp__lettura__*"]\n'
EID = re.compile(r"approve effect (e-[0-9a-f]{8})")


def github(lab, repo_key=REPO, url=ORIGIN) -> None:
    """Il banco su github.com: `origin` senza `insteadOf` (nessun `fetch` dopo) e il lavoro sulla chiave `repo_key`."""
    run_git(lab.main, "config", "--unset-all", f"url.{lab.origin}.insteadOf")
    run_git(lab.main, "config", "remote.origin.url", url)
    lab.conn.execute("UPDATE work_items SET repo_key = ?", (repo_key,))


def advance(lab, to: str, at) -> None:
    """Il lavoro alla fase dopo, con la causa che la sequenza vuole."""
    row = phases.get_work(lab.conn, lab.work)
    cause = phases._FORWARD_CONDITION.get((row["phase"], to), "advance")
    phases.set_phase(lab.conn, lab.ts.state, lab.work, to, cause, now=at)


def rows(conn, kind="field_value") -> list:
    return conn.execute("SELECT * FROM gh_queue WHERE kind = ? ORDER BY id", (kind,)).fetchall()


def card(conn, issue=7) -> dict:
    """I valori in coda della scheda dell'issue: campo -> valore."""
    out = {}
    for row in rows(conn):
        payload = json.loads(row["payload"])
        if row["issue"] == issue:
            out[payload["field"]] = payload["value"]
    return out


def revs(conn, issue=7) -> dict:
    return {json.loads(r["payload"])["field"]: r["rev"] for r in rows(conn) if r["issue"] == issue}


def repo_card(conn, repo_key=REPO):
    found = [r for r in rows(conn, "repo_card") if r["repo_key"] == repo_key]
    return (json.loads(found[0]["payload"]), found[0]["rev"]) if found else (None, 0)


def syncs(conn) -> list[dict]:
    return [json.loads(r["data"]) for r in conn.execute("SELECT data FROM events WHERE type = 'sync' ORDER BY seq")]


def meta(conn, key):
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return None if row is None else json.loads(row["value"])


class BoardsCase(unittest.TestCase):
    def setUp(self):
        board_token(self)
        patch = mock.patch.dict(os.environ, {"GIT_ALLOW_PROTOCOL": "file"})
        patch.start()
        self.addCleanup(patch.stop)
        os.environ.pop(ghdrain.KICK_ENV, None)

    def lab(self, *, size="medium", repo_key=REPO, url=ORIGIN, **kw):
        kw.setdefault("origin_url", url)
        lab = Lab(**kw)
        self.addCleanup(lab.close)
        github(lab, repo_key, url)
        if lab.work is not None and size:
            sizes.set_by_user(lab.conn, lab.work, size, "prova", now=T0)
        return lab

    def refresh(self, lab, at=None, *, cfg=CFG, repo=REPO, **kw):
        lab.now = at or lab.now + timedelta(seconds=1)
        return boards.refresh(lab.conn, lab.ts.state, cfg, repo, now=lab.now, **kw)

    def event(self, lab, at=None, work=None, type_="commit"):
        lab.now = at or lab.now + timedelta(seconds=1)
        return events.record_event(lab.conn, type_, {"sha": "0" * 40}, now=lab.now,
                                   work=work if work is not None else lab.work)

    def kicked(self) -> list:
        """`ghdrain.kick` sostituito: registra `urgent`, non avvia niente."""
        calls = []

        def kick(conn, state, *, now, urgent=False):
            calls.append(urgent)
            return False
        patch = mock.patch.object(ghdrain, "kick", kick)
        patch.start()
        self.addCleanup(patch.stop)
        return calls

    def hook(self, lab, payload, *, kick=True, now=None):
        lab.now = now or lab.now + timedelta(seconds=1)
        return runner.run_hook(payload["hook_event_name"], json.dumps(payload), env=lab.ts.env(), now=lab.now,
                               plugin_root=lab.plugin_root, kick=kick)

    def spy(self) -> list:
        """`boards.refresh` con un registratore: le chiavi del repo con cui gira."""
        calls, real = [], boards.refresh

        def spy(conn, state, cfg, repo_key, **kw):
            calls.append(repo_key)
            return real(conn, state, cfg, repo_key, **kw)
        patch = mock.patch.object(boards, "refresh", spy)
        patch.start()
        self.addCleanup(patch.stop)
        return calls

    def session_start(self, lab, cwd=None):
        return sample("SessionStart-none", session_id=lab.session, cwd=str(cwd or lab.wt))


class CardValuesTest(BoardsCase):
    def test_card_values_only_safe_values(self):
        lab = self.lab(level="L2", phase="execution")
        conn, work = lab.conn, lab.work
        for n in range(1, 8):
            tasks.add_task(conn, work, n, source="plan", now=T0)
        for n in range(1, 4):
            for step in ("start", "report_done", "approved"):
                tasks.task_event(conn, work, n, step, now=T0)
        tasks.add_task(conn, work, 8, source="fix", kind="fix", now=T0)     # un task di correzione non conta
        cycle = reviews.open_cycle(conn, work, sha="0" * 40, patch_id=None, code="c0de", reviewers=["revisore"],
                                   now=T0)
        reviews.add_report(conn, work, cycle, source="revisore", outcome="needs_fix",
                           findings=[{"severity": "major", "text": f"RILIEVO-SEGRETO {i}"} for i in range(3)],
                           rejected=[], blocking_rules=set(), known_rules=set(), now=T0)
        judged = reviews.to_verify(conn, work, cycle, max_findings=15, now=T0)
        reviews.apply_verification(conn, work, cycle, [{"id": r["id"], "verification": "confirmed", "reason": "ok"}
                                                       for r in judged], now=T0)
        self.assertEqual(reviews.close_cycle(conn, lab.ts.state, work, cycle, now=T0), "needs_fix")
        phases.open_block(conn, lab.ts.state, work, "needs_you", "BLOCCO-SEGRETO motivo", now=T0)
        events.record_event(conn, "cost", {"agent": "a1", "tokens": 12345, "task": 1}, now=T0, work=work)
        last = T0 + timedelta(minutes=7, seconds=30)
        events.record_event(conn, "commit", {"sha": "1" * 40}, now=last, work=work)
        # un `sync` dopo non è attività
        events.record_event(conn, "sync", {"item": 1, "kind": "repo_card", "outcome": "done", "attempts": 0,
                                           "error_class": None}, now=last + timedelta(hours=1), work=work)
        row = phases.get_work(conn, work)
        values = boards.card_values(conn, row, now=last + timedelta(hours=2))
        self.assertEqual(values, {
            "Status": {"option": "Aspetta te"}, "Fase": {"text": "bloccato"},
            "A chi tocca": {"text": "una tua decisione"}, "Livello": {"text": "L2"}, "Taglia": {"text": "medio"},
            "Task": {"text": "3/7"}, "Revisione": {"text": "da correggere (3 rilievi)"}, "Blocchi": {"number": 1},
            "Token (migliaia)": {"number": 12}, "PR": {"text": "—"},
            "Ultima attività": {"text": boardview.minute(clock.fmt(last))}})
        self.assertEqual(values["Ultima attività"], {"text": "2026-10-09 10:07"})
        text = json.dumps(values, ensure_ascii=False)
        for secret in ("RILIEVO-SEGRETO", "BLOCCO-SEGRETO", str(lab.wt), "tg/7-demo"):
            self.assertNotIn(secret, text)
        # Ogni valore è di un elenco chiuso, un numero, un `#<n>` o un'ora `AAAA-MM-GG HH:MM`.
        self.assertIn(values["Status"]["option"], boardview.COLUMNS)

    def test_wait_items_effect_veto_superseded(self):
        lab = self.lab()
        conn = lab.conn
        veto = events.record_event(conn, "veto", {"event": "pre_bash", "rule": "effects", "reason": "x"}, now=lab.now,
                                   session=SESSION, work=lab.work)
        events.record_event(conn, "veto", {"event": "pre_bash", "rule": "bash", "reason": "x"}, now=lab.now,
                            session=SESSION, work=None)
        row = phases.get_work(conn, lab.work)
        self.assertEqual(boards.wait_items(conn, row), [boardview.WaitItem("effect_veto", str(veto), veto, False)])
        self.assertEqual(boardview.shown_turn(row["phase"], boards.wait_items(conn, row)), "decision")
        # (b) un hook della stessa sessione dopo l'ora del veto
        conn.execute("INSERT OR REPLACE INTO session_seen (session, last_seen) VALUES (?, ?)",
                     (SESSION, clock.fmt(lab.now + timedelta(seconds=1))))
        self.assertTrue(boards.wait_items(conn, row)[0].superseded)
        conn.execute("UPDATE session_seen SET last_seen = ?", (clock.fmt(lab.now),))
        self.assertFalse(boards.wait_items(conn, row)[0].superseded)
        # (a) un evento del lavoro dopo il veto che non è `sync`
        events.record_event(conn, "sync", {"item": 1}, now=lab.now, work=lab.work)
        self.assertFalse(boards.wait_items(conn, row)[0].superseded)
        self.event(lab)
        self.assertTrue(boards.wait_items(conn, row)[0].superseded)


class RefreshTest(BoardsCase):
    def test_refresh_off_without_token(self):
        lab = self.lab()
        enabled_off = config.load_config_text(TOML + "[board]\nenabled = false\n")
        with mock.patch.dict(os.environ):
            os.environ.pop("TOLLGATE_BOARD_TOKEN_FILE")
            self.assertEqual(self.refresh(lab), boards.RefreshResult(0, 0, True, 0))
        self.assertEqual(self.refresh(lab, cfg=enabled_off), boards.RefreshResult(0, 0, True, 0))
        self.assertEqual(self.refresh(lab, repo=str(lab.origin).lower()), boards.RefreshResult(0, 0, True, 0))
        ghqueue.set_foreign(lab.conn, REPO, now=lab.now)
        self.assertEqual(self.refresh(lab), boards.RefreshResult(0, 0, True, 0))
        self.assertEqual(lab.conn.execute("SELECT count(*) FROM gh_queue").fetchone()[0], 0)
        self.assertIsNone(meta(lab.conn, boards.SEEN_PREFIX + REPO))
        # Controllo positivo: tolto il segno, lo stesso giro mette in coda.
        ghqueue.reopen_foreign(lab.conn, REPO, now=lab.now)
        result = self.refresh(lab)
        self.assertEqual((result.off, result.works), (False, 1))
        self.assertEqual(result.submitted, 12)
        self.assertEqual(len(rows(lab.conn)), 11)

    def test_refresh_only_after_new_events(self):
        lab = self.lab()
        first = self.refresh(lab)
        self.assertEqual((first.works, first.submitted), (1, 12))
        seq = boards.last_event_seq(lab.conn)
        self.assertEqual(meta(lab.conn, boards.SEEN_PREFIX + REPO), {"seq": seq, "effect_wait": False})
        self.assertEqual(self.refresh(lab), boards.RefreshResult(0, 0, False, 0))
        self.event(lab)
        again = self.refresh(lab)
        self.assertEqual(again.works, 1)
        self.assertEqual(meta(lab.conn, boards.SEEN_PREFIX + REPO)["seq"], seq + 1)

    def test_sync_events_do_not_retrigger(self):
        lab = self.lab()
        self.event(lab, T0 + timedelta(minutes=5))
        self.refresh(lab)
        before = card(lab.conn)["Ultima attività"]
        self.assertEqual(before, {"text": "2026-10-09 10:05"})
        # Uno svuotamento registra solo `sync` (anche con il lavoro).
        for row in rows(lab.conn):
            ghqueue.mark_done(lab.conn, row["id"], row["rev"], {"id": "x"}, now=lab.now + timedelta(minutes=9))
            ghdrain._sync(lab.conn, row["id"], row["kind"], row["work"], "done", 0, None,
                          lab.now + timedelta(minutes=9))
        self.assertEqual(self.refresh(lab, lab.now + timedelta(minutes=20)), boards.RefreshResult(0, 0, False, 0))
        self.assertEqual(card(lab.conn)["Ultima attività"], before)
        # Controllo positivo: un evento vero sì.
        self.event(lab, T0 + timedelta(minutes=40))
        self.assertEqual(self.refresh(lab).works, 1)
        self.assertEqual(card(lab.conn)["Ultima attività"], {"text": "2026-10-09 10:40"})

    def test_answered_read_once_per_round(self):
        # m3: le domande risposte si leggono una volta per giro, non per lavoro.
        from tollgate_core import snapshot
        lab = self.lab()
        other = phases.create_work(lab.conn, repo_key=REPO, issue=3, level="L1", now=T0)
        sizes.set_by_user(lab.conn, other, "medium", "prova", now=T0)
        with mock.patch.object(snapshot, "answered_ids", wraps=snapshot.answered_ids) as spy:
            self.assertEqual(self.refresh(lab).works, 2)
        self.assertEqual(spy.call_count, 1)

    def test_refresh_small_work_has_no_card(self):
        lab = self.lab(size="small")
        result = self.refresh(lab)
        self.assertEqual((result.works, result.submitted), (1, 1))
        self.assertEqual(rows(lab.conn), [])
        self.assertEqual(repo_card(lab.conn)[0]["phase"], "esecuzione")
        sizes.set_by_user(lab.conn, lab.work, "large", "prova", now=lab.now)
        self.refresh(lab)
        self.assertEqual(card(lab.conn)["Taglia"], {"text": "grande"})

    def test_refresh_growing_work_gets_card(self):
        lab = self.lab(size=None)
        self.refresh(lab)
        self.assertEqual(rows(lab.conn), [])
        sizes.set_by_user(lab.conn, lab.work, "medium", "prova", now=lab.now)
        self.refresh(lab)
        values = card(lab.conn)
        self.assertEqual(set(values), {boardview.STATUS_FIELD, *boardview.WORK_FIELDS})
        self.assertEqual((values["Status"], values["Taglia"]), ({"option": "In corso"}, {"text": "medio"}))
        payload = json.loads(rows(lab.conn)[0]["payload"])
        self.assertEqual((payload["project"], payload["target"], payload["issue"]), (TITLE, "issue", 7))

    def test_project_board_off(self):
        lab = self.lab()
        off = config.load_config_text(TOML + "[board]\nproject_board = false\n")
        result = self.refresh(lab, cfg=off)
        self.assertEqual((result.works, result.submitted, result.off), (1, 1, False))
        self.assertEqual(rows(lab.conn), [])
        self.assertIsNotNone(repo_card(lab.conn)[0])
        self.event(lab)
        self.refresh(lab)
        self.assertEqual(len(rows(lab.conn)), 11)

    def test_soft_fields_throttled(self):
        lab = self.lab()
        self.refresh(lab)
        start = lab.now
        events.record_event(lab.conn, "cost", {"agent": "a", "tokens": 5000, "task": None},
                            now=start + timedelta(minutes=1), work=lab.work)
        self.refresh(lab, start + timedelta(minutes=1))
        self.assertEqual(revs(lab.conn)["Token (migliaia)"], 1)
        self.assertEqual(revs(lab.conn)["Ultima attività"], 1)
        self.assertEqual(card(lab.conn)["Token (migliaia)"], {"number": 0})
        # Passata la soglia, al primo evento sì.
        events.record_event(lab.conn, "cost", {"agent": "a", "tokens": 7000, "task": None},
                            now=start + timedelta(minutes=11), work=lab.work)
        self.refresh(lab, start + timedelta(minutes=11))
        self.assertEqual(card(lab.conn)["Token (migliaia)"], {"number": 7})
        self.assertEqual(revs(lab.conn)["Token (migliaia)"], 2)
        # Con un altro campo cambiato, subito.
        events.record_event(lab.conn, "cost", {"agent": "a", "tokens": 9000, "task": None},
                            now=start + timedelta(minutes=12), work=lab.work)
        advance(lab, "review", start + timedelta(minutes=12))
        self.refresh(lab, start + timedelta(minutes=12))
        self.assertEqual((card(lab.conn)["Token (migliaia)"], card(lab.conn)["Fase"]),
                         ({"number": 9}, {"text": "revisione"}))

    def test_repo_card_two_open_works(self):
        lab = self.lab()
        other = phases.create_work(lab.conn, repo_key=REPO, issue=3, level="L1", now=T0)
        self.refresh(lab)
        payload, rev = repo_card(lab.conn)
        self.assertEqual((payload["phase"], rev), ("piano", 1))         # l'issue più bassa
        for k in range(3):
            self.event(lab, work=other)
            self.refresh(lab)
        self.assertEqual(repo_card(lab.conn)[1], 1)
        advance(lab, "review", lab.now)
        self.refresh(lab)
        self.assertEqual(repo_card(lab.conn)[1], 1)         # la fase dell'issue 7 non è quella mostrata

    def test_repo_card_throttled(self):
        lab = self.lab()
        start = lab.now
        self.refresh(lab, start)
        self.assertEqual(meta(lab.conn, boards.CARD_AT_PREFIX + REPO), {"at": clock.fmt(start), "phase": "esecuzione"})
        for k in (1, 2):
            self.event(lab, start + timedelta(seconds=60 * k))
            self.refresh(lab, start + timedelta(seconds=60 * k))
        payload, rev = repo_card(lab.conn)
        self.assertEqual((rev, payload["last"]), (1, "2026-10-09 10:00"))
        self.assertEqual(meta(lab.conn, boards.CARD_AT_PREFIX + REPO), {"at": clock.fmt(start), "phase": "esecuzione"})
        advance(lab, "review", start + timedelta(seconds=180))
        self.refresh(lab, start + timedelta(seconds=180))
        payload, rev = repo_card(lab.conn)
        self.assertEqual((rev, payload["phase"]), (2, "revisione"))
        # Passata la soglia dall'ultimo invio deciso, anche solo `last`.
        self.event(lab, start + timedelta(seconds=181 + boards.REPO_CARD_MIN_S))
        self.refresh(lab, start + timedelta(seconds=181 + boards.REPO_CARD_MIN_S))
        self.assertEqual(repo_card(lab.conn)[1], 3)

    def test_project_title_lowercase(self):
        # Revisione del Task 5: il titolo dal nome minuscolo dello slug, come lo confronta `ghops.set_field`.
        url = "https://github.com/Prova/Flow-App.git"
        key = paths.repo_key(url)
        self.assertEqual(key, "github.com/prova/flow-app")
        lab = self.lab(repo_key=key, url=url)
        self.hook(lab, sample("PostToolUse-Bash", session_id=lab.session, cwd=str(lab.wt),
                              tool_input={"command": "ls"}, tool_response={"stdout": ""}), kick=False)
        projects = {json.loads(r["payload"])["project"] for r in rows(lab.conn)}
        self.assertEqual(projects, {"flow-app · tollgate"})
        self.assertEqual(repo_card(lab.conn, key)[0]["repo"], "flow-app")


class RefusedTest(BoardsCase):
    def setUp(self):
        super().setUp()
        patch = mock.patch.object(getpass, "getuser", lambda: "ziggy")
        patch.start()
        self.addCleanup(patch.stop)

    def status_text(self, lab) -> str:
        out = io.StringIO()
        board_cli.status(lab.ts.state, as_json=False, out=out)
        return out.getvalue()

    def test_rejected_payload_not_resubmitted(self):
        repo = "github.com/prova/ziggy"
        lab = self.lab(size="small", repo_key=repo, url="https://github.com/prova/ziggy.git")
        for _ in range(3):
            self.event(lab)
            self.refresh(lab, repo=repo)
        skipped = [s for s in syncs(lab.conn) if s["outcome"] == "skipped"]
        self.assertEqual([(s["kind"], s["reason"]) for s in skipped], [("repo_card", "forbidden")])
        self.assertEqual(rows(lab.conn, "repo_card"), [])
        refused = boards.refused(lab.conn)[repo]
        self.assertEqual(list(refused.values())[0]["codes"], ["user"])
        self.assertIn(f"bacheche: {repo}: 1 scritta rifiutata dal filtro (user)\n", self.status_text(lab))
        # Un payload accettato toglie la chiave.
        with mock.patch.object(getpass, "getuser", lambda: "altro"):
            self.event(lab)
            self.refresh(lab, lab.now + timedelta(hours=2), repo=repo)
        self.assertEqual(len(rows(lab.conn, "repo_card")), 1)
        self.assertNotIn(repo, boards.refused(lab.conn))
        self.assertNotIn("rifiutat", self.status_text(lab))

    def test_word_in_repo_name_refuses_every_key(self):
        # D14: un repo il cui nome contiene come parola il nome utente.
        repo = "github.com/prova/app-ziggy"
        lab = self.lab(repo_key=repo, url="https://github.com/prova/app-ziggy.git")
        self.event(lab)
        self.refresh(lab, repo=repo)
        self.assertEqual(lab.conn.execute("SELECT count(*) FROM gh_queue").fetchone()[0], 0)
        skipped = [s for s in syncs(lab.conn) if s["outcome"] == "skipped"]
        self.assertEqual(len(skipped), 12)
        self.assertEqual(len(boards.refused(lab.conn)[repo]), 12)
        self.assertIn(f"bacheche: {repo}: 12 scritte rifiutate dal filtro (user)\n", self.status_text(lab))
        self.event(lab)
        self.refresh(lab, repo=repo)        # stesso minuto: payload uguali, nessun `sync` in più
        self.assertEqual(len([s for s in syncs(lab.conn) if s["outcome"] == "skipped"]), 12)
        # I1: un minuto dopo cambiano `Ultima attività` e `last`, non il campo rifiutato (`project`, `repo`): la
        # chiave non si ripropone.
        for minutes in (1, 2, 15):
            self.event(lab, lab.now + timedelta(minutes=minutes))
            events.record_event(lab.conn, "cost", {"agent": "a", "tokens": 3000 * minutes, "task": None},
                                now=lab.now, work=lab.work)
            self.refresh(lab, repo=repo)
            self.assertEqual(len([s for s in syncs(lab.conn) if s["outcome"] == "skipped"]), 12)
        self.assertEqual(len(boards.refused(lab.conn)[repo]), 12)

    def test_submit_card_refused_and_signals(self):
        # m2: `submit_card` da sola: un campo accettato, uno rifiutato e ricordato, `progress.signals`; il rifiuto si
        # riprova solo quando cambia il campo rifiutato (I1).
        lab = self.lab()
        progress = boards.RefreshProgress()

        def submit(fase):
            values = {"Status": {"option": "In corso"}, "Fase": {"text": fase}}
            return boards.submit_card(lab.conn, lab.ts.state, CFG, REPO, 7, 7, values, work=lab.work, now=lab.now,
                                      progress=progress)

        def skipped():
            return [s for s in syncs(lab.conn) if s["outcome"] == "skipped"]
        first = submit("/home/qualcuno/x")
        self.assertEqual([r.outcome for r in first], ["queued", "skipped"])
        self.assertEqual(progress.signals, 1)
        self.assertEqual([(p.field, p.code) for p in first[1].problems], [("value", "abs_path")])
        self.assertEqual(list(card(lab.conn)), ["Status"])
        [(key, entry)] = boards.refused(lab.conn)[REPO].items()
        self.assertEqual((key.split("|")[-1], entry["codes"]), ("Fase", ["abs_path"]))
        self.assertEqual([r.outcome for r in submit("/home/qualcuno/x")], ["kept"])
        self.assertEqual((progress.signals, len(skipped())), (1, 1))
        # cambia il campo rifiutato: si riprova
        self.assertEqual([r.outcome for r in submit("/tmp/altro")], ["kept", "skipped"])
        self.assertEqual(len(skipped()), 2)
        # accettato: la chiave esce dalla memoria
        self.assertEqual([r.outcome for r in submit("esecuzione")], ["kept", "queued"])
        self.assertNotIn(REPO, boards.refused(lab.conn))
        self.assertEqual(progress.signals, 1)

    def test_refused_key_same_as_submit_key(self):
        lab = self.lab()
        seen, real = [], ghqueue.submit

        def spy(conn, state, cfg, kind, repo_key, issue, payload, **kw):
            result = real(conn, state, cfg, kind, repo_key, issue, payload, **kw)
            seen.append((ghqueue.item_key(kind, repo_key, issue, payload), result))
            return result
        with mock.patch.object(ghqueue, "submit", spy):
            self.refresh(lab)
        self.assertEqual(len(seen), 12)
        for key, result in seen:
            self.assertEqual(result.outcome, "queued")
            self.assertEqual(key, result.key)

    def test_closed_work_cleans_meta(self):
        repo = "github.com/prova/ziggy"
        lab = self.lab(repo_key=repo, url="https://github.com/prova/ziggy.git")
        self.refresh(lab, repo=repo)
        self.assertEqual(len(boards.refused(lab.conn)[repo]), 12)
        phases.set_phase(lab.conn, lab.ts.state, lab.work, "closed", "abandoned", now=lab.now)
        self.refresh(lab, repo=repo)
        left = boards.refused(lab.conn)[repo]
        self.assertEqual([k.split("|")[0] for k in left], ["repo_card"])

    def test_closed_then_new_work_keeps_keys(self):
        repo = "github.com/prova/ziggy"
        lab = self.lab(repo_key=repo, url="https://github.com/prova/ziggy.git")
        self.refresh(lab, repo=repo)
        phases.set_phase(lab.conn, lab.ts.state, lab.work, "closed", "abandoned", now=lab.now)
        new = phases.create_work(lab.conn, repo_key=repo, issue=7, level="L1", now=lab.now)
        sizes.set_by_user(lab.conn, new, "medium", "prova", now=lab.now)
        self.refresh(lab, repo=repo)
        self.assertEqual(len(boards.refused(lab.conn)[repo]), 12)


class ClosedWorksTest(BoardsCase):
    def test_closed_before_first_seen_ignored(self):
        lab = self.lab()
        phases.set_phase(lab.conn, lab.ts.state, lab.work, "closed", "abandoned", now=lab.now)
        result = self.refresh(lab)
        self.assertEqual((result.works, rows(lab.conn)), (0, []))
        # Controllo positivo: con un giro prima, la chiusura arriva.
        other = self.lab()
        self.refresh(other)
        phases.set_phase(other.conn, other.ts.state, other.work, "closed", "abandoned", now=other.now)
        self.assertEqual(self.refresh(other).works, 1)
        self.assertEqual(card(other.conn)["Status"], {"option": "Fatto"})

    def test_close_seen_by_seq_not_time(self):
        lab = self.lab()
        self.refresh(lab, T0 + timedelta(minutes=30))           # il giro di un'altra sessione, più avanti
        phases.set_phase(lab.conn, lab.ts.state, lab.work, "closed", "abandoned", now=T0 + timedelta(minutes=5))
        result = self.refresh(lab, T0 + timedelta(minutes=31))
        self.assertEqual(result.works, 1)
        values = card(lab.conn)
        self.assertEqual((values["Status"], values["Fase"], values["A chi tocca"]),
                         ({"option": "Fatto"}, {"text": "chiuso"}, {"text": "agente"}))

    def test_closed_then_new_work_same_issue(self):
        lab = self.lab()
        self.refresh(lab)
        phases.set_phase(lab.conn, lab.ts.state, lab.work, "closed", "abandoned", now=lab.now)
        new = phases.create_work(lab.conn, repo_key=REPO, issue=7, level="L1", now=lab.now)
        sizes.set_by_user(lab.conn, new, "medium", "prova", now=lab.now)
        result = self.refresh(lab)
        self.assertEqual(result.works, 2)
        values = card(lab.conn)
        self.assertEqual((values["Status"], values["Fase"]), ({"option": "In corso"}, {"text": "piano"}))

    def test_size_down_keeps_card(self):
        lab = self.lab()
        self.refresh(lab)
        sizes.set_by_user(lab.conn, lab.work, "small", "prova", now=lab.now)
        self.refresh(lab)
        self.assertEqual(card(lab.conn)["Taglia"], {"text": "piccolo"})
        phases.set_phase(lab.conn, lab.ts.state, lab.work, "closed", "abandoned", now=lab.now)
        self.refresh(lab)
        self.assertEqual(card(lab.conn)["Status"], {"option": "Fatto"})


class InterleaveTest(BoardsCase):
    def test_two_hooks_same_repo(self):
        lab = self.lab()
        other = lab.ts.state
        second = db.open_db(other)
        self.addCleanup(second.close)
        real = boards._repo_card
        nested = []

        def interleaved(conn, *args, **kw):
            if not nested:
                nested.append(None)
                nested[0] = boards.refresh(second, other, CFG, REPO, now=lab.now)
            return real(conn, *args, **kw)
        with mock.patch.object(boards, "_repo_card", interleaved):
            self.refresh(lab)
        self.assertEqual(nested[0].works, 1)
        self.assertEqual(len(rows(lab.conn)), 11)
        self.assertEqual({r["rev"] for r in rows(lab.conn)}, {1})
        self.assertEqual(len(rows(lab.conn, "repo_card")), 1)
        self.assertEqual(meta(lab.conn, boards.SEEN_PREFIX + REPO)["seq"], boards.last_event_seq(lab.conn))

    def test_refresh_interrupted_redoes(self):
        lab = self.lab()
        with mock.patch.object(boards, "_repo_card", side_effect=RuntimeError("guasto")):
            with self.assertRaises(RuntimeError):
                self.refresh(lab)
        self.assertIsNone(meta(lab.conn, boards.SEEN_PREFIX + REPO))
        self.assertEqual(len(rows(lab.conn)), 11)              # le voci messe prima restano
        result = self.refresh(lab)
        self.assertEqual(result.works, 1)
        self.assertIsNotNone(meta(lab.conn, boards.SEEN_PREFIX + REPO))


class HookTest(BoardsCase):
    def post_bash(self, lab, command="ls", cwd=None):
        return sample("PostToolUse-Bash", session_id=lab.session, cwd=str(cwd or lab.wt),
                      tool_input={"command": command, "description": "x"},
                      tool_response={"stdout": "", "stderr": "", "interrupted": False})

    def pre_bash(self, lab, command="ls", cwd=None):
        return sample("PreToolUse-Bash", session_id=lab.session, cwd=str(cwd or lab.wt),
                      tool_input={"command": command, "description": "x"})

    def test_refresh_hooks(self):
        lab = self.lab(toml=EFFECTS_TOML)
        calls = self.spy()
        self.kicked()

        def runs(payload, expected):
            before = len(calls)
            self.hook(lab, payload)
            self.assertEqual(calls[before:], [REPO] if expected else [], payload["hook_event_name"])
        # sì: un veto degli effetti nel `PreToolUse` di Bash
        runs(self.pre_bash(lab, "ssh a"), True)
        # no: `PreToolUse` di Bash e di Edit senza veto degli effetti (controllo positivo sopra)
        runs(self.pre_bash(lab, "ls"), False)
        runs(sample("PreToolUse-Edit", session_id=lab.session, cwd=str(lab.wt),
                    tool_input={"file_path": str(lab.wt / "src/app.py"), "old_string": "a", "new_string": "b"}),
             False)
        # sì: lo strumento MCP approvato che applica `effect_execute` (prima il veto, poi l'atto)
        before = len(calls)
        denied = mcp(lab, "mcp__srv__scrivi", {"testo": "x"})
        self.assertEqual(denied.exit, 2)
        self.assertEqual(calls[before:], [REPO])     # anche il veto di uno strumento MCP
        eid = EID.search(denied.stderr).group(1)
        approve(lab, eid)
        before = len(calls)
        allowed = mcp(lab, "mcp__srv__scrivi", {"testo": "x"})
        self.assertEqual(allowed.exit, 0)
        self.assertEqual(calls[before:], [REPO])
        self.assertEqual(len(lab.events("effect_executed")), 1)
        # no: lo stesso strumento MCP lasciato passare da `mcp_allow` (niente da eseguire)
        before = len(calls)
        self.assertEqual(mcp(lab, "mcp__lettura__cerca", {"q": "x"}).exit, 0)
        self.assertEqual(calls[before:], [])
        # sì: gli eventi che non sono di controllo
        runs(question_pre(lab), True)
        runs(question_post(lab, "PostToolUseFailure"), True)
        runs(self.post_bash(lab), True)
        runs(self.session_start(lab), True)
        runs(sample("SubagentStop-none", session_id=lab.session, cwd=str(lab.wt)), True)
        runs(sample("UserPromptSubmit-none", session_id=lab.session, cwd=str(lab.wt),
                    prompt="<task-notification>fatto</task-notification>"), True)

    def test_refresh_hooks_without_work_and_outside(self):
        lab = self.lab(work=False)
        calls = self.spy()
        self.hook(lab, self.session_start(lab, lab.main))
        self.assertEqual(calls, [REPO])             # dal `origin`
        outside = Path(tempfile.mkdtemp(prefix="tollgate-fuori-"))
        self.addCleanup(shutil.rmtree, outside, ignore_errors=True)
        self.hook(lab, self.session_start(lab, outside))
        self.assertEqual(calls, [REPO])
        self.assertIsNotNone(repo_card(lab.conn)[0])

    def test_no_git_without_token(self):
        # m1: senza lavoro l'`origin` si legge solo con il token presente (decisione 12).
        from tollgate_core import git as core_git
        lab = self.lab(work=False)
        counts = []
        for with_token in (True, False):
            with mock.patch.dict(os.environ), mock.patch.object(core_git, "origin_url",
                                                                wraps=core_git.origin_url) as spy:
                if not with_token:
                    os.environ.pop("TOLLGATE_BOARD_TOKEN_FILE")
                r = self.hook(lab, self.session_start(lab, lab.main), kick=False)
                self.assertEqual(r.exit, 0)
                counts.append(spy.call_count)
        self.assertEqual(counts, [1, 0])

    def test_no_origin_exits_quietly(self):
        lab = self.lab(work=False)
        # Il repo resta attivo (i riferimenti `origin/*` restano), ma senza l'indirizzo dell'`origin`.
        run_git(lab.main, "config", "--unset", "remote.origin.url")
        calls = self.spy()
        r = self.hook(lab, self.session_start(lab, lab.main))
        self.assertEqual((r.exit, r.stdout, r.stderr), (0, "", ""))
        # `git remote get-url` senza indirizzo dà il nome del remoto, che non è di github.com: niente giro.
        self.assertTrue(all(outbound.repo_slug(key) is None for key in calls))
        self.assertEqual(lab.conn.execute("SELECT count(*) FROM gh_queue").fetchone()[0], 0)
        self.assertFalse((lab.ts.dir / ghdrain.ERRORS_LOG).exists())
        # Controllo positivo: con l'`origin` gira.
        run_git(lab.main, "config", "remote.origin.url", ORIGIN)
        self.hook(lab, self.session_start(lab, lab.main))
        self.assertEqual(calls[-1], REPO)
        self.assertIsNotNone(repo_card(lab.conn)[0])
        self.assertFalse((lab.ts.dir / ghdrain.ERRORS_LOG).exists())

    def test_small_work_phase_change_kicks_urgent(self):
        lab = self.lab(size="small")
        kicks = self.kicked()
        self.hook(lab, self.post_bash(lab))
        self.assertEqual(kicks, [True])                 # la prima scheda del repo
        advance(lab, "review", lab.now)
        self.hook(lab, self.post_bash(lab))
        self.assertEqual(repo_card(lab.conn)[0]["phase"], "revisione")
        self.assertEqual(kicks, [True, True])
        self.event(lab)
        self.hook(lab, self.post_bash(lab))            # solo `last`: rimandata, nessun segnale
        self.hook(lab, self.post_bash(lab))            # niente di nuovo: `kept` o nessun giro
        self.assertEqual(kicks, [True, True, False, False])

    def test_status_change_kicks_urgent(self):
        lab = self.lab()
        spawned = []
        os.environ[ghdrain.KICK_ENV] = "1"
        self.hook(lab, self.post_bash(lab), kick=False)
        (lab.ts.dir / ghdrain.STAMP_FILE).write_text(clock.fmt(lab.now + timedelta(seconds=-1)) + "\n")
        with mock.patch.object(ghdrain, "_spawn", spawned.append):
            # niente cambia: il timbro di un secondo fa tiene fermo lo svuotatore
            self.hook(lab, self.post_bash(lab), now=lab.now + timedelta(seconds=1))
            self.assertEqual(spawned, [])
            question = question_pre(lab)
            self.hook(lab, question, now=lab.now + timedelta(seconds=1))
        self.assertEqual(card(lab.conn)["Status"], {"option": "Aspetta te"})
        self.assertEqual(len(spawned), 1)

    def test_urgent_after_refresh_exception(self):
        lab = self.lab()
        kicks = self.kicked()
        with mock.patch.object(boards, "_repo_card", side_effect=RuntimeError("guasto")):
            r = self.hook(lab, self.post_bash(lab))
        self.assertEqual(r.exit, 0)
        self.assertEqual(card(lab.conn)["Status"], {"option": "In corso"})
        self.assertEqual(kicks, [True])
        self.assertIn("RuntimeError: guasto", (lab.ts.dir / ghdrain.ERRORS_LOG).read_text())

    def test_effect_request_from_control_hook(self):
        lab = self.lab()
        kicks = self.kicked()

        def status():
            return card(lab.conn)["Status"]["option"]
        self.hook(lab, self.post_bash(lab))
        self.assertEqual((status(), kicks), ("In corso", [True]))
        # veto con una richiesta nuova
        r = self.hook(lab, self.pre_bash(lab, "ssh a"))
        self.assertEqual(r.exit, 2)
        self.assertEqual((status(), kicks[-1]), ("Aspetta te", True))
        self.assertEqual(card(lab.conn)["A chi tocca"], {"text": "una tua decisione"})
        eid = EID.search(r.stderr).group(1)
        # l'atto `approve effect`: torna com'era senza aspettare l'esecuzione
        self.hook(lab, sample("UserPromptExpansion-none", session_id=lab.session, cwd=str(lab.wt),
                              command_name="tollgate:approve", command_args=f"effect {eid}",
                              prompt=f"/tollgate:approve effect {eid}"))
        self.assertEqual((status(), kicks[-1]), ("In corso", True))
        # veto con l'atto scaduto (10 minuti): attesa di nuovo
        r = self.hook(lab, self.pre_bash(lab, "ssh a"), now=lab.now + timedelta(minutes=11))
        self.assertEqual(r.exit, 2)
        self.assertEqual(status(), "Aspetta te")
        # un `PostToolUse` di un altro comando, senza eventi: torna com'era
        seq = boards.last_event_seq(lab.conn)
        self.hook(lab, self.post_bash(lab, "ls"))
        self.assertEqual(boards.last_event_seq(lab.conn), seq)
        self.assertEqual(status(), "In corso")
        # veto «già eseguito» dopo un'esecuzione
        approve(lab, eid)
        self.assertEqual(lab.bash("ssh a").exit, 0)
        lab.bash("ssh a", post=True)
        self.assertEqual(len(lab.events("effect_executed")), 1)
        r = self.hook(lab, self.pre_bash(lab, "ssh a"))
        self.assertIn("già eseguito", r.stderr)
        self.assertEqual((status(), kicks[-1]), ("Aspetta te", True))
        # una lettura dopo il veto: il wrapper esce prima di Python, l'attesa resta
        seen = lab.conn.execute("SELECT last_seen FROM session_seen WHERE session = ?", (lab.session,)).fetchone()[0]
        read = sample("PostToolUse-Read", session_id=lab.session, cwd=str(lab.wt),
                      tool_input={"file_path": str(lab.wt / "src/app.py")})
        read.pop("agent_id", None)
        read.pop("agent_type", None)
        done = subprocess.run([str(ROOT / "hooks" / "run"), "PostToolUse"], input=json.dumps(read),
                              capture_output=True, text=True, env=lab.ts.env(), cwd=str(lab.wt), timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(lab.conn.execute("SELECT last_seen FROM session_seen WHERE session = ?",
                                          (lab.session,)).fetchone()[0], seen)
        self.refresh(lab)
        self.assertEqual(status(), "Aspetta te")

    def test_subagent_hook_ends_effect_wait(self):
        """F1 della revisione finale (scelta dell'utente del 07/12/2026): il comportamento dichiarato come costo nella
        pagina e nella spec 12.2. Gli hook di un subagente hanno lo stesso `session_id` del coordinatore, quindi il
        `SubagentStop` dopo un veto nato nel subagente supera il veto (`session_seen`) anche se serve ancora il sì
        dell'utente. La parte 2 (C4b-2) cambia la regola: un veto lo supera solo un hook del coordinatore, non un
        hook con `agent_id` né `SubagentStop`; allora questo test cambia con lei."""
        lab = self.lab()
        self.kicked()

        def status():
            return card(lab.conn)["Status"]["option"]
        self.hook(lab, self.post_bash(lab))
        self.assertEqual(status(), "In corso")
        r = self.hook(lab, sample("PreToolUse-Bash", session_id=lab.session, cwd=str(lab.wt), agent_id="a-prova",
                                  agent_type="general-purpose", tool_input={"command": "ssh a", "description": "x"}))
        self.assertEqual(r.exit, 2)
        self.assertEqual(status(), "Aspetta te")
        self.assertEqual(card(lab.conn)["A chi tocca"], {"text": "una tua decisione"})
        self.hook(lab, sample("SubagentStop-none", session_id=lab.session, cwd=str(lab.wt), agent_id="a-prova",
                              agent_type="general-purpose"))
        self.assertEqual(status(), "In corso")
        self.assertEqual(card(lab.conn)["A chi tocca"], {"text": "agente"})
        self.assertFalse(meta(lab.conn, boards.SEEN_PREFIX + REPO)["effect_wait"])

    def test_effect_wait_keeps_refresh_running(self):
        lab = self.lab()
        self.hook(lab, self.pre_bash(lab, "ssh a"))
        self.assertTrue(meta(lab.conn, boards.SEEN_PREFIX + REPO)["effect_wait"])
        seq = boards.last_event_seq(lab.conn)
        # senza eventi nuovi il giro si rifà finché l'attesa è aperta (stesso `now` del veto: non superata)
        self.assertEqual(self.refresh(lab, lab.now).works, 1)
        self.assertEqual(boards.last_event_seq(lab.conn), seq)
        self.hook(lab, self.post_bash(lab))
        self.assertFalse(meta(lab.conn, boards.SEEN_PREFIX + REPO)["effect_wait"])
        self.assertEqual(self.refresh(lab), boards.RefreshResult(0, 0, False, 0))


class ClosingFlowTest(SyncCase, BoardsCase):
    """Le chiusure dei comandi veri arrivano alla bacheca dal hook dopo, senza più lavoro (decisione 12)."""

    def setUp(self):
        BoardsCase.setUp(self)

    def board_lab(self, fl):
        github(fl.lab)
        sizes.set_by_user(fl.conn, fl.work, "medium", "prova", now=fl.lab.now)
        return fl

    def post_hook(self, fl, command):
        return fl.lab.bash(command, post=True, cwd=fl.wt)

    def test_close_by_merge_reaches_board(self):
        fl = self.board_lab(self.pr_open_lab())
        self.post_hook(fl, "tollgate open-pr")
        values = card(fl.conn)
        self.assertEqual((values["Status"], values["PR"]), ({"option": "Aspetta te"}, {"text": "#1 aperta"}))
        fl.set_gh(prs=[pr(1, "MERGED", mergedAt="2026-10-19T00:00:00Z")])
        self.run_sync(fl)
        self.assertEqual(phases.get_work(fl.conn, fl.work)["phase"], "closed")
        self.post_hook(fl, "tollgate sync")
        values = card(fl.conn)
        self.assertEqual((values["Status"], values["Fase"], values["PR"], values["A chi tocca"]),
                         ({"option": "Fatto"}, {"text": "chiuso"}, {"text": "#1 unita"}, {"text": "agente"}))

    def test_merge_with_open_veto_reaches_fatto(self):
        fl = self.board_lab(self.pr_open_lab())
        events.record_event(fl.conn, "veto", {"event": "pre_bash", "rule": "effects", "reason": "x"},
                            now=fl.lab.now, session="altra-sessione", work=fl.work)
        self.post_hook(fl, "ls")
        self.assertEqual(card(fl.conn)["A chi tocca"], {"text": "una tua decisione"})
        fl.set_gh(prs=[pr(1, "MERGED", mergedAt="2026-10-19T00:00:00Z")])
        self.run_sync(fl)
        self.post_hook(fl, "tollgate sync")
        values = card(fl.conn)
        self.assertEqual((values["Status"], values["A chi tocca"]), ({"option": "Fatto"}, {"text": "agente"}))

    def abandon(self, fl):
        acts.record_act(fl.conn, type_="abandon", target="7", session=FLOW_SESSION, work=None,
                        typed_text="/tollgate:abandon 7", now=clock.now(), ttl_minutes=10)
        r = fl.cli("abandon", "7")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(phases.get_work(fl.conn, fl.work)["phase"], "closed")

    def flow_lab(self):
        fl = FlowLab(issue=7)
        self.addCleanup(fl.close)
        return self.board_lab(fl)

    def test_abandon_reaches_board(self):
        fl = self.flow_lab()
        self.post_hook(fl, "ls")
        self.assertEqual(card(fl.conn)["Status"], {"option": "In corso"})
        self.abandon(fl)
        self.post_hook(fl, "tollgate abandon 7")
        values = card(fl.conn)
        self.assertEqual((values["Status"], values["Fase"], values["PR"]),
                         ({"option": "Fatto"}, {"text": "chiuso"}, {"text": "—"}))

    def test_abandon_with_open_question_reaches_fatto(self):
        fl = self.flow_lab()
        fl.lab.hook(question_pre(fl.lab))
        values = card(fl.conn)
        self.assertEqual((values["Status"], values["A chi tocca"]),
                         ({"option": "Aspetta te"}, {"text": "una tua decisione"}))
        self.abandon(fl)
        self.post_hook(fl, "tollgate abandon 7")
        values = card(fl.conn)
        self.assertEqual((values["Status"], values["A chi tocca"]), ({"option": "Fatto"}, {"text": "agente"}))


class HookOutcomeTest(BoardsCase):
    """Un hook non cambia esito né si rompe per le bacheche (decisione 12, D9)."""

    def outcomes(self, lab, payloads):
        return [(r.exit, r.stdout, r.stderr) for r in (self.hook(lab, p, kick=False) for p in payloads)]

    def payloads(self, lab):
        return [sample("PreToolUse-Bash", session_id=lab.session, cwd=str(lab.wt),
                       tool_input={"command": "ssh a", "description": "x"}),
                sample("PostToolUse-Bash", session_id=lab.session, cwd=str(lab.wt),
                       tool_input={"command": "ls", "description": "x"}, tool_response={"stdout": ""})]

    def test_refresh_never_breaks_hook(self):
        clean = self.lab()
        expected = self.outcomes(clean, self.payloads(clean))
        self.assertEqual([e[0] for e in expected], [2, 0])
        for error in (RuntimeError("guasto"), runner._Timeout()):
            with self.subTest(error=type(error).__name__):
                lab = self.lab()
                with mock.patch.object(boards, "refresh", side_effect=error):
                    got = self.outcomes(lab, self.payloads(lab))
                self.assertEqual([g[:2] for g in got], [e[:2] for e in expected])
                self.assertEqual(got[0][2].split("/tollgate:approve effect")[0],
                                 expected[0][2].split("/tollgate:approve effect")[0])
                log = (lab.ts.dir / ghdrain.ERRORS_LOG).read_text().splitlines()
                self.assertEqual(len(log), 2)
                self.assertTrue(all(type(error).__name__ in line for line in log))

    def test_refresh_sqlite_error_keeps_outcome(self):
        lab = self.lab()
        with mock.patch.object(boards, "refresh", side_effect=sqlite3.OperationalError("database is locked")):
            got = self.outcomes(lab, self.payloads(lab))
        self.assertEqual([g[0] for g in got], [2, 0])
        self.assertEqual(got[1][1:], ("", ""))
        self.assertIn("OperationalError: database is locked", (lab.ts.dir / ghdrain.ERRORS_LOG).read_text())


if __name__ == "__main__":
    unittest.main()
