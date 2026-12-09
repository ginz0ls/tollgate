"""`tollgate_core.ghdrain`: lo svuotamento della coda verso GitHub (C4a, Task 9), su `tests/fakegh.py`.

Il rischio da chiudere: un hook che aspetta GitHub, due svuotatori che mandano due volte, uno svuotamento che insiste
con un limite di frequenza o con un accesso negato, una voce persa per la rete assente, il testo di un errore nello
stato. L'ora del DB è data (`now`); il tempo che misura il budget e le attese tra le scritture è finto, salvo nei test
che lanciano processi. Ogni processo staccato si ferma per gruppo, letto dal suo PID (D21), mai per nome."""
import ast
import contextlib
import fcntl
import io
import json
import os
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
import warnings
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from unittest import mock

from tests.helpers import (BIN, ROOT, TempState, board_token, make_origin_repo, no_network, telegram_calls,
                           telegram_fake, telegram_files)
from tests.hookkit import Lab, sample
from tests.test_check_stops import pre as question_pre
from tests.test_ghops import _GQL_NAME, REST_RE, _row
from tollgate_analysis import boardview, outbound
from tollgate_core import board_cli, boardtoken, cli, clock, config, db, ghcli, ghdrain, ghops, ghqueue
from tollgate_hooks import runner

FAKEGH = ROOT / "tests" / "fakegh.py"
TOKEN = "PROVA-123"
REPO_KEY = "github.com/prova/flow"
CONFIG_TOML = 'schema_version = 1\n[gate]\nmode = "detect"\n'
CFG = config.load_config_text(CONFIG_TOML)
DRAIN_ARGV = [sys.executable, "-B", str(BIN / "tollgate"), "board", "drain"]
NOTIFY_ARGV = [sys.executable, "-B", str(BIN / "tollgate"), "board", "notify-wait"]
# I tempi corti del notificatore nei test con processi veri: `delay`, `poll`, `horizon`, `life` (decisione 23).
SHORT_TIMES = "2,0.1,10,30"
TIMES_ENV = "TOLLGATE_NOTIFY_TIMES"
# Il `_spawn` vero, preso prima che un test lo sostituisca.
REAL_SPAWN = ghdrain._spawn
ORIGIN = "https://github.com/prova/flow.git"


class Tty(io.StringIO):
    def isatty(self):
        return True


