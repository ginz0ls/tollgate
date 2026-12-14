"""`board token set|status|check|remove` (C4a, decisione 4). Cartella personale temporanea,
stato di test e `TOLLGATE_BOARD_TOKEN_FILE` in ogni test: nessuno arriva al file vero."""
import fcntl
import io
import json
import os
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock

from tests.helpers import BIN, ROOT, TempState, no_network
from tollgate_analysis.specdoc import SliceEntry
from tests.test_boards import BoardsCase
from tollgate_core import (board_cli, boards, boardtoken, cli, clock, config, db, ghcli, ghdrain, ghops, ghqueue,
                           paths, phases, slicing)
from tollgate_core.paths import State

TOKEN = "PROVA-123"
FAKEGH = ROOT / "tests" / "fakegh.py"
ENVGH = ROOT / "tests" / "envgh.py"


class Tty(io.StringIO):
    def __init__(self, tty: bool):
        super().__init__("")
        self._tty = tty

    def isatty(self):
        return self._tty


def asker(*answers):
    seq = list(answers)

    def ask(prompt=""):
        value = seq.pop(0)
        if isinstance(value, BaseException):
            raise value
        return value
    return ask


class BoardCase(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp(prefix="tollgate-home-"))
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        self.ts = TempState()
        self.addCleanup(self.ts.cleanup)
        self.state = self.ts.state
        self.tmp = Path(tempfile.mkdtemp(prefix="tollgate-board-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.path = self.tmp / "conf" / "board-token"
        self.data = self.tmp / "data.json"
        self.log = self.tmp / "log"
        self.data.write_text("{}")
        env = mock.patch.dict(os.environ, {
            "HOME": str(self.home), boardtoken.TOKEN_ENV: str(self.path),
            "TOLLGATE_STATE": str(self.ts.dir), "TOLLGATE_GH": str(FAKEGH),
            "TOLLGATE_FAKEGH_DATA": str(self.data), "TOLLGATE_FAKEGH_LOG": str(self.log)})
        env.start()
        self.addCleanup(env.stop)
        home = mock.patch.object(Path, "home", lambda: self.home)
        home.start()
        self.addCleanup(home.stop)
        self.out, self.err = io.StringIO(), io.StringIO()

    def text(self):
        return self.out.getvalue() + self.err.getvalue()

    def reset(self):
        self.out, self.err = io.StringIO(), io.StringIO()

    def set_token(self, value=TOKEN, *, tty=True):
        return board_cli.token_set(self.state, stdin=Tty(tty), ask=asker(value), out=self.out,
                                   err=self.err)

    def calls(self):
        return [json.loads(x)["argv"] for x in self.log.read_text().splitlines()] \
            if self.log.exists() else []


class SetTest(BoardCase):
    def test_set_refuses_without_tty(self):
        code = board_cli.token_set(self.state, stdin=Tty(False),
                                   ask=asker(AssertionError("ask chiamato")),
                                   out=self.out, err=self.err)
        self.assertEqual(code, 1)
        self.assertIn("serve un terminale", self.err.getvalue())
        self.assertIn("board token set", self.err.getvalue())
        self.assertFalse(self.path.exists())

    def test_set_writes_file(self):
        code = self.set_token()
        self.assertEqual(code, 0, self.text())
        self.assertTrue(self.path.read_text() == TOKEN, "contenuto diverso")
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
        self.assertIn("token delle bacheche salvato", self.out.getvalue())
        self.assertIn("avviso:", self.out.getvalue())
        self.assertIn("Tokens (classic)", self.out.getvalue())
        self.assertFalse(self.state.db_path.exists())

    def test_set_classic_shape_no_warning(self):
        self.assertEqual(self.set_token("gh" + "p_" + "A" * 36), 0)
        self.assertNotIn("avviso:", self.out.getvalue())

    def test_set_refusals(self):
        for value, needle in (("", "vuoto"), ("a b", "spazi"), ("a" * 256, "255"),
                              ("github" + "_pat_x", "grana fine")):
            with self.subTest(needle=needle):
                self.reset()
                self.assertEqual(self.set_token(value), 1)
                self.assertIn(needle, self.err.getvalue())
                self.assertNotIn(value or "\0", self.text())
                self.assertFalse(self.path.exists())

    def test_messages_name_both_scopes(self):
        """Decisione 2 di C4b: l'avviso di `set` e il rifiuto del token a grana fine chiedono
        `project` e `repo`, non il solo `project`."""
        self.assertEqual(self.set_token(), 0)
        self.assertIn("avviso:", self.out.getvalue())
        self.assertIn("con gli scope project e repo", self.out.getvalue())
        self.reset()
        self.assertEqual(self.set_token("github" + "_pat_x"), 1)
        self.assertIn("grana fine", self.err.getvalue())
        self.assertIn("con gli scope project e repo", self.err.getvalue())
        for text in board_cli._REFUSALS.values():
            self.assertNotIn("solo scope", text)

    def test_set_interrupted(self):
        for exc in (EOFError(), KeyboardInterrupt()):
            with self.subTest(exc=type(exc).__name__):
                self.reset()
                code = board_cli.token_set(self.state, stdin=Tty(True), ask=asker(exc),
                                           out=self.out, err=self.err)
                self.assertEqual(code, 1)
                self.assertFalse(self.path.exists())

    def test_set_refused_in_test_mode_without_variable(self):
        os.environ.pop(boardtoken.TOKEN_ENV)
        self.assertEqual(self.set_token(), 1)
        self.assertIn("rifiuto", self.err.getvalue())


class StatusTest(BoardCase):
    def test_status_lines(self):
        code = board_cli.token_status(self.state, out=self.out)
        self.assertEqual((code, self.out.getvalue()), (1, "token delle bacheche: assente\n"))
        self.set_token()
        self.reset()
        code = board_cli.token_status(self.state, out=self.out)
        self.assertEqual((code, self.out.getvalue()), (0, "token delle bacheche: presente\n"))
        os.chmod(self.path, 0o644)
        self.reset()
        code = board_cli.token_status(self.state, out=self.out)
        self.assertEqual((code, self.out.getvalue()),
                         (1, "token delle bacheche: non sicuro (mode)\n"))


class CheckTest(BoardCase):
    def setUp(self):
        super().setUp()
        self.set_token()
        self.reset()
        self.state = State(self.tmp / "stato nuovo", True)

    def check(self, **data):
        self.data.write_text(json.dumps(data))
        return board_cli.token_check(self.state, out=self.out, err=self.err)

    def test_check_prints_scopes(self):
        self.assertFalse(self.state.root.exists())
        self.assertEqual(self.check(scopes="project, repo"), 0, self.text())
        self.assertEqual(self.out.getvalue(), "scope del token: project, repo\n")
        self.assertEqual(self.err.getvalue(), "")
        self.assertTrue(self.state.root.is_dir())
        self.assertEqual(stat.S_IMODE((self.state.root / "tmp").stat().st_mode), 0o700)
        self.assertEqual(self.calls(), [["api", "--hostname", "github.com", "--include",
                                         "rate_limit"]])
        self.reset()
        self.assertEqual(self.check(), 1)
        self.assertIn("scope del token: nessuno", self.out.getvalue())
        self.assertIn("manca lo scope project", self.err.getvalue())
        self.assertIn("manca lo scope repo", self.err.getvalue())

    def test_check_requires_project_and_repo(self):
        """Decisione 2 di C4b: servono `project` e `repo`; chi manca si nomina, gli altri sono in più."""
        self.assertEqual(board_cli.REQUIRED_SCOPES, ("project", "repo"))
        self.assertEqual(self.check(scopes="project, repo"), 0, self.text())
        self.assertNotIn("in più", self.text())
        self.reset()
        self.assertEqual(self.check(scopes="project"), 1)
        self.assertIn("manca lo scope repo", self.err.getvalue())
        self.assertNotIn("manca lo scope project", self.err.getvalue())
        self.assertNotIn("in più", self.text())
        self.reset()
        self.assertEqual(self.check(scopes="repo"), 1)
        self.assertIn("scope del token: repo", self.out.getvalue())
        self.assertIn("manca lo scope project", self.err.getvalue())
        self.assertNotIn("manca lo scope repo", self.err.getvalue())
        self.reset()
        self.assertEqual(self.check(scopes="project, repo, gist"), 0, self.text())
        self.assertEqual(self.out.getvalue(), "scope del token: project, repo, gist\n"
                                              "il token ha scope in più (gist): bastano project e repo\n")
        self.assertEqual(self.err.getvalue(), "")

    def test_check_rejected_token(self):
        code = self.check(api_status={"rate_limit": {
            "status": 401, "message": "Bad credentials", "body": {"message": "Bad credentials"}}})
        self.assertEqual(code, 1)
        self.assertIn("auth", self.err.getvalue())
        self.assertIn("board token set", self.err.getvalue())

    def test_check_without_token(self):
        self.path.unlink()
        self.assertEqual(self.check(scopes="project"), 1)
        self.assertIn("assente", self.err.getvalue())
        self.assertEqual(self.calls(), [])

    def test_check_passes_token_only_in_child_env(self):
        spec = self.tmp / "spec.json"
        envlog = self.tmp / "envlog"
        spec.write_text(json.dumps({"log": str(envlog), "stdout": (
            "HTTP/2.0 200 OK\nX-Oauth-Scopes: project, repo\r\n\r\n{}")}))
        with mock.patch.dict(os.environ, {"TOLLGATE_GH": str(ENVGH),
                                          "TOLLGATE_ENVGH_SPEC": str(spec)}):
            code = board_cli.token_check(self.state, out=self.out, err=self.err)
        self.assertEqual(code, 0, self.text())
        entry = json.loads(envlog.read_text().splitlines()[0])
        self.assertEqual(entry["gh_token"], "match")
        self.assertEqual(entry["argv"][:3], ["api", "--hostname", "github.com"])
        self.assertFalse(TOKEN in json.dumps(entry["argv"]), "token in un argomento")


class RemoveTest(BoardCase):
    def remove(self, *answers, tty=True):
        return board_cli.token_remove(self.state, stdin=Tty(tty), ask=asker(*answers),
                                      out=self.out, err=self.err)

    def test_remove_needs_tty_and_confirm(self):
        self.set_token()
        self.reset()
        self.assertEqual(self.remove(AssertionError("ask chiamato"), tty=False), 1)
        # Il rifiuto va sullo stderr, come quelli di `set`.
        self.assertIn("serve un terminale", self.err.getvalue())
        self.assertEqual(self.out.getvalue(), "")
        self.assertTrue(self.path.exists())
        # Decisione 20 di C5: la conferma è `sì` o `si` (`test_confirm_accepts_si_without_accent`).
        for answer in ("no", "", "s", "sii", "yes", EOFError()):
            with self.subTest(answer=answer):
                self.reset()
                self.assertEqual(self.remove(answer), 1)
                self.assertTrue(self.path.exists())
        self.reset()
        self.assertEqual(self.remove("sì"), 0)
        self.assertFalse(self.path.exists())
        self.assertIn("cancellato", self.out.getvalue())
        self.reset()
        self.assertEqual(self.remove("sì"), 0)
        self.assertIn("assente", self.out.getvalue())


class OutputsTest(BoardCase):
    def test_outputs_never_contain_token(self):
        self.set_token()
        board_cli.token_status(self.state, out=self.out)
        self.data.write_text(json.dumps({"scopes": "project, repo"}))
        board_cli.token_check(self.state, out=self.out, err=self.err)
        self.data.write_text(json.dumps({"api_status": {"rate_limit": {
            "status": 401, "message": f"Bad credentials {TOKEN}", "body": {}}}}))
        board_cli.token_check(self.state, out=self.out, err=self.err)
        self.set_token(TOKEN + " x")
        self.set_token(TOKEN, tty=False)
        os.chmod(self.path, 0o644)
        board_cli.token_status(self.state, out=self.out)
        board_cli.token_check(self.state, out=self.out, err=self.err)
        os.chmod(self.path, 0o600)
        board_cli.token_remove(self.state, stdin=Tty(True), ask=asker("sì"), out=self.out)
        self.assertFalse(TOKEN in self.text(), "il token è comparso in un'uscita")


class CliWiringTest(BoardCase):
    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "stdout", out), mock.patch.object(sys, "stderr", err), \
                mock.patch.object(sys, "stdin", Tty(False)):
            code = cli.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_board_commands_dispatch_without_db(self):
        self.assertEqual(self.run_main("board", "token", "status"),
                         (1, "token delle bacheche: assente\n", ""))
        code, _, err = self.run_main("board", "token", "set")
        self.assertEqual(code, 1)
        self.assertIn("serve un terminale", err)
        code, out, err = self.run_main("board", "token", "remove")
        self.assertEqual(code, 1)
        self.assertIn("serve un terminale", err)
        self.assertEqual(out, "")
        self.assertEqual(self.run_main("board", "token", "check")[0], 1)
        self.assertFalse(self.state.db_path.exists())

    def test_board_needs_subcommand(self):
        for argv in (["board"], ["board", "token"]):
            with self.subTest(argv=argv), mock.patch.object(sys, "stderr", io.StringIO()):
                with self.assertRaises(SystemExit):
                    cli.main(argv)

    def test_program_status_from_a_process(self):
        r = subprocess.run([sys.executable, "-B", str(BIN / "tollgate"), "board", "token",
                            "status"], capture_output=True, text=True, env=dict(os.environ),
                           stdin=subprocess.DEVNULL, timeout=60)
        self.assertEqual((r.returncode, r.stdout), (1, "token delle bacheche: assente\n"),
                         r.stderr)
        self.assertFalse(self.state.db_path.exists())


REPO_KEY = "github.com/prova/flow"
CFG = config.load_config_text('schema_version = 1\n[gate]\nmode = "detect"\n')
OUTSIDE = "bacheche: la cartella corrente non è in un repo con il remote origin\n"


def _issue(number):
    return {"number": number, "id": 9000 + number, "node_id": f"I_{9000 + number}", "title": f"issue {number}",
            "body": "", "state": "open", "user": {"login": "prova"}, "assignees": [], "sub_issues": [],
            "blocked_by": [], "comments": []}


class QueueCommandsTest(BoardCase):
    """`board sync|retry|status` (Task 9) e il blocco `auth` tolto dai comandi del token (D16)."""

    run_main = CliWiringTest.run_main

    def setUp(self):
        super().setUp()
        for name in (*ghcli.TOKEN_ENV_DROP, ghcli.RETRY_DELAYS_ENV, ghdrain.KICK_ENV):
            os.environ.pop(name, None)
        sleep = mock.patch.object(ghops, "_sleep", lambda s: None)
        sleep.start()
        self.addCleanup(sleep.stop)
        # D6 di C5: `board sync` dal comando guarda il repo della cartella corrente; la cartella della suite ha
        # `origin` nella CI e non sulla macchina, quindi la si fissa (una temporanea fuori da un repo), mai con
        # `os.chdir`.
        cwd = mock.patch.object(Path, "cwd", lambda: self.tmp)
        cwd.start()
        self.addCleanup(cwd.stop)
        self.data.write_text(json.dumps({
            "viewer": {"id": "U_prova", "login": "prova"}, "board_token": TOKEN, "board_scopes": "project",
            "agent_scopes": "repo, read:org, gist", "open_issues": [_issue(7), _issue(8), _issue(99)],
            "projects": [], "api_rate_limit": {"POST repos/prova/flow/issues/99/assignees": {"status": 422}}}))
        self.now = clock.parse(clock.fmt(clock.now() - timedelta(hours=1)))

    def open(self):
        conn = db.open_db(self.state)
        self.addCleanup(conn.close)
        return conn

    def queue(self, conn, issue, *, group=12):
        result = ghqueue.submit(conn, self.state, CFG, "assignee", REPO_KEY, group, {"issue": issue, "on": "yes"},
                                work=None, now=self.now)
        self.assertEqual(result.outcome, "queued")
        return conn.execute("SELECT id FROM gh_queue WHERE key = ?", (result.key,)).fetchone()["id"]

    def test_sync_prints_summary(self):
        self.set_token()
        conn = self.open()
        self.queue(conn, 7, group=12)
        self.queue(conn, 99, group=13)
        self.assertEqual(self.run_main("board", "sync"),
                         (0, "bacheche: 1 scritte, 1 da riprovare, 0 abbandonate, 1 in attesa\n", OUTSIDE))
        # Con il lucchetto preso da un altro svuotatore: niente, uscita 0.
        fd = os.open(self.state.root / ghdrain.LOCK_FILE, os.O_RDWR | os.O_CREAT, 0o600)
        self.addCleanup(os.close, fd)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.log.unlink()
        self.assertEqual(self.run_main("board", "sync"), (0, "bacheche: svuotamento già in corso\n", OUTSIDE))
        self.assertFalse(self.log.exists())
        fcntl.flock(fd, fcntl.LOCK_UN)
        # Un blocco che resta (`force` riprova la voce rifiutata, niente riesce): la riga in più dice il rimedio,
        # uscita 1.
        ghqueue.set_block(conn, "auth_agent", until=None, strikes=1)
        code, out, err = self.run_main("board", "sync")
        self.assertEqual((code, out), (1, "bacheche: 0 scritte, 1 da riprovare, 0 abbandonate, 1 in attesa\n"))
        self.assertEqual(err, OUTSIDE + "bacheche: coda ferma: gh non autenticato: gh auth login\n")
        # Senza token: la riga del token, uscita 1, nessuna chiamata.
        self.path.unlink()
        self.log.unlink()
        self.assertEqual(self.run_main("board", "sync"), (1, "", "token delle bacheche: assente\n"))
        self.assertFalse(self.log.exists())

    def test_sync_dispatch_passes_cwd(self):
        """D6 di C5: `cli.py` passa a `board sync` la cartella corrente."""
        calls = []
        with mock.patch.object(board_cli, "sync", lambda state, cwd, *, out, err: calls.append(cwd) or 0):
            self.assertEqual(self.run_main("board", "sync"), (0, "", ""))
        self.assertEqual(calls, [self.tmp])

    def test_board_sync_outside_repo(self):
        # Fuori da un repo: solo lo svuotamento, come prima di C5, con la sola riga del perché su `err`; le fette non
        # si toccano.
        self.set_token()
        conn = self.open()
        self.queue(conn, 7, group=12)
        self.reset()
        with mock.patch.object(slicing, "advance", side_effect=AssertionError("advance chiamata")) as advance:
            code = board_cli.sync(self.state, self.tmp, out=self.out, err=self.err)
        self.assertEqual((code, self.out.getvalue(), self.err.getvalue()),
                         (0, "bacheche: 1 scritte, 0 da riprovare, 0 abbandonate, 0 in attesa\n", OUTSIDE))
        self.assertEqual(advance.call_count, 0)
        # Senza cartella (le chiamate di prima di C5): nemmeno la riga.
        self.queue(conn, 8, group=13)
        self.reset()
        self.assertEqual(board_cli.sync(self.state, out=self.out, err=self.err), 0)
        self.assertEqual((self.out.getvalue(), self.err.getvalue()),
                         ("bacheche: 1 scritte, 0 da riprovare, 0 abbandonate, 0 in attesa\n", ""))

    def test_retry_and_status_json(self):
        self.set_token()
        conn = self.open()
        ident = self.queue(conn, 7)
        other = self.queue(conn, 8, group=13)
        self.assertTrue(ghqueue.abandon(conn, ident, now=self.now))
        self.assertTrue(ghqueue.abandon(conn, other, now=self.now))
        code, out, _ = self.run_main("board", "status", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), ghqueue.summary(conn, now=clock.now(), token="present"))
        self.assertEqual(json.loads(out)["abandoned"], 2)
        # Decisione 24: gli avvisi hanno i loro contatori, e `--json` resta uguale a `summary`.
        self.assertEqual(json.loads(out)["notify"], {"pending": 0, "abandoned": 0})
        program = paths.program_command(db.BIN_PATH)
        machine = boards.machine_id(conn)
        self.assertEqual(self.run_main("board", "status"), (0, (
            "bacheche: coda attiva\n"
            "voci in attesa: 0 (da mandare adesso: 0)\n"
            f"voci abbandonate: 2: per rimetterle in attesa {program} board retry\n"
            "ultima scritta: nessuna\n"
            f"questa macchina: {machine}\n"
            "avvisi Telegram: spenti (manca la chiave del bot)\n"), ""))
        self.assertEqual(self.run_main("board", "retry", "--id", str(ident)),
                         (0, "bacheche: 1 voce rimessa in attesa\n", ""))
        self.assertEqual(conn.execute("SELECT state, attempts FROM gh_queue WHERE id = ?", (ident,)).fetchone()[:],
                         ("pending", 0))
        code, out, _ = self.run_main("board", "retry", "--id", str(ident))
        self.assertEqual((code, out), (1, f"bacheche: la voce {ident} non è abbandonata né chiusa per un repo di "
                                          f"altri, o non esiste\n"))
        self.assertEqual(self.run_main("board", "retry"), (0, "bacheche: 1 voce rimessa in attesa\n", ""))
        status = json.loads(self.run_main("board", "status", "--json")[1])
        self.assertEqual((status["state"], status["pending"], status["abandoned"]), ("on", 2, 0))
        self.path.unlink()
        self.assertEqual(json.loads(self.run_main("board", "status", "--json")[1])["reason"], "no_token")

    def test_retry_reopens_foreign(self):
        # C4b, decisione 18 (D5): `board retry` toglie il segno dei repo di altri e riapre le loro voci chiuse senza
        # invio; `board status` li dice, con i doppioni della bacheca principale.
        self.set_token()
        conn = self.open()
        altro = "github.com/altro/flow"
        idents = []
        for issue in (7, 8):
            result = ghqueue.submit(conn, self.state, CFG, "assignee", altro, issue, {"issue": issue, "on": "yes"},
                                    work=None, now=self.now)
            ident = conn.execute("SELECT id FROM gh_queue WHERE key = ?", (result.key,)).fetchone()["id"]
            self.assertTrue(ghqueue.mark_done(conn, ident, 1, ghqueue.FOREIGN_RESULT, now=self.now))
            idents.append(ident)
        ghqueue.set_foreign(conn, altro, now=self.now)
        card = ghqueue.submit(conn, self.state, CFG, "repo_card", REPO_KEY, None,
                              {"main": "tollgate", "repo": "flow", "phase": "", "last": "2026-11-30 14:00",
                               "tick": 3}, work=None, now=self.now)
        card_id = conn.execute("SELECT id FROM gh_queue WHERE key = ?", (card.key,)).fetchone()["id"]
        ghqueue.mark_done(conn, card_id, 1, {"id": "PVTI_x", "written": [], "duplicates": 1, "duplicate_cards": 2},
                          now=self.now)
        program = paths.program_command(db.BIN_PATH)
        code, out, _ = self.run_main("board", "status")
        self.assertEqual(code, 0)
        self.assertIn(f"bacheche: {altro}: repo di un altro account, niente scritte: se adesso è tuo "
                      f"{program} board retry\n", out)
        self.assertIn("bacheche: 1 Project «tollgate» in più (doppioni, da cancellare a mano: tollgate usa quello "
                      "col numero più basso)\n", out)
        self.assertIn(f"bacheche: {REPO_KEY}: 2 schede del repo in più sulla bacheca «tollgate» (doppioni, da "
                      f"cancellare a mano)\n", out)
        # `--json` resta uguale a `ghqueue.summary`.
        self.assertEqual(json.loads(self.run_main("board", "status", "--json")[1]),
                         ghqueue.summary(conn, now=clock.now(), token="present"))
        # Con `--id` solo quella voce; il segno resta.
        self.assertEqual(self.run_main("board", "retry", "--id", str(idents[0])),
                         (0, "bacheche: 1 voce rimessa in attesa\n", ""))
        self.assertEqual(ghqueue.foreign(conn), [altro])
        self.assertEqual(self.run_main("board", "retry"), (0, "bacheche: 1 voce rimessa in attesa\n", ""))
        self.assertEqual([conn.execute("SELECT state FROM gh_queue WHERE id = ?", (i,)).fetchone()[0]
                          for i in idents], ["pending", "pending"])
        self.assertEqual(ghqueue.foreign(conn), [])
        self.assertNotIn("altro account", self.run_main("board", "status")[1])
        self.assertEqual(conn.execute("SELECT state FROM gh_queue WHERE id = ?", (card_id,)).fetchone()[0], "done")

    def test_status_one_line_for_duplicate_boards(self):
        # m7: i Project «tollgate» in più sono dell'account: una riga sola, con il conto più alto.
        self.set_token()
        conn = self.open()
        for repo, (boards_more, cards_more) in (("github.com/prova/uno", (1, 0)), ("github.com/prova/due", (3, 1))):
            card = ghqueue.submit(conn, self.state, CFG, "repo_card", repo, None,
                                  {"main": "tollgate", "repo": repo.rsplit("/", 1)[1], "phase": "",
                                   "last": "2026-11-30 14:00", "tick": 3}, work=None, now=self.now)
            ident = conn.execute("SELECT id FROM gh_queue WHERE key = ?", (card.key,)).fetchone()["id"]
            ghqueue.mark_done(conn, ident, 1, {"id": "PVTI_x", "written": [], "duplicates": boards_more,
                                               "duplicate_cards": cards_more}, now=self.now)
        out = self.run_main("board", "status")[1]
        lines = [line for line in out.splitlines() if "Project «tollgate» in più" in line]
        self.assertEqual(lines, ["bacheche: 3 Project «tollgate» in più (doppioni, da cancellare a mano: tollgate usa "
                                 "quello col numero più basso)"])
        # minore 33 della revisione finale: una sola scheda in più, al singolare.
        self.assertIn("bacheche: github.com/prova/due: 1 scheda del repo in più sulla bacheca «tollgate» "
                      "(doppioni, da cancellare a mano)\n", out)
        self.assertNotIn("1 schede", out)

    def test_status_plain_words(self):
        # m7: parole semplici, il blocco come nelle righe di `board sync`; niente `on`, `blocked`, `rate_limit`.
        program = paths.program_command(db.BIN_PATH)
        self.set_token()
        conn = self.open()
        self.queue(conn, 7)
        until = clock.now() + timedelta(hours=1)
        cases = [
            ("auth", f"bacheche: coda ferma: token rifiutato: {program} board token set"),
            ("auth_agent", "bacheche: coda ferma: gh non autenticato: gh auth login"),
            ("rate_limit", f"bacheche: limite di frequenza di GitHub, coda ferma fino a {clock.fmt(until)}"),
            (None, "bacheche: coda spenta: token delle bacheche assente"),
        ]
        for reason, head in cases:
            with self.subTest(reason=reason):
                if reason is None:
                    ghqueue.clear_block(conn)
                    self.path.unlink()
                else:
                    ghqueue.set_block(conn, reason, until=until if reason == "rate_limit" else None, strikes=1)
                code, out, _ = self.run_main("board", "status")
                self.assertEqual(code, 0)
                self.assertEqual(out.splitlines()[:2], [head, "voci in attesa: 1"])
                for word in ("coda on", "blocked", "rate_limit", "no_token", "auth_agent"):
                    self.assertNotIn(word, out)
        self.set_token()
        os.chmod(self.path, 0o644)
        self.assertEqual(self.run_main("board", "status")[1].splitlines()[0],
                         f"bacheche: coda spenta: token delle bacheche non sicuro: {program} board token status")

    def test_clear_block_warning_on_stderr(self):
        # m9: l'avviso va sullo stderr, la riga del token sullo stdout.
        conn = self.open()
        conn.close()
        self.state.db_path.write_bytes(b"non sono un database" * 10)
        self.assertEqual(self.set_token(), 0)
        self.assertIn("token delle bacheche salvato", self.out.getvalue())
        self.assertNotIn("blocco della coda", self.out.getvalue())
        self.assertIn("avviso: blocco della coda non tolto", self.err.getvalue())
        self.reset()
        err = io.StringIO()
        self.assertEqual(board_cli.token_remove(self.state, stdin=Tty(True), ask=asker("sì"), out=self.out,
                                                err=err), 0)
        self.assertIn("avviso: blocco della coda non tolto", err.getvalue())
        self.assertNotIn("blocco della coda", self.out.getvalue())

    def test_token_set_and_remove_clear_block(self):
        # Senza DB: nessun `tollgate.db` nasce.
        self.assertEqual(self.set_token(), 0, self.text())
        self.assertFalse(self.state.db_path.exists())
        conn = self.open()
        for remove in (False, True):
            with self.subTest(remove=remove):
                ghqueue.set_block(conn, "auth", until=None, strikes=1)
                self.reset()
                if remove:
                    code = board_cli.token_remove(self.state, stdin=Tty(True), ask=asker("sì"), out=self.out)
                else:
                    code = self.set_token()
                self.assertEqual(code, 0, self.text())
                self.assertIsNone(ghqueue.block(conn))
        # `auth_agent` e `rate_limit` restano: non dipendono dal token.
        for reason, until in (("auth_agent", None), ("rate_limit", self.now + timedelta(hours=2))):
            with self.subTest(reason=reason):
                ghqueue.set_block(conn, reason, until=until, strikes=1)
                self.assertEqual(self.set_token(), 0)
                self.assertEqual(ghqueue.block(conn)["reason"], reason)
        conn.close()
        # Un DB allo schema 7 con il blocco in `meta` resta allo schema 7: la connessione non migra.
        old = State(self.tmp / "stato vecchio", True)
        old.root.mkdir()
        with mock.patch.object(db, "MIGRATIONS", [m for m in db.MIGRATIONS if m[0] <= 7]):
            seven = db.open_db(old)
        try:
            ghqueue.set_block(seven, "auth", until=None, strikes=1)
        finally:
            seven.close()
        self.state = old
        self.assertEqual(self.set_token(), 0, self.text())
        raw = sqlite3.connect(old.db_path)
        try:
            self.assertEqual(raw.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()[0], "7")
            self.assertIsNone(raw.execute("SELECT value FROM meta WHERE key = ?", (ghqueue.BLOCK_KEY,)).fetchone())
            self.assertIsNone(raw.execute("SELECT 1 FROM sqlite_master WHERE name = 'gh_queue'").fetchone())
        finally:
            raw.close()
        # Un file vuoto (nessuna tabella `meta`) non è un errore.
        empty = State(self.tmp / "stato vuoto", True)
        empty.root.mkdir()
        empty.db_path.write_bytes(b"")
        self.state = empty
        self.reset()
        self.assertEqual(self.set_token(), 0, self.text())
        self.assertNotIn("blocco della coda", self.text())
        self.assertEqual(empty.db_path.read_bytes(), b"")


