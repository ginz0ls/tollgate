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
from tests.helpers import (ROOT, board_token, git as run_git, no_network, telegram_calls, telegram_fake,
                           telegram_files)
from tests.hookkit import SESSION, T0, Lab, sample
from tests.test_check_effects import approve, mcp
from tests.test_check_stops import TUID, post as question_post, pre as question_pre
from tests.test_ghops import _row as gh_issue
from tests.test_openpr import pr
from tests.test_sync import SyncCase
from tollgate_analysis import boardview, outbound
from tollgate_analysis.specdoc import SliceEntry
from tollgate_core import (acts, board_cli, boards, clock, config, db, events, ghcli, ghdrain, ghops, ghqueue,
                           paths, phases, reviews, sizes, slicing, tasks)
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


def assignee(conn, issue=7):
    """La voce `assignee` del lavoro: `(payload, stato, rev)`, o `None`."""
    row = conn.execute("SELECT payload, state, rev FROM gh_queue WHERE kind = 'assignee' AND issue = ?",
                       (issue,)).fetchone()
    return None if row is None else (json.loads(row["payload"]), row["state"], row["rev"])


def seq_of(conn, type_, work=None) -> int:
    """Il `seq` dell'ultimo evento `type_` (del lavoro, se dato)."""
    return conn.execute("SELECT max(seq) FROM events WHERE type = ? AND (? IS NULL OR work = ?)",
                        (type_, work, work)).fetchone()[0]


def post_bash(lab, command="ls", cwd=None):
    """Un `PostToolUse` di Bash del coordinatore (senza `agent_id`)."""
    return sample("PostToolUse-Bash", session_id=lab.session, cwd=str(cwd or lab.wt),
                  tool_input={"command": command, "description": "x"},
                  tool_response={"stdout": "", "stderr": "", "interrupted": False})


def pre_bash(lab, command="ls", cwd=None):
    return sample("PreToolUse-Bash", session_id=lab.session, cwd=str(cwd or lab.wt),
                  tool_input={"command": command, "description": "x"})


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

    def fake_github(self, *, assignees=()):
        """GitHub finto (`tests/fakegh.py`) per uno svuotamento nel processo del test: il repo `prova/flow` con
        l'issue 7 (`assignees` i login già assegnati), il `Viewer` `prova`, nessun Project. Dà il file dei dati e
        quello del registro."""
        tmp = Path(tempfile.mkdtemp(prefix="tollgate-boards-gh-"))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        data, log = tmp / "data.json", tmp / "log.jsonl"
        data.write_text(json.dumps({"viewer": {"id": "U_prova", "login": "prova"}, "board_token": "PROVA-123",
                                    "board_scopes": "project", "agent_scopes": "repo", "projects": [],
                                    "open_issues": [gh_issue(7, assignees=list(assignees))]}))
        patch = mock.patch.dict(os.environ, {"TOLLGATE_GH": str(ROOT / "tests" / "fakegh.py"),
                                             "TOLLGATE_FAKEGH_DATA": str(data), "TOLLGATE_FAKEGH_LOG": str(log)})
        patch.start()
        self.addCleanup(patch.stop)
        for name in (*ghcli.TOKEN_ENV_DROP, ghcli.RETRY_DELAYS_ENV):
            os.environ.pop(name, None)
        sleep = mock.patch.object(ghops, "_sleep", lambda seconds: None)
        sleep.start()
        self.addCleanup(sleep.stop)
        return data, log

    def drain(self, lab):
        """Uno svuotamento in primo piano, come `board sync` (`force`), all'ora del banco."""
        return ghdrain.drain(lab.ts.state, budget=ghdrain.SYNC_BUDGET_S, force=True, now=lab.now)

    @staticmethod
    def gh_names(log) -> list[str]:
        """Le chiamate del registro di `fakegh`: il documento GraphQL o `<METODO> <percorso>`."""
        out = []
        for line in log.read_text().splitlines() if log.exists() else ():
            argv = json.loads(line)["argv"]
            if argv[-1] == "graphql":
                query = json.loads(json.loads(line)["inputs"][0])["query"]
                out.append(re.match(r"\s*(?:query|mutation)\s+([A-Za-z0-9_]+)", query).group(1))
            else:
                method = argv[argv.index("--method") + 1] if "--method" in argv else "GET"
                out.append(f"{method} {argv[-1]}")
        return out

    @staticmethod
    def assigned(data) -> list[str]:
        return json.loads(data.read_text())["open_issues"][0]["assignees"]

    @staticmethod
    def waiting(data):
        """«Aspettano te» della scheda del repo sul finto (un solo elemento sulla bacheca principale)."""
        project = next(p for p in json.loads(data.read_text())["projects"]
                       if p["title"] == boardview.MAIN_TITLE and not p.get("deleted"))
        field = next(f for f in project["fields"] if f["name"] == "Aspettano te")
        [item] = project["items"]
        raw = item["values"].get(field["id"])
        return next(iter(raw.values())) if raw else None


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
        # (b) un hook del coordinatore della stessa sessione dopo l'ora del veto (D1: `board_lead_seen:`, non
        # `session_seen`, che aggiornano anche gli hook dei subagenti)
        conn.execute("INSERT OR REPLACE INTO session_seen (session, last_seen) VALUES (?, ?)",
                     (SESSION, clock.fmt(lab.now + timedelta(seconds=1))))
        self.assertFalse(boards.wait_items(conn, row)[0].superseded)
        boards.lead_seen(conn, SESSION, now=lab.now + timedelta(seconds=1))
        self.assertTrue(boards.wait_items(conn, row)[0].superseded)
        boards.lead_seen(conn, SESSION, now=lab.now)
        self.assertFalse(boards.wait_items(conn, row)[0].superseded)
        boards.lead_seen(conn, "altra-sessione", now=lab.now + timedelta(seconds=1))
        self.assertFalse(boards.wait_items(conn, row)[0].superseded)
        # (a) un evento del lavoro dopo il veto di un tipo che un subagente non produce; `sync` e gli eventi nati
        # dagli hook (anche di un subagente) no
        for type_ in ("sync", "commit", "receipt", "cost", "subagent_stop", "task_change", "effect_requested"):
            self.event(lab, type_=type_)
            self.assertFalse(boards.wait_items(conn, row)[0].superseded, type_)
        self.event(lab, type_="act")
        self.assertTrue(boards.wait_items(conn, row)[0].superseded)

    def test_lead_events_closed(self):
        """D1: la tupla chiusa dei tipi che superano un veto, e ognuno lo supera."""
        self.assertEqual(boards.LEAD_EVENTS,
                         ("act", "session_start", "phase_change", "base_realigned", "finish_check"))
        self.assertTrue(set(boards.LEAD_EVENTS) <= events.EVENT_TYPES)
        for type_ in boards.LEAD_EVENTS:
            with self.subTest(type_=type_):
                lab = self.lab()
                conn = lab.conn
                events.record_event(conn, "veto", {"event": "pre_bash", "rule": "effects", "reason": "x"},
                                    now=lab.now, session=SESSION, work=lab.work)
                row = phases.get_work(conn, lab.work)
                self.assertFalse(boards.wait_items(conn, row)[0].superseded)
                self.event(lab, type_=type_)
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
        # `Macchina` solo per un lavoro rivendicato da questa macchina (D3): questo non lo è.
        self.assertEqual(set(values), {boardview.STATUS_FIELD, *boardview.WORK_FIELDS} - {boardview.MACHINE_FIELD})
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

    def subagent_veto(self, lab):
        """Un veto degli effetti nato in un subagente (stesso `session_id` del coordinatore)."""
        self.hook(lab, self.post_bash(lab))
        self.assertEqual(card(lab.conn)["Status"]["option"], "In corso")
        r = self.hook(lab, sample("PreToolUse-Bash", session_id=lab.session, cwd=str(lab.wt), agent_id="a-prova",
                                  agent_type="general-purpose", tool_input={"command": "ssh a", "description": "x"}))
        self.assertEqual(r.exit, 2)
        self.assertEqual(card(lab.conn)["Status"]["option"], "Aspetta te")
        self.assertEqual(card(lab.conn)["A chi tocca"], {"text": "una tua decisione"})

    def test_subagent_hook_keeps_effect_wait(self):
        """D1 (F1 della parte 1, scelta dell'utente del 07/12/2026): gli hook di un subagente hanno lo stesso
        `session_id` del coordinatore, ma non superano il veto: né un hook con `agent_id`, né `SubagentStop` (e i suoi
        eventi `subagent_stop` e `cost`). L'attesa resta finché il coordinatore non fa un hook."""
        lab = self.lab()
        self.kicked()
        self.subagent_veto(lab)
        lead = meta(lab.conn, boards.LEAD_SEEN_PREFIX + lab.session)
        r = self.hook(lab, sample("PostToolUse-Bash", session_id=lab.session, cwd=str(lab.wt), agent_id="a-prova",
                                  agent_type="general-purpose", tool_input={"command": "ls", "description": "x"},
                                  tool_response={"stdout": "", "stderr": "", "interrupted": False}))
        self.assertEqual(r.exit, 0)
        self.hook(lab, sample("SubagentStop-none", session_id=lab.session, cwd=str(lab.wt), agent_id="a-prova",
                              agent_type="general-purpose"))
        self.assertEqual(card(lab.conn)["Status"]["option"], "Aspetta te")
        self.assertEqual(card(lab.conn)["A chi tocca"], {"text": "una tua decisione"})
        self.assertTrue(meta(lab.conn, boards.SEEN_PREFIX + REPO)["effect_wait"])
        # L'ora del coordinatore è ancora quella del suo ultimo hook, prima del veto.
        self.assertEqual(meta(lab.conn, boards.LEAD_SEEN_PREFIX + lab.session), lead)

    def test_task_notification_keeps_effect_wait(self):
        """Q1 della revisione finale (scelta dell'utente del 07/12/2026): la fine di un subagente in background arriva
        al coordinatore come `UserPromptSubmit` con `<task-notification>`, senza `agent_id`; è il ritorno del
        subagente, non un sì: l'attesa del veto resta e l'ora del coordinatore non si scrive."""
        lab = self.lab()
        self.kicked()
        self.subagent_veto(lab)
        lead = meta(lab.conn, boards.LEAD_SEEN_PREFIX + lab.session)
        r = self.hook(lab, sample("UserPromptSubmit-none", session_id=lab.session, cwd=str(lab.wt),
                                  prompt="<task-notification>fatto</task-notification>"))
        self.assertEqual(r.exit, 0)
        self.assertEqual(card(lab.conn)["Status"]["option"], "Aspetta te")
        self.assertEqual(card(lab.conn)["A chi tocca"], {"text": "una tua decisione"})
        self.assertTrue(meta(lab.conn, boards.SEEN_PREFIX + REPO)["effect_wait"])
        self.assertEqual(meta(lab.conn, boards.LEAD_SEEN_PREFIX + lab.session), lead)
        # Controllo positivo: un atto vero del coordinatore dopo la notifica chiude l'attesa.
        self.hook(lab, self.post_bash(lab))
        self.assertEqual(card(lab.conn)["Status"]["option"], "In corso")

    def test_lead_hook_ends_effect_wait(self):
        """D1: un hook del coordinatore dopo il veto (senza eventi nuovi) lo supera, con il token presente."""
        lab = self.lab()
        self.kicked()
        self.subagent_veto(lab)
        seq = boards.last_event_seq(lab.conn)
        self.hook(lab, self.post_bash(lab))
        self.assertEqual(boards.last_event_seq(lab.conn), seq)
        self.assertEqual(meta(lab.conn, boards.LEAD_SEEN_PREFIX + lab.session), {"at": clock.fmt(lab.now)})
        self.assertEqual(card(lab.conn)["Status"]["option"], "In corso")
        self.assertEqual(card(lab.conn)["A chi tocca"], {"text": "agente"})
        self.assertFalse(meta(lab.conn, boards.SEEN_PREFIX + REPO)["effect_wait"])
        # Senza il token l'ora non si scrive (chi non usa le bacheche non paga la scrittura).
        other = self.lab()
        with mock.patch.dict(os.environ):
            os.environ.pop("TOLLGATE_BOARD_TOKEN_FILE")
            self.hook(other, self.post_bash(other))
        self.assertIsNone(meta(other.conn, boards.LEAD_SEEN_PREFIX + other.session))

    def test_lead_seen_error_keeps_hook(self):
        """D1: un errore nello scrivere l'ora del coordinatore non cambia l'esito dell'hook (come `refresh`)."""
        lab = self.lab()
        self.kicked()
        with mock.patch.object(boards, "lead_seen", side_effect=RuntimeError("guasto")):
            r = self.hook(lab, self.post_bash(lab))
        self.assertEqual((r.exit, r.stdout, r.stderr), (0, "", ""))
        self.assertIn("RuntimeError: guasto", (lab.ts.dir / ghdrain.ERRORS_LOG).read_text())
        self.assertEqual(card(lab.conn)["Status"], {"option": "In corso"})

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