def alive(pid: int) -> bool:
    """Vero se il processo c'è e non è uno zombie."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] != "Z"
    except OSError:
        return False


def stop_group(pid: int) -> None:
    """D21: ferma il gruppo di processi del PID (il nipote staccato e il `fakegh` suo figlio), per PID e mai per
    nome; mai il gruppo del test. Poi aspetta che il PID non ci sia più."""
    try:
        group = os.getpgid(pid)
    except ProcessLookupError:
        return
    if group == os.getpgid(0):
        raise AssertionError("il processo da fermare è nel gruppo del test")
    with contextlib.suppress(ProcessLookupError):
        os.killpg(group, signal.SIGTERM)
    deadline = time.monotonic() + 10
    while alive(pid) and time.monotonic() < deadline:
        time.sleep(0.05)
    if alive(pid):
        with contextlib.suppress(ProcessLookupError):
            os.killpg(group, signal.SIGKILL)
        time.sleep(0.2)
    if alive(pid):
        raise AssertionError(f"il processo {pid} è ancora vivo")


def wait_for(predicate, seconds: float, step: float = 0.05) -> bool:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(step)
    return predicate()


class DrainCase(unittest.TestCase):
    """Stato di test, cartella personale temporanea, token `PROVA-123` in `TOLLGATE_BOARD_TOKEN_FILE`, `fakegh`."""

    fake_time = True

    def setUp(self):
        self.ts = TempState()
        self.addCleanup(self.ts.cleanup)
        self.state = self.ts.state
        self.tmp = Path(tempfile.mkdtemp(prefix="tollgate-drain-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.home = self.tmp / "home"
        self.home.mkdir()
        conf = self.tmp / "conf"
        conf.mkdir(mode=0o700)
        self.token = conf / boardtoken.TOKEN_NAME
        self.write_token()
        self.data, self.log = self.tmp / "data.json", self.tmp / "log.jsonl"
        env = mock.patch.dict(os.environ, {
            "HOME": str(self.home), boardtoken.TOKEN_ENV: str(self.token), "TOLLGATE_STATE": str(self.ts.dir),
            "TOLLGATE_GH": str(FAKEGH), "TOLLGATE_FAKEGH_DATA": str(self.data),
            "TOLLGATE_FAKEGH_LOG": str(self.log)})
        env.start()
        self.addCleanup(env.stop)
        for name in (*ghcli.TOKEN_ENV_DROP, ghcli.RETRY_DELAYS_ENV, ghdrain.KICK_ENV):
            os.environ.pop(name, None)
        home = mock.patch.object(Path, "home", lambda: self.home)
        home.start()
        self.addCleanup(home.stop)
        self.sleeps = []
        if self.fake_time:
            self.t = [1000.0]

            def sleep(seconds):
                self.sleeps.append(seconds)
                self.t[0] += seconds
            for patch in (mock.patch.object(ghops, "_sleep", sleep),
                          mock.patch.object(ghops, "_clock", lambda: self.t[0]),
                          mock.patch.object(ghdrain, "_clock", lambda: self.t[0])):
                patch.start()
                self.addCleanup(patch.stop)
        self.conn = db.open_db(self.state)
        self.addCleanup(self.conn.close)
        self.t0 = clock.parse(clock.fmt(clock.now() - timedelta(hours=2)))
        self.set()

    def write_token(self):
        self.token.write_text(TOKEN + "\n")
        os.chmod(self.token, 0o600)

    def set(self, **extra):
        data = {"viewer": {"id": "U_prova", "login": "prova"}, "board_token": TOKEN, "board_scopes": "project",
                "agent_scopes": "repo, read:org, gist", "open_issues": [_row(7), _row(8), _row(9)], "projects": []}
        data.update(extra)
        self.data.write_text(json.dumps(data))

    def update(self, **extra):
        self.data.write_text(json.dumps({**json.loads(self.data.read_text()), **extra}))

    def queue(self, kind, payload, *, issue=12, now=None):
        result = ghqueue.submit(self.conn, self.state, CFG, kind, REPO_KEY, issue, payload, work=None,
                                now=now or self.t0)
        self.assertIn(result.outcome, ("queued", "replaced"))
        return self.conn.execute("SELECT id FROM gh_queue WHERE key = ?", (result.key,)).fetchone()["id"]

    def drain(self, now=None, *, force=False, budget=ghdrain.DRAIN_BUDGET_S):
        return ghdrain.drain(self.state, budget=budget, force=force, now=now or self.t0)

    def item(self, ident):
        return self.conn.execute("SELECT * FROM gh_queue WHERE id = ?", (ident,)).fetchone()

    def syncs(self):
        return [json.loads(r["data"]) for r in
                self.conn.execute("SELECT data FROM events WHERE type = 'sync' ORDER BY seq")]

    def calls(self):
        if not self.log.exists():
            return []
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def name(self, entry):
        argv = entry["argv"]
        if argv[-1] == "graphql":
            return _GQL_NAME.match(json.loads(entry["inputs"][0])["query"]).group(1)
        method = argv[argv.index("--method") + 1] if "--method" in argv else "GET"
        found = [n for n, (m, rx) in REST_RE.items() if m == method and rx.fullmatch(argv[-1])]
        return found[0] if len(found) == 1 else f"{method} {argv[-1]}"

    def names(self):
        return [self.name(e) for e in self.calls()]

    def paths_of(self, name):
        return [e["argv"][-1] for e in self.calls() if self.name(e) == name]

    def clear_log(self):
        self.log.unlink(missing_ok=True)

    def env(self, **extra):
        return {**os.environ, **extra}

    def insert(self, kind, payload_text, *, key, issue=12, now=None):
        at = clock.fmt(now or self.t0)
        cur = self.conn.execute(
            "INSERT INTO gh_queue (kind, key, repo_key, issue, payload, state, next_at, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, 'pending', ?, ?, ?)", (kind, key, REPO_KEY, issue, payload_text, at, at, at))
        return cur.lastrowid

    def count_due(self) -> list:
        """Sostituisce `ghqueue.due` con un involucro che conta: una voce per chiamata, quante voci ha dato."""
        calls, real = [], ghqueue.due

        def counting(conn, *, now, force=False):
            if len(calls) >= 20:
                raise AssertionError("troppe chiamate a due(): lo svuotamento non finisce")
            out = real(conn, now=now, force=force)
            calls.append(len(out))
            return out
        patch = mock.patch.object(ghqueue, "due", counting)
        patch.start()
        self.addCleanup(patch.stop)
        return calls


class DrainTest(DrainCase):
    def test_drain_sends_due_in_order(self):
        first = self.queue("assignee", {"issue": 8, "on": "yes"})
        second = self.queue("assignee", {"issue": 7, "on": "yes"}, issue=12)
        result = self.drain()
        self.assertEqual((result.done, result.retry, result.abandoned, result.skipped), (2, 0, 0, 0))
        # Nell'ordine di `id`, non dei numeri; il `Viewer` dell'agente si legge una volta (un solo `Clients`). Ogni
        # `assignee` legge gli assegnati prima di scrivere: in `prepare` (il «prima») e in `run` (decisione 21).
        self.assertEqual(self.names(), ["Viewer", "issue_get", "issue_get", "assignees_add",
                                        "issue_get", "issue_get", "assignees_add"])
        self.assertEqual(self.paths_of("assignees_add"),
                         ["repos/prova/flow/issues/8/assignees", "repos/prova/flow/issues/7/assignees"])
        # Tra le due scritture il tempo finto avanza di `WRITE_GAP_S`: l'attesa c'è stata, una volta.
        self.assertEqual(self.sleeps, [ghops.WRITE_GAP_S])
        self.assertEqual([self.item(i)["state"] for i in (first, second)], ["done", "done"])

    def test_drain_stops_group_after_failure(self):
        # L'issue 99 c'è (gli assegnati si leggono prima di scrivere): rifiuta solo il `POST`.
        self.update(open_issues=[_row(7), _row(8), _row(9), _row(99)],
                    api_rate_limit={"POST repos/prova/flow/issues/99/assignees": {"status": 422}})
        a1 = self.queue("assignee", {"issue": 99, "on": "yes"}, issue=12)
        a2 = self.queue("assignee", {"issue": 7, "on": "yes"}, issue=12)
        b = self.queue("assignee", {"issue": 8, "on": "yes"}, issue=13)
        result = self.drain()
        self.assertEqual((result.done, result.retry), (1, 1))
        self.assertEqual(self.paths_of("assignees_add"),
                         ["repos/prova/flow/issues/99/assignees", "repos/prova/flow/issues/8/assignees"])
        self.assertEqual((self.item(a1)["attempts"], self.item(a1)["error_class"]), (1, "rejected"))
        self.assertEqual((self.item(a2)["state"], self.item(a2)["attempts"]), ("pending", 0))
        self.assertEqual(self.item(b)["state"], "done")

    def test_network_down_closes_drain_for_all_groups(self):
        self.update(network_down=True)
        a = self.queue("assignee", {"issue": 7, "on": "yes"}, issue=12)
        b = self.queue("assignee", {"issue": 8, "on": "yes"}, issue=13)
        result = self.drain()
        self.assertEqual(len(self.calls()), 1)
        self.assertEqual((result.done, result.retry), (0, 1))
        self.assertEqual((self.item(a)["attempts"], self.item(a)["error_class"]), (1, "transient"))
        self.assertEqual((self.item(b)["attempts"], self.item(b)["error_class"]), (0, None))

    def test_drain_marks_done_and_records_sync(self):
        self.update(api_rate_limit={"POST repos/prova/flow/issues/7/assignees": {"status": 500}})
        ident = self.queue("assignee", {"issue": 7, "on": "yes"})
        self.assertEqual(self.drain().retry, 1)
        self.update(api_rate_limit={})
        result = self.drain(self.t0 + timedelta(seconds=60))
        self.assertEqual(result.done, 1)
        row = self.item(ident)
        self.assertEqual((row["state"], row["attempts"], row["error_class"]), ("done", 1, None))
        key = row["key"]
        self.assertEqual(ghqueue.result(self.conn, key), {"number": 7, "assigned": True})
        done = [s for s in self.syncs() if s["outcome"] == "done"]
        self.assertEqual(done, [{"item": ident, "kind": "assignee", "outcome": "done", "attempts": 1,
                                 "error_class": None}])

    def test_transient_schedules_retry_once_event(self):
        self.update(api_rate_limit={"POST repos/prova/flow/issues/7/assignees": {"status": 500}})
        ident = self.queue("assignee", {"issue": 7, "on": "yes"})
        self.drain()
        self.assertEqual(self.item(ident)["next_at"], clock.fmt(self.t0 + timedelta(seconds=60)))
        later = self.t0 + timedelta(seconds=60)
        self.drain(later)
        row = self.item(ident)
        self.assertEqual((row["state"], row["attempts"], row["error_class"]), ("pending", 2, "transient"))
        self.assertEqual(row["next_at"], clock.fmt(later + timedelta(seconds=300)))
        self.assertEqual(self.syncs(), [{"item": ident, "kind": "assignee", "outcome": "retry", "attempts": 1,
                                         "error_class": "transient"}])

    def test_abandon_records_event(self):
        self.update(api_rate_limit={"POST repos/prova/flow/issues/7/assignees": {"status": 422}})
        ident = self.queue("assignee", {"issue": 7, "on": "yes"})
        at = self.t0
        for delay in ghqueue.RETRY_DELAYS_S[:ghqueue.MAX_REJECTED]:
            result = self.drain(at)
            at += timedelta(seconds=delay)
        self.assertEqual(result.abandoned, 1)
        row = self.item(ident)
        self.assertEqual((row["state"], row["attempts"], row["error_class"]), ("abandoned", 3, "rejected"))
        self.assertEqual([s["outcome"] for s in self.syncs()], ["retry", "abandoned"])
        self.assertEqual(self.syncs()[-1], {"item": ident, "kind": "assignee", "outcome": "abandoned",
                                            "attempts": 3, "error_class": "rejected"})
        self.clear_log()
        self.drain(at + timedelta(days=1), force=True)
        self.assertEqual(self.calls(), [])

    def test_rate_limit_blocks_without_attempt(self):
        def run(expected_waits, **limit):
            ghqueue.clear_block(self.conn)
            self.conn.execute("DELETE FROM gh_queue")
            self.update(api_rate_limit={"POST graphql Viewer": {"status": 429, **limit}})
            a = self.queue("assignee", {"issue": 7, "on": "yes"}, issue=12)
            b = self.queue("assignee", {"issue": 8, "on": "yes"}, issue=13)
            at = self.t0
            for n, wait in enumerate(expected_waits, 1):
                self.clear_log()
                result = self.drain(at)
                until = clock.fmt(at + timedelta(seconds=wait))
                self.assertEqual((result.blocked, result.until), ("rate_limit", until), (limit, n))
                self.assertEqual(ghqueue.block(self.conn), {"reason": "rate_limit", "until": until, "strikes": n})
                self.assertEqual(len(self.calls()), 1)          # le voci dopo non partono
                self.assertEqual((self.item(a)["attempts"], self.item(a)["error_class"]), (0, "rate_limit"))
                self.assertEqual((self.item(b)["attempts"], self.item(b)["error_class"]), (0, None))
                # Prima della scadenza nemmeno `force` prova.
                self.clear_log()
                self.assertEqual(self.drain(at + timedelta(seconds=wait - 1), force=True).blocked, "rate_limit")
                self.assertEqual(self.calls(), [])
                at += timedelta(seconds=wait)
            return at

        run((60, 120, 240))
        at = run((120, 120, 240), retry_after=120)
        # Il tetto: un limite scaduto con molti `strikes` non aspetta più di un'ora.
        ghqueue.set_block(self.conn, "rate_limit", until=at, strikes=10)
        self.assertEqual(self.drain(at).until, clock.fmt(at + timedelta(seconds=ghdrain.RATE_LIMIT_MAX_S)))
        # Un successo azzera gli `strikes` (toglie il blocco scaduto).
        self.update(api_rate_limit={})
        later = at + timedelta(seconds=ghdrain.RATE_LIMIT_MAX_S)
        self.assertEqual(self.drain(later).done, 2)
        self.assertIsNone(ghqueue.block(self.conn))

    def test_auth_blocks_until_token_set(self):
        self.update(api_rate_limit={"POST graphql FindProject": {"status": 401}})
        ident = self.queue("project", {"title": "Bacheca"})
        result = self.drain()
        self.assertEqual((result.blocked, result.until), ("auth", None))
        self.assertEqual((self.item(ident)["attempts"], self.item(ident)["error_class"]), (0, "auth"))
        self.assertEqual(self.syncs()[0]["error_class"], "auth")
        self.clear_log()
        self.assertEqual(self.drain(self.t0 + timedelta(days=1)).blocked, "auth")   # `drain` non parte
        self.assertEqual(self.calls(), [])
        out = io.StringIO()
        self.assertEqual(board_cli.token_set(self.state, stdin=Tty(), ask=lambda p: TOKEN, out=out, err=out), 0)
        self.assertIsNone(ghqueue.block(self.conn))
        ghqueue.set_block(self.conn, "auth", until=None, strikes=1)
        self.assertEqual(board_cli.token_remove(self.state, stdin=Tty(), ask=lambda p: "sì", out=out), 0)
        self.assertIsNone(ghqueue.block(self.conn))
        self.write_token()
        ghqueue.set_block(self.conn, "auth", until=None, strikes=1)
        # Un `board sync` che riesce lo toglie; uno che non manda niente no.
        self.update(api_rate_limit={})
        out, err = io.StringIO(), io.StringIO()
        self.assertEqual(board_cli.sync(self.state, out=out, err=err), 0, err.getvalue())
        self.assertIn("bacheche: 1 scritte, 0 da riprovare, 0 abbandonate", out.getvalue())
        self.assertIsNone(ghqueue.block(self.conn))
        self.assertEqual(self.item(ident)["state"], "done")
        ghqueue.set_block(self.conn, "auth", until=None, strikes=1)
        self.assertEqual(board_cli.sync(self.state, out=out, err=err), 1)
        self.assertEqual(ghqueue.block(self.conn)["reason"], "auth")

    def test_auth_agent_blocks_with_own_reason(self):
        # La voce `item` è del client `board`, ma la lettura dell'issue è dell'agente: il blocco viene da lì.
        self.update(api_rate_limit={"GET repos/prova/flow/issues/7": {"status": 401}})
        ident = self.queue("item", {"project": "Bacheca", "issue": 7})
        self.assertEqual(ghops.OPS["item"].client, "board")
        result = self.drain()
        self.assertEqual(result.blocked, "auth_agent")
        self.assertEqual(self.names(), ["issue_get"])
        self.assertEqual((self.item(ident)["attempts"], self.item(ident)["error_class"]), (0, "auth"))
        out = io.StringIO()
        self.assertEqual(board_cli.token_set(self.state, stdin=Tty(), ask=lambda p: TOKEN, out=out, err=out), 0)
        self.assertEqual(ghqueue.block(self.conn)["reason"], "auth_agent")      # il token non c'entra
        self.clear_log()
        self.assertEqual(self.drain(self.t0 + timedelta(days=1)).blocked, "auth_agent")
        self.assertEqual(self.calls(), [])
        self.update(api_rate_limit={})
        err = io.StringIO()
        self.assertEqual(board_cli.sync(self.state, out=out, err=err), 0, err.getvalue())
        self.assertIsNone(ghqueue.block(self.conn))
        self.assertEqual(self.item(ident)["state"], "done")

    def test_network_down_keeps_item(self):
        self.update(network_down=True)
        ident = self.queue("assignee", {"issue": 7, "on": "yes"})
        at = self.t0
        for n, delay in enumerate(ghqueue.RETRY_DELAYS_S[:3], 1):
            self.drain(at)
            row = self.item(ident)
            self.assertEqual((row["state"], row["attempts"], row["error_class"]), ("pending", n, "transient"))
            self.assertEqual(row["next_at"], clock.fmt(at + timedelta(seconds=delay)))
            at += timedelta(seconds=delay)
        self.assertEqual([s["outcome"] for s in self.syncs()], ["retry"])
        # `board sync` senza rete (il modello nella sandbox): nessun tentativo in più.
        for _ in range(3):
            self.drain(at, force=True)
        self.assertEqual((self.item(ident)["state"], self.item(ident)["attempts"]), ("pending", 3))
        self.assertNotIn("abandoned", [s["outcome"] for s in self.syncs()])

    def test_drain_passes_draft_ref_key(self):
        seen = []

        def run(cl, target, payload):
            seen.append(target)
            return {"id": "PVTI_x"}
        payload = {"project": "Bacheca | 100%", "target": "draft", "field": "Fase", "value": {"text": "uno"}}
        ident = self.queue("field_value", payload)
        with mock.patch.dict(ghops.OPS, {"field_value": ghops.Op(run, "board", "safe")}):
            self.assertEqual(self.drain().done, 1)
        key = self.item(ident)["key"]
        self.assertEqual(seen, [ghops.Target("prova", "flow", REPO_KEY, 12, key,
                                             ghqueue.item_key("draft", REPO_KEY, 12, {"project": "Bacheca | 100%"}))])
        # Su un'issue nessuna chiave di bozza.
        seen.clear()
        self.queue("field_value", {**payload, "target": "issue", "issue": 7})
        with mock.patch.dict(ghops.OPS, {"field_value": ghops.Op(run, "board", "safe")}):
            self.drain()
        self.assertIsNone(seen[0].ref_key)

    def test_refilter_before_call(self):
        hostile = self.insert("issue", json.dumps({"title": "vedi /tmp/x", "body": "B", "slot": "s1"}),
                              key="issue|x|12|s1")
        broken = self.insert("comment", "non è JSON", key="comment|x|13|c1", issue=13)
        unknown = self.insert("boh", json.dumps({"a": 1}), key="boh|x|14", issue=14)
        after = self.queue("assignee", {"issue": 7, "on": "yes"}, issue=12)
        result = self.drain()
        self.assertEqual((result.done, result.skipped, result.abandoned), (1, 1, 1))
        self.assertEqual([self.item(i)["state"] for i in (hostile, broken)], ["abandoned"] * 2)
        # Un tipo che questa versione non conosce si tiene (decisione 11).
        self.assertEqual((self.item(unknown)["state"], self.item(unknown)["attempts"]), ("pending", 0))
        # Nessuna chiamata per le voci fermate; la voce dopo, nello stesso gruppo, parte.
        self.assertEqual(self.names(), ["Viewer", "issue_get", "issue_get", "assignees_add"])
        self.assertEqual(self.item(after)["state"], "done")
        by_item = {s["item"]: s for s in self.syncs()}
        self.assertEqual(by_item[hostile], {"item": hostile, "kind": "issue", "outcome": "skipped", "attempts": 0,
                                            "error_class": None, "reason": "forbidden",
                                            "problems": [{"field": "title", "code": "abs_path"}]})
        self.assertEqual(by_item[broken], {"item": broken, "kind": "comment", "outcome": "abandoned", "attempts": 0,
                                           "error_class": None})
        self.assertNotIn(unknown, by_item)

    def test_force_respects_first_wait_for_check_first(self):
        # S22: dopo un 500 su una creazione, un `board sync` subito non la ritenta; dopo 60 s sì.
        self.update(api_rate_limit={"GET repos/prova/flow/issues": {"status": 500}})
        ident = self.queue("issue", {"title": "T", "body": "B", "slot": "s1"})
        self.drain()
        self.assertEqual((self.item(ident)["attempts"], self.item(ident)["error_class"]), (1, "transient"))
        failed_at = clock.parse(self.item(ident)["updated_at"])
        self.update(api_rate_limit={})
        self.clear_log()
        self.drain(failed_at + timedelta(seconds=30), force=True)
        self.assertEqual(self.calls(), [])
        self.drain(failed_at + timedelta(seconds=ghqueue.RETRY_DELAYS_S[0]), force=True)
        self.assertEqual(self.item(ident)["state"], "done")
        # Dopo un accesso negato (o un limite, o un rifiuto) GitHub non l'ha applicata: rimediato, `board sync`
        # la manda subito.
        self.update(api_rate_limit={"GET repos/prova/flow/issues": {"status": 401}})
        denied = self.queue("issue", {"title": "T2", "body": "B", "slot": "s2"}, issue=21)
        self.drain(self.t0 + timedelta(minutes=30))
        self.assertEqual((self.item(denied)["error_class"], ghqueue.block(self.conn)["reason"]), ("auth", "auth_agent"))
        denied_at = clock.parse(self.item(denied)["updated_at"])
        self.update(api_rate_limit={})
        self.assertEqual(self.drain(denied_at + timedelta(seconds=1), force=True).done, 1)
        self.assertEqual(self.item(denied)["state"], "done")
        # Una voce che si ripete senza controllo non aspetta sotto `force`.
        self.update(api_rate_limit={"POST repos/prova/flow/issues/7/assignees": {"status": 500}})
        other = self.queue("assignee", {"issue": 7, "on": "yes"}, issue=20)
        self.drain(self.t0 + timedelta(hours=1))
        self.update(api_rate_limit={})
        self.drain(self.t0 + timedelta(hours=1), force=True)
        self.assertEqual(self.item(other)["state"], "done")

    def test_first_wait_after_uncounted_failure_holds_every_drain(self):
        # F1: un 500 a corpo vuoto sotto `board sync` non conta il tentativo (`next_at` resta nel passato); lo
        # svuotamento normale avviato subito dopo dall'hook rispetta lo stesso la prima attesa, e non nasce un doppione.
        self.update(api_500_after={"POST repos/prova/flow/issues": 1}, list_lag=True)
        ident = self.queue("issue", {"title": "T", "body": "B", "slot": "s1"})
        at = self.t0 + timedelta(hours=1)
        self.drain(at, force=True)
        self.assertEqual((self.item(ident)["attempts"], self.item(ident)["error_class"]), (0, "transient"))
        self.clear_log()
        self.drain(at + timedelta(seconds=5))
        self.assertEqual(self.calls(), [])
        self.assertEqual(len(self.marked_issues()), 1)
        # Dopo la prima attesa la lista mostra l'issue creata: la voce la adotta, senza crearne un'altra.
        data = json.loads(self.data.read_text())
        for row in data["open_issues"]:
            row.pop("lag", None)
        data["list_lag"] = 0
        self.data.write_text(json.dumps(data))
        self.drain(at + timedelta(seconds=ghqueue.RETRY_DELAYS_S[0]))
        self.assertEqual(self.item(ident)["state"], "done")
        self.assertEqual(len(self.marked_issues()), 1)

    def test_agent_calls_pin_github_com(self):
        # F2: con `GH_HOST` nell'ambiente (chi usa anche un altro host) le chiamate dell'agente vanno lo stesso a
        # github.com; quelle col token delle bacheche lo facevano già.
        os.environ["GH_HOST"] = "ghe.prova.invalid"
        ident = self.queue("assignee", {"issue": 7, "on": "yes"}, issue=12)
        self.assertEqual(self.drain().done, 1)
        self.assertEqual(self.item(ident)["state"], "done")
        calls = self.calls()
        self.assertEqual([c["auth"] for c in calls], ["agent"] * 4)       # `Viewer`, due `issue_get`, il `POST`
        for call in calls:
            self.assertEqual(call["argv"][:3], ["api", "--hostname", "github.com"])

    def marked_issues(self):
        data = json.loads(self.data.read_text())
        return [r["number"] for r in data["open_issues"] if "tollgate:issue:" in (r.get("body") or "")]

    def test_unexpected_exception_is_logged_and_transient(self):
        def boom(cl, target, payload):
            raise TypeError(f"forma sbagliata vicino a {TOKEN}")
        ident = self.queue("project", {"title": "Bacheca"}, issue=12)
        other = self.queue("assignee", {"issue": 7, "on": "yes"}, issue=13)
        with mock.patch.dict(ghops.OPS, {"project": ghops.Op(boom, "board", "check_first")}):
            result = self.drain()
        self.assertEqual((result.done, result.retry), (1, 1))
        self.assertEqual((self.item(ident)["attempts"], self.item(ident)["error_class"]), (1, "transient"))
        self.assertEqual(self.item(other)["state"], "done")
        logged = (self.ts.dir / ghdrain.ERRORS_LOG).read_text()
        self.assertIn("TypeError: forma sbagliata vicino a [token]", logged)
        self.assertNotIn(TOKEN, logged)

    def test_drain_stores_only_error_class(self):
        canary = "CANARINO-11"
        message = f"guasto {canary} con {TOKEN} e {'gh' + 'p_' + 'A' * 36}"
        self.update(api_rate_limit={"POST repos/prova/flow/issues/7/assignees": {"status": 500, "message": message},
                                    "POST graphql FindProject": {"status": 401, "message": message}})

        def boom(cl, target, payload):
            raise ValueError(f"gh: {TOKEN}")
        # Prima l'eccezione generica, poi il 500 e il 401 (che ferma lo svuotamento).
        self.queue("draft", {"project": "Bacheca", "title": "Bozza", "body": "corpo"}, issue=11)
        self.queue("assignee", {"issue": 7, "on": "yes"}, issue=12)
        self.queue("project", {"title": "Bacheca"}, issue=13)
        with mock.patch.dict(ghops.OPS, {"draft": ghops.Op(boom, "board", "check_first")}):
            self.drain()
            self.drain(self.t0 + timedelta(hours=1), force=True)
        self.assertEqual(self.names().count("assignees_add"), 2, "il test non passa dallo svuotamento")
        self.assertEqual(self.names().count("FindProject"), 2)
        tables = "\n".join(repr(tuple(r)) for r in self.conn.execute("SELECT * FROM gh_queue"))
        tables += "\n".join(repr(tuple(r)) for r in self.conn.execute("SELECT * FROM events"))
        tables += "\n".join(repr(tuple(r)) for r in self.conn.execute("SELECT * FROM meta"))
        logged = (self.ts.dir / ghdrain.ERRORS_LOG).read_text()
        for text, where in ((tables, "nel DB"), (logged, "in board-errors.log")):
            for secret in (canary, TOKEN, "gh" + "p_"):
                self.assertFalse(secret in text, f"un testo d'errore è {where}")


STATUS = {"project": "Bacheca", "target": "issue", "issue": 7, "field": "Status", "value": {"option": "In attesa"}}


class QueueRulesTest(DrainCase):
    """Decisioni 10 e 11: i tipi sconosciuti tenuti, i rinvii F4 e F5, `Target.last_error`."""

    def test_unknown_kind_held_not_abandoned(self):
        unknown = self.insert("boh", json.dumps({"a": 1}), key="boh|x|12", issue=12)
        behind = self.queue("assignee", {"issue": 7, "on": "yes"}, issue=12)
        other = self.queue("assignee", {"issue": 8, "on": "yes"}, issue=13)
        # `due`, `summary` e `kick` dicono lo stesso: la voce sconosciuta ferma il suo gruppo, anche sotto `force`.
        for force in (False, True):
            self.assertEqual([i.id for i in ghqueue.due(self.conn, now=self.t0, force=force)], [other])
        self.assertEqual(ghqueue.summary(self.conn, now=self.t0, token="present")["due"], 1)
        for force in (False, True):
            result = self.drain(self.t0 + timedelta(hours=int(force)), force=force)
            self.assertEqual((result.done, result.abandoned, result.skipped, result.retry), (int(not force), 0, 0, 0))
        row = self.item(unknown)
        self.assertEqual((row["state"], row["attempts"], row["error_class"], row["rev"]), ("pending", 0, None, 1))
        # Minore del Task 2: anche illeggibile, una voce di un tipo sconosciuto non è abbandonata.
        unreadable = self.insert("boh", "{guasto", key="boh|y|15", issue=15)
        self.assertNotIn(unreadable, [i for i, _ in ghqueue.broken(self.conn)])
        self.drain(self.t0 + timedelta(hours=3))
        self.assertEqual((self.item(unreadable)["state"], self.item(unreadable)["attempts"]), ("pending", 0))
        # Controllo positivo: un tipo conosciuto illeggibile sì.
        known = self.insert("assignee", "{guasto", key="assignee|y|16", issue=16)
        self.assertIn(known, [i for i, _ in ghqueue.broken(self.conn)])
        self.assertEqual((self.item(behind)["state"], self.item(behind)["attempts"]), ("pending", 0))
        self.assertEqual(self.item(other)["state"], "done")
        self.assertEqual([s["item"] for s in self.syncs()], [other])
        self.assertEqual(self.paths_of("assignees_add"), ["repos/prova/flow/issues/8/assignees"])
        calls = []
        os.environ[ghdrain.KICK_ENV] = "1"
        with mock.patch.object(ghdrain, "_spawn", calls.append):
            self.assertFalse(ghdrain.kick(self.conn, self.state, now=self.t0, urgent=True))
            self.assertEqual(calls, [])
            # Controllo positivo: una voce conosciuta in un altro gruppo fa partire.
            self.queue("assignee", {"issue": 9, "on": "yes"}, issue=14)
            self.assertTrue(ghdrain.kick(self.conn, self.state, now=self.t0))
        self.assertEqual(len(calls), 1)

    def test_success_clears_only_own_block(self):
        # F5 (decisione 10): dopo un successo `auth` si toglie solo se l'operazione usa `board`, `auth_agent` solo
        # se usa `agent`; un `rate_limit` (scaduto) dopo ogni successo.
        self.assertEqual(ghops.OPS["item"].clients, ("board", "agent"))
        self.assertEqual(ghops.OPS["field_value"].clients, ("board", "agent"))
        self.assertEqual(ghops.OPS["assignee"].clients, ("agent",))
        self.assertEqual(ghops.OPS["project"].clients, ("board",))
        assignee, project, item = (("assignee", {"issue": 7, "on": "yes"}), ("project", {"title": "Bacheca"}),
                                   ("item", {"project": "Bacheca", "issue": 7}))
        cases = [("auth", assignee, False), ("auth_agent", project, False), ("auth", project, True),
                 ("auth_agent", assignee, True), ("auth", item, True), ("auth_agent", item, True),
                 ("rate_limit", assignee, True), ("rate_limit", project, True)]
        for n, (reason, (kind, payload), cleared) in enumerate(cases):
            with self.subTest(block=reason, kind=kind):
                until = self.t0 if reason == "rate_limit" else None        # scaduto: non ferma
                ghqueue.set_block(self.conn, reason, until=until, strikes=2)
                ident = self.queue(kind, payload, issue=30 + n)
                result = self.drain(force=True)
                self.assertEqual((result.done, self.item(ident)["state"]), (1, "done"))
                self.assertEqual(ghqueue.block(self.conn) is None, cleared)
                ghqueue.clear_block(self.conn)

    def test_drain_passes_last_error(self):
        seen = []

        def run(cl, target, payload):
            seen.append((payload["value"]["option"], target.last_error))
            if len(seen) == 1:
                raise ghops.CallFailed("transient", "board", status=500, what="SetField")
            return {"id": "PVTI_x"}
        ident = self.queue("field_value", STATUS)
        with mock.patch.dict(ghops.OPS, {"field_value": ghops.Op(run, "board", "safe", ("board", "agent"))}):
            self.assertEqual(self.drain().retry, 1)
            self.assertEqual(self.drain(self.t0 + timedelta(seconds=60)).done, 1)
            # Una voce nuova: nessuna classe.
            self.queue("field_value", {**STATUS, "issue": 8}, issue=13)
            self.assertEqual(self.drain(self.t0 + timedelta(seconds=61)).done, 1)
        self.assertEqual(seen, [("In attesa", None), ("In attesa", "transient"), ("In attesa", None)])
        self.assertEqual(self.item(ident)["state"], "done")


class PassesTest(DrainCase):
    """Decisione 22: O3 (i giri finché ci sono (`id`, `rev`) non provati) e R (il ricontrollo dopo il lucchetto)."""

    def patch_op(self, kind, run, *uses):
        op = ghops.OPS[kind]
        patch = mock.patch.dict(ghops.OPS, {kind: ghops.Op(run, op.client, op.repeat, uses or op.uses)})
        patch.start()
        self.addCleanup(patch.stop)

    def reset(self):
        self.conn.execute("DELETE FROM gh_queue")
        ghqueue.clear_block(self.conn)
        self.update(api_rate_limit={})
        self.clear_log()

    def test_passes_until_no_untried(self):
        calls = self.count_due()
        real = ghops.OPS["assignee"].run
        added = {}

        def run(cl, target, payload):
            # Una voce nuova arriva durante una chiamata, in un altro gruppo: parte nello stesso svuotamento.
            new = {7: (8, 13), 8: (9, 22)}.get(payload["issue"])
            if new is not None and new not in added:
                added[new] = self.queue("assignee", {"issue": new[0], "on": "yes"}, issue=new[1])
            return real(cl, target, payload)
        self.patch_op("assignee", run)
        first = self.queue("assignee", {"issue": 7, "on": "yes"}, issue=12)
        result = self.drain()
        self.assertEqual(result.done, 3)
        self.assertEqual([self.item(i)["state"] for i in (first, *added.values())], ["done"] * 3)
        # Tre giri con voci nuove, uno vuoto, e il ricontrollo (una chiamata, niente di nuovo).
        self.assertEqual(calls, [1, 1, 1, 0, 0])
        # Un gruppo con la testa fallita resta fermo, anche sotto `force` e anche se altri giri mandano voci; la
        # voce `rejected` si prova una volta sola per `rev`.
        self.reset()
        added.clear()
        calls.clear()
        self.update(open_issues=[_row(7), _row(8), _row(9), _row(99)],
                    api_rate_limit={"POST repos/prova/flow/issues/99/assignees": {"status": 422}})
        head = self.queue("assignee", {"issue": 99, "on": "yes"}, issue=20)
        behind = self.queue("assignee", {"issue": 7, "on": "yes"}, issue=20)
        self.queue("assignee", {"issue": 8, "on": "yes"}, issue=21)
        result = self.drain(force=True)
        self.assertEqual((result.done, result.retry), (2, 1))
        self.assertEqual(self.paths_of("assignees_add"),
                         ["repos/prova/flow/issues/99/assignees", "repos/prova/flow/issues/8/assignees",
                          "repos/prova/flow/issues/9/assignees"])
        self.assertEqual((self.item(head)["attempts"], self.item(head)["error_class"]), (1, "rejected"))
        self.assertEqual((self.item(behind)["state"], self.item(behind)["attempts"]), ("pending", 0))
        self.assertEqual(self.item(added[(9, 22)])["state"], "done")
        # Dopo un `rate_limit` nessuna chiamata in più, né a GitHub né a `due()`.
        self.reset()
        calls.clear()
        self.update(api_rate_limit={"POST graphql Viewer": {"status": 429}})
        self.queue("assignee", {"issue": 9, "on": "yes"}, issue=30)
        self.queue("assignee", {"issue": 9, "on": "yes"}, issue=31)
        self.assertEqual(self.drain().blocked, "rate_limit")
        self.assertEqual((len(self.calls()), calls), (1, [2]))

    def test_passes_stop_when_nothing_sent(self):
        calls = self.count_due()
        # Sotto `force`: la testa fallita è ancora scaduta, la voce dietro non provata ma ferma.
        self.update(open_issues=[_row(7), _row(8), _row(9), _row(99)],
                    api_rate_limit={"POST repos/prova/flow/issues/99/assignees": {"status": 422}})
        head = self.queue("assignee", {"issue": 99, "on": "yes"}, issue=12)
        behind = self.queue("assignee", {"issue": 7, "on": "yes"}, issue=12)
        start = self.t[0]
        result = self.drain(force=True)
        self.assertEqual((result.done, result.retry), (0, 1))
        self.assertLessEqual(len(calls), 2)
        self.assertLess(self.t[0] - start, ghdrain.CALL_TIMEOUT_S)
        self.assertEqual(self.paths_of("assignees_add"), ["repos/prova/flow/issues/99/assignees"])
        self.assertEqual((self.item(head)["attempts"], self.item(behind)["attempts"]), (1, 0))
        # Senza `force`: una creazione `check_first` trattenuta dalla prima attesa (un guasto senza stato sotto
        # `force` lascia `next_at` nel passato) ferma il suo gruppo e non si manda niente.
        self.reset()
        calls.clear()
        held = self.queue("issue", {"title": "T", "body": "B", "slot": "s1"}, issue=12)
        after = self.queue("comment", {"issue": 7, "body": "x", "slot": "c1"}, issue=12)
        self.assertEqual(ghqueue.mark_failed(self.conn, held, "transient", now=self.t0, count=False), "retry")
        start = self.t[0]
        result = self.drain(self.t0 + timedelta(seconds=5))
        self.assertEqual((result.done, result.retry, result.abandoned), (0, 0, 0))
        self.assertLessEqual(len(calls), 2)
        self.assertLess(self.t[0] - start, ghdrain.CALL_TIMEOUT_S)
        self.assertEqual(self.calls(), [])
        self.assertEqual([self.item(i)["state"] for i in (held, after)], ["pending", "pending"])
        # Controllo positivo: passata la prima attesa la voce parte.
        self.assertEqual(self.drain(self.t0 + timedelta(seconds=ghqueue.RETRY_DELAYS_S[0])).done, 2)

    def test_replaced_during_call_not_stopped(self):
        order = []

        def run(cl, target, payload):
            order.append(payload["value"]["option"])
            if len(order) == 1:         # la riga cambia mentre la chiamata è in corso
                self.queue("field_value", {**STATUS, "value": {"option": "Fatto"}})
            return {"id": "PVTI_x"}

        def assign(cl, target, payload):
            order.append("assignee")
            return {"number": payload["issue"], "assigned": True}
        self.patch_op("field_value", run)
        self.patch_op("assignee", assign)
        head = self.queue("field_value", STATUS)
        behind = self.queue("assignee", {"issue": 7, "on": "yes"})
        result = self.drain()
        # Il gruppo non resta fermo: nello stesso svuotamento parte il valore nuovo, poi la voce dietro.
        self.assertEqual(order, ["In attesa", "Fatto", "assignee"])
        self.assertEqual(result.done, 2)
        self.assertEqual((self.item(head)["state"], self.item(head)["rev"]), ("done", 2))
        self.assertEqual(self.item(behind)["state"], "done")

    def test_replaced_after_send_resent_by_recheck(self):
        seen = []

        def run(cl, target, payload):
            seen.append(payload["value"]["option"])
            return {"id": "PVTI_x"}
        self.patch_op("field_value", run)
        ident = self.queue("field_value", STATUS)
        calls, real = [], ghqueue.due

        def due(conn, *, now, force=False):
            out = real(conn, now=now, force=force)
            calls.append(len(out))
            if len(calls) == 2:
                # Dopo l'ultima lettura dello svuotatore, prima della sua uscita: un altro valore di `Status`.
                self.queue("field_value", {**STATUS, "value": {"option": "Fatto"}})
            return out
        with mock.patch.object(ghqueue, "due", due):
            result = self.drain()
        self.assertEqual(seen, ["In attesa", "Fatto"])
        self.assertEqual(result.done, 2)
        self.assertEqual((self.item(ident)["state"], self.item(ident)["rev"]), ("done", 2))
        # Il giro, quello vuoto, il ricontrollo che trova la riga nuova, il giro dopo il lucchetto e quello vuoto.
        self.assertEqual(calls, [1, 0, 1, 1, 0])

    def test_recheck_after_unlock(self):
        real_release = ghdrain._release_lock
        submitted = []

        def release(fd):
            # Una voce arriva prima che il lucchetto sia libero: un `kick` in quel momento non avvierebbe niente.
            n = len(submitted)
            submitted.append(self.queue("assignee", {"issue": 7 + n % 3, "on": "yes"}, issue=40 + n))
            real_release(fd)
        calls = self.count_due()
        first = self.queue("assignee", {"issue": 7, "on": "yes"}, issue=12)
        with mock.patch.object(ghdrain, "_release_lock", release):
            result = self.drain()
        self.assertEqual(result.done, 2)
        self.assertEqual(self.item(first)["state"], "done")
        # Il ricontrollo si fa una volta sola: la voce arrivata al secondo rilascio aspetta.
        self.assertEqual(len(submitted), 2)
        self.assertEqual(self.item(submitted[0])["state"], "done")
        self.assertEqual((self.item(submitted[1])["state"], self.item(submitted[1])["attempts"]), ("pending", 0))
        self.assertEqual(calls, [1, 0, 1, 1, 0])
        # Non dopo un'uscita per budget.
        self.reset()
        submitted.clear()
        calls.clear()
        waiting = self.queue("assignee", {"issue": 8, "on": "yes"}, issue=12)
        with mock.patch.object(ghdrain, "_release_lock", release):
            result = self.drain(budget=ghdrain.CALL_TIMEOUT_S - 1)
        self.assertEqual((result.done, len(submitted), calls), (0, 1, [1]))
        self.assertEqual(self.calls(), [])
        self.assertEqual([self.item(i)["state"] for i in (waiting, submitted[0])], ["pending", "pending"])

    def test_recheck_lock_taken_by_another(self):
        # Minore del Task 2: R trova la voce arrivata dopo, ma il lucchetto è di un altro svuotatore: non riprende.
        real_release = ghdrain._release_lock
        submitted, held = [], []

        def release(fd):
            submitted.append(self.queue("assignee", {"issue": 8, "on": "yes"}, issue=41))
            real_release(fd)
            other = os.open(self.state.root / ghdrain.LOCK_FILE, os.O_RDWR)
            self.addCleanup(os.close, other)
            fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
            held.append(other)
        calls = self.count_due()
        first = self.queue("assignee", {"issue": 7, "on": "yes"}, issue=12)
        with mock.patch.object(ghdrain, "_release_lock", release):
            result = self.drain()
        self.assertEqual((result.done, result.locked, len(submitted), len(held)), (1, False, 1, 1))
        self.assertEqual(self.item(first)["state"], "done")
        self.assertEqual((self.item(submitted[0])["state"], self.item(submitted[0])["attempts"]), ("pending", 0))
        self.assertEqual(calls, [1, 0, 1])          # il ricontrollo ha visto la voce
        self.assertEqual(self.paths_of("assignees_add"), ["repos/prova/flow/issues/7/assignees"])


class OrderRulesTest(DrainCase):
    """Decisioni 21, 22 e 24 (parte 2): i canali, O1 (`AFTER_DONE`), O2 (`HOLD_WHILE_PENDING`) e il «prima» salvato
    prima di scrivere. I tipi di prova entrano in `KINDS`, `ghops.OPS` e nelle regole solo qui, e ne escono in
    `addCleanup`."""

    def kind(self, name, run, *, channel="github", prepare=None):
        spec = outbound.Kind({"issue": "int", "n": "int"}, frozenset({"issue"}), ("issue",), "replace",
                             channel=channel)
        for patch in (mock.patch.dict(outbound.KINDS, {name: spec}),
                      mock.patch.dict(ghops.OPS, {name: ghops.Op(run, "agent", "safe", prepare=prepare)})):
            patch.start()
            self.addCleanup(patch.stop)

    def rules(self, *, hold=None, after=None):
        for target, value in ((ghqueue.HOLD_WHILE_PENDING, hold), (ghdrain.AFTER_DONE, after)):
            if value is not None:
                patch = mock.patch.dict(target, value)
                patch.start()
                self.addCleanup(patch.stop)

    def recorder(self, sent, name):
        def run(cl, target, payload):
            sent.append((name, payload.get("issue"), target.prepared))
            return {"number": payload.get("issue")}
        return run

    def test_drain_sees_only_github(self):
        sent = []
        self.kind("prova_tg", self.recorder(sent, "prova_tg"), channel="telegram")
        tg = self.queue("prova_tg", {"issue": 12})
        gh = self.queue("assignee", {"issue": 7, "on": "yes"}, issue=12)
        result = self.drain(force=True)
        self.assertEqual((result.done, result.retry, result.abandoned, result.skipped), (1, 0, 0, 0))
        self.assertEqual(sent, [])
        self.assertEqual(self.item(gh)["state"], "done")
        r = self.item(tg)
        self.assertEqual((r["state"], r["attempts"], r["rev"], r["error_class"]), ("pending", 0, 1, None))
        # `kick` non avvia uno svuotatore per un avviso.
        calls = []
        os.environ[ghdrain.KICK_ENV] = "1"
        with mock.patch.object(ghdrain, "_spawn", calls.append):
            self.assertFalse(ghdrain.kick(self.conn, self.state, now=self.t0, urgent=True))
        self.assertEqual(calls, [])
        # D2: un avviso illeggibile non lo abbandona lo svuotatore verso GitHub (`broken` per canale).
        self.conn.execute("UPDATE gh_queue SET payload = '{guasto' WHERE id = ?", (tg,))
        self.assertEqual(ghqueue.broken(self.conn), [])
        self.assertEqual(ghqueue.broken(self.conn, "telegram"), [(tg, 1)])
        self.assertEqual(self.drain(self.t0 + timedelta(minutes=1)).abandoned, 0)
        self.assertEqual(self.item(tg)["state"], "pending")

    def test_not_before(self):
        later = self.t0 + timedelta(seconds=120)
        result = ghqueue.submit(self.conn, self.state, CFG, "assignee", REPO_KEY, 12, {"issue": 7, "on": "yes"},
                                work=None, now=self.t0, not_before=later)
        self.assertEqual(result.outcome, "queued")
        ident = self.conn.execute("SELECT id FROM gh_queue WHERE key = ?", (result.key,)).fetchone()["id"]
        self.assertEqual(self.item(ident)["next_at"], clock.fmt(later))
        self.assertEqual(ghqueue.due(self.conn, now=self.t0 + timedelta(seconds=119)), [])
        self.assertEqual(self.drain().done, 0)
        self.assertEqual(self.drain(later).done, 1)
        # Una sostituzione di una voce chiusa: `pending`, con l'attesa data.
        again = self.t0 + timedelta(minutes=10)
        result = ghqueue.submit(self.conn, self.state, CFG, "assignee", REPO_KEY, 12, {"issue": 7, "on": "no"},
                                work=None, now=self.t0 + timedelta(minutes=5), not_before=again)
        self.assertEqual(result.outcome, "replaced")
        r = self.item(ident)
        self.assertEqual((r["state"], r["rev"], r["next_at"]), ("pending", 2, clock.fmt(again)))
        # Lo stesso payload resta `kept`: l'attesa non si sposta.
        result = ghqueue.submit(self.conn, self.state, CFG, "assignee", REPO_KEY, 12, {"issue": 7, "on": "no"},
                                work=None, now=self.t0, not_before=self.t0 + timedelta(hours=1))
        self.assertEqual((result.outcome, self.item(ident)["next_at"]), ("kept", clock.fmt(again)))
        # Senza `not_before` la voce parte subito, come prima.
        result = ghqueue.submit(self.conn, self.state, CFG, "assignee", REPO_KEY, 12, {"issue": 7, "on": "yes"},
                                work=None, now=self.t0 + timedelta(minutes=6))
        self.assertEqual(self.item(ident)["next_at"], clock.fmt(self.t0 + timedelta(minutes=6)))

    def test_prep_saved_before_run(self):
        prepared, seen = [], []

        def prepare(cl, target, payload):
            prepared.append(target.prepared)
            return {"was": len(prepared)}

        def run(cl, target, payload):
            # Il «prima» è già nel DB, in una transazione chiusa, quando parte la scrittura: lo legge un'altra
            # connessione (quella del test).
            seen.append((target.prepared, ghqueue.prep(self.conn, target.key)))
            if len(seen) == 1:
                raise ghops.CallFailed("transient", "agent", status=500, what="prova")
            return {"number": payload["issue"]}
        self.kind("prova", run, prepare=prepare)
        ident = self.queue("prova", {"issue": 7})
        key = self.item(ident)["key"]
        self.assertEqual(self.drain().retry, 1)
        # Salvato anche se la scrittura è fallita.
        self.assertEqual(ghqueue.prep(self.conn, key), {"was": 1})
        self.assertEqual(self.drain(self.t0 + timedelta(seconds=60)).done, 1)
        # `prepare` una volta sola: al secondo tentativo il «prima» è quello salvato, non riletto.
        self.assertEqual(prepared, [None])
        self.assertEqual(seen, [({"was": 1}, {"was": 1}), ({"was": 1}, {"was": 1})])
        self.assertEqual(ghqueue.prep(self.conn, key), {"was": 1})
        # Un `prepare` che dà `None` non salva niente; un tipo senza `prepare` riceve `None`.
        nothing = []
        self.kind("prova2", lambda cl, t, p: nothing.append(t.prepared) or {}, prepare=lambda cl, t, p: None)
        other = self.queue("prova2", {"issue": 8}, issue=13)
        self.assertEqual(self.drain(self.t0 + timedelta(seconds=61)).done, 1)
        self.assertEqual((nothing, ghqueue.prep(self.conn, self.item(other)["key"])), ([None], None))
        self.kind("prova4", lambda cl, t, p: nothing.append(t.prepared) or {})
        plain = self.queue("prova4", {"issue": 9}, issue=14)
        self.assertEqual(self.drain(self.t0 + timedelta(seconds=62)).done, 1)
        self.assertEqual((nothing, ghqueue.prep(self.conn, self.item(plain)["key"])), ([None, None], None))
        # Un `prepare` che fallisce è un fallimento della voce, senza scrittura e senza «prima».
        calls = []

        def failing(cl, target, payload):
            raise ghops.CallFailed("transient", "agent", status=502, what="prova")
        self.kind("prova3", lambda cl, t, p: calls.append(p) or {}, prepare=failing)
        bad = self.queue("prova3", {"issue": 9}, issue=15)
        self.assertEqual(self.drain(self.t0 + timedelta(seconds=63)).retry, 1)
        r = self.item(bad)
        self.assertEqual((calls, r["attempts"], r["error_class"]), ([], 1, "transient"))
        self.assertIsNone(ghqueue.prep(self.conn, r["key"]))
        self.assertEqual(ghops.Target("o", "r", REPO_KEY, 1, "k").prepared, None)

    def test_after_done_reopens(self):
        calls = self.count_due()
        sent, seen = [], []
        self.kind("prova", self.recorder(sent, "prova"))
        first = self.queue("assignee", {"issue": 7, "on": "yes"}, issue=12)
        self.assertEqual(self.drain().done, 1)
        key = self.item(first)["key"]

        def after(conn, item):
            seen.append((item.kind, item.payload, conn.in_transaction))
            return [key, "assignee|github.com/prova/flow|99|"]           # la seconda chiave non c'è
        self.rules(after={"prova": after})
        self.clear_log()
        calls.clear()
        trigger = self.queue("prova", {"issue": 7}, issue=13)
        result = self.drain(self.t0 + timedelta(minutes=1))
        # Riaperta nella stessa transazione della chiusura, e mandata nello stesso svuotamento, alla chiamata dopo
        # di `due()`, anche se ha l'`id` più basso.
        self.assertEqual(seen, [("prova", {"issue": 7}, True)])
        self.assertEqual(result.done, 2)
        self.assertEqual(calls, [1, 1, 0, 0])
        self.assertEqual(sent, [("prova", 7, None)])
        # Riaperta e mandata: con il «prima» già salvato rilegge solo gli assegnati, e il login c'è già (decisione
        # 21): nessun `POST` in più.
        self.assertEqual(self.paths_of("issue_get"), ["repos/prova/flow/issues/7"])
        self.assertEqual(self.paths_of("assignees_add"), [])
        r = self.item(first)
        self.assertEqual((r["state"], r["rev"], r["attempts"]), ("done", 2, 0))
        self.assertEqual(self.item(trigger)["state"], "done")
        self.assertEqual([s["outcome"] for s in self.syncs()], ["done", "done", "done"])
        # Una voce chiusa senza invio (repo di un altro account, decisione 18) non fa riaprire niente.
        seen.clear()

        def foreign(cl, target, payload):
            raise ghops.ForeignRepo("prova")
        ghops.OPS["prova"] = ghops.Op(foreign, "agent", "safe")
        self.queue("prova", {"issue": 8}, issue=13)
        self.drain(self.t0 + timedelta(minutes=2))
        self.assertEqual((seen, self.item(first)["state"], self.item(first)["rev"]), ([], "done", 2))

    def test_after_done_skips_abandoned(self):
        calls = self.count_due()
        sent = []
        self.kind("prova", self.recorder(sent, "prova"))
        lost = self.queue("assignee", {"issue": 7, "on": "yes"}, issue=12)
        self.assertTrue(ghqueue.abandon(self.conn, lost, now=self.t0))
        key = self.item(lost)["key"]
        self.rules(after={"prova": lambda conn, item: [key]})
        for n in range(3):
            self.queue("prova", {"issue": 8, "n": n}, issue=13)
            self.assertEqual(self.drain(self.t0 + timedelta(minutes=n)).done, 1)
        # Resta abbandonata a ogni successo: la rimette solo `board retry`.
        r = self.item(lost)
        self.assertEqual((r["state"], r["rev"], r["attempts"]), ("abandoned", 1, 0))
        self.assertEqual(self.paths_of("assignees_add"), [])
        self.assertEqual(calls, [1, 0, 0] * 3)
        self.assertEqual(len(sent), 3)

    def test_hold_while_pending_does_not_stop_group(self):
        calls = self.count_due()
        order = []
        self.kind("prova", self.recorder(order, "prova"))

        def field_value(cl, target, payload):
            order.append(("field_value", payload["issue"], target.prepared))
            if payload["value"]["option"] == "rifiuta":
                raise ghops.CallFailed("rejected", "board", status=422, what="SetField")
            return {"id": "PVTI_x"}
        patch = mock.patch.dict(ghops.OPS, {"field_value": ghops.Op(field_value, "board", "safe",
                                                                    ("board", "agent"))})
        patch.start()
        self.addCleanup(patch.stop)
        self.rules(hold={"prova": ("field_value",)})
        held = self.queue("prova", {"issue": 12})
        value = self.queue("field_value", STATUS)
        result = self.drain()
        # La voce di prova (`id` più basso) aspetta senza fermare il gruppo: parte la `field_value`, poi lei,
        # nello stesso svuotamento, alla chiamata dopo di `due()`.
        self.assertEqual(order, [("field_value", 7, None), ("prova", 12, None)])
        self.assertEqual(result.done, 2)
        self.assertEqual(calls, [1, 1, 0, 0])
        self.assertEqual([self.item(i)["state"] for i in (held, value)], ["done", "done"])
        # Con la `field_value` fallita la voce resta trattenuta per tutto lo svuotamento, senza tentativi.
        order.clear()
        calls.clear()
        self.queue("prova", {"issue": 12, "n": 1})
        self.queue("field_value", {**STATUS, "value": {"option": "rifiuta"}})
        result = self.drain(self.t0 + timedelta(minutes=1), force=True)
        self.assertEqual(order, [("field_value", 7, None)])
        self.assertEqual((result.done, result.retry), (0, 1))
        r = self.item(held)
        self.assertEqual((r["state"], r["attempts"], r["error_class"], r["rev"]), ("pending", 0, None, 2))
        # Il giro che manda la `field_value`, quello che non dà voci non provate, e il ricontrollo.
        self.assertEqual(calls, [1, 1, 1])

    def test_assignee_resent_by_recheck(self):
        ident = self.queue("assignee", {"issue": 7, "on": "no"})
        calls, real = [], ghqueue.due

        def due(conn, *, now, force=False):
            out = real(conn, now=now, force=force)
            calls.append(len(out))
            if len(calls) == 2:
                # Dopo l'ultima lettura dello svuotatore, prima della sua uscita: l'attesa ricomincia.
                self.queue("assignee", {"issue": 7, "on": "yes"})
            return out
        with mock.patch.object(ghqueue, "due", due):
            result = self.drain()
        self.assertEqual(result.done, 2)
        # Il `no` senza un «prima» non chiama niente (decisione 21); il `yes` legge, salva e aggiunge.
        self.assertEqual(self.names(), ["Viewer", "issue_get", "issue_get", "assignees_add"])
        self.assertEqual(self.paths_of("assignees_add"), ["repos/prova/flow/issues/7/assignees"])
        r = self.item(ident)
        self.assertEqual((r["state"], r["rev"], json.loads(r["payload"])["on"]), ("done", 2, "yes"))
        self.assertEqual(calls, [1, 0, 1, 1, 0])


class AlignDrainTest(DrainCase):
    """L'allineamento nello svuotamento (C4b, decisione 26): la voce `align` aspetta le `field_value` del suo gruppo
    (O2), si chiude, e le differenze stanno nell'evento `sync`, solo codici."""

    def test_align_queues_and_drains(self):
        self.assertEqual(ghqueue.HOLD_WHILE_PENDING.get("align"), ("field_value",))
        align = self.queue("align", {"issue": 7, "tick": 3}, issue=7)
        value = self.queue("field_value", {**STATUS, "project": boardview.project_title("flow"),
                                           "value": {"option": "In corso"}}, issue=7)
        result = self.drain()
        self.assertEqual(result.done, 2)
        names = self.names()
        # La `field_value` (`id` più alto) parte prima: la voce `align` la aspetta.
        self.assertLess(names.index("SetField"), len(names) - 1)
        self.assertEqual(names[-1], "issue_get")
        self.assertEqual([self.item(i)["state"] for i in (align, value)], ["done", "done"])
        done = [d for d in self.syncs() if d.get("kind") == "align"]
        self.assertEqual(done[-1]["outcome"], "done")
        self.assertEqual(done[-1]["differences"], [])
        self.assertEqual(json.loads(self.item(align)["result"]), {"differences": []})
        # Un'issue chiusa: un codice, e l'azione «reported»; niente scritture.
        self.update(open_issues=[_row(7, state="closed")])
        self.queue("align", {"issue": 7, "tick": 4}, issue=7)
        self.clear_log()
        self.drain(self.t0 + timedelta(minutes=1))
        self.assertEqual([d for d in self.syncs() if d.get("kind") == "align"][-1]["differences"],
                         [{"code": "issue_closed", "action": "reported"}])
        self.assertEqual([n for n in self.names() if n not in ("Viewer", "issue_get")], [])
        # Dietro una `field_value` ferma (un'opzione che manca su una bacheca che non è di tollgate) l'allineamento
        # resta trattenuto, senza tentativi (O2).
        held = self.queue("align", {"issue": 8, "tick": 1}, issue=8)
        self.queue("field_value", {**STATUS, "issue": 8}, issue=8)
        self.clear_log()
        self.drain(self.t0 + timedelta(minutes=2))
        r = self.item(held)
        self.assertEqual((r["state"], r["attempts"]), ("pending", 0))
        self.assertNotIn("BoardItems", self.names())


