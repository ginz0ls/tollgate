"""`board token set|status|check|remove` (C4a, decisione 4). Cartella personale temporanea,
stato di test e `TOLLGATE_BOARD_TOKEN_FILE` in ogni test: nessuno arriva al file vero."""
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import BIN, ROOT, TempState
from tollgate_core import board_cli, boardtoken, cli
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
        self.assertEqual(self.check(scopes="project"), 0, self.text())
        self.assertEqual(self.out.getvalue(), "scope del token: project\n")
        self.assertTrue(self.state.root.is_dir())
        self.assertEqual(stat.S_IMODE((self.state.root / "tmp").stat().st_mode), 0o700)
        self.assertEqual(self.calls(), [["api", "--hostname", "github.com", "--include",
                                         "rate_limit"]])
        self.reset()
        self.assertEqual(self.check(scopes="project, repo"), 0, self.text())
        self.assertEqual(self.out.getvalue(), "scope del token: project, repo\n"
                                              "il token ha scope in più (repo): basta project\n")
        self.reset()
        self.assertEqual(self.check(scopes="repo"), 1)
        self.assertIn("scope del token: repo", self.out.getvalue())
        self.assertIn("manca lo scope project", self.err.getvalue())
        self.reset()
        self.assertEqual(self.check(), 1)
        self.assertIn("manca lo scope project", self.err.getvalue())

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
            "HTTP/2.0 200 OK\nX-Oauth-Scopes: project\r\n\r\n{}")}))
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
                                      out=self.out)

    def test_remove_needs_tty_and_confirm(self):
        self.set_token()
        self.assertEqual(self.remove(AssertionError("ask chiamato"), tty=False), 1)
        self.assertIn("serve un terminale", self.out.getvalue())
        self.assertTrue(self.path.exists())
        for answer in ("no", "", EOFError()):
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
        code, out, _ = self.run_main("board", "token", "remove")
        self.assertEqual(code, 1)
        self.assertIn("serve un terminale", out)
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


if __name__ == "__main__":
    unittest.main()
