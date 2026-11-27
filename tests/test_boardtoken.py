"""Il token delle bacheche in un file protetto (C4a, decisioni 3 e 4).

Ogni test sostituisce la cartella personale (`HOME` e `Path.home`) con una cartella temporanea:
il percorso «vero» del token, qui, è sempre dentro quella cartella. Il valore del token nei test
è `PROVA-123`; un messaggio d'errore non lo contiene mai."""
import os
import shutil
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import TempState
from tollgate_core import boardtoken, ghcli
from tollgate_core.paths import State

TOKEN = "PROVA-123"


class HomeCase(unittest.TestCase):
    """Cartella personale temporanea e stato di test; `TOLLGATE_BOARD_TOKEN_FILE` tolta."""

    def setUp(self):
        self.home = Path(tempfile.mkdtemp(prefix="tollgate-home-"))
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        env = mock.patch.dict(os.environ, {"HOME": str(self.home)})
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop(boardtoken.TOKEN_ENV, None)
        home = mock.patch.object(Path, "home", lambda: self.home)
        home.start()
        self.addCleanup(home.stop)
        self.ts = TempState()
        self.addCleanup(self.ts.cleanup)
        self.state = self.ts.state
        self.dir = Path(tempfile.mkdtemp(prefix="tollgate-tok-"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.tokdir = self.dir / "conf"
        self.path = self.tokdir / "board-token"

    def use_path(self, path=None):
        os.environ[boardtoken.TOKEN_ENV] = str(path or self.path)

    def put(self, text=TOKEN, mode=0o600, dir_mode=0o700):
        self.tokdir.mkdir(mode=dir_mode, exist_ok=True)
        os.chmod(self.tokdir, dir_mode)
        self.path.write_text(text)
        os.chmod(self.path, mode)


class StatusTest(HomeCase):
    def test_status_absent_present(self):
        self.use_path()
        self.assertEqual(boardtoken.status(self.state), ("absent", None))
        self.tokdir.mkdir(mode=0o700)
        self.assertEqual(boardtoken.status(self.state), ("absent", None))
        self.put()
        self.assertEqual(boardtoken.status(self.state), ("present", None))
        os.chmod(self.path, 0o400)
        self.assertEqual(boardtoken.status(self.state), ("present", None))

    def test_status_unsafe_reasons(self):
        self.use_path()
        other = self.dir / "altro"
        other.write_text(TOKEN)

        def link():
            self.tokdir.mkdir(mode=0o700)
            self.path.symlink_to(other)

        def directory():
            self.tokdir.mkdir(mode=0o700)
            self.path.mkdir()

        def wide_file():
            self.put(mode=0o640)

        def wide_dir():
            self.put(dir_mode=0o777)

        def dir_link():
            real = self.dir / "vera"
            real.mkdir(mode=0o700)
            (real / "board-token").write_text(TOKEN)
            os.chmod(real / "board-token", 0o600)
            self.tokdir.symlink_to(real)

        cases = [(link, "symlink"), (directory, "not_file"), (wide_file, "mode"),
                 (wide_dir, "dir_mode"), (dir_link, "dir")]

        def refuse_open(*a, **kw):
            raise AssertionError("status ha aperto il file")

        for make, reason in cases:
            with self.subTest(reason=reason):
                make()
                with mock.patch("builtins.open", refuse_open), \
                        mock.patch.object(os, "open", refuse_open):
                    self.assertEqual(boardtoken.status(self.state), ("unsafe", reason))
                if self.tokdir.is_symlink():
                    self.tokdir.unlink()
                else:
                    os.chmod(self.tokdir, 0o700)
                    shutil.rmtree(self.tokdir)
                shutil.rmtree(self.dir / "vera", ignore_errors=True)

    def test_status_owner(self):
        self.use_path()
        self.put()
        real = os.lstat
        uid = os.getuid()

        def other_owner(path, *a, **kw):
            st = real(path, *a, **kw)
            if Path(path) == self.path:
                return os.stat_result((st.st_mode, st.st_ino, st.st_dev, st.st_nlink, uid + 1,
                                       st.st_gid, st.st_size, st.st_atime, st.st_mtime,
                                       st.st_ctime))
            return st
        with mock.patch.object(os, "lstat", other_owner):
            self.assertEqual(boardtoken.status(self.state), ("unsafe", "owner"))


class ReadTest(HomeCase):
    def test_read_present(self):
        self.use_path()
        self.put(TOKEN + "\n")
        got = boardtoken.read(self.state)
        self.assertIsInstance(got, ghcli.Secret)
        self.assertTrue(got.reveal() == TOKEN, "valore letto diverso")
        self.assertFalse(TOKEN in repr(got), "token nella repr")

    def test_read_absent_and_empty(self):
        self.use_path()
        self.assertIsNone(boardtoken.read(self.state))
        self.put("\n")
        self.assertIsNone(boardtoken.read(self.state))

    def test_read_refuses_unsafe(self):
        self.use_path()
        self.put(mode=0o644)
        self.assertIsNone(boardtoken.read(self.state))
        os.chmod(self.path, 0o600)
        os.chmod(self.tokdir, 0o777)
        self.assertIsNone(boardtoken.read(self.state))

    def test_read_checks_descriptor(self):
        """Tra `status` e l'apertura il file cambia: `O_NOFOLLOW` e `fstat` lo vedono."""
        self.use_path()
        self.put()
        other = self.dir / "altro"
        other.write_text(TOKEN)
        os.chmod(other, 0o600)
        self.path.unlink()
        self.path.symlink_to(other)
        with mock.patch.object(boardtoken, "status", return_value=("present", None)):
            self.assertIsNone(boardtoken.read(self.state))
        self.path.unlink()
        self.path.write_text(TOKEN)
        os.chmod(self.path, 0o644)
        with mock.patch.object(boardtoken, "status", return_value=("present", None)):
            self.assertIsNone(boardtoken.read(self.state))


class WriteTest(HomeCase):
    def test_write_creates_0700_0600(self):
        self.use_path()
        boardtoken.write(self.state, TOKEN)
        self.assertEqual(stat.S_IMODE(os.lstat(self.tokdir).st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(os.lstat(self.path).st_mode), 0o600)
        self.assertTrue(self.path.read_text() == TOKEN, "contenuto diverso")
        self.assertEqual(boardtoken.status(self.state), ("present", None))
        self.assertEqual(sorted(p.name for p in self.tokdir.iterdir()), ["board-token"])

    def test_write_replaces_value(self):
        self.use_path()
        boardtoken.write(self.state, TOKEN)
        boardtoken.write(self.state, "PROVA-456")
        self.assertTrue(self.path.read_text() == "PROVA-456", "contenuto diverso")

    def test_write_does_not_follow_symlink(self):
        self.use_path()
        target = self.dir / "bersaglio"
        target.write_text("intatto")
        self.tokdir.mkdir(mode=0o700)
        self.path.symlink_to(target)
        boardtoken.write(self.state, TOKEN)
        self.assertEqual(target.read_text(), "intatto")
        self.assertFalse(self.path.is_symlink())
        self.assertEqual(boardtoken.status(self.state), ("present", None))

    def test_write_refuses_unsafe_dir(self):
        self.use_path()
        real = self.dir / "vera"
        real.mkdir(mode=0o700)
        self.tokdir.symlink_to(real)
        with self.assertRaises(boardtoken.TokenPathError):
            boardtoken.write(self.state, TOKEN)
        self.assertEqual(list(real.iterdir()), [])
        self.tokdir.unlink()
        self.tokdir.mkdir()
        os.chmod(self.tokdir, 0o777)
        with self.assertRaises(boardtoken.TokenPathError):
            boardtoken.write(self.state, TOKEN)
        self.assertEqual(list(self.tokdir.iterdir()), [])

    def test_write_survives_leftover_temp(self):
        self.use_path()
        self.tokdir.mkdir(mode=0o700)
        left = self.tokdir / "board-token.abc123"
        left.write_text("resto")
        boardtoken.write(self.state, TOKEN)
        self.assertEqual(sorted(p.name for p in self.tokdir.iterdir()), ["board-token"])

    def test_interrupted_write_leaves_no_temp(self):
        self.use_path()
        with mock.patch.object(boardtoken.os, "replace", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                boardtoken.write(self.state, TOKEN)
        self.assertEqual(list(self.tokdir.iterdir()), [])

    def test_write_refuses_bad_value_without_showing_it(self):
        self.use_path()
        bad = "github" + "_pat_x"
        with self.assertRaises(ValueError) as cm:
            boardtoken.write(self.state, bad)
        self.assertNotIn(bad, str(cm.exception))
        self.assertFalse(self.path.exists())

    def test_remove(self):
        self.use_path()
        self.assertFalse(boardtoken.remove(self.state))
        boardtoken.write(self.state, TOKEN)
        (self.tokdir / "board-token.resto").write_text("resto")
        self.assertTrue(boardtoken.remove(self.state))
        self.assertEqual(list(self.tokdir.iterdir()), [])
        self.assertEqual(boardtoken.status(self.state), ("absent", None))


    def test_remove_does_not_follow_dir_link(self):
        self.use_path()
        real = self.dir / "vera"
        real.mkdir(mode=0o700)
        (real / "board-token").write_text("intatto")
        self.tokdir.symlink_to(real)
        with self.assertRaises(boardtoken.TokenPathError):
            boardtoken.remove(self.state)
        self.assertEqual((real / "board-token").read_text(), "intatto")


class CheckValueTest(unittest.TestCase):
    def test_check_value(self):
        self.assertEqual(boardtoken.check_value(""), ("empty", None))
        self.assertEqual(boardtoken.check_value("a b"), ("spaces", None))
        self.assertEqual(boardtoken.check_value("a\tb"), ("spaces", None))
        self.assertEqual(boardtoken.check_value("github" + "_pat_x"), ("fine_grained", None))
        self.assertEqual(boardtoken.check_value("a" * 256), ("too_long", None))
        self.assertEqual(boardtoken.check_value("a" * boardtoken.TOKEN_MAX_LEN),
                         (None, "not_classic"))
        self.assertEqual(boardtoken.check_value(TOKEN), (None, "not_classic"))
        self.assertEqual(boardtoken.check_value("gh" + "p_" + "A" * 36), (None, None))


class TestModeTest(HomeCase):
    def test_default_path(self):
        self.assertEqual(boardtoken.default_token_path(),
                         self.home / ".config" / "tollgate" / "board-token")

    def test_test_path_only_in_test_mode(self):
        self.use_path()
        real = State(self.dir / "stato", False)
        self.assertEqual(boardtoken.token_path(real), boardtoken.default_token_path())
        self.assertEqual(boardtoken.token_path(self.state), self.path)
        os.environ.pop(boardtoken.TOKEN_ENV)
        self.assertIsNone(boardtoken.token_path(self.state))

    def test_test_mode_never_uses_real_path(self):
        real = boardtoken.default_token_path()
        real.parent.mkdir(mode=0o700, parents=True)
        real.write_text(TOKEN)
        os.chmod(real, 0o600)
        link = self.dir / "link"
        link.symlink_to(real)
        dir_link = self.dir / "dirlink"
        dir_link.symlink_to(real.parent)
        for value in (None, str(real), str(real.parent / "." / "board-token"), str(link),
                      str(dir_link / "board-token"), str(real.parent / "altro")):
            with self.subTest(value=value):
                if value is None:
                    os.environ.pop(boardtoken.TOKEN_ENV, None)
                else:
                    os.environ[boardtoken.TOKEN_ENV] = value
                self.assertIsNone(boardtoken.token_path(self.state))
                self.assertEqual(boardtoken.status(self.state), ("absent", None))
                self.assertIsNone(boardtoken.read(self.state))
                with self.assertRaises(boardtoken.TokenPathError):
                    boardtoken.write(self.state, "PROVA-456")
                with self.assertRaises(boardtoken.TokenPathError):
                    boardtoken.remove(self.state)
                self.assertTrue(real.read_text() == TOKEN, "file vero cambiato")
                self.assertEqual(sorted(p.name for p in real.parent.iterdir()), ["board-token"])


if __name__ == "__main__":
    unittest.main()