class AssigneeTest(DrainCase):
    """Decisione 21 (una riga della tabella per test): «torna com'era», ricordato prima di scrivere. Il login è quello
    dell'agente (`prova`); «utente» = già assegnato da sé prima dell'attesa. Decisioni 18 e 22: il repo dell'account e
    la scheda del repo riaperta dopo l'assegnazione."""

    POST = "POST repos/prova/flow/issues/7/assignees"
    DELETE = "DELETE repos/prova/flow/issues/7/assignees"

    def assigned(self):
        return json.loads(self.data.read_text())["open_issues"][0]["assignees"]

    def set_assigned(self, logins):
        data = json.loads(self.data.read_text())
        data["open_issues"][0]["assignees"] = list(logins)
        self.data.write_text(json.dumps(data))

    def key(self):
        return ghqueue.item_key("assignee", REPO_KEY, 12, {"issue": 7})

    def yes(self, **kw):
        return self.queue("assignee", {"issue": 7, "on": "yes", "episode": kw.pop("episode", 1)}, **kw)

    def no(self, **kw):
        return self.queue("assignee", {"issue": 7, "on": "no", "episode": kw.pop("episode", 1)}, **kw)

    def writes(self):
        return [n for n in self.names() if n in ("assignees_add", "assignees_remove")]

    def test_assignee_foreign_repo_not_sent(self):
        # Il proprietario del repo non è il login dell'agente: nessuna lettura né scrittura dell'issue.
        self.update(viewer={"id": "U_altro", "login": "altro"})
        ident = self.yes()
        result = self.drain()
        self.assertEqual((result.done, result.retry, result.abandoned), (0, 0, 0))
        self.assertEqual(self.names(), ["Viewer"])
        r = self.item(ident)
        self.assertEqual((r["state"], json.loads(r["result"])), ("done", ghqueue.FOREIGN_RESULT))
        self.assertEqual(self.syncs()[-1]["reason"], "foreign")
        self.assertIsNone(ghqueue.prep(self.conn, self.key()))
        self.assertEqual(ghqueue.foreign(self.conn), [REPO_KEY])

    def test_assign_never_sent_then_no(self):
        for before in ([], ["prova"]):
            with self.subTest(before=before):
                self.conn.execute("DELETE FROM gh_queue")
                self.set_assigned(before)
                self.clear_log()
                self.yes()
                self.no()                                   # sostituisce il `yes` prima di ogni invio
                self.assertEqual(self.drain().done, 1)
                self.assertEqual(self.names(), ["Viewer"])  # nessuna lettura, nessuna scrittura
                self.assertEqual(self.assigned(), before)
                self.assertIsNone(ghqueue.prep(self.conn, self.key()))

    def test_assign_prepare_failed_then_no(self):
        self.update(api_rate_limit={"GET repos/prova/flow/issues/7": {"status": 502}})
        ident = self.yes()
        self.assertEqual(self.drain().retry, 1)
        self.assertIsNone(ghqueue.prep(self.conn, self.key()))
        self.assertEqual(self.writes(), [])
        self.update(api_rate_limit={})
        self.no()
        self.clear_log()
        self.assertEqual(self.drain(self.t0 + timedelta(seconds=60)).done, 1)
        self.assertEqual(self.names(), ["Viewer"])          # senza «prima» nessuna lettura né scrittura
        self.assertEqual(self.item(ident)["state"], "done")
        self.assertEqual(self.assigned(), [])

    def test_assign_prepared_post_not_sent_then_no(self):
        # Il «prima» è salvato, il `POST` non parte davvero (un 500 rifiutato, niente applicato).
        self.update(api_rate_limit={self.POST: {"status": 500}})
        self.yes()
        self.assertEqual(self.drain().retry, 1)
        self.assertEqual(ghqueue.prep(self.conn, self.key()), {"was_present": False})
        self.assertEqual(self.assigned(), [])
        self.update(api_rate_limit={})
        self.no()
        self.clear_log()
        self.assertEqual(self.drain(self.t0 + timedelta(seconds=60)).done, 1)
        self.assertEqual(self.writes(), [])                 # login assente: nessuna chiamata
        self.assertEqual(self.assigned(), [])
        self.assertIsNone(ghqueue.prep(self.conn, self.key()))

    def test_assign_applied_then_500_replaced_by_no(self):
        # S18: il `POST` è applicato ma la risposta è un 500 a corpo vuoto.
        self.update(api_500_after={self.POST: 1})
        self.yes()
        self.assertEqual(self.drain().retry, 1)
        self.assertEqual(self.assigned(), ["prova"])
        self.assertEqual(ghqueue.prep(self.conn, self.key()), {"was_present": False})
        self.no()                                           # prima del ritentativo
        self.clear_log()
        self.assertEqual(self.drain(self.t0 + timedelta(seconds=1)).done, 1)
        self.assertEqual(self.writes(), ["assignees_remove"])
        self.assertNotIn("prova", self.assigned())
        self.assertIsNone(ghqueue.prep(self.conn, self.key()))

    def patch_applied_then_fails(self):
        """`run` di `assignee` che scrive davvero e poi fallisce come un 500 senza risposta, la prima volta."""
        real, failed = ghops.OPS["assignee"], []

        def run(cl, target, payload):
            result = real.run(cl, target, payload)
            if not failed:
                failed.append(target.prepared)
                raise ghops.CallFailed("transient", "agent", status=500, what="assignees_add")
            return result
        patch = mock.patch.dict(ghops.OPS, {"assignee": replace(real, run=run)})
        patch.start()
        self.addCleanup(patch.stop)
        return failed

    def test_assign_applied_then_500_user_was_present(self):
        self.set_assigned(["prova"])
        failed = self.patch_applied_then_fails()
        self.yes()
        self.assertEqual(self.drain().retry, 1)
        self.assertEqual(failed, [{"was_present": True}])
        self.no()
        self.clear_log()
        self.assertEqual(self.drain(self.t0 + timedelta(seconds=1)).done, 1)
        self.assertEqual(self.names(), ["Viewer"])          # `was_present` vero: nessuna chiamata
        self.assertEqual(self.assigned(), ["prova"])
        self.assertIsNone(ghqueue.prep(self.conn, self.key()))

    def test_assign_ok_then_no(self):
        self.yes()
        self.assertEqual(self.drain().done, 1)
        self.assertEqual(self.assigned(), ["prova"])
        self.no()
        self.clear_log()
        self.assertEqual(self.drain(self.t0 + timedelta(seconds=1)).done, 1)
        self.assertEqual(self.names(), ["Viewer", "issue_get", "assignees_remove"])
        self.assertEqual(self.assigned(), [])
        self.assertIsNone(ghqueue.prep(self.conn, self.key()))

    def test_assign_keeps_user_assignment(self):
        self.set_assigned(["altro", "prova"])
        self.yes()
        self.assertEqual(self.drain().done, 1)
        self.assertEqual(self.writes(), [])                 # c'era già: niente da aggiungere
        self.assertEqual(ghqueue.prep(self.conn, self.key()), {"was_present": True})
        self.no()
        self.clear_log()
        self.assertEqual(self.drain(self.t0 + timedelta(seconds=1)).done, 1)
        self.assertEqual(self.names(), ["Viewer"])
        self.assertEqual(self.assigned(), ["altro", "prova"])

    def test_assign_retried_keeps_first_prep(self):
        self.update(api_rate_limit={self.POST: {"status": 500}})
        ident = self.yes()
        self.assertEqual(self.drain().retry, 1)
        self.assertEqual(ghqueue.prep(self.conn, self.key()), {"was_present": False})
        # Prima del ritentativo il login compare (per esempio il `POST` era arrivato): il «prima» non si rilegge.
        self.update(api_rate_limit={})
        self.set_assigned(["prova"])
        self.clear_log()
        self.assertEqual(self.drain(self.t0 + timedelta(seconds=60)).done, 1)
        self.assertEqual(self.names(), ["Viewer", "issue_get"])     # solo la lettura di `run`, nessun `prepare`
        self.assertEqual(ghqueue.prep(self.conn, self.key()), {"was_present": False})
        self.assertEqual(self.item(ident)["state"], "done")
        self.no()
        self.assertEqual(self.drain(self.t0 + timedelta(seconds=61)).done, 1)
        self.assertEqual(self.assigned(), [])

    def test_assign_abandoned_keeps_prep(self):
        self.update(api_rate_limit={self.POST: {"status": 422}})
        ident = self.yes()
        at = self.t0
        for delay in ghqueue.RETRY_DELAYS_S[:ghqueue.MAX_REJECTED]:
            self.drain(at)
            at += timedelta(seconds=delay)
        self.assertEqual(self.item(ident)["state"], "abandoned")
        self.assertEqual(ghqueue.prep(self.conn, self.key()), {"was_present": False})
        # Il `POST` non applicato: il `no` trova il login assente e non chiama.
        self.update(api_rate_limit={})
        self.no()
        self.clear_log()
        self.assertEqual(self.drain(at).done, 1)
        self.assertEqual(self.writes(), [])
        # Applicato (un tentativo arrivato senza risposta): il «prima» tenuto lo toglie.
        self.conn.execute("DELETE FROM gh_queue")
        self.update(api_rate_limit={self.POST: {"status": 422}})
        ident = self.yes()
        for delay in ghqueue.RETRY_DELAYS_S[:ghqueue.MAX_REJECTED]:
            self.drain(at)
            at += timedelta(seconds=delay)
        self.assertEqual(self.item(ident)["state"], "abandoned")
        self.update(api_rate_limit={})
        self.set_assigned(["prova"])
        self.no()
        self.assertEqual(self.drain(at).done, 1)
        self.assertEqual(self.assigned(), [])

    def test_unassign_applied_then_500_retry(self):
        self.yes()
        self.drain()
        self.update(api_500_after={self.DELETE: 1})
        ident = self.no()
        self.assertEqual(self.drain(self.t0 + timedelta(seconds=1)).retry, 1)
        self.assertEqual(self.assigned(), [])               # applicato senza risposta
        self.assertEqual(ghqueue.prep(self.conn, self.key()), {"was_present": False})
        self.clear_log()
        self.assertEqual(self.drain(self.t0 + timedelta(seconds=61)).done, 1)
        self.assertEqual(self.names(), ["Viewer", "issue_get"])     # login già assente: nessuna chiamata
        self.assertEqual(self.item(ident)["state"], "done")
        self.assertIsNone(ghqueue.prep(self.conn, self.key()))

    def test_yes_then_no_same_drain_rereads(self):
        real = ghops.OPS["assignee"]
        ident = self.yes()

        def run(cl, target, payload):
            result = real.run(cl, target, payload)
            if payload["on"] == "yes":
                self.no()                                   # l'attesa finisce durante lo svuotamento
            return result
        with mock.patch.dict(ghops.OPS, {"assignee": replace(real, run=run)}):
            result = self.drain()
        # Il `yes` è stato sostituito durante la sua chiamata: conta solo il `no`, mandato al giro dopo.
        self.assertEqual(result.done, 1)
        r = self.item(ident)
        self.assertEqual((r["state"], json.loads(r["payload"])["on"]), ("done", "no"))
        # Il `no` rilegge gli assegnati (non stanno nella cache) e toglie il login.
        self.assertEqual(self.names(), ["Viewer", "issue_get", "issue_get", "assignees_add", "issue_get",
                                        "assignees_remove"])
        self.assertEqual(self.assigned(), [])
        self.assertIsNone(ghqueue.prep(self.conn, self.key()))

    def test_no_abandoned_retry_unassigns(self):
        self.yes()
        self.drain()
        self.update(api_rate_limit={self.DELETE: {"status": 422}})
        ident = self.no()
        at = self.t0 + timedelta(seconds=1)
        for delay in ghqueue.RETRY_DELAYS_S[:ghqueue.MAX_REJECTED]:
            self.drain(at)
            at += timedelta(seconds=delay)
        self.assertEqual(self.item(ident)["state"], "abandoned")
        self.assertEqual(self.assigned(), ["prova"])        # resta assegnata fino a `board retry`
        self.assertEqual(ghqueue.prep(self.conn, self.key()), {"was_present": False})
        self.update(api_rate_limit={})
        self.assertEqual(ghqueue.retry(self.conn, ident, now=at), 1)
        self.assertEqual(self.drain(at).done, 1)
        self.assertEqual(self.assigned(), [])
        self.assertIsNone(ghqueue.prep(self.conn, self.key()))

    def card(self):
        payload = {"main": boardview.MAIN_TITLE, "repo": "flow", "phase": "esecuzione", "last": "2026-10-09 10:00",
                   "tick": 1}
        return self.queue("repo_card", payload, issue=None)

    def test_repo_card_after_assignment_existing_row(self):
        card = self.card()
        self.assertEqual(self.drain().done, 1)
        self.assertLess(card, self.yes())                   # la scheda ha l'`id` più basso, ed è `done`
        self.clear_log()
        self.assertEqual(self.drain(self.t0 + timedelta(seconds=1)).done, 2)
        names = self.names()
        self.assertLess(names.index("assignees_add"), names.index("RepoCard"))
        self.assertEqual((self.item(card)["state"], self.item(card)["rev"]), ("done", 2))
        # Anche alla fine dell'attesa.
        self.no()
        self.clear_log()
        self.assertEqual(self.drain(self.t0 + timedelta(seconds=2)).done, 2)
        names = self.names()
        self.assertLess(names.index("assignees_remove"), names.index("RepoCard"))
        self.assertEqual(self.item(card)["rev"], 3)

    def waiting(self):
        """«Aspettano te» della scheda del repo sul finto (un solo elemento sulla bacheca principale)."""
        project = next(p for p in json.loads(self.data.read_text())["projects"]
                       if p["title"] == boardview.MAIN_TITLE and not p.get("deleted"))
        field = next(f for f in project["fields"] if f["name"] == "Aspettano te")
        [item] = project["items"]
        raw = item["values"].get(field["id"])
        return next(iter(raw.values())) if raw else None

    def test_repo_card_same_drain_rereads_count(self):
        """I1 della revisione del Task 10: la scheda del repo in coda con l'`id` più basso parte prima
        dell'assegnazione nello stesso svuotamento; riaperta dopo, rilegge `RepoCard` (non la cache) e scrive il
        conteggio nuovo. Lo stesso alla fine dell'attesa."""
        self.card()
        self.yes()
        self.assertEqual(self.drain().done, 3)
        names = self.names()
        self.assertEqual(names.count("RepoCard"), 2)
        self.assertLess(names.index("assignees_add"), len(names) - 1 - names[::-1].index("RepoCard"))
        self.assertEqual(self.waiting(), 1)
        # La scheda sostituita (tiene l'`id`) nello stesso giro del `no`.
        self.queue("repo_card", {"main": boardview.MAIN_TITLE, "repo": "flow", "phase": "esecuzione",
                                 "last": "2026-10-09 10:01", "tick": 2}, issue=None, now=self.t0 + timedelta(seconds=1))
        self.no()
        self.clear_log()
        self.assertEqual(self.drain(self.t0 + timedelta(seconds=1)).done, 3)
        names = self.names()
        self.assertEqual(names.count("RepoCard"), 2)
        self.assertLess(names.index("assignees_remove"), len(names) - 1 - names[::-1].index("RepoCard"))
        self.assertEqual(self.waiting(), 0)

    def test_after_done_raising(self):
        """M2 della revisione del Task 9: una funzione di `AFTER_DONE` che solleva annulla la chiusura della voce
        (stessa transazione): la voce fallisce come un guasto passeggero e si ritenta, il gruppo si ferma, l'errore
        va in `ERRORS_LOG`. Per questo `AFTER_DONE` fa solo letture e `item_key`."""
        def broken(conn, item):
            raise RuntimeError("guasto di prova")
        ident = self.yes()
        behind = self.queue("assignee", {"issue": 8, "on": "yes"}, issue=12, now=self.t0)
        with mock.patch.dict(ghdrain.AFTER_DONE, {"assignee": broken}):
            result = self.drain()
        self.assertEqual((result.done, result.retry), (0, 1))
        r = self.item(ident)
        self.assertEqual((r["state"], r["attempts"], r["error_class"]), ("pending", 1, "transient"))
        self.assertEqual([s["outcome"] for s in self.syncs()], ["retry"])
        self.assertIn("RuntimeError: guasto di prova", (self.ts.dir / ghdrain.ERRORS_LOG).read_text())
        self.assertEqual(self.item(behind)["state"], "pending")
        # La funzione vera non solleva: dà solo chiavi, anche per un repo senza scheda.
        item = ghqueue.due(self.conn, now=self.t0 + timedelta(days=1), force=True)[0]
        self.assertEqual(ghdrain.AFTER_DONE["assignee"](self.conn, item),
                         [ghqueue.item_key("repo_card", REPO_KEY, None, {"main": boardview.MAIN_TITLE})])

    def test_after_done_has_no_chains(self):
        """M3 della revisione del Task 9: nessun tipo riaperto da `AFTER_DONE` è a sua volta una chiave di
        `AFTER_DONE`."""
        self.assertEqual(set(ghdrain.AFTER_DONE), {"assignee"})
        for kind, after in ghdrain.AFTER_DONE.items():
            payload = {"issue": 7, "on": "yes"}
            item = ghqueue.QueueItem(1, kind, ghqueue.item_key(kind, REPO_KEY, 12, payload), REPO_KEY, 12, None,
                                     payload, 1, "done", 0, clock.fmt(self.t0), None)
            for key in after(self.conn, item):
                self.assertNotIn(key.split("|", 1)[0], ghdrain.AFTER_DONE, (kind, key))