class SignalTest(BoardsCase):
    """Il segnale d'attesa (decisioni 20-22): l'issue assegnata al login dell'agente mentre il turno mostrato aspetta
    l'utente, con l'episodio come memoria; il via subito (K2) e il giro rifatto (F2)."""

    def test_wait_start_assigns(self):
        lab = self.lab()
        self.refresh(lab)
        self.assertIsNone(assignee(lab.conn))
        self.hook(lab, question_pre(lab), kick=False)
        asked = seq_of(lab.conn, "stop_asked")
        self.assertEqual(assignee(lab.conn), ({"issue": 7, "on": "yes", "episode": asked}, "pending", 1))
        # Una fase dell'utente senza cose in attesa: l'episodio è il passaggio di fase.
        other = self.lab()
        advance(other, "review", other.now)
        advance(other, "pr_open", other.now)
        result = self.refresh(other)
        changed = seq_of(other.conn, "phase_change", other.work)
        self.assertEqual(assignee(other.conn)[0], {"issue": 7, "on": "yes", "episode": changed})
        self.assertGreaterEqual(result.signals, 1)

    def test_wait_end_unassigns(self):
        lab = self.lab()
        self.hook(lab, question_pre(lab), kick=False)
        asked = seq_of(lab.conn, "stop_asked")
        self.hook(lab, question_post(lab), kick=False)
        self.assertEqual(assignee(lab.conn), ({"issue": 7, "on": "no", "episode": asked}, "pending", 2))
        # Il turno resta all'agente: niente di nuovo.
        self.hook(lab, post_bash(lab), kick=False)
        self.assertEqual(assignee(lab.conn)[2], 2)

    def test_no_signal_while_wait_stays(self):
        lab = self.lab()
        kicks = self.kicked()
        self.hook(lab, question_pre(lab))
        first = assignee(lab.conn)
        self.assertEqual(first[:2], ({"issue": 7, "on": "yes", "episode": seq_of(lab.conn, "stop_asked")}, "pending"))
        self.assertEqual(kicks[-1], True)
        # Altri eventi mentre la domanda resta aperta (un commit, un hook del coordinatore): la voce non cambia e
        # non c'è un segnale.
        self.event(lab)
        self.hook(lab, post_bash(lab))
        self.hook(lab, post_bash(lab))
        self.assertEqual(assignee(lab.conn), first)
        self.assertEqual(kicks[-2:], [False, False])

    def test_new_episode_without_agent_turn(self):
        lab = self.lab(size="small")
        data, log = self.fake_github()
        block = phases.open_block(lab.conn, lab.ts.state, lab.work, "needs_you", "motivo", now=lab.now)
        self.refresh(lab)
        opened = seq_of(lab.conn, "block_opened")
        self.assertEqual(assignee(lab.conn)[0], {"issue": 7, "on": "yes", "episode": opened})
        self.assertEqual(self.drain(lab).done, 2)                     # la scheda del repo e l'assegnazione
        self.assertEqual(self.assigned(data), ["prova"])
        # Una domanda mentre il blocco resta: episodio nuovo, senza che il turno torni all'agente.
        self.hook(lab, question_pre(lab), kick=False)
        asked = seq_of(lab.conn, "stop_asked")
        self.assertGreater(asked, opened)
        self.assertEqual(assignee(lab.conn)[:2], ({"issue": 7, "on": "yes", "episode": asked}, "pending"))
        self.drain(lab)
        self.assertEqual(assignee(lab.conn)[1], "done")
        # Nessun `POST` in più su GitHub: l'issue era già assegnata da tollgate.
        self.assertEqual(self.gh_names(log).count("POST repos/prova/flow/issues/7/assignees"), 1)
        self.assertEqual(self.assigned(data), ["prova"])
        # La domanda si chiude e resta il blocco: l'episodio scende, niente di nuovo (né `no` né un altro `yes`).
        self.hook(lab, question_post(lab), kick=False)
        self.assertEqual(assignee(lab.conn)[:2], ({"issue": 7, "on": "yes", "episode": asked}, "done"))
        # Chiuso il blocco il turno torna all'agente: `no`, e lo svuotamento toglie l'assegnazione di tollgate.
        phases.close_block(lab.conn, lab.ts.state, block, "fatto", now=lab.now)
        self.refresh(lab)
        self.assertEqual(assignee(lab.conn)[0], {"issue": 7, "on": "no", "episode": asked})
        self.drain(lab)
        self.assertEqual(self.assigned(data), [])

    def test_effect_request_assigns(self):
        lab = self.lab()
        self.kicked()
        self.hook(lab, post_bash(lab))
        r = self.hook(lab, pre_bash(lab, "ssh a"))
        self.assertEqual(r.exit, 2)
        veto = seq_of(lab.conn, "veto")
        self.assertEqual(assignee(lab.conn)[0], {"issue": 7, "on": "yes", "episode": veto})
        eid = EID.search(r.stderr).group(1)
        # L'atto `approve effect`: `no` subito, senza aspettare l'esecuzione.
        self.hook(lab, sample("UserPromptExpansion-none", session_id=lab.session, cwd=str(lab.wt),
                              command_name="tollgate:approve", command_args=f"effect {eid}",
                              prompt=f"/tollgate:approve effect {eid}"))
        self.assertEqual(lab.events("effect_executed"), [])
        self.assertEqual(assignee(lab.conn)[0], {"issue": 7, "on": "no", "episode": veto})
        # Eseguito, poi lo stesso comando rilanciato: il veto «già eseguito» è un'attesa nuova.
        self.assertEqual(lab.bash("ssh a").exit, 0)
        lab.bash("ssh a", post=True)
        r = self.hook(lab, pre_bash(lab, "ssh a"))
        self.assertIn("già eseguito", r.stderr)
        again = seq_of(lab.conn, "veto")
        self.assertGreater(again, veto)
        self.assertEqual(assignee(lab.conn)[0], {"issue": 7, "on": "yes", "episode": again})

    def test_abandoned_effect_does_not_block_signals(self):
        lab = self.lab()
        self.kicked()
        self.hook(lab, post_bash(lab))
        self.hook(lab, pre_bash(lab, "ssh a"))
        veto = seq_of(lab.conn, "veto")
        self.assertEqual(assignee(lab.conn)[0]["on"], "yes")
        # Il modello cambia strada: l'effetto resta `requested`, ma non è un'attesa.
        self.hook(lab, post_bash(lab, "ls"))
        self.assertEqual(lab.conn.execute("SELECT state FROM intents WHERE action = 'effect'").fetchone()[0],
                         "requested")
        self.assertEqual(assignee(lab.conn)[0], {"issue": 7, "on": "no", "episode": veto})
        self.assertFalse(meta(lab.conn, boards.SEEN_PREFIX + REPO)["effect_wait"])
        # Una domanda dopo apre un episodio nuovo.
        self.hook(lab, question_pre(lab))
        asked = seq_of(lab.conn, "stop_asked")
        self.assertGreater(asked, veto)
        self.assertEqual(assignee(lab.conn)[0], {"issue": 7, "on": "yes", "episode": asked})

    def test_wait_signal_for_small_work(self):
        """F4 della parte 1, chiuso come voluto: un lavoro piccolo non ha la scheda, ma il segnale sì, quindi
        `effect_wait` conta anche per lui."""
        lab = self.lab(size="small")
        self.kicked()
        self.hook(lab, post_bash(lab))
        self.hook(lab, pre_bash(lab, "ssh a"))
        self.assertEqual(rows(lab.conn), [])
        self.assertEqual(assignee(lab.conn)[0], {"issue": 7, "on": "yes", "episode": seq_of(lab.conn, "veto")})
        self.assertTrue(meta(lab.conn, boards.SEEN_PREFIX + REPO)["effect_wait"])
        # Anche senza la bacheca di progetto.
        off = config.load_config_text(TOML + "[board]\nproject_board = false\n")
        other = self.lab()
        self.refresh(other, cfg=off)
        phases.open_block(other.conn, other.ts.state, other.work, "needs_you", "motivo", now=other.now)
        self.refresh(other, cfg=off)
        self.assertEqual(rows(other.conn), [])
        self.assertEqual(assignee(other.conn)[0]["on"], "yes")

    def test_ceded_work_has_no_signal(self):
        """D8: nessun segnale per un lavoro ceduto a un'altra macchina (`other_machine` in `board_reported`)."""
        lab = self.lab()
        boards._set_meta(lab.conn, boards.REPORTED_KEY, {str(lab.work): ["other_machine"]})
        self.hook(lab, question_pre(lab), kick=False)
        self.assertIsNone(assignee(lab.conn))
        row = phases.get_work(lab.conn, lab.work)
        self.assertEqual(boards.wait_signals(lab.conn, lab.ts.state, CFG, REPO, row, now=lab.now), [])
        # Controllo positivo: con un'altra differenza sì.
        boards._set_meta(lab.conn, boards.REPORTED_KEY, {str(lab.work): ["closed_on_github"]})
        progress = boards.RefreshProgress()
        results = boards.wait_signals(lab.conn, lab.ts.state, CFG, REPO, row, now=lab.now, progress=progress)
        self.assertEqual([r.outcome for r in results], ["queued"])
        self.assertEqual(progress.signals, 1)

    def test_signal_after_recent_drainer(self):
        """K2 con l'assegnazione: uno svuotatore partito 2 s fa (timbro recente) non ferma il via di un'attesa
        nuova, anche per un lavoro senza scheda (il segnale è solo l'`assignee`)."""
        lab = self.lab(size="small")
        spawned = []
        os.environ[ghdrain.KICK_ENV] = "1"
        self.addCleanup(os.environ.pop, ghdrain.KICK_ENV, None)
        self.hook(lab, post_bash(lab), kick=False)
        (lab.ts.dir / ghdrain.STAMP_FILE).write_text(clock.fmt(lab.now + timedelta(seconds=-1)) + "\n")
        with mock.patch.object(ghdrain, "_spawn", spawned.append):
            self.hook(lab, post_bash(lab), now=lab.now + timedelta(seconds=1))
            self.assertEqual(spawned, [])                 # niente di nuovo: il timbro tiene fermo
            self.hook(lab, question_pre(lab), now=lab.now + timedelta(seconds=1))
        self.assertEqual(assignee(lab.conn)[0]["on"], "yes")
        self.assertEqual(rows(lab.conn), [])
        self.assertEqual(len(spawned), 1)

    def test_two_hooks_refresh_rereads(self):
        """F2 della parte 1: un hook A calcola i valori prima del veto, un hook B registra il veto e fa il suo giro,
        poi A mette in coda i suoi valori vecchi. A vede che `last_event_seq` è cambiato e rifà il giro: in coda
        restano l'attesa e il segnale."""
        lab = self.lab()
        self.refresh(lab)
        other = db.open_db(lab.ts.state)
        self.addCleanup(other.close)
        real, done = boards._values, []

        def interleaved(conn, *args, **kw):
            values = real(conn, *args, **kw)
            if not done:
                done.append(None)
                events.record_event(other, "veto", {"event": "pre_bash", "rule": "effects", "reason": "x"},
                                    now=lab.now, session=SESSION, work=lab.work)
                boards.refresh(other, lab.ts.state, CFG, REPO, now=lab.now)
            return values
        self.event(lab)
        with mock.patch.object(boards, "_values", interleaved):
            self.refresh(lab, lab.now)
        self.assertEqual(card(lab.conn)["Status"], {"option": "Aspetta te"})
        self.assertEqual(assignee(lab.conn)[0]["on"], "yes")
        self.assertEqual(meta(lab.conn, boards.SEEN_PREFIX + REPO),
                         {"seq": boards.last_event_seq(lab.conn), "effect_wait": True})

    def test_reopen_keeps_card_at(self):
        """La riapertura O1 della scheda del repo dopo l'assegnazione non sposta `board_card_at:` (è del
        produttore)."""
        lab = self.lab(size="small")
        data, log = self.fake_github()
        self.refresh(lab)
        self.drain(lab)
        at = meta(lab.conn, boards.CARD_AT_PREFIX + REPO)
        self.assertIsNotNone(at)
        self.hook(lab, question_pre(lab), kick=False, now=lab.now + timedelta(seconds=5))
        self.drain(lab)
        self.assertEqual(self.assigned(data), ["prova"])
        names = self.gh_names(log)
        self.assertEqual(names.count("RepoCard"), 2)        # la prima volta e dopo l'assegnazione
        self.assertLess(names.index("POST repos/prova/flow/issues/7/assignees"), len(names) - 1 -
                        names[::-1].index("RepoCard"))
        self.assertEqual(meta(lab.conn, boards.CARD_AT_PREFIX + REPO), at)