def bot_key() -> str:
    """La chiave del bot dei test, costruita a pezzi: mai una forma di chiave come letterale."""
    return "123456" + ":" + "A" * 34


CHAT = "424242"


class TelegramCase(BoardCase):
    """`board telegram set|chat|status|remove` (C4b, decisione 27): i due file solo nelle
    variabili di test, in una cartella temporanea. Sotto `no_network()` (vincoli globali): anche
    se mancassero il modo di test o il finto, `telegram.call` non raggiungerebbe la rete."""

    def setUp(self):
        super().setUp()
        self.enterContext(no_network())
        self.key_path = self.tmp / "conf" / boardtoken.TG_BOT.name
        self.chat_path = self.tmp / "conf" / boardtoken.TG_CHAT.name
        env = mock.patch.dict(os.environ, {boardtoken.TG_BOT.env: str(self.key_path),
                                           boardtoken.TG_CHAT.env: str(self.chat_path)})
        env.start()
        self.addCleanup(env.stop)

    def set_key(self, value=None, *, tty=True):
        return board_cli.telegram_set(self.state, stdin=Tty(tty),
                                      ask=asker(bot_key() if value is None else value),
                                      out=self.out, err=self.err)

    def put_chat(self, value=CHAT):
        boardtoken.write(self.state, value, boardtoken.TG_CHAT)

    def remove(self, *answers, tty=True):
        return board_cli.telegram_remove(self.state, stdin=Tty(tty), ask=asker(*answers),
                                         out=self.out, err=self.err)

    def status(self):
        self.reset()
        code = board_cli.telegram_status(self.state, out=self.out)
        return code, self.out.getvalue()