class ForeignTest(DrainCase):
    def test_foreign_marks_repo(self):
        # C4b, decisione 18: una voce di un repo di un altro account si chiude senza invio, non conta in nessun
        # contatore, registra un `sync` `skipped`/`foreign` e segna il repo.
        altro = "github.com/altro/flow"
        value = {"project": "flow · tollgate", "target": "issue", "issue": 7, "field": "Fase",
                 "value": {"text": "esecuzione"}}
        result = ghqueue.submit(self.conn, self.state, CFG, "field_value", altro, 7, value, work=None, now=self.t0)
        card = ghqueue.submit(self.conn, self.state, CFG, "repo_card", altro, None,
                              {"main": "tollgate", "repo": "flow", "phase": "", "last": "2026-11-30 14:00",
                               "tick": 3}, work=None, now=self.t0)
        own = self.queue("assignee", {"issue": 7, "on": "yes"}, issue=12)
        drained = self.drain()
        self.assertEqual((drained.done, drained.retry, drained.abandoned, drained.skipped), (1, 0, 0, 0))
        for key in (result.key, card.key):
            row = self.conn.execute("SELECT * FROM gh_queue WHERE key = ?", (key,)).fetchone()
            self.assertEqual((row["state"], json.loads(row["result"]), row["attempts"]),
                             ("done", ghqueue.FOREIGN_RESULT, 0))
        self.assertEqual(self.item(own)["state"], "done")
        foreign = [s for s in self.syncs() if s.get("reason") == "foreign"]
        self.assertEqual([(s["outcome"], s["kind"]) for s in foreign],
                         [("skipped", "field_value"), ("skipped", "repo_card")])
        self.assertEqual(ghqueue.foreign(self.conn), [altro])
        self.assertEqual(ghqueue.summary(self.conn, now=self.t0, token="present")["abandoned"], 0)
        # Nessuna scrittura verso il repo di altri.
        self.assertFalse([n for n in self.names() if n in ("SetField", "AddItem", "AddDraft", "CreateProject")])