class NotifyTest(BoardsCase):
    """L'avviso dopo 2 minuti (decisioni 20, 23 e 29): la `notify` nasce con l'attesa, prima dell'`assignee`, con
    `next_at` = ora + 120 s; il notificatore (qui nel processo del test, con l'ora finta) ricalcola al momento
    dell'invio. Telegram è solo il finto a file, sotto `no_network()`."""

    def setUp(self):
        super().setUp()
        self.enterContext(no_network())
        telegram_files(self)
        self.fake = telegram_fake(self)
        os.environ.pop("TOLLGATE_NOTIFY_TIMES", None)

    @staticmethod
    def notify(lab):
        row = lab.conn.execute("SELECT payload, state, rev, next_at FROM gh_queue WHERE kind = 'notify'").fetchone()
        return None if row is None else (json.loads(row["payload"]), row["state"], row["rev"], row["next_at"])

    def notifier(self, lab, start=None):
        """Il notificatore all'ora finta: parte da `start` (o dall'ora del banco), dorme facendola avanzare."""
        moment = [start or lab.now]

        def sleep(seconds):
            moment[0] += timedelta(seconds=seconds)
        return ghdrain.notify_loop(lab.ts.state, now_fn=lambda: moment[0], sleep_fn=sleep,
                                   spawn=lambda argv: self.fail("successore avviato"))

    def sends(self):
        return [c for c in telegram_calls(self.fake) if c["method"] == "sendMessage"]

    def skipped(self, lab):
        row = lab.conn.execute("SELECT result FROM gh_queue WHERE kind = 'notify'").fetchone()
        return json.loads(row["result"])

    def test_question_opens_wait_and_notifies(self):
        lab = self.lab()
        kicks = self.kicked()
        self.hook(lab, question_pre(lab))
        asked = seq_of(lab.conn, "stop_asked")
        self.assertEqual(assignee(lab.conn)[:2], ({"issue": 7, "on": "yes", "episode": asked}, "pending"))
        self.assertEqual(self.notify(lab), ({"issue": 7, "reason": "decision", "episode": asked}, "pending", 1,
                                            clock.fmt(lab.now + timedelta(seconds=120))))
        self.assertEqual(kicks[-1], True)
        # Prima la `notify`, poi l'`assignee` (decisione 20).
        kinds = [r["kind"] for r in lab.conn.execute("SELECT kind FROM gh_queue WHERE kind IN ('notify', "
                                                     "'assignee') ORDER BY id")]
        self.assertEqual(kinds, ["notify", "assignee"])
        row = lab.conn.execute("SELECT repo_key, issue, work FROM gh_queue WHERE kind = 'notify'").fetchone()
        self.assertEqual(tuple(row), (REPO, 7, lab.work))
        # Una fase dell'utente senza cose in attesa: `tocca a te`.
        other = self.lab()
        advance(other, "review", other.now)
        advance(other, "pr_open", other.now)
        self.refresh(other)
        self.assertEqual(self.notify(other)[0]["reason"], "user")

    def test_one_notify_per_wait(self):
        lab = self.lab()
        self.kicked()
        self.hook(lab, question_pre(lab))
        first = self.notify(lab)
        self.event(lab)
        self.hook(lab, post_bash(lab))
        self.hook(lab, post_bash(lab), now=lab.now + timedelta(minutes=1))
        self.assertEqual(self.notify(lab), first)
        self.assertEqual(lab.conn.execute("SELECT count(*) FROM gh_queue WHERE kind = 'notify'").fetchone()[0], 1)

    def veto(self, lab):
        self.hook(lab, post_bash(lab))
        r = self.hook(lab, pre_bash(lab, "ssh a"))
        self.assertEqual(r.exit, 2)
        veto = seq_of(lab.conn, "veto")
        self.assertEqual(self.notify(lab), ({"issue": 7, "reason": "decision", "episode": veto}, "pending", 1,
                                            clock.fmt(lab.now + timedelta(seconds=120))))
        return r, lab.now

    def test_effect_notifies_after_delay(self):
        # Se nel frattempo non succede niente, parte.
        lab = self.lab()
        self.kicked()
        _, at = self.veto(lab)
        self.assertEqual(self.notifier(lab, at).sent, 1)
        self.assertEqual(len(self.sends()), 1)
        # Con l'approvazione prima della scadenza: `done` non mandata, `ended`.
        lab = self.lab()
        r, at = self.veto(lab)
        eid = EID.search(r.stderr).group(1)
        self.hook(lab, sample("UserPromptExpansion-none", session_id=lab.session, cwd=str(lab.wt),
                              command_name="tollgate:approve", command_args=f"effect {eid}",
                              prompt=f"/tollgate:approve effect {eid}"))
        self.assertEqual(self.notifier(lab, at).skipped, 1)
        self.assertEqual(self.skipped(lab), {"sent": False, "reason": "ended"})
        # Con un altro comando del modello prima della scadenza: `ended`.
        lab = self.lab()
        _, at = self.veto(lab)
        self.hook(lab, post_bash(lab, "ls"))
        self.assertEqual(self.notifier(lab, at).skipped, 1)
        self.assertEqual(self.skipped(lab), {"sent": False, "reason": "ended"})
        # D1: solo hook di un subagente dopo il veto, prima della scadenza: l'avviso parte.
        lab = self.lab()
        _, at = self.veto(lab)
        self.hook(lab, sample("PostToolUse-Bash", session_id=lab.session, cwd=str(lab.wt), agent_id="a-prova",
                              agent_type="general-purpose", tool_input={"command": "ls", "description": "x"},
                              tool_response={"stdout": "", "stderr": "", "interrupted": False}))
        self.hook(lab, sample("SubagentStop-none", session_id=lab.session, cwd=str(lab.wt), agent_id="a-prova",
                              agent_type="general-purpose"))
        self.assertEqual(self.notifier(lab, at).sent, 1)
        self.assertEqual(len(self.sends()), 2)

    def test_wait_episode_lower_not_new(self):
        """La risposta alla domanda più nuova con il blocco ancora aperto: l'episodio scende, nessuna attesa nuova."""
        lab = self.lab()
        self.kicked()
        phases.open_block(lab.conn, lab.ts.state, lab.work, "needs_you", "motivo", now=lab.now)
        self.refresh(lab)
        self.hook(lab, question_pre(lab))
        asked = seq_of(lab.conn, "stop_asked")
        before = (assignee(lab.conn), self.notify(lab))
        self.hook(lab, question_post(lab))
        row = phases.get_work(lab.conn, lab.work)
        self.assertEqual(boards.wait_signals(lab.conn, lab.ts.state, CFG, REPO, row, now=lab.now), [])
        self.assertEqual((assignee(lab.conn), self.notify(lab)), before)
        self.assertEqual(self.notify(lab)[0]["episode"], asked)

    def test_new_episode_renotifies(self):
        lab = self.lab()
        self.kicked()
        phases.open_block(lab.conn, lab.ts.state, lab.work, "needs_you", "motivo", now=lab.now)
        self.refresh(lab)
        opened = seq_of(lab.conn, "block_opened")
        self.assertEqual(self.notify(lab), ({"issue": 7, "reason": "decision", "episode": opened}, "pending", 1,
                                            clock.fmt(lab.now + timedelta(seconds=120))))
        # Una domanda dopo un minuto: la `notify` è sostituita e il ritardo ricomincia.
        self.hook(lab, question_pre(lab), now=lab.now + timedelta(minutes=1))
        asked = seq_of(lab.conn, "stop_asked")
        self.assertEqual(self.notify(lab), ({"issue": 7, "reason": "decision", "episode": asked}, "pending", 2,
                                            clock.fmt(lab.now + timedelta(seconds=120))))
        at = lab.now
        # La risposta con il blocco ancora aperto: episodio minore, nessun avviso nuovo; quella pendente va `ended`.
        self.hook(lab, question_post(lab))
        self.assertEqual(self.notify(lab)[2], 2)
        self.assertEqual(self.notifier(lab, at).skipped, 1)
        self.assertEqual(self.skipped(lab), {"sent": False, "reason": "ended"})
        self.assertEqual(self.sends(), [])

    def test_refresh_interrupted_between_notify_and_assignee(self):
        lab = self.lab()
        self.kicked()
        real, failed = boards._submit, []

        def submit(conn, state, cfg, kind, *args, **kw):
            if kind == "assignee" and not failed:
                failed.append(kind)
                raise RuntimeError("interrotto")
            return real(conn, state, cfg, kind, *args, **kw)
        with mock.patch.object(boards, "_submit", submit):
            self.hook(lab, question_pre(lab))
        self.assertEqual(failed, ["assignee"])
        self.assertIn("RuntimeError: interrotto", (lab.ts.dir / ghdrain.ERRORS_LOG).read_text())
        first = self.notify(lab)
        self.assertIsNotNone(first)
        self.assertIsNone(assignee(lab.conn))
        # Al giro dopo nascono tutte e due: la `notify` resta quella (stesso episodio, stesso ritardo).
        self.hook(lab, post_bash(lab))
        asked = seq_of(lab.conn, "stop_asked")
        self.assertEqual(assignee(lab.conn)[0], {"issue": 7, "on": "yes", "episode": asked})
        self.assertEqual(self.notify(lab), first)

    def test_no_notify_without_telegram(self):
        for missing in ("TOLLGATE_TG_BOT_FILE", "TOLLGATE_TG_CHAT_FILE"):
            with self.subTest(missing=missing), mock.patch.dict(os.environ):
                os.environ.pop(missing)
                lab = self.lab()
                self.kicked()
                self.hook(lab, question_pre(lab))
                self.assertEqual(assignee(lab.conn)[0]["on"], "yes")
                self.assertIsNone(self.notify(lab))