class TelegramTest(TelegramCase):
    def test_telegram_set_needs_tty(self):
        code = self.set_key(AssertionError("ask chiamato"), tty=False)
        self.assertEqual(code, 1)
        self.assertIn("serve un terminale", self.err.getvalue())
        self.assertIn("board telegram set", self.err.getvalue())
        self.assertNotIn("board token", self.err.getvalue())
        self.assertEqual(self.out.getvalue(), "")
        self.assertFalse(self.key_path.exists())
        # D12: `_no_tty` prende il comando intero, anche per il token
        self.reset()
        self.assertEqual(self.set_token(tty=False), 1)
        self.assertIn("board token set", self.err.getvalue())

    def test_telegram_set_writes_file(self):
        self.assertEqual(self.set_key(), 0, self.text())
        self.assertTrue(self.key_path.read_text() == bot_key(), "contenuto diverso")
        self.assertEqual(stat.S_IMODE(self.key_path.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.key_path.parent.stat().st_mode), 0o700)
        self.assertIn("chiave del bot salvata", self.out.getvalue())
        self.assertFalse(self.chat_path.exists())
        self.assertFalse(self.path.exists(), "toccato il file del token")
        self.assertFalse(self.state.db_path.exists())
        for value, needle in (("", "vuota"), ("123456" + ":" + "A" * 249, "255"),
                              ("ab" + bot_key(), "forma"), (bot_key() + "/x", "forma"),
                              (bot_key() + " ", "forma")):
            with self.subTest(needle=needle, size=len(value)):
                self.reset()
                self.assertEqual(self.set_key(value), 1)
                self.assertIn(needle, self.err.getvalue())
                self.assertFalse(value and value in self.text(), "valore in un'uscita")
                self.assertTrue(self.key_path.read_text() == bot_key(), "chiave sovrascritta")
        for exc in (EOFError(), KeyboardInterrupt()):
            with self.subTest(exc=type(exc).__name__):
                self.reset()
                self.assertEqual(self.set_key(exc), 1)
                self.assertIn("non salvata", self.err.getvalue())
        os.environ.pop(boardtoken.TG_BOT.env)
        self.reset()
        self.assertEqual(self.set_key(), 1)
        self.assertIn("rifiuto", self.err.getvalue())
        self.assertFalse(self.state.db_path.exists())

    def test_telegram_status_lines(self):
        program = paths.program_command(db.BIN_PATH)
        self.assertEqual(self.status(), (1, "avvisi Telegram: spenti (manca la chiave del bot)\n"))
        self.put_chat()
        self.assertEqual(self.status(), (1, "avvisi Telegram: spenti (manca la chiave del bot)\n"))
        self.chat_path.unlink()
        self.assertEqual(self.set_key(), 0)
        self.assertEqual(self.status(), (1, "avvisi Telegram: spenti (manca la chat): "
                                            f"{program} board telegram chat\n"))
        self.put_chat()
        # Senza il token delle bacheche nessun avviso parte (minore M4 del Task 11): una riga con il rimedio.
        self.assertEqual(self.status(), (1, "avvisi Telegram: spenti (manca il token delle bacheche): "
                                            f"{program} board token set\n"))
        self.assertEqual(self.set_token(), 0)
        os.chmod(self.path, 0o644)
        self.assertEqual(self.status(), (1, "avvisi Telegram: spenti (token delle bacheche non sicuro): "
                                            f"{program} board token status\n"))
        os.chmod(self.path, 0o600)
        self.assertEqual(self.status(), (0, "avvisi Telegram: attivi\n"))
        os.chmod(self.chat_path, 0o644)
        self.assertEqual(self.status(), (1, "avvisi Telegram: non sicuri (mode)\n"))
        os.chmod(self.chat_path, 0o600)
        self.key_path.unlink()
        self.key_path.symlink_to(self.chat_path)
        self.assertEqual(self.status(), (1, "avvisi Telegram: non sicuri (symlink)\n"))
        self.key_path.unlink()
        self.assertEqual(self.status(), (1, "avvisi Telegram: spenti (manca la chiave del bot)\n"))
        # solo `lstat`: il contenuto non si apre
        self.assertEqual(self.set_key(), 0)

        def refuse_open(*a, **kw):
            raise AssertionError("status ha aperto un file")
        with mock.patch("builtins.open", refuse_open), mock.patch.object(os, "open", refuse_open):
            self.assertEqual(self.status(), (0, "avvisi Telegram: attivi\n"))
        self.assertFalse(self.state.db_path.exists())

    def test_telegram_remove_both(self):
        self.assertEqual(self.set_key(), 0)
        self.put_chat()
        self.reset()
        self.assertEqual(self.remove(AssertionError("ask chiamato"), tty=False), 1)
        self.assertIn("serve un terminale", self.err.getvalue())
        self.assertIn("board telegram remove", self.err.getvalue())
        self.assertEqual(self.out.getvalue(), "")
        for answer in ("no", "", "s", "sii", "yes", EOFError(), KeyboardInterrupt()):
            with self.subTest(answer=answer):
                self.reset()
                self.assertEqual(self.remove(answer), 1)
                self.assertTrue(self.key_path.exists() and self.chat_path.exists())
        self.reset()
        self.assertEqual(self.remove("sì"), 0, self.text())
        self.assertFalse(self.key_path.exists())
        self.assertFalse(self.chat_path.exists())
        self.assertIn("chiave del bot cancellata", self.out.getvalue())
        self.assertIn("chat cancellata", self.out.getvalue())
        self.reset()
        self.assertEqual(self.remove("sì"), 0)
        self.assertIn("assenti, niente da cancellare", self.out.getvalue())
        # solo la chat: si cancella lo stesso
        self.put_chat()
        self.reset()
        self.assertEqual(self.remove("sì"), 0)
        self.assertFalse(self.chat_path.exists())
        self.assertEqual(self.out.getvalue(), "chat cancellata\n")
        self.assertFalse(self.state.db_path.exists())
        # senza le due variabili: due righe di rifiuto, uscita 1, niente cancellato altrove
        self.assertEqual(self.set_key(), 0)
        os.environ.pop(boardtoken.TG_BOT.env)
        os.environ.pop(boardtoken.TG_CHAT.env)
        self.reset()
        self.assertEqual(self.remove("sì"), 1)
        refusals = self.err.getvalue().splitlines()
        self.assertEqual(len(refusals), 2, self.err.getvalue())
        self.assertTrue(all(x.startswith("rifiuto: ") for x in refusals))
        self.assertEqual(self.out.getvalue(), "")
        self.assertTrue(self.key_path.exists())

    def test_telegram_outputs_never_contain_key(self):
        key = bot_key()
        self.set_key()
        board_cli.telegram_status(self.state, out=self.out)
        self.set_key(key + " ")
        self.set_key(key + "/x")
        self.set_key(key, tty=False)
        self.put_chat()
        board_cli.telegram_status(self.state, out=self.out)
        os.chmod(self.key_path, 0o644)
        board_cli.telegram_status(self.state, out=self.out)
        os.chmod(self.key_path, 0o600)
        self.remove("sì")
        codes = []
        for argv in (["board", "telegram", "status"], ["board", "telegram", "set"],
                     ["board", "telegram", "remove"]):
            code, out, err = CliWiringTest.run_main(self, *argv)
            codes.append(code)
            self.out.write(out)
            self.err.write(err)
        self.assertEqual(codes, [1, 1, 1])
        self.assertFalse(key in self.text(), "la chiave è comparsa in un'uscita")
        self.assertFalse(key.split(":")[1] in self.text(), "parte della chiave in un'uscita")
        self.assertFalse(CHAT in self.text(), "la chat è comparsa in un'uscita")