class DrainRobustnessTest(DrainCase):
    def test_unreadable_token_never_kicks(self):
        # m1: un file presente e sicuro ma con un contenuto che `set` non accetterebbe.
        self.token.write_text("a b\n")
        self.assertEqual(boardtoken.status(self.state)[0], "present")
        self.assertIsNone(boardtoken.read(self.state))
        self.queue("assignee", {"issue": 7, "on": "yes"})       # `submit` guarda solo `status`: la voce entra
        calls = []
        os.environ[ghdrain.KICK_ENV] = "1"
        with mock.patch.object(ghdrain, "_spawn", calls.append):
            self.assertFalse(ghdrain.kick(self.conn, self.state, now=self.t0))
        self.assertEqual(calls, [])
        self.assertEqual(self.drain(), ghdrain.DrainResult(0, 0, 0, 0, None, None))
        logged = (self.ts.dir / ghdrain.ERRORS_LOG).read_text()
        self.assertEqual(len(logged.splitlines()), 1)
        self.assertIn("token delle bacheche non leggibile", logged)
        out, err = io.StringIO(), io.StringIO()
        self.assertEqual(board_cli.sync(self.state, out=out, err=err), 1)
        self.assertEqual((out.getvalue(), err.getvalue()), ("", "token delle bacheche: non leggibile\n"))
        self.assertEqual(self.calls(), [])

    def test_exception_anywhere_in_item_fails_it(self):
        # m2: un risultato che non si scrive (dopo la chiamata) non chiude lo svuotamento.
        def odd(cl, target, payload):
            return {"id": object()}
        ident = self.queue("project", {"title": "Bacheca"}, issue=12)
        other = self.queue("assignee", {"issue": 7, "on": "yes"}, issue=13)
        with mock.patch.dict(ghops.OPS, {"project": ghops.Op(odd, "board", "check_first")}):
            result = self.drain()
        self.assertEqual((result.done, result.retry), (1, 1))
        row = self.item(ident)
        self.assertEqual((row["state"], row["attempts"], row["error_class"]), ("pending", 1, "transient"))
        self.assertEqual(self.item(other)["state"], "done")
        self.assertIn("TypeError", (self.ts.dir / ghdrain.ERRORS_LOG).read_text())

    def test_row_and_event_in_one_transaction(self):
        # m3: se l'evento `done` non si scrive, la voce non resta `done` senza evento.
        real = ghdrain.record_event

        def flaky(conn, type_, data, **kw):
            if data.get("outcome") == "done":
                raise RuntimeError("evento non scritto")
            return real(conn, type_, data, **kw)
        ident = self.queue("assignee", {"issue": 7, "on": "yes"})
        with mock.patch.object(ghdrain, "record_event", flaky):
            self.drain()
        row = self.item(ident)
        self.assertEqual((row["state"], row["attempts"], row["error_class"]), ("pending", 1, "transient"))
        self.assertNotIn("done", [s["outcome"] for s in self.syncs()])
        self.assertFalse(self.conn.in_transaction)

    def test_errors_log_is_short_and_plain(self):
        # m5: al più 500 caratteri di messaggio, nessun carattere di controllo.
        def boom(cl, target, payload):
            raise ValueError("a\x1b[31mb\rc\x07" + "x" * 2000)
        self.queue("project", {"title": "Bacheca"})
        with mock.patch.dict(ghops.OPS, {"project": ghops.Op(boom, "board", "check_first")}):
            self.drain()
        line = (self.ts.dir / ghdrain.ERRORS_LOG).read_text()
        self.assertEqual(line.count("\n"), 1)
        message = line.rstrip("\n").split(" ValueError: ", 1)[1]
        self.assertEqual(len(message), ghdrain.ERROR_TEXT_MAX)
        self.assertTrue(message.startswith("a [31mb c "))
        self.assertFalse([c for c in line.rstrip("\n") if ord(c) < 32 or ord(c) == 127])

    def test_errors_log_unencodable_text(self):
        # F3 della revisione finale: un carattere che `utf-8` non scrive (un surrogato, da un percorso con byte
        # non validi) non fa sollevare `log_error`, così l'esito dell'hook non cambia (decisione 12).
        ghdrain.log_error(self.state, ValueError("percorso a\udcffb"), (), clock.now())
        line = (self.ts.dir / ghdrain.ERRORS_LOG).read_text(encoding="utf-8")
        self.assertTrue(line.endswith(" ValueError: percorso a\\udcffb\n"), line)