def card_then_align(log, data, title=TITLE) -> tuple[list[int], int]:
    """Nel registro di `fakegh`: le posizioni degli `SetField` sulla bacheca `title` e quella del `BoardItems` di
    quella bacheca letto per ultimo (l'allineamento). Le scritture della bacheca principale (la scheda del repo)
    non contano."""
    board = next(p["id"] for p in json.loads(data.read_text())["projects"]
                 if p["title"] == title and not p.get("deleted"))
    sets, reads = [], []
    for i, line in enumerate(log.read_text().splitlines()):
        entry = json.loads(line)
        if entry["argv"][-1] != "graphql":
            continue
        request = json.loads(entry["inputs"][0])
        name = re.match(r"\s*(?:query|mutation)\s+([A-Za-z0-9_]+)", request["query"]).group(1)
        variables = request.get("variables") or {}
        if name == "SetField" and variables.get("projectId") == board:
            sets.append(i)
        elif name == "BoardItems" and variables.get("projectId") == board:
            reads.append(i)
    return sets, reads[-1] if reads else -1


def align_row(conn, issue=7):
    """La voce `align` del lavoro: `(payload, stato, rev, id)`, o `None`."""
    row = conn.execute("SELECT payload, state, rev, id FROM gh_queue WHERE kind = 'align' AND issue = ?",
                       (issue,)).fetchone()
    return None if row is None else (json.loads(row["payload"]), row["state"], row["rev"], row["id"])