def _update(uid, chat_id=int(CHAT), text="ciao", kind="private", **chat):
    return {"update_id": uid, "message": {"message_id": uid, "date": 1, "text": text,
                                          "chat": {"id": chat_id, "type": kind, **chat}}}


class TelegramChatTest(TelegramCase):
    """`board telegram chat` (C4b, decisione 27): l'unica chat privata di `getUpdates`, mostrata
    solo sul terminale, salvata dopo `sì`, poi il messaggio di prova. Telegram è il finto a file."""

    def setUp(self):
        super().setUp()
        self.fake = self.tmp / "telegram.json"
        env = mock.patch.dict(os.environ, {"TOLLGATE_TG_FAKE": str(self.fake)})
        env.start()
        self.addCleanup(env.stop)

    def use_fake(self, updates):
        self.fake.write_text(json.dumps({"bot": bot_key(), "updates": updates}))

    def fake_calls(self):
        return json.loads(self.fake.read_text()).get("calls", [])

    def chat(self, *answers, tty=True):
        return board_cli.telegram_chat(self.state, stdin=Tty(tty), ask=asker(*answers),
                                       out=self.out, err=self.err)

    def test_confirm_accepts_si_without_accent(self):
        """Decisione 20 di C5: `token remove`, `telegram chat` e `telegram remove` accettano anche
        `si` senza accento, in maiuscolo o minuscolo; nient'altro (vedi i rifiuti qui sopra)."""
        for answer in ("si", "SI", "Sì"):
            with self.subTest(command="token remove", answer=answer):
                self.reset()
                self.assertEqual(self.set_token(), 0, self.text())
                self.reset()
                self.assertEqual(board_cli.token_remove(self.state, stdin=Tty(True),
                                                        ask=asker(answer), out=self.out,
                                                        err=self.err), 0, self.text())
                self.assertFalse(self.path.exists())
            with self.subTest(command="telegram chat", answer=answer):
                self.reset()
                self.assertEqual(self.set_key(), 0, self.text())
                self.use_fake([_update(1, first_name="Ada")])
                self.reset()
                self.assertEqual(self.chat(answer), 0, self.text())
                self.assertTrue(self.chat_path.read_text() == CHAT, "chat salvata diversa")
            with self.subTest(command="telegram remove", answer=answer):
                self.reset()
                self.assertEqual(self.remove(answer), 0, self.text())
                self.assertFalse(self.key_path.exists())
                self.assertFalse(self.chat_path.exists())

    def test_chat_saves_and_sends_test(self):
        self.assertEqual(self.set_key(), 0)
        name = "\x1b[2J\x1b]0;titolo\x07Ada"
        last = "Lovelace\x1b[31m\r\n" + "\u202e" + "N" * 5000
        username = "ada_" + "u" * 5000
        text = "\x1b[1;1H\x08ultimo " + "T" * 5000
        self.use_fake([_update(1, text="vecchio", first_name="Ada"),
                       _update(2, text=text, first_name=name, last_name=last, username=username)])
        # un'altra risposta: non salva e non manda niente
        for answer in ("no", "", "s", "sii", "yes", EOFError(), KeyboardInterrupt()):
            with self.subTest(answer=answer):
                self.reset()
                self.assertEqual(self.chat(answer), 1)
                self.assertIn("annullato", self.out.getvalue())
                self.assertFalse(self.chat_path.exists())
                self.assertEqual([c["method"] for c in self.fake_calls()
                                  if c["method"] != "getUpdates"], [])
        self.reset()
        self.assertEqual(self.chat("sì"), 0, self.text())
        self.assertTrue(self.chat_path.read_text() == CHAT, "chat salvata diversa")
        self.assertEqual(stat.S_IMODE(self.chat_path.stat().st_mode), 0o600)
        sent = [c for c in self.fake_calls() if c["method"] == "sendMessage"]
        self.assertEqual([(c["body"], c["bot_ok"]) for c in sent],
                         [({"chat_id": int(CHAT), "text": "tollgate: avvisi attivi"}, True)])
        shown = self.text()
        lines = self.out.getvalue().splitlines()
        values = {}
        for prefix in ("chat: ", "utente: ", "ultimo messaggio: "):
            values[prefix] = next(x for x in lines if x.startswith(prefix))[len(prefix):]
        # nome, utente e ultimo messaggio, senza caratteri di controllo né di formato, al più 80
        # caratteri ciascuno
        self.assertIn("Ada Lovelace", values["chat: "])
        self.assertTrue(values["utente: "].startswith("@ada_u"), values["utente: "][:20])
        self.assertIn("ultimo T", values["ultimo messaggio: "])
        self.assertEqual({k: len(v) for k, v in values.items()},
                         {"chat: ": 80, "utente: ": 80, "ultimo messaggio: ": 80})
        self.assertNotIn("vecchio", shown)
        self.assertFalse(any(unicodedata.category(c) in ("Cc", "Cf") for c in shown if c != "\n"),
                         "carattere di controllo in un'uscita")
        self.assertIn("chat salvata", shown)
        self.assertIn("tollgate: avvisi attivi", shown)
        self.assertFalse(CHAT in shown, "l'id della chat è in un'uscita")
        self.assertFalse(bot_key() in shown, "la chiave è in un'uscita")
        # il nome non finisce in nessun file (salvo i dati del finto, scritti dal test)
        for root in (self.ts.dir, self.tmp, self.home):
            for f in root.rglob("*"):
                if f.is_file() and f != self.fake:
                    data = f.read_bytes()
                    self.assertFalse(b"NNNN" in data or b"Lovelace" in data or b"ada_u" in data,
                                     f"nome della chat in {f.name}")
        self.assertFalse((self.ts.dir / ghdrain.ERRORS_LOG).exists())
        self.assertFalse(self.state.db_path.exists())

    def test_chat_shown_without_surrogates(self):
        """Minore 25: chiunque può scrivere al bot; un surrogato solitario (categoria `Cs`, arriva da un `\\ud800` nel
        JSON) nel nome o nel messaggio non arriva al terminale, dove la codifica in UTF-8 fallirebbe."""
        self.assertEqual(board_cli._shown("Ada\ud800 Love\udfffl"), "Ada Love l")
        self.assertEqual(self.set_key(), 0)
        self.use_fake([_update(1, text="ciao\ud83d", first_name="Ada\udc00", last_name="Lovelace")])
        self.assertEqual(self.chat("sì"), 0, self.text())
        shown = self.out.getvalue()
        self.assertFalse(any(unicodedata.category(c) == "Cs" for c in shown), "surrogato in un'uscita")
        shown.encode("utf-8")

    def test_chat_send_failure_after_save(self):
        self.assertEqual(self.set_key(), 0)
        data = {"bot": bot_key(), "updates": [_update(1)], "fail": [None, 500]}
        self.fake.write_text(json.dumps(data))
        self.assertEqual(self.chat("sì"), 1)
        self.assertTrue(self.chat_path.read_text() == CHAT, "chat non salvata")
        self.assertIn("messaggio di prova non mandato", self.err.getvalue())
        self.assertIn("board telegram chat", self.err.getvalue())

    def test_chat_none_asks_to_write(self):
        self.assertEqual(self.set_key(), 0)
        for updates in ([], [_update(1, chat_id=-100123, kind="group")],
                        [{"update_id": 1,
                          "channel_post": {"chat": {"id": -1, "type": "channel"}}}]):
            with self.subTest(n=len(updates)):
                self.use_fake(updates)
                self.reset()
                self.assertEqual(self.chat(AssertionError("ask chiamato")), 1)
                err = self.err.getvalue()
                self.assertIn("scrivi un messaggio al tuo bot e rilancia", err)
                self.assertIn("altro programma", err)
                self.assertIn("crea un bot nuovo solo per tollgate", err)
                self.assertFalse(self.chat_path.exists())

    def test_chat_refuses_two_private_chats(self):
        self.assertEqual(self.set_key(), 0)
        self.use_fake([_update(1, first_name="Ada"), _update(2, chat_id=31337, first_name="Eve"),
                       _update(3, first_name="Ada")])
        self.assertEqual(self.chat(AssertionError("ask chiamato")), 1)
        err = self.err.getvalue()
        self.assertIn("al bot ha scritto anche qualcun altro", err)
        self.assertIn("crea con @BotFather un bot nuovo solo per tollgate", err)
        self.assertNotIn("Eve", self.text())
        self.assertNotIn("31337", self.text())
        self.assertFalse(self.chat_path.exists())
        self.assertEqual([c["method"] for c in self.fake_calls()], ["getUpdates"])

    def test_chat_needs_tty_and_key(self):
        self.use_fake([_update(1)])
        # senza terminale: niente chiamate
        self.assertEqual(self.chat(AssertionError("ask chiamato"), tty=False), 1)
        self.assertIn("serve un terminale", self.err.getvalue())
        self.assertIn("board telegram chat", self.err.getvalue())
        self.assertEqual(self.fake_calls(), [])
        # senza chiave del bot: il rimedio è `board telegram set`
        self.reset()
        self.assertEqual(self.chat(AssertionError("ask chiamato")), 1)
        self.assertIn("board telegram set", self.err.getvalue())
        self.assertEqual(self.fake_calls(), [])
        # chiave non sicura: come assente
        self.assertEqual(self.set_key(), 0)
        os.chmod(self.key_path, 0o644)
        self.reset()
        self.assertEqual(self.chat(AssertionError("ask chiamato")), 1)
        self.assertIn("board telegram status", self.err.getvalue())
        self.assertEqual(self.fake_calls(), [])
        os.chmod(self.key_path, 0o600)
        # Telegram che non risponde: rifiuto con la classe, senza URL né chiave
        self.fake.write_text(json.dumps({"bot": bot_key(), "updates": [], "fail": [401]}))
        self.reset()
        self.assertEqual(self.chat(AssertionError("ask chiamato")), 1)
        self.assertIn("rejected", self.err.getvalue())
        self.assertFalse("api.telegram.org" in self.text(), "un URL di Telegram è in un'uscita")
        self.assertFalse(bot_key() in self.text(), "la chiave è in un'uscita")
        # senza la variabile del file della chat: rifiuto prima di salvare
        self.use_fake([_update(1)])
        os.environ.pop(boardtoken.TG_CHAT.env)
        self.reset()
        self.assertEqual(self.chat("sì"), 1)
        self.assertIn("rifiuto", self.err.getvalue())
        self.assertEqual([c["method"] for c in self.fake_calls()], ["getUpdates"])
        self.assertFalse(self.state.db_path.exists())