class LockAndProcessTest(DrainCase):
    """I test che lanciano `board drain` come processo: tempo vero."""

    fake_time = False

    def popen(self, argv=DRAIN_ARGV, **kw):
        # Una sessione sua: la fermata prende anche il `fakegh` figlio (D21), mai il gruppo del test.
        p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             text=True, env=self.env(), start_new_session=True, **kw)

        def finish():
            if p.poll() is None:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(p.pid, signal.SIGKILL)
            p.communicate()
            with contextlib.suppress(ProcessLookupError):
                os.killpg(p.pid, signal.SIGKILL)        # un figlio rimasto del gruppo, se c'è
        self.addCleanup(finish)
        return p

    def lock_free(self) -> bool:
        fd = os.open(self.ts.dir / ghdrain.LOCK_FILE, os.O_RDWR | os.O_CREAT, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except BlockingIOError:
            return False
        finally:
            os.close(fd)

    def test_second_drainer_exits(self):
        ident = self.queue("assignee", {"issue": 7, "on": "yes"})
        fd = os.open(self.ts.dir / ghdrain.LOCK_FILE, os.O_RDWR | os.O_CREAT, 0o600)
        self.addCleanup(os.close, fd)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        p = self.popen()
        out, err = p.communicate(timeout=60)
        self.assertEqual((p.returncode, out, err), (0, "", ""))
        self.assertEqual(self.calls(), [])
        self.assertEqual((self.item(ident)["state"], self.item(ident)["attempts"]), ("pending", 0))
        result = ghdrain.drain(self.state, budget=ghdrain.SYNC_BUDGET_S, force=True)
        self.assertTrue(result.locked)
        self.assertEqual(self.calls(), [])

    def test_concurrent_drains_send_once(self):
        self.update(sleep_s=0.3)
        for n, issue in enumerate((7, 8, 9)):
            self.queue("assignee", {"issue": issue, "on": "yes"}, issue=20 + n)
        procs = [self.popen(), self.popen()]
        for p in procs:
            out, err = p.communicate(timeout=120)
            self.assertEqual((p.returncode, err), (0, ""))
        writes = self.paths_of("assignees_add")
        self.assertEqual(sorted(writes), [f"repos/prova/flow/issues/{n}/assignees" for n in (7, 8, 9)])
        self.assertEqual(self.conn.execute("SELECT count(*) FROM gh_queue WHERE state = 'done'").fetchone()[0], 3)
        self.assertEqual(len([s for s in self.syncs() if s["outcome"] == "done"]), 3)

    def test_drain_holds_no_transaction_during_call(self):
        self.update(sleep_s=3)
        self.queue("assignee", {"issue": 7, "on": "yes"})
        p = self.popen()
        self.assertTrue(wait_for(lambda: self.log.exists() and self.log.read_text().strip(), 30),
                        "lo svuotatore non ha chiamato gh")
        other = sqlite3.connect(self.state.db_path, timeout=0.5, isolation_level=None)
        self.addCleanup(other.close)
        # Con una transazione dello svuotatore aperta `BEGIN IMMEDIATE` darebbe `OperationalError` dopo 0,5 s.
        other.execute("BEGIN IMMEDIATE")
        other.execute("INSERT INTO events (v, at, host, type, data) VALUES (1, ?, 'h', 'cost', '{}')",
                      (clock.fmt(clock.now()),))
        other.execute("COMMIT")
        self.assertIsNone(p.poll(), "lo svuotatore è finito prima della prova: la chiamata non era in corso")
        out, err = p.communicate(timeout=120)
        self.assertEqual((p.returncode, err), (0, ""))

    def test_drain_respects_budget(self):
        self.update(sleep_s=1)
        a = self.queue("assignee", {"issue": 7, "on": "yes"}, issue=12)
        b = self.queue("assignee", {"issue": 8, "on": "yes"}, issue=13)
        # Dopo la prima voce (due chiamate da almeno un secondo) restano meno di `CALL_TIMEOUT_S` secondi.
        result = ghdrain.drain(self.state, budget=ghdrain.CALL_TIMEOUT_S + 1.5, force=False, now=self.t0)
        self.assertEqual(result.done, 1)
        self.assertEqual(self.item(a)["state"], "done")
        self.assertEqual((self.item(b)["state"], self.item(b)["attempts"]), ("pending", 0))
        self.assertEqual(self.paths_of("assignees_add"), ["repos/prova/flow/issues/7/assignees"])
        self.clear_log()
        self.assertEqual(ghdrain.drain(self.state, budget=ghdrain.CALL_TIMEOUT_S - 1, force=False,
                                       now=self.t0).done, 0)
        self.assertEqual(self.calls(), [])


class KickTest(DrainCase):
    def spawned(self):
        calls = []
        patch = mock.patch.object(ghdrain, "_spawn", calls.append)
        patch.start()
        self.addCleanup(patch.stop)
        return calls

    def test_kick_conditions(self):
        calls = self.spawned()
        now = self.t0
        self.assertFalse(ghdrain.kick(self.conn, self.state, now=now))           # modo di test senza la variabile
        os.environ[ghdrain.KICK_ENV] = "1"
        self.assertFalse(ghdrain.kick(self.conn, self.state, now=now))           # niente da mandare
        self.queue("assignee", {"issue": 7, "on": "yes"}, now=now + timedelta(minutes=5))
        self.assertFalse(ghdrain.kick(self.conn, self.state, now=now))           # non ancora scaduta
        with mock.patch.dict(os.environ):
            os.environ.pop(boardtoken.TOKEN_ENV)
            self.assertFalse(ghdrain.kick(self.conn, self.state, now=now + timedelta(minutes=10)))
        later = now + timedelta(minutes=10)
        for reason, until in (("auth", None), ("auth_agent", None), ("rate_limit", later + timedelta(seconds=1))):
            with self.subTest(block=reason):
                ghqueue.set_block(self.conn, reason, until=until, strikes=1)
                self.assertFalse(ghdrain.kick(self.conn, self.state, now=later))
        ghqueue.set_block(self.conn, "rate_limit", until=later, strikes=1)    # scaduto: non blocca
        stamp = self.ts.dir / ghdrain.STAMP_FILE
        stamp.write_text(clock.fmt(later - timedelta(seconds=ghdrain.KICK_INTERVAL_S - 1)) + "\n")
        self.assertFalse(ghdrain.kick(self.conn, self.state, now=later))         # timbro recente
        self.assertEqual(calls, [])
        stamp.write_text(clock.fmt(later - timedelta(seconds=ghdrain.KICK_INTERVAL_S)) + "\n")
        self.assertTrue(ghdrain.kick(self.conn, self.state, now=later))
        self.assertEqual(calls, [[sys.executable, "-B", str(db.BIN_PATH), "board", "drain"]])
        self.assertEqual(stamp.read_text().strip(), clock.fmt(later))
        self.assertFalse(ghdrain.kick(self.conn, self.state, now=later + timedelta(seconds=1)))
        self.assertEqual(len(calls), 1)
        # Non solleva mai: una connessione chiusa, un `_spawn` che fallisce.
        closed = db.open_db(self.state)
        closed.close()
        self.assertFalse(ghdrain.kick(closed, self.state, now=later + timedelta(hours=1)))
        with mock.patch.object(ghdrain, "_spawn", side_effect=OSError("fork")):
            self.assertFalse(ghdrain.kick(self.conn, self.state, now=later + timedelta(hours=2)))

    def test_kick_urgent_ignores_stamp(self):
        # K2 (decisione 22): con `urgent` il timbro dei 30 s non conta; il lucchetto tiene comunque uno svuotatore.
        calls = self.spawned()
        os.environ[ghdrain.KICK_ENV] = "1"
        ident = self.queue("assignee", {"issue": 7, "on": "yes"})
        stamp = self.ts.dir / ghdrain.STAMP_FILE
        stamp.write_text(clock.fmt(self.t0 - timedelta(seconds=2)) + "\n")
        self.assertFalse(ghdrain.kick(self.conn, self.state, now=self.t0))
        self.assertFalse(ghdrain.kick(self.conn, self.state, now=self.t0, urgent=False))
        self.assertEqual(calls, [])
        self.assertTrue(ghdrain.kick(self.conn, self.state, now=self.t0, urgent=True))
        self.assertEqual(calls, [[sys.executable, "-B", str(db.BIN_PATH), "board", "drain"]])
        self.assertEqual(stamp.read_text().strip(), clock.fmt(self.t0))
        # Le altre condizioni restano: un blocco attivo ferma anche il via urgente.
        ghqueue.set_block(self.conn, "auth", until=None, strikes=1)
        self.assertFalse(ghdrain.kick(self.conn, self.state, now=self.t0, urgent=True))
        ghqueue.clear_block(self.conn)
        self.assertEqual(len(calls), 1)
        # Lo svuotatore avviato mentre un altro tiene il lucchetto esce senza fare niente.
        fd = os.open(self.ts.dir / ghdrain.LOCK_FILE, os.O_RDWR | os.O_CREAT, 0o600)
        self.addCleanup(os.close, fd)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.assertEqual(self.drain(), ghdrain.DrainResult(0, 0, 0, 0, None, None, locked=True))
        self.assertEqual(self.calls(), [])
        self.assertEqual((self.item(ident)["state"], self.item(ident)["attempts"]), ("pending", 0))

    def test_kick_never_runs_gh(self):
        self.spawned()
        os.environ[ghdrain.KICK_ENV] = "1"
        self.queue("assignee", {"issue": 7, "on": "yes"})
        with mock.patch.object(ghcli, "run", side_effect=AssertionError("gh in kick")) as run:
            self.assertTrue(ghdrain.kick(self.conn, self.state, now=self.t0))
        self.assertEqual(run.call_count, 0)
        self.assertEqual(self.calls(), [])

    def test_hook_kicks_after_alarm_off(self):
        lab = Lab()
        self.addCleanup(lab.close)
        order = []
        real_alarm = signal.alarm

        def alarm(seconds):
            order.append(("alarm", seconds))
            return real_alarm(seconds)

        def kick(conn, state, *, now, urgent=False):
            conn.execute("SELECT 1")             # aperta: `kick` gira prima di `conn.close()`
            order.append(("kick", state.root, now, urgent))
            return False
        payload = sample("SessionStart-none", session_id=lab.session, cwd=str(lab.wt))
        with mock.patch.object(runner.signal, "alarm", alarm), mock.patch.object(ghdrain, "kick", kick):
            runner.run_hook("SessionStart", json.dumps(payload), env=lab.ts.env(), now=lab.now,
                            plugin_root=lab.plugin_root, alarm=True, kick=True)
            # D3 di C4b: `urgent` passa sempre per nome; senza segnali sulla bacheca è falso.
            self.assertEqual(order[-2:], [("alarm", 0), ("kick", lab.ts.dir, lab.now, False)])
            order.clear()
            runner.run_hook("SessionStart", json.dumps(payload), env=lab.ts.env(), now=lab.now,
                            plugin_root=lab.plugin_root, alarm=True)
            self.assertNotIn("kick", [o[0] for o in order])
            # Un `kick` che solleva non cambia l'esito del hook.
            with mock.patch.object(ghdrain, "kick", side_effect=RuntimeError("guasto")):
                result = runner.run_hook("SessionStart", json.dumps(payload), env=lab.ts.env(), now=lab.now,
                                         plugin_root=lab.plugin_root, kick=True)
            self.assertEqual(result.exit, 0)

    def test_kick_and_spawn_named_only_in_hook_path(self):
        # m14: nessun comando avvia lo svuotatore: `kick` e `_spawn` si nominano solo in `ghdrain` e nel `finally` di
        # `run_hook`; `cli.py` passa soltanto `kick=True` a `run_hook` (nel ramo `hook`).
        names, keywords = {}, {}
        for path in sorted(BIN.rglob("*.py")):
            rel = path.relative_to(BIN).as_posix()
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Name) and node.id in ("kick", "_spawn") \
                        or isinstance(node, ast.Attribute) and node.attr in ("kick", "_spawn") \
                        or isinstance(node, ast.alias) and node.name in ("kick", "_spawn") \
                        or isinstance(node, ast.FunctionDef) and node.name in ("kick", "_spawn"):
                    names.setdefault(rel, set()).add(type(node).__name__)
                if isinstance(node, ast.keyword) and node.arg == "kick":
                    keywords.setdefault(rel, 0)
                    keywords[rel] += 1
        self.assertEqual(set(names), {"tollgate_core/ghdrain.py", "tollgate_hooks/runner.py"})
        self.assertEqual(keywords, {"tollgate_core/cli.py": 1})

    def test_cli_never_kicks(self):
        lab = Lab()
        self.addCleanup(lab.close)
        calls = self.spawned()
        os.environ[ghdrain.KICK_ENV] = "1"
        os.environ["TOLLGATE_STATE"] = str(lab.ts.dir)
        ghqueue.submit(lab.conn, lab.ts.state, CFG, "assignee", REPO_KEY, 12, {"issue": 7, "on": "yes"}, work=None,
                       now=self.t0)
        text = "cosa: una scelta\nperché: per prova\ncosto: nessuno\n"
        with mock.patch.object(sys, "stdin", io.StringIO(text)), \
                mock.patch.object(Path, "cwd", return_value=lab.wt), \
                contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            code = cli.main(["ruling", "add"])
        self.assertEqual(code, 0, out.getvalue())
        self.assertEqual(calls, [])
        # Controllo positivo: con le stesse condizioni il hook l'avrebbe avviato.
        self.assertTrue(ghdrain.kick(lab.conn, lab.ts.state, now=clock.now()))
        self.assertEqual(len(calls), 1)