def align_syncs(conn) -> list:
    """Le differenze degli eventi `sync` delle voci `align` chiuse, in ordine."""
    return [d["differences"] for d in syncs(conn) if d.get("kind") == "align" and d["outcome"] == "done"]


class MachineAlignTest(BoardsCase):
    """La macchina che possiede un lavoro e l'allineamento (C4b, decisioni 25 e 26)."""

    def claim(self, lab):
        lab.now += timedelta(seconds=1)
        boards.claim(lab.conn, lab.ts.state, CFG, phases.get_work(lab.conn, lab.work), now=lab.now)

    def request(self, lab):
        lab.now += timedelta(seconds=1)
        return boards.request_align(lab.conn, lab.ts.state, CFG, phases.get_work(lab.conn, lab.work), now=lab.now)

    @staticmethod
    def gh(data) -> dict:
        return json.loads(data.read_text())

    @staticmethod
    def write_gh(data, value) -> None:
        data.write_text(json.dumps(value))

    def card_on_github(self, data, field):
        """Il valore di `field` della scheda dell'issue 7 sulla bacheca di progetto del finto (testo o colonna)."""
        project = next(p for p in self.gh(data)["projects"] if p["title"] == TITLE and not p.get("deleted"))
        f = next(x for x in project["fields"] if x["name"] == field)
        item = next(i for i in project["items"] if not i.get("draft"))
        raw = item["values"].get(f["id"])
        if raw and "singleSelectOptionId" in raw:
            return next(o["name"] for o in f["options"] if o["id"] == raw["singleSelectOptionId"])
        return next(iter(raw.values())) if raw else None

    def set_on_github(self, data, field, text):
        value = self.gh(data)
        project = next(p for p in value["projects"] if p["title"] == TITLE and not p.get("deleted"))
        f = next((x for x in project["fields"] if x["name"] == field), None)
        if f is None:               # il campo lo ha creato l'altra macchina
            f = {"id": f"F_{len(project['fields'])}", "name": field, "dataType": "TEXT"}
            project["fields"].append(f)
        next(i for i in project["items"] if not i.get("draft"))["values"][f["id"]] = {"text": text}
        self.write_gh(data, value)

    def test_machine_id_stable_and_opaque(self):
        lab = self.lab()
        with mock.patch("socket.gethostname", lambda: "macchina-finta"):
            first = boards.machine_id(lab.conn)
            self.assertRegex(first, r"\A[0-9a-f]{8}\Z")
            self.assertEqual(boards.machine_id(lab.conn), first)
            self.assertEqual(meta(lab.conn, boards.MACHINE_KEY), first)
            self.assertNotIn("macchina", first)
        self.assertEqual(boards.MACHINE_KEY, "board_machine")
        # Un altro stato, un'altra macchina: un id nuovo, scelto a caso (`secrets`), mai dal nome dell'host.
        other = Lab()
        self.addCleanup(other.close)
        with mock.patch.object(boards.secrets, "token_hex", lambda n: "ab" * n):
            self.assertEqual(boards.machine_id(other.conn), "abababab")
        self.assertEqual(boards.machine_id(other.conn), "abababab")

    def test_unclaimed_work_has_no_machine(self):
        """D3: un lavoro aperto prima dell'aggiornamento resta senza `Macchina` finché non è avviato o adottato."""
        lab = self.lab()
        self.refresh(lab)
        self.assertNotIn(boardview.MACHINE_FIELD, card(lab.conn))
        self.assertNotIn(boardview.MACHINE_FIELD, boards.card_values(lab.conn, phases.get_work(lab.conn, lab.work),
                                                                     now=lab.now))
        self.request(lab)
        # Minore 60: l'id di questa macchina va sempre nel payload dell'allineamento, solo per il confronto con
        # `Macchina`; la scheda resta senza `Macchina` (la rivendicazione è di `start` e `adopt`).
        self.assertEqual(align_row(lab.conn)[0]["machine"], boards.machine_id(lab.conn))
        self.assertNotIn(boardview.MACHINE_FIELD, card(lab.conn))
        self.claim(lab)
        self.assertEqual(card(lab.conn)[boardview.MACHINE_FIELD], {"text": boards.machine_id(lab.conn)})
        payload = align_row(lab.conn)[0]
        self.assertEqual((payload["machine"], payload["project"], payload["status"], payload["issue"]),
                         (boards.machine_id(lab.conn), TITLE, "In corso", 7))
        last = lab.conn.execute("SELECT max(seq) FROM events WHERE work = ? AND type <> 'sync'",
                                (lab.work,)).fetchone()[0]
        self.assertEqual(payload["tick"], last)

    def test_apply_align_fixes_and_records(self):
        lab = self.lab()
        self.claim(lab)
        values = rows(lab.conn)
        self.assertTrue(ghqueue.abandon(lab.conn, values[0]["id"], now=lab.now))      # una voce abbandonata
        for row in values[1:]:
            self.assertTrue(ghqueue.mark_done(lab.conn, row["id"], row["rev"], {"id": "x"}, now=lab.now))
        payload, _, rev, ident = align_row(lab.conn)
        item = ghqueue.QueueItem(ident, "align", ghqueue.item_key("align", REPO, 7, payload), REPO, 7, lab.work,
                                 payload, rev, "pending", 0, clock.fmt(lab.now), None)
        before = revs(lab.conn)
        with db.tx(lab.conn):
            found = boards.apply_align(lab.conn, item, {"differences": ["card_missing", "issue_closed"]},
                                       now=lab.now)
        self.assertEqual(found, [{"code": "card_missing", "action": "fixed"},
                                 {"code": "issue_closed", "action": "reported"}])
        # Tutte le voci della scheda di nuovo in attesa, anche l'abbandonata, con un `rev` nuovo.
        self.assertEqual({r["state"] for r in rows(lab.conn)}, {"pending"})
        self.assertTrue(all(revs(lab.conn)[k] == before[k] + 1 for k in before))
        self.assertEqual(boards.reported(lab.conn), {lab.work: ["issue_closed"]})
        # Con `other_machine` non si sistema niente: si segnala tutto.
        for row in rows(lab.conn):
            self.assertTrue(ghqueue.mark_done(lab.conn, row["id"], row["rev"], {"id": "x"}, now=lab.now))
        found = boards.apply_align(lab.conn, item, {"differences": ["status_moved", "other_machine"]}, now=lab.now)
        self.assertEqual([f["action"] for f in found], ["reported", "reported"])
        self.assertEqual({r["state"] for r in rows(lab.conn)}, {"done"})
        self.assertEqual(boards.reported(lab.conn), {lab.work: ["status_moved", "other_machine"]})
        # Un codice che non si conosce, o un risultato storto, non entra.
        self.assertEqual(boards.apply_align(lab.conn, item, {"differences": ["boh", 5]}, now=lab.now), [])
        self.assertEqual(boards.apply_align(lab.conn, item, {"x": 1}, now=lab.now), [])

    def test_reported_cleared_when_clean(self):
        lab = self.lab()
        self.claim(lab)
        payload, _, rev, ident = align_row(lab.conn)
        item = ghqueue.QueueItem(ident, "align", "k", REPO, 7, lab.work, payload, rev, "pending", 0,
                                 clock.fmt(lab.now), None)
        boards.apply_align(lab.conn, item, {"differences": ["issue_closed"]}, now=lab.now)
        self.assertEqual(boards.reported(lab.conn), {lab.work: ["issue_closed"]})
        self.assertEqual(boards.apply_align(lab.conn, item, {"differences": []}, now=lab.now), [])
        self.assertEqual(boards.reported(lab.conn), {})
        self.assertIsNone(meta(lab.conn, boards.REPORTED_KEY))

    def test_reported_only_open_works(self):
        lab = self.lab()
        other = phases.create_work(lab.conn, repo_key=REPO, issue=8, level="L1", now=lab.now)
        boards._set_meta(lab.conn, boards.REPORTED_KEY, {str(lab.work): ["issue_closed"], str(other): ["card_missing"],
                                                         "9999": ["issue_closed"], "x": ["issue_closed"]})
        phases.set_phase(lab.conn, lab.ts.state, other, "closed", "abandoned", now=lab.now)
        self.assertEqual(boards.reported(lab.conn), {lab.work: ["issue_closed"]})
        # `refresh` toglie la voce del lavoro che si chiude.
        self.refresh(lab)
        phases.set_phase(lab.conn, lab.ts.state, lab.work, "closed", "abandoned", now=lab.now)
        self.refresh(lab)
        self.assertNotIn(str(lab.work), meta(lab.conn, boards.REPORTED_KEY) or {})
        self.assertEqual(boards.reported(lab.conn), {})

    def test_yielded_work_gets_nothing(self):
        """Un lavoro ceduto a un'altra macchina (`other_machine`): né campi, né `assignee`, né `notify`, nemmeno
        alla chiusura (decisione 25)."""
        self.enterContext(no_network())
        telegram_files(self)
        telegram_fake(self)
        lab = self.lab()
        boards._set_meta(lab.conn, boards.REPORTED_KEY, {str(lab.work): ["other_machine"]})
        self.hook(lab, question_pre(lab), kick=False)
        self.refresh(lab)
        self.assertEqual(lab.conn.execute("SELECT kind FROM gh_queue WHERE issue = 7").fetchall(), [])
        phases.set_phase(lab.conn, lab.ts.state, lab.work, "closed", "abandoned", now=lab.now)
        self.refresh(lab)
        self.assertEqual(lab.conn.execute("SELECT kind FROM gh_queue WHERE issue = 7").fetchall(), [])
        # Controllo positivo: lo stesso lavoro non ceduto riceve scheda, segnale e avviso.
        other = self.lab()
        self.hook(other, question_pre(other), kick=False)
        kinds = {r[0] for r in other.conn.execute("SELECT kind FROM gh_queue WHERE issue = 7")}
        self.assertEqual(kinds, {"field_value", "assignee", "notify"})

    def test_yielded_work_queued_notify_ends(self):
        """F2 della revisione finale (decisione 25): una `notify` già in coda quando il lavoro risulta ceduto a un'altra
        macchina non parte: il notificatore la chiude come `ended`."""
        self.enterContext(no_network())
        telegram_files(self)
        telegram_fake(self)
        lab = self.lab()
        self.hook(lab, question_pre(lab), kick=False)
        item = ghqueue.next_notify(lab.conn)
        self.assertEqual((item.kind, item.work), ("notify", lab.work))
        self.assertIsNone(boards.notify_skip(lab.conn, item, now=lab.now))          # controllo positivo
        boards._set_meta(lab.conn, boards.REPORTED_KEY, {str(lab.work): ["other_machine"]})
        self.assertEqual(boards.notify_skip(lab.conn, item, now=lab.now), "ended")

    def test_align_board_missing_heals(self):
        data, log = self.fake_github()
        lab = self.lab()
        self.claim(lab)
        self.drain(lab)
        self.assertEqual(align_syncs(lab.conn), [[]])
        value = self.gh(data)
        for project in value["projects"]:
            if project["title"] == TITLE:
                project["deleted"] = True                           # l'utente cancella la bacheca
        self.write_gh(data, value)
        self.request(lab)
        self.drain(lab)
        self.assertEqual(align_syncs(lab.conn)[-1], [{"code": "board_missing", "action": "fixed"}])
        # Nello stesso svuotamento la scheda torna, su una bacheca nuova.
        self.assertEqual(self.card_on_github(data, "Status"), "In corso")
        self.assertEqual(self.card_on_github(data, boardview.MACHINE_FIELD), boards.machine_id(lab.conn))
        self.assertEqual({r["state"] for r in rows(lab.conn)}, {"done"})
        self.assertEqual(boards.reported(lab.conn), {})

    def test_issue_closed_reported_not_touched(self):
        data, log = self.fake_github()
        value = self.gh(data)
        value["open_issues"][0]["state"] = "closed"                 # chiusa a mano su GitHub
        self.write_gh(data, value)
        lab = self.lab()
        self.claim(lab)
        self.drain(lab)
        self.assertEqual(align_syncs(lab.conn), [[{"code": "issue_closed", "action": "reported"}]])
        self.assertEqual(boards.reported(lab.conn), {lab.work: ["issue_closed"]})
        self.assertEqual(self.gh(data)["open_issues"][0]["state"], "closed")
        self.assertEqual([n for n in self.gh_names(log) if "/issues/7" in n and not n.startswith("GET ")], [])
        self.assertEqual(phases.get_work(lab.conn, lab.work)["phase"], "execution")

    def test_align_other_machine_yields(self):
        data, log = self.fake_github()
        lab = self.lab()
        self.claim(lab)
        self.drain(lab)
        self.assertEqual(self.card_on_github(data, boardview.MACHINE_FIELD), boards.machine_id(lab.conn))
        self.set_on_github(data, boardview.MACHINE_FIELD, "ffff0000")      # un'altra macchina ha adottato il lavoro
        self.request(lab)
        self.drain(lab)
        self.assertEqual(align_syncs(lab.conn)[-1], [{"code": "other_machine", "action": "reported"}])
        self.assertEqual(boards.reported(lab.conn), {lab.work: ["other_machine"]})
        self.assertEqual(self.card_on_github(data, boardview.MACHINE_FIELD), "ffff0000")    # non si riprende
        # Ceduto: la domanda dopo non mette niente in coda per il lavoro.
        self.hook(lab, question_pre(lab), kick=False)
        self.assertEqual(lab.conn.execute("SELECT count(*) FROM gh_queue WHERE state = 'pending' AND issue = 7")
                         .fetchone()[0], 0)
        # Avviarlo o adottarlo di nuovo qui lo riprende.
        self.claim(lab)
        self.assertEqual(boards.reported(lab.conn), {})
        self.drain(lab)
        self.assertEqual(self.card_on_github(data, boardview.MACHINE_FIELD), boards.machine_id(lab.conn))

    def test_unclaimed_work_yields_to_other_machine(self):
        """Rilievo I1: un lavoro non rivendicato (aperto prima dell'aggiornamento, o avviato con le bacheche spente)
        la cui scheda porta `Macchina` di un'altra macchina cede: niente `status_moved` sistemata, nessuna voce della
        scheda riaperta, e la scheda dell'altra macchina resta com'è."""
        data, log = self.fake_github()
        lab = self.lab()
        self.refresh(lab)
        self.drain(lab)
        # Un'altra macchina adotta il lavoro e lo porta avanti: `Macchina` sua e un'altra colonna.
        self.set_on_github(data, boardview.MACHINE_FIELD, "ffff0000")
        value = self.gh(data)
        project = next(p for p in value["projects"] if p["title"] == TITLE and not p.get("deleted"))
        status = next(f for f in project["fields"] if f["name"] == "Status")
        option = next(o["id"] for o in status["options"] if o["name"] == "In revisione")
        next(i for i in project["items"] if not i.get("draft"))["values"][status["id"]] = {
            "singleSelectOptionId": option}
        self.write_gh(data, value)
        self.request(lab)
        self.drain(lab)
        self.assertEqual(align_syncs(lab.conn)[-1], [{"code": "status_moved", "action": "reported"},
                                                     {"code": "other_machine", "action": "reported"}])
        self.assertEqual({r["state"] for r in rows(lab.conn)}, {"done"})
        self.assertTrue(boards.ceded(lab.conn, lab.work))
        self.assertEqual((self.card_on_github(data, "Status"), self.card_on_github(data, boardview.MACHINE_FIELD)),
                         ("In revisione", "ffff0000"))

    def test_unclaimed_work_does_not_yield_to_itself(self):
        """Minore 60 (N1 della revisione finale): un lavoro non rivendicato qui la cui scheda porta in `Macchina` l'id
        di questa stessa macchina (bacheche spente all'avvio, DB ripristinato) non cede a se stesso: nessuna
        `other_machine`, il lavoro non è ceduto e riceve ancora le scritture."""
        data, log = self.fake_github()
        lab = self.lab()
        self.refresh(lab)
        self.drain(lab)
        self.set_on_github(data, boardview.MACHINE_FIELD, boards.machine_id(lab.conn))
        self.request(lab)
        self.drain(lab)
        self.assertEqual(align_syncs(lab.conn)[-1], [])
        self.assertFalse(boards.ceded(lab.conn, lab.work))
        self.assertEqual(boards.reported(lab.conn), {})
        self.hook(lab, question_pre(lab), kick=False)
        self.assertGreater(lab.conn.execute("SELECT count(*) FROM gh_queue WHERE state = 'pending' AND issue = 7")
                           .fetchone()[0], 0)

    def test_ceded_closed_work_stays_ceded(self):
        """Rilievo I2: un lavoro ceduto e poi chiuso resta ceduto anche se il giro si rifà (`board_seen` non ancora
        scritto, due hook insieme, un giro interrotto): la scheda finale non va sul lavoro dell'altra macchina."""
        lab = self.lab()
        self.refresh(lab)
        for row in rows(lab.conn):
            ghqueue.mark_done(lab.conn, row["id"], row["rev"], {"id": "x"}, now=lab.now)
        boards._set_meta(lab.conn, boards.REPORTED_KEY, {str(lab.work): ["issue_closed", "other_machine"]})
        phases.set_phase(lab.conn, lab.ts.state, lab.work, "closed", "abandoned", now=lab.now)
        before = meta(lab.conn, boards.SEEN_PREFIX + REPO)
        self.refresh(lab)
        self.assertEqual(lab.conn.execute("SELECT count(*) FROM gh_queue WHERE kind = 'field_value' "
                                          "AND state = 'pending'").fetchone()[0], 0)
        # Il giro «non finito»: `board_seen` di prima, un altro giro.
        boards._set_meta(lab.conn, boards.SEEN_PREFIX + REPO, before)
        self.refresh(lab)
        self.assertEqual(lab.conn.execute("SELECT count(*) FROM gh_queue WHERE kind = 'field_value' "
                                          "AND state = 'pending'").fetchone()[0], 0)
        self.assertTrue(boards.ceded(lab.conn, lab.work))
        # La voce del lavoro chiuso tiene solo la cessione; `reported()` guarda solo i lavori aperti.
        self.assertEqual(meta(lab.conn, boards.REPORTED_KEY), {str(lab.work): ["other_machine"]})
        self.assertEqual(boards.reported(lab.conn), {})

    def test_status_changed_before_send_is_no_difference(self):
        """Rilievo I3: la colonna cambia tra la richiesta dell'allineamento e il suo invio (una domanda dopo
        `claim`): la scheda nuova arriva prima, e l'allineamento non la chiama `status_moved`."""
        data, log = self.fake_github()
        lab = self.lab()
        self.claim(lab)
        self.assertEqual(align_row(lab.conn)[0]["status"], "In corso")
        self.hook(lab, question_pre(lab), kick=False)
        self.assertEqual(card(lab.conn)["Status"], {"option": "Aspetta te"})
        self.assertEqual(align_row(lab.conn)[0]["status"], "In corso")     # la voce vecchia, ancora in coda
        log.unlink(missing_ok=True)
        self.drain(lab)
        self.assertEqual(align_syncs(lab.conn), [[]])
        self.assertEqual(boards.reported(lab.conn), {})
        self.assertEqual(self.card_on_github(data, "Status"), "Aspetta te")
        # Nessuna riapertura: ogni voce della scheda è stata mandata una volta sola.
        self.assertEqual({r["rev"] for r in rows(lab.conn)} - {1, 2}, set())
        sets, read = card_then_align(log, data)
        self.assertEqual(len(sets), len(rows(lab.conn)))

    def test_grown_work_align_waits_for_card(self):
        data, log = self.fake_github()
        lab = self.lab(size="small")
        self.claim(lab)
        self.assertNotIn("project", align_row(lab.conn)[0])
        self.drain(lab)
        self.assertEqual(align_syncs(lab.conn), [[]])
        sizes.set_by_user(lab.conn, lab.work, "medium", "prova", now=lab.now)
        self.refresh(lab)
        self.request(lab)
        self.assertEqual(align_row(lab.conn)[0]["project"], TITLE)
        log.unlink()
        self.drain(lab)
        sets, read = card_then_align(log, data)
        self.assertTrue(sets)
        self.assertLess(max(sets), read)
        self.assertEqual(align_syncs(lab.conn)[-1], [])

    def test_readopt_with_existing_align_row(self):
        """Riadottato: la riga `align` c'è già, con un `id` più basso delle voci nuove della scheda. Nello stesso
        svuotamento lo `SetField` di `Macchina` parte prima di `BoardItems` (O2, non l'`id`)."""
        data, log = self.fake_github()
        lab = self.lab(size="small")
        self.claim(lab)
        self.drain(lab)
        sizes.set_by_user(lab.conn, lab.work, "medium", "prova", now=lab.now)
        self.claim(lab)
        align_id = align_row(lab.conn)[3]
        self.assertTrue(all(r["id"] > align_id for r in rows(lab.conn)))
        log.unlink()
        self.drain(lab)
        sets, read = card_then_align(log, data)
        lines = log.read_text().splitlines()
        machine = [i for i in sets if boards.machine_id(lab.conn) in lines[i]]
        self.assertTrue(machine)
        self.assertLess(max(sets), read)
        self.assertEqual(align_syncs(lab.conn)[-1], [])
        self.assertEqual(boards.reported(lab.conn), {})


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


    def test_abandon_with_open_question_unassigns(self):
        fl = self.flow_lab()
        fl.lab.hook(question_pre(fl.lab))
        self.assertEqual(assignee(fl.conn)[0]["on"], "yes")
        asked = seq_of(fl.conn, "stop_asked")
        self.abandon(fl)
        self.post_hook(fl, "tollgate abandon 7")
        self.assertEqual(assignee(fl.conn)[0], {"issue": 7, "on": "no", "episode": asked})

    def test_close_while_waiting_unassigns(self):
        fl = self.pr_open_lab()
        github(fl.lab)
        sizes.set_by_user(fl.conn, fl.work, "small", "prova", now=fl.lab.now)
        data, log = self.fake_github()
        gh = json.loads(fl.gh_data.read_text())
        gh.update(json.loads(data.read_text()))
        # `issue_get` del finto dà prima le issue del gate (`issues`, senza assegnati): qui l'issue 7 è solo quella
        # delle scritture (`open_issues`).
        gh.pop("issues", None)
        fl.gh_data.write_text(json.dumps(gh))
        os.environ["TOLLGATE_FAKEGH_DATA"] = str(fl.gh_data)
        # La scheda del repo in coda da una fase di prima (riga con l'`id` più basso): il giro dell'attesa la
        # sostituisce insieme all'assegnazione, e così la chiusura insieme al `no` (I1 della revisione).
        before = {"main": boardview.MAIN_TITLE, "repo": "flow", "phase": "esecuzione", "last": "2026-10-09 10:00",
                  "tick": 1}
        self.assertEqual(ghqueue.submit(fl.conn, fl.lab.ts.state, CFG, "repo_card", REPO, None, before, work=None,
                                        now=fl.lab.now).outcome, "queued")
        self.post_hook(fl, "tollgate open-pr")
        self.assertEqual(assignee(fl.conn)[0]["on"], "yes")             # `pr_open`: aspetta te
        fl.lab.now = fl.lab.now + timedelta(seconds=1)
        self.drain(fl.lab)
        key = ghqueue.item_key("assignee", REPO, 7, {"issue": 7})
        self.assertEqual(ghqueue.prep(fl.conn, key), {"was_present": False})
        self.assertEqual(self.assigned(fl.gh_data), ["prova"])
        self.assertEqual(self.waiting(fl.gh_data), 1)          # I1: la scheda dello stesso svuotamento rilegge
        gh = json.loads(fl.gh_data.read_text())
        gh["prs"] = [pr(1, "MERGED", mergedAt="2026-10-19T00:00:00Z")]
        fl.gh_data.write_text(json.dumps(gh))
        self.run_sync(fl)
        self.assertEqual(phases.get_work(fl.conn, fl.work)["phase"], "closed")
        self.post_hook(fl, "tollgate sync")
        self.assertEqual(assignee(fl.conn)[0]["on"], "no")
        fl.lab.now = fl.lab.now + timedelta(seconds=1)
        self.drain(fl.lab)
        self.assertEqual(assignee(fl.conn)[1], "done")
        self.assertIsNone(ghqueue.prep(fl.conn, key))
        self.assertEqual(self.assigned(fl.gh_data), [])
        self.assertEqual(self.waiting(fl.gh_data), 0)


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