class TelegramCliTest(TelegramCase):
    run_main = CliWiringTest.run_main

    def test_telegram_commands_dispatch_without_db(self):
        """D12: il ramo `telegram` di `cli._board` viene prima dell'apertura del DB."""
        self.assertEqual(self.run_main("board", "telegram", "status"),
                         (1, "avvisi Telegram: spenti (manca la chiave del bot)\n", ""))
        for sub in ("set", "remove", "chat"):
            with self.subTest(sub=sub):
                code, out, err = self.run_main("board", "telegram", sub)
                self.assertEqual((code, out), (1, ""))
                self.assertIn(f"board telegram {sub}", err)
                self.assertIn("serve un terminale", err)
        with mock.patch.object(sys, "stderr", io.StringIO()):
            with self.assertRaises(SystemExit):
                cli.main(["board", "telegram"])
        with mock.patch.object(db, "open_db", side_effect=AssertionError("DB aperto")):
            self.assertEqual(self.run_main("board", "telegram", "status")[0], 1)
        self.assertFalse(self.state.db_path.exists())
        self.assertFalse(self.key_path.exists())


class AlignCommandTest(BoardsCase):
    """`board align` e `board status` della parte 2 (C4b, decisioni 25 e 26), sul banco di `test_boards` (repo con
    l'`origin` di github.com, stato di test, token `PROVA-123`) e su `fakegh` nel processo del test."""

    def setUp(self):
        super().setUp()
        self.case = self
        self.out, self.err = io.StringIO(), io.StringIO()

    def align(self, lab):
        self.out, self.err = io.StringIO(), io.StringIO()
        return board_cli.align(lab.ts.state, lab.main, out=self.out, err=self.err)

    def issue_on_github(self, data, **values):
        value = json.loads(data.read_text())
        value["open_issues"][0].update(values)
        data.write_text(json.dumps(value))

    def names(self, log):
        return self.case.gh_names(log)

    def test_board_align_aligns_same_command(self):
        lab = self.case.lab()
        data, log = self.case.fake_github()
        self.case.refresh(lab)                      # la scheda in coda, `pending`
        self.issue_on_github(data, state="closed")
        self.assertEqual(self.align(lab), 0, self.out.getvalue() + self.err.getvalue())
        from tests.test_boards import card_then_align
        sets, read = card_then_align(log, data)
        self.assertTrue(sets)
        self.assertLess(max(sets), read)
        self.assertIn("bacheche: #7: issue_closed, da guardare", self.out.getvalue())
        self.assertEqual(boards.reported(lab.conn), {lab.work: ["issue_closed"]})
        # `board align` non rivendica: il lavoro non è segnato come rivendicato, e l'id di questa macchina sta nel
        # payload solo per il confronto con `Macchina` (minore 60 della revisione finale).
        self.assertEqual(json.loads(lab.conn.execute(
            "SELECT payload FROM gh_queue WHERE kind = 'align'").fetchone()[0])["machine"], boards.machine_id(lab.conn))
        self.assertNotIn(str(lab.work), boards._meta(lab.conn, boards.CLAIMED_KEY) or {})

    def test_board_align_twice_rereads(self):
        lab = self.case.lab()
        data, log = self.case.fake_github()
        self.case.refresh(lab)
        self.assertEqual(self.align(lab), 0, self.out.getvalue() + self.err.getvalue())
        self.assertIn("bacheche: allineamento: nessuna differenza (1 lavori)", self.out.getvalue())
        # La scheda tolta a mano su GitHub, nessun evento locale: il secondo comando rilegge lo stesso.
        value = json.loads(data.read_text())
        board = next(p for p in value["projects"] if p["title"] == "flow · tollgate")
        board["items"] = []
        data.write_text(json.dumps(value))
        log.unlink()
        self.assertEqual(self.align(lab), 0, self.out.getvalue() + self.err.getvalue())
        self.assertIn("BoardItems", self.names(log))
        self.assertIn("bacheche: #7: card_missing, sistemata", self.out.getvalue())
        # Sistemata nello stesso comando: la scheda c'è di nuovo.
        board = next(p for p in json.loads(data.read_text())["projects"] if p["title"] == "flow · tollgate")
        self.assertEqual(len(board["items"]), 1)
        self.assertEqual(boards.reported(lab.conn), {})

    def test_board_align_reports_held(self):
        lab = self.case.lab()
        data, log = self.case.fake_github()
        value = json.loads(data.read_text())
        value["api_rate_limit"] = {"POST graphql SetField": {"status": 422}}
        data.write_text(json.dumps(value))
        self.case.refresh(lab)
        self.assertEqual(self.align(lab), 1)
        self.assertIn("bacheche: allineamento non fatto per 1 lavori: una scrittura della scheda è ferma "
                      f"({paths.program_command(db.BIN_PATH)} board status)", self.out.getvalue())
        # L'allineamento non è partito: trattenuto, senza tentativi (la lettura di `BoardItems` nel registro è quella
        # della scheda del repo, per `Fette`).
        row = lab.conn.execute("SELECT state, attempts FROM gh_queue WHERE kind = 'align'").fetchone()
        self.assertEqual(tuple(row), ("pending", 0))

    def test_board_align_lock_busy(self):
        lab = self.case.lab()
        data, log = self.case.fake_github()
        self.case.refresh(lab)
        fd = os.open(lab.ts.state.root / ghdrain.LOCK_FILE, os.O_RDWR | os.O_CREAT, 0o600)
        self.addCleanup(os.close, fd)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.assertEqual(self.align(lab), 1)
        self.assertEqual(self.out.getvalue(), "bacheche: svuotamento già in corso: le differenze arrivano con quello; "
                                              f"rilancia {paths.program_command(db.BIN_PATH)} board align fra poco\n")
        self.assertEqual(self.names(log), [])
        # La voce resta in coda per lo svuotamento in corso.
        self.assertEqual(lab.conn.execute("SELECT state FROM gh_queue WHERE kind = 'align'").fetchone()[0], "pending")

    def test_board_align_without_token(self):
        lab = self.case.lab()
        os.environ.pop(boardtoken.TOKEN_ENV)
        self.assertEqual(self.align(lab), 1)
        self.assertIn("token delle bacheche", self.err.getvalue())
        self.assertIsNone(lab.conn.execute("SELECT 1 FROM gh_queue WHERE kind = 'align'").fetchone())

    def test_status_shows_machine_telegram_differences(self):
        from tests.helpers import telegram_files
        lab = self.case.lab()
        telegram_files(self)
        boards._set_meta(lab.conn, boards.REPORTED_KEY, {str(lab.work): ["issue_closed", "duplicate_board"]})
        out = io.StringIO()
        self.assertEqual(board_cli.status(lab.ts.state, as_json=False, out=out), 0)
        text = out.getvalue()
        machine = boards.machine_id(lab.conn)
        self.assertRegex(machine, r"\A[0-9a-f]{8}\Z")
        self.assertIn(f"questa macchina: {machine}\n", text)
        self.assertIn("avvisi Telegram: attivi\n", text)
        self.assertIn("bacheche: #7: issue_closed, da guardare\n", text)
        self.assertIn("bacheche: #7: duplicate_board, da guardare\n", text)
        # Le `notify` abbandonate per un fallimento vero.
        key = ghqueue.item_key("notify", "github.com/prova/flow", 7, {"issue": 7})
        ghqueue._enqueue(lab.conn, "notify", "github.com/prova/flow", 7, {"issue": 7, "reason": "user", "episode": 1},
                         work=lab.work, upsert="replace", key=key, now=lab.now)
        ident = lab.conn.execute("SELECT id FROM gh_queue WHERE key = ?", (key,)).fetchone()[0]
        ghqueue.abandon(lab.conn, ident, now=lab.now)
        out = io.StringIO()
        board_cli.status(lab.ts.state, as_json=False, out=out)
        self.assertIn(f"avvisi Telegram non mandati: 1: {paths.program_command(db.BIN_PATH)} board telegram status\n",
                      out.getvalue())
        # `--json` resta uguale a `ghqueue.summary`.
        out = io.StringIO()
        board_cli.status(lab.ts.state, as_json=True, out=out)
        self.assertEqual(json.loads(out.getvalue()), ghqueue.summary(lab.conn, now=clock.now(), token="present"))

    def plan_three(self, lab):
        row = phases.get_work(lab.conn, lab.work)
        result = slicing.plan_slices(lab.conn, lab.ts.state, CFG, row, spec_path="docs/spec.md",
                                     entries=[SliceEntry(k, f"Fetta {k}", None) for k in range(1, 4)], now=lab.now)
        self.assertEqual(result.outcome, "queued")

    def sync(self, lab):
        self.out, self.err = io.StringIO(), io.StringIO()
        return board_cli.sync(lab.ts.state, lab.main, out=self.out, err=self.err)

    def test_board_sync_creates_and_links_in_one_run(self):
        # Decisione 6 e D5: un solo `board sync` dal repo crea S1..S3 (primo svuotamento, `force`), poi `advance`
        # mette in coda collegamenti e dipendenze e il secondo svuotamento (senza `force`) li manda; il terzo
        # `advance` non ha più niente e il ciclo finisce. Una sola riga di riepilogo, con i conti sommati.
        lab = self.case.lab()
        data, log = self.case.fake_github()
        self.plan_three(lab)
        forces, real = [], ghdrain.drain

        def drain(state, **kw):
            forces.append(kw["force"])
            return real(state, **kw)
        with mock.patch.object(ghdrain, "drain", drain):
            self.assertEqual(self.sync(lab), 0, self.out.getvalue() + self.err.getvalue())
        self.assertEqual(forces, [True, False])
        self.assertEqual((self.out.getvalue(), self.err.getvalue()),
                         ("bacheche: 7 scritte, 0 da riprovare, 0 abbandonate, 0 in attesa\n", ""))
        github = json.loads(data.read_text())["open_issues"]
        mother = next(r for r in github if r["number"] == 7)
        slices = sorted((r for r in github if r["number"] != 7), key=lambda r: r["number"])
        self.assertEqual([r["title"] for r in slices], [f"Fetta {k} (fetta {k}/3)" for k in range(1, 4)])
        self.assertEqual(mother["sub_issues"], [r["id"] for r in slices])
        # La catena senza annotazioni: 3 dopo 2 (la fetta 1 implicita non si scrive).
        self.assertEqual([r["blocked_by"] for r in slices], [[], [], [slices[1]["id"]]])
        plan = json.loads(lab.conn.execute("SELECT value FROM meta WHERE key = ?",
                                           (f"{slicing.PLAN_PREFIX}{lab.work}",)).fetchone()[0])
        self.assertTrue(plan["complete"])
        self.assertEqual(plan["issues"], {str(k): r["number"] for k, r in enumerate(slices, start=1)})

    def test_board_sync_loop_stops(self):
        # D5: al più tre svuotamenti; il ciclo si ferma quando `advance` non mette più niente in coda, al primo
        # `locked` (uscita 0) o al primo blocco (uscita 1 con la riga del blocco); un errore di `advance` è una riga
        # d'avviso.
        lab = self.case.lab()
        self.case.fake_github()
        done = ghdrain.DrainResult(1, 0, 0, 0, None, None)
        cases = [
            ("tre al più", [done] * 4, [1, 1, 1, 1], 0, [True, False, False], 3, ""),
            ("niente di nuovo", [done] * 4, [0, 0], 0, [True], 1, ""),
            ("locked dopo", [done, ghdrain.DrainResult(0, 0, 0, 0, None, None, locked=True)], [0, 1], 0,
             [True, False], 1, ""),
            ("bloccato", [ghdrain.DrainResult(0, 1, 0, 0, "auth_agent", None)], [0, 1], 1, [True], 0,
             "bacheche: coda ferma: gh non autenticato: gh auth login\n"),
        ]
        for label, results, queued, code, forces, written, err in cases:
            with self.subTest(case=label):
                seen, left, counts = [], list(results), list(queued)

                def drain(state, **kw):
                    seen.append(kw["force"])
                    return left.pop(0)
                with mock.patch.object(ghdrain, "drain", drain), \
                        mock.patch.object(slicing, "advance", lambda *a, **kw: counts.pop(0)):
                    self.assertEqual(self.sync(lab), code)
                self.assertEqual(seen, forces)
                self.assertIn(f"bacheche: {written} scritte", self.out.getvalue())
                self.assertEqual(self.out.getvalue().count("bacheche: "), 2 if label == "locked dopo" else 1)
                self.assertEqual(self.err.getvalue(), err)
        with mock.patch.object(ghdrain, "drain", lambda state, **kw: done), \
                mock.patch.object(slicing, "advance", side_effect=db.DbError("il campo meta.slice_plan:1 guasto")):
            self.assertEqual(self.sync(lab), 0)
        self.assertEqual(self.err.getvalue(), "bacheche: fette non avanzate: il campo meta.slice_plan:1 guasto\n" * 2)

    def test_align_dispatch(self):
        """D12: `board align` nel ramo di `cli._board`, con la cartella corrente."""
        calls = []
        ts = TempState()
        self.addCleanup(ts.cleanup)
        with mock.patch.dict(os.environ, {"TOLLGATE_STATE": str(ts.dir)}), \
                mock.patch.object(board_cli, "align", lambda state, cwd, *, out, err: calls.append(cwd) or 0):
            self.assertEqual(cli.main(["board", "align"]), 0)
        self.assertEqual(calls, [Path.cwd()])


if __name__ == "__main__":
    unittest.main()