class SpawnTest(unittest.TestCase):
    CHILD = ("import os, sys, time; open(sys.argv[1] + '.tmp', 'w').write(str(os.getpid())); "
             "os.replace(sys.argv[1] + '.tmp', sys.argv[1]); time.sleep(float(sys.argv[2]))")

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="tollgate-spawn-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def test_spawn_leaves_no_zombie(self):
        pidfile = self.tmp / "pid"
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always")
            ghdrain._spawn([sys.executable, "-B", "-c", self.CHILD, str(pidfile), "2"])
        self.assertTrue(wait_for(pidfile.exists, 10), "il nipote non è partito")
        pid = int(pidfile.read_text())
        self.addCleanup(stop_group, pid)
        with self.assertRaises(ChildProcessError):          # nessun figlio, quindi nessuno zombie
            os.waitpid(-1, os.WNOHANG)
        self.assertNotEqual(os.getsid(pid), os.getsid(0))
        parent = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[1]
        self.assertNotEqual(parent, str(os.getpid()))
        self.assertEqual([w for w in seen if issubclass(w.category, ResourceWarning)], [])
        self.assertTrue(wait_for(lambda: not alive(pid), 15), "il nipote non è finito da solo")

    def test_spawn_failed_exec_never_continues(self):
        # D3: se `execv` fallisce, il nipote esce; non torna nel codice del test.
        marker = self.tmp / "continuato"
        me = os.getpid()
        ghdrain._spawn([str(self.tmp / "manca")])
        if os.getpid() != me:
            marker.write_text(str(os.getpid()))
            os._exit(0)
        time.sleep(0.5)
        self.assertFalse(marker.exists(), "un secondo processo ha continuato il codice del test")
        with self.assertRaises(ChildProcessError):
            os.waitpid(-1, os.WNOHANG)


class HookDoesNotWaitTest(DrainCase):
    fake_time = False

    def test_hook_does_not_wait_for_drain(self):
        # Una voce `assignee` scaduta: `Viewer`, due `issue_get` e `assignees_add`, 3 s ciascuna (sotto
        # `CALL_TIMEOUT_S`; il hook deve finire in meno di 8 s, lo svuotatore entro i 40 s dell'attesa: 12 s di
        # chiamate lasciano margine sotto carico, minore 9).
        self.update(sleep_s=3)
        ident = self.queue("assignee", {"issue": 7, "on": "yes"})
        toml = 'schema_version = 1\n[gate]\nmode = "protected"\n'
        repo, _, _ = make_origin_repo(self.tmp / "r", {"a.txt": "a\n"}, toml)
        payload = sample("SessionStart-none", session_id="sessione-kick", cwd=str(repo))
        env = self.env(**{ghdrain.KICK_ENV: "1", "GIT_CONFIG_GLOBAL": "/dev/null"})
        lock = self.ts.dir / ghdrain.LOCK_FILE
        t0 = time.monotonic()
        r = subprocess.run([str(ROOT / "hooks" / "run"), "SessionStart"], input=json.dumps(payload),
                           capture_output=True, text=True, env=env, cwd=str(repo), timeout=60)
        took = time.monotonic() - t0
        pid = None

        def read_pid():
            nonlocal pid
            try:
                text = lock.read_text().strip()
            except OSError:
                return False
            pid = int(text) if text.isdigit() else None
            return pid is not None
        found = wait_for(read_pid, 10)

        def stop_late():
            # Anche uno svuotatore partito dopo l'attesa: il PID si rilegge dal lucchetto prima di cancellare.
            if pid is not None:
                stop_group(pid)
            elif read_pid():
                stop_group(pid)
        self.addCleanup(stop_late)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLess(took, 8, "il hook ha aspettato lo svuotatore")
        self.assertTrue(found, "lo svuotatore non ha scritto il suo PID nel lucchetto")

        def free():
            fd = os.open(lock, os.O_RDWR)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return True
            except BlockingIOError:
                return False
            finally:
                os.close(fd)
        self.assertTrue(wait_for(free, 40, step=0.2), "lo svuotatore non ha finito in tempo")
        self.assertIn("repos/prova/flow/issues/7/assignees", self.paths_of("assignees_add"))
        self.assertEqual(self.item(ident)["state"], "done")
        self.assertTrue(wait_for(lambda: not alive(pid), 10))