def slice_cards(conn, target: int) -> dict:
    """I valori in coda della scheda sull'issue `target` (il bersaglio del payload, non il gruppo): campo -> valore."""
    out = {}
    for row in rows(conn):
        payload = json.loads(row["payload"])
        if payload["issue"] == target:
            out[payload["field"]] = payload["value"]
    return out


class SliceCardsTest(BoardsCase):
    """C5, Task 6 (decisioni 6 e 19): `refresh` fa avanzare il piano a fette anche senza eventi nuovi e mette le
    schede delle fette sulla bacheca di progetto; la scheda di S1 segue lo `Status` della madre."""

    TODO = {"option": "Da fare"}

    def plan(self, lab, n=3):
        row = phases.get_work(lab.conn, lab.work)
        result = slicing.plan_slices(lab.conn, lab.ts.state, CFG, row, spec_path="docs/spec.md",
                                     entries=[SliceEntry(k, f"Fetta {k}", None) for k in range(1, n + 1)],
                                     now=lab.now)
        self.assertEqual(result.outcome, "queued")

    def created(self, lab, k, number):
        key = ghqueue.item_key("issue", REPO, 7, outbound.normalize("issue", {"slot": f"fetta {k}"}))
        row = lab.conn.execute("SELECT id, rev FROM gh_queue WHERE key = ?", (key,)).fetchone()
        self.assertTrue(ghqueue.mark_done(lab.conn, row["id"], row["rev"], {"number": number, "id": 1000 + number,
                                                                            "node_id": f"I_{number}"}, now=lab.now))

    def links(self, lab):
        return sorted(json.loads(r["payload"])["child"] for r in rows(lab.conn, "sub_issue"))

    def test_refresh_advances_without_new_events(self):
        lab = self.lab()
        self.refresh(lab)
        self.plan(lab)
        self.created(lab, 1, 21)
        # Nessun evento nuovo dall'ultimo giro: l'uscita rapida resta, ma prima il piano va avanti.
        self.assertEqual(self.refresh(lab).works, 0)
        self.assertEqual(self.links(lab), [21])
        self.created(lab, 2, 22)
        self.refresh(lab)
        self.assertEqual(self.links(lab), [21, 22])

    def test_refresh_advance_error_is_logged(self):
        lab = self.lab()
        self.refresh(lab)
        log = lab.ts.dir / ghdrain.ERRORS_LOG
        with mock.patch.object(slicing, "advance", side_effect=db.DbError("il campo meta.slice_plan:1 guasto")):
            self.assertEqual(self.refresh(lab), boards.RefreshResult(0, 0, False, 0))
        self.assertIn("DbError: il campo meta.slice_plan:1 guasto", log.read_text())
        # Anche `pending_cards`: una riga d'avviso, il giro va avanti (la scheda del lavoro arriva lo stesso).
        self.event(lab)
        with mock.patch.object(slicing, "pending_cards", side_effect=db.DbError("piano illeggibile")):
            self.assertEqual(self.refresh(lab).works, 1)
        self.assertIn("DbError: piano illeggibile", log.read_text())
        # Un `BaseException` (lo scadere dell'hook) non si prende: lo gestisce `run_hook`.
        with mock.patch.object(slicing, "advance", side_effect=runner._Timeout()):
            with self.assertRaises(runner._Timeout):
                self.refresh(lab)

    def test_refresh_queues_slice_cards(self):
        for project_board in (True, False):
            with self.subTest(project_board=project_board):
                lab = self.lab()
                cfg = CFG if project_board else config.load_config_text(TOML + "[board]\nproject_board = false\n")
                self.plan(lab)
                for k, number in ((1, 21), (2, 22), (3, 23)):
                    self.created(lab, k, number)
                self.refresh(lab, cfg=cfg)
                self.assertEqual(self.links(lab), [21, 22, 23])
                if project_board:
                    self.assertEqual(slice_cards(lab.conn, 22), {"Status": self.TODO})
                    self.assertEqual(slice_cards(lab.conn, 23), {"Status": self.TODO})
                    # Le schede delle fette stanno nel gruppo del lavoro madre.
                    self.assertTrue(all(r["issue"] == 7 and r["work"] == lab.work for r in rows(lab.conn)))
                    plan = meta(lab.conn, f"{slicing.PLAN_PREFIX}{lab.work}")
                    self.assertEqual(plan["cards"], [2, 3])
                    # Il giro dopo non le rimette.
                    self.event(lab)
                    self.refresh(lab, cfg=cfg)
                    self.assertEqual(len([r for r in rows(lab.conn)
                                          if json.loads(r["payload"])["issue"] in (22, 23)]), 2)
                else:
                    self.assertEqual(rows(lab.conn), [])

    def test_adopted_mother_does_not_queue_slice_cards(self):
        lab = self.lab()
        slicing.record_plan_from_github(lab.conn, phases.get_work(lab.conn, lab.work), n=3,
                                        issues={1: 21, 2: 22, 3: 23}, deps=None, spec=None)
        self.refresh(lab)
        self.assertEqual(slice_cards(lab.conn, 22), {})
        self.assertEqual(slice_cards(lab.conn, 23), {})
        # S1 segue la madre.
        self.assertEqual(slice_cards(lab.conn, 21), {"Status": slice_cards(lab.conn, 7)["Status"]})

    def test_slice_one_card_follows_mother_status(self):
        lab = self.lab()
        self.plan(lab)
        for k, number in ((1, 21), (2, 22), (3, 23)):
            self.created(lab, k, number)
        self.refresh(lab)
        mother = slice_cards(lab.conn, 7)["Status"]
        self.assertEqual(mother, {"option": "In corso"})
        self.assertEqual(slice_cards(lab.conn, 21), {"Status": mother})
        self.assertNotEqual(slice_cards(lab.conn, 21)["Status"], self.TODO)
        phases.set_phase(lab.conn, lab.ts.state, lab.work, "closed", "abandoned", now=lab.now)
        self.refresh(lab)
        self.assertEqual(slice_cards(lab.conn, 7)["Status"], {"option": "Fatto"})
        self.assertEqual(slice_cards(lab.conn, 21), {"Status": {"option": "Fatto"}})

    def test_slice_one_card_follows_mother_from_board_align(self):
        lab = self.lab()
        self.plan(lab)
        self.created(lab, 1, 21)
        slicing.advance(lab.conn, lab.ts.state, CFG, REPO, now=lab.now)       # S1 nota nel piano, nessuna scheda
        self.assertEqual(rows(lab.conn), [])
        out, err = io.StringIO(), io.StringIO()
        idle = ghdrain.DrainResult(0, 0, 0, 0, None, None)
        # Lo svuotamento finto non manda niente: l'allineamento resta trattenuto e il comando esce con 1.
        with mock.patch.object(ghdrain, "drain", return_value=idle):
            self.assertEqual(board_cli.align(lab.ts.state, lab.main, out=out, err=err), 1, err.getvalue())
        self.assertEqual(err.getvalue(), "")
        self.assertEqual(slice_cards(lab.conn, 21), {"Status": slice_cards(lab.conn, 7)["Status"]})
        self.assertEqual(slice_cards(lab.conn, 21), {"Status": {"option": "In corso"}})


if __name__ == "__main__":
    unittest.main()