class KickNotifierTest(DrainCase):
    """K1 (decisione 23): `kick_notifier`, separato da `kick`, con `_spawn` sostituito."""

    def setUp(self):
        super().setUp()
        self.key, self.chat = telegram_files(self)
        os.environ[ghdrain.KICK_ENV] = "1"
        os.environ[TIMES_ENV] = SHORT_TIMES
        self.spawned = []
        patch = mock.patch.object(ghdrain, "_spawn", self.spawned.append)
        patch.start()
        self.addCleanup(patch.stop)

    def notify(self, at, *, issue=7, episode=1):
        return ghqueue.submit(self.conn, self.state, CFG, "notify", REPO_KEY, issue,
                              {"issue": issue, "reason": "decision", "episode": episode}, work=None, now=self.t0,
                              not_before=at)

    def kick(self, now) -> bool:
        return ghdrain.kick_notifier(self.conn, self.state, now=now)

    def argv(self, now):
        return [*NOTIFY_ARGV[:2], str(db.BIN_PATH), "board", "notify-wait", "--stamp", clock.fmt(now)]

    def test_kick_notifier_rule(self):
        now = self.t0
        self.assertFalse(self.kick(now))                                       # nessuna voce
        self.notify(now + timedelta(seconds=5))
        self.assertTrue(self.kick(now))
        self.assertEqual(self.spawned, [self.argv(now)])
        self.assertEqual((self.ts.dir / ghdrain.NOTIFY_STAMP).read_text().strip(), clock.fmt(now))
        # Il timbro senza uscita tiene fermi gli avvii dei 5 s dopo; da qui ogni caso scrive l'uscita.
        self.assertFalse(self.kick(now + timedelta(seconds=1)))

        def exited(at):
            (self.ts.dir / ghdrain.NOTIFY_EXIT).write_text(clock.fmt(at) + "\n")
        later = now + timedelta(seconds=1)
        exited(later)
        # Notificatore vivo (lucchetto preso): nessun secondo.
        fd = os.open(self.ts.dir / ghdrain.NOTIFY_LOCK, os.O_RDWR | os.O_CREAT, 0o600)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.assertFalse(self.kick(later))
        os.close(fd)
        # Senza chiave o senza chat, con la voce non ancora scaduta: nessun avvio.
        for spec in (boardtoken.TG_BOT, boardtoken.TG_CHAT):
            with self.subTest(missing=spec.env), mock.patch.dict(os.environ):
                os.environ.pop(spec.env)
                self.assertFalse(self.kick(later))
        # Senza chiave ma con la voce già scaduta: sì (N4 la chiude con `no_telegram`).
        with mock.patch.dict(os.environ):
            os.environ.pop(boardtoken.TG_BOT.env)
            self.assertTrue(self.kick(now + timedelta(seconds=6)))
        exited(now + timedelta(seconds=6))
        # Senza il token delle bacheche: no.
        with mock.patch.dict(os.environ):
            os.environ.pop(boardtoken.TOKEN_ENV)
            self.assertFalse(self.kick(now + timedelta(seconds=7)))
        # Una `notify` oltre `horizon` (10 s): no.
        self.conn.execute("UPDATE gh_queue SET next_at = ? WHERE kind = 'notify'",
                          (clock.fmt(now + timedelta(seconds=30)),))
        self.assertFalse(self.kick(now + timedelta(seconds=8)))
        self.assertTrue(self.kick(now + timedelta(seconds=21)))
        exited(now + timedelta(seconds=21))
        # Con un blocco di GitHub (e il timbro dello svuotatore recente): sì.
        ghqueue.set_block(self.conn, "auth", until=None, strikes=1)
        (self.ts.dir / ghdrain.STAMP_FILE).write_text(clock.fmt(now + timedelta(seconds=22)) + "\n")
        self.assertTrue(self.kick(now + timedelta(seconds=22)))
        exited(now + timedelta(seconds=22))
        # In modo di test senza `TOLLGATE_NOTIFY_TIMES`, o con un valore malformato, o senza
        # `TOLLGATE_BOARD_KICK`: no.
        for env, value in ((TIMES_ENV, None), (TIMES_ENV, "2,0.1,10"), (TIMES_ENV, "a,b,c,d"),
                           (TIMES_ENV, "2,0,10,30"), (ghdrain.KICK_ENV, None)):
            with self.subTest(env=env, value=value), mock.patch.dict(os.environ):
                if value is None:
                    os.environ.pop(env)
                else:
                    os.environ[env] = value
                self.assertFalse(self.kick(now + timedelta(seconds=23)))
        self.assertEqual(len(self.spawned), 4)
        # Non solleva mai: un `_spawn` che fallisce, una connessione chiusa.
        with mock.patch.object(ghdrain, "_spawn", side_effect=OSError("fork")):
            self.assertFalse(self.kick(now + timedelta(seconds=40)))
        closed = db.open_db(self.state)
        closed.close()
        self.assertFalse(ghdrain.kick_notifier(closed, self.state, now=now + timedelta(seconds=60)))

    def test_kick_notifier_crash_guard(self):
        now = self.t0
        self.notify(now + timedelta(seconds=5))
        stamp, exit_file = self.ts.dir / ghdrain.NOTIFY_STAMP, self.ts.dir / ghdrain.NOTIFY_EXIT
        # Un avvio scritto da `kick` 2 s fa, senza uscita: no.
        stamp.write_text(clock.fmt(now - timedelta(seconds=2)) + "\n")
        self.assertFalse(self.kick(now))
        # Con l'uscita scritta dopo: sì.
        exit_file.write_text(clock.fmt(now - timedelta(seconds=1)) + "\n")
        self.assertTrue(self.kick(now))
        self.assertEqual(len(self.spawned), 1)
        # Un'uscita più vecchia del timbro non vale.
        exit_file.write_text(clock.fmt(now - timedelta(seconds=10)) + "\n")
        self.assertFalse(self.kick(now + timedelta(seconds=1)))
        # Un `board notify-wait` che muore all'import (processo vero, mai l'uscita scritta) non riparte al hook dopo,
        # e riparte passati i 5 s.
        exit_file.unlink()
        pids = self.tmp / "pids"
        dying = [sys.executable, "-B", "-c",
                 "import os, sys; open(sys.argv[1], 'a').write(f'{os.getpid()}\\n'); raise SystemExit(1)", str(pids)]
        with mock.patch.object(ghdrain, "_spawn", lambda argv: REAL_SPAWN(dying)):
            at = now + timedelta(seconds=30)
            self.assertTrue(self.kick(at))
            self.assertTrue(wait_for(pids.exists, 10), "il processo non è partito")
            self.assertTrue(wait_for(lambda: not alive(int(pids.read_text().split()[0])), 10))
            self.assertFalse(self.kick(at + timedelta(seconds=1)))
            self.assertFalse(self.kick(at + timedelta(seconds=4)))
            self.assertTrue(self.kick(at + timedelta(seconds=ghdrain.NOTIFY_KICK_S)))
        self.assertFalse(exit_file.exists())
        # D13: un notificatore che trova il lucchetto preso scrive l'uscita solo se il timbro è il suo.
        fd = os.open(self.ts.dir / ghdrain.NOTIFY_LOCK, os.O_RDWR | os.O_CREAT, 0o600)
        self.addCleanup(os.close, fd)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        stamp.write_text(clock.fmt(now) + "\n")
        slept = []
        for mine, written in ((clock.fmt(now - timedelta(seconds=1)), False), (None, False),
                              (clock.fmt(now), True)):
            with self.subTest(stamp=mine):
                result = ghdrain.notify_loop(self.state, now_fn=lambda: now, sleep_fn=slept.append, stamp=mine)
                self.assertEqual(result, ghdrain.NotifyResult(0, 0, 0, 0, "locked"))
                self.assertEqual(exit_file.exists(), written)
        self.assertEqual(slept, [0.2] * 15)


class NotifierProcessTest(unittest.TestCase):
    """I test con processi veri del notificatore (decisione 23): stato, `HOME` e Telegram temporanei, tempi corti da
    `TOLLGATE_NOTIFY_TIMES`, attesa al più `WAIT_S` (un margine: quando tutto va bene non costa niente; a 20 s è
    fallito una volta con la macchina carica, S1 della revisione finale). Ogni processo avviato finisce entro il test: alla fine si aspetta
    che i lucchetti siano liberi e che ogni avvio del notificatore abbia la sua uscita; un processo ancora vivo si
    ferma per gruppo, dal PID del suo lucchetto (D21), mai per nome. `no_network()` copre le chiamate a
    `notify_loop` nel processo del test (non i processi figli, che rispondono solo al finto a file)."""

    WAIT_S = 60

    def setUp(self):
        self.enterContext(no_network())
        self.tmp = Path(tempfile.mkdtemp(prefix="tollgate-notify-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.home = self.tmp / "home"
        self.home.mkdir()
        board_token(self)
        telegram_files(self)
        self.fake = telegram_fake(self)
        self.data, self.log = self.tmp / "data.json", self.tmp / "log.jsonl"
        self.data.write_text(json.dumps({
            "viewer": {"id": "U_prova", "login": "prova"}, "board_token": TOKEN, "board_scopes": "project",
            "agent_scopes": "repo", "projects": [], "open_issues": [_row(7)]}))
        env = mock.patch.dict(os.environ, {
            "HOME": str(self.home), "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_ALLOW_PROTOCOL": "file",
            "TOLLGATE_GH": str(FAKEGH), "TOLLGATE_FAKEGH_DATA": str(self.data), "TOLLGATE_FAKEGH_LOG": str(self.log),
            ghdrain.KICK_ENV: "1", TIMES_ENV: SHORT_TIMES, "PYTHONWARNINGS": "error::ResourceWarning"})
        env.start()
        self.addCleanup(env.stop)
        for name in (*ghcli.TOKEN_ENV_DROP, ghcli.RETRY_DELAYS_ENV):
            os.environ.pop(name, None)
        self.lab = Lab(origin_url=ORIGIN)
        self.addCleanup(self.lab.close)
        from tests.test_notifier import github
        github(self.lab)
        self.root = self.lab.ts.dir
        self.addCleanup(self.settle)

    # --- processi ---------------------------------------------------------------------------------------------------

    def lock_free(self, name) -> bool:
        path = self.root / name
        if not path.exists():
            return True
        fd = os.open(path, os.O_RDWR)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except BlockingIOError:
            return False
        finally:
            os.close(fd)

    def quiet(self) -> bool:
        """Nessun processo del test vivo o in partenza: lucchetti liberi, lo svuotatore avviato ha preso (e lasciato)
        il suo lucchetto, ogni avvio del notificatore ha l'uscita scritta dopo."""
        if not (self.lock_free(ghdrain.LOCK_FILE) and self.lock_free(ghdrain.NOTIFY_LOCK)):
            return False
        if (self.root / ghdrain.STAMP_FILE).exists() and not (self.root / ghdrain.LOCK_FILE).exists():
            return False
        stamp, done = self.root / ghdrain.NOTIFY_STAMP, self.root / ghdrain.NOTIFY_EXIT
        if stamp.exists() and (not done.exists() or done.read_text().strip() < stamp.read_text().strip()):
            return False
        return True

    def settle(self, seconds=None):
        ok = wait_for(self.quiet, self.WAIT_S if seconds is None else seconds, step=0.1)
        time.sleep(0.3)
        ok = ok and self.quiet()
        if not ok:
            for name in (ghdrain.LOCK_FILE, ghdrain.NOTIFY_LOCK):
                text = (self.root / name).read_text().strip() if (self.root / name).exists() else ""
                if text.isdigit():
                    stop_group(int(text))
        self.assertTrue(ok, "un processo del test è rimasto vivo")

    def popen(self, argv=NOTIFY_ARGV, times=SHORT_TIMES):
        p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             text=True, env=dict(os.environ, TOLLGATE_STATE=str(self.root), **{TIMES_ENV: times}),
                             start_new_session=True)

        def finish():
            if p.poll() is None:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(p.pid, signal.SIGKILL)
            p.communicate()
        self.addCleanup(finish)
        return p

    def run_hook(self, payload, event="PreToolUse"):
        r = subprocess.run([str(ROOT / "hooks" / "run"), event], input=json.dumps(payload), capture_output=True,
                           text=True, env=dict(os.environ, TOLLGATE_STATE=str(self.root)), cwd=str(self.lab.wt),
                           timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def ask_in_process(self, tuid="toolu_01DOMANDA", times=SHORT_TIMES):
        """Una domanda con il hook nel processo del test, senza avvii: la `notify` scade fra `delay` di `times`."""
        with mock.patch.dict(os.environ, {TIMES_ENV: times}):
            r = self.lab.hook(question_pre(self.lab, tool_use_id=tuid), now=clock.now())
        self.assertEqual(r.exit, 0, r.stderr)

    def sends(self):
        return [c for c in telegram_calls(self.fake) if c["method"] == "sendMessage"]

    def gh_paths(self):
        if not self.log.exists():
            return []
        return [" ".join(json.loads(line)["argv"][-1:]) for line in self.log.read_text().splitlines()]

    def notify_due(self) -> float:
        row = self.lab.conn.execute("SELECT next_at FROM gh_queue WHERE kind = 'notify'").fetchone()
        return clock.parse(row["next_at"]).timestamp()

    # --- test -------------------------------------------------------------------------------------------------------

    def test_notify_from_single_hook(self):
        born = time.time()
        self.run_hook(question_pre(self.lab))
        due = self.notify_due()
        self.assertGreaterEqual(due, born + 2 - 0.01)
        # A metà di `delay` il registro è vuoto (se il hook non ha già passato quel punto).
        half = born + 1
        if time.time() < half:
            time.sleep(half - time.time())
        if time.time() < due - 0.3:
            self.assertEqual(self.sends(), [])
        self.assertTrue(wait_for(lambda: self.sends(), self.WAIT_S), "nessun avviso mandato")
        [sent] = self.sends()
        self.assertGreaterEqual(sent["at"], due)
        self.assertEqual(sent["body"]["text"],
                         "tollgate: aspetta una tua decisione: https://github.com/prova/flow/issues/7")
        self.settle()
        self.assertEqual(len(self.sends()), 1)
        row = self.lab.conn.execute("SELECT state, result FROM gh_queue WHERE kind = 'notify'").fetchone()
        self.assertEqual((row["state"], json.loads(row["result"])["sent"]), ("done", True))

    def test_signal_after_finished_drainer(self):
        from tests.test_boards import post_bash
        self.run_hook(post_bash(self.lab), "PostToolUse")
        self.settle()
        time.sleep(2)
        self.run_hook(question_pre(self.lab))
        self.assertTrue(wait_for(lambda: "repos/prova/flow/issues/7/assignees" in self.gh_paths()
                                 and self.sends(), self.WAIT_S), "segnale o avviso mancante")
        self.settle()
        self.assertEqual(len(self.sends()), 1)

    def test_one_notifier_one_send(self):
        self.ask_in_process()
        procs = [self.popen(), self.popen()]
        for p in procs:
            out, err = p.communicate(timeout=self.WAIT_S)
            self.assertEqual((p.returncode, out, err), (0, "", ""))
        self.assertEqual(len(self.sends()), 1)
        self.settle()

    def test_notifier_exits(self):
        exit_file = self.root / ghdrain.NOTIFY_EXIT
        t0 = time.monotonic()
        p = self.popen()
        out, err = p.communicate(timeout=self.WAIT_S)
        self.assertEqual((p.returncode, out, err), (0, "", ""))
        self.assertLess(time.monotonic() - t0, 10, "il notificatore senza voci non è uscito subito")
        self.assertTrue(exit_file.exists())
        # Con una voce: la manda ed esce appena non ne ha altre entro `horizon`.
        self.ask_in_process()
        p = self.popen()
        out, err = p.communicate(timeout=self.WAIT_S)
        self.assertEqual((p.returncode, out, err), (0, "", ""))
        self.assertEqual(len(self.sends()), 1)
        self.assertFalse(alive(p.pid))
        with self.assertRaises(ChildProcessError):
            os.waitpid(-1, os.WNOHANG)

    def test_notifier_retries_lock_briefly(self):
        import threading
        self.ask_in_process()
        fd = os.open(self.root / ghdrain.NOTIFY_LOCK, os.O_RDWR | os.O_CREAT, 0o600)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        timer = threading.Timer(0.3, os.close, (fd,))
        timer.start()
        self.addCleanup(timer.cancel)
        result = ghdrain.notify_loop(self.lab.ts.state, now_fn=clock.now, sleep_fn=time.sleep)
        timer.join()
        self.assertEqual(result, ghdrain.NotifyResult(1, 0, 0, 0, "none"))
        # Tenuto oltre 1 s: esce con `locked`, senza mandare.
        self.ask_in_process("toolu_02DOMANDA")
        fd = os.open(self.root / ghdrain.NOTIFY_LOCK, os.O_RDWR | os.O_CREAT, 0o600)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            t0 = time.monotonic()
            result = ghdrain.notify_loop(self.lab.ts.state, now_fn=clock.now, sleep_fn=time.sleep)
            self.assertLess(time.monotonic() - t0, 5)
        finally:
            os.close(fd)
        self.assertEqual(result.exit_reason, "locked")
        self.assertEqual(len(self.sends()), 1)
        # La voce resta per il prossimo notificatore.
        self.assertEqual(ghdrain.notify_loop(self.lab.ts.state, now_fn=clock.now, sleep_fn=time.sleep).sent, 1)

    def test_notifier_pid_in_lock(self):
        self.ask_in_process()
        p = self.popen()
        lock = self.root / ghdrain.NOTIFY_LOCK
        self.assertTrue(wait_for(lambda: lock.exists() and lock.read_text().strip() == str(p.pid), 10),
                        "il notificatore non ha scritto il suo PID nel lucchetto")
        out, err = p.communicate(timeout=self.WAIT_S)
        self.assertEqual((p.returncode, err), (0, ""))
        self.assertEqual(lock.read_text(), "")

    def test_sync_not_blocked_by_notifier(self):
        # La voce scade fra 60 s: il notificatore resta vivo durante `board sync`; poi la scadenza si anticipa.
        long_times = "60,0.1,120,300"
        self.ask_in_process(times=long_times)
        p = self.popen(times=long_times)
        lock = self.root / ghdrain.NOTIFY_LOCK
        self.assertTrue(wait_for(lambda: lock.exists() and lock.read_text().strip() == str(p.pid), 10))
        out, err = io.StringIO(), io.StringIO()
        self.assertEqual(board_cli.sync(self.lab.ts.state, out=out, err=err), 0, err.getvalue())
        self.assertNotIn("già in corso", out.getvalue())
        self.assertIn("repos/prova/flow/issues/7/assignees", self.gh_paths())
        self.assertIsNone(p.poll(), "il notificatore è uscito prima della prova")
        self.lab.conn.execute("UPDATE gh_queue SET next_at = ? WHERE kind = 'notify'", (clock.fmt(clock.now()),))
        out, err = p.communicate(timeout=self.WAIT_S)
        self.assertEqual((p.returncode, err), (0, ""))
        self.assertEqual(len(self.sends()), 1)


if __name__ == "__main__":
    unittest.main()
