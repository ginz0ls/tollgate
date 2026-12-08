"""Il modello non legge il file del token chiamandolo per nome (C4a, decisione 10).

Ogni test usa una cartella personale temporanea (`HOME` e `Path.home`): la cartella del token qui
è `<home temporanea>/.config/tollgate`, mai quella vera. I comandi Bash sono solo testo dato al
controllo: nessuno viene eseguito."""
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from tests.hookkit import SESSION, Lab, sample
from tollgate_checks import token_file
from tollgate_core import boardtoken, sessions
from tollgate_hooks import adapter

FAKE = "PROVA-123"
# I nomi dei file della chiave del bot e della chat (C4b, decisione 27), presi dal codice.
KEY_NAME = boardtoken.TG_BOT.name
CHAT_NAME = boardtoken.TG_CHAT.name


def linked_config_home(test) -> tuple[Path, Path, Path]:
    """La `HOME` di `ConfigLinkTest`: `<tmp>/casa` con `.config` collegata a `<tmp>/dotfile`, che contiene la
    cartella del token. Dà (casa, cartella reale di configurazione, file reale del token); chiude tutto con
    `addCleanup`."""
    tmp = Path(tempfile.mkdtemp(prefix="tollgate-home-"))
    test.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
    home = tmp / "casa"
    home.mkdir()
    real_config = tmp / "dotfile"
    (real_config / "tollgate").mkdir(parents=True, mode=0o700)
    real_token = real_config / "tollgate" / "board-token"
    real_token.write_text(FAKE)
    os.chmod(real_token, 0o600)
    (home / ".config").symlink_to(real_config)
    env = mock.patch.dict(os.environ, {"HOME": str(home)})
    env.start()
    test.addCleanup(env.stop)
    patch = mock.patch.object(Path, "home", lambda: home)
    patch.start()
    test.addCleanup(patch.stop)
    return home, real_config, real_token


class TokenHomeCase(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp(prefix="tollgate-home-"))
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        env = mock.patch.dict(os.environ, {"HOME": str(self.home)})
        env.start()
        self.addCleanup(env.stop)
        home = mock.patch.object(Path, "home", lambda: self.home)
        home.start()
        self.addCleanup(home.stop)
        self.config = self.home / ".config"
        self.tokdir = self.config / "tollgate"
        self.tokdir.mkdir(parents=True, mode=0o700)
        self.token = self.tokdir / "board-token"
        self.token.write_text(FAKE)
        os.chmod(self.token, 0o600)
        (self.config / "git").mkdir()
        (self.config / "git" / "config").write_text("[core]\n")
        self.ctx = SimpleNamespace(plugin_bin=Path("/plugin/bin/tollgate"))

    def event(self, tool, tool_input, cwd):
        hook = "PreToolUse"
        raw = sample(f"{hook}-{tool}", tool_name=tool, tool_input=tool_input, cwd=str(cwd))
        return adapter.to_event(hook, raw)

    def decide(self, tool, tool_input, cwd):
        return token_file.decide(self.event(tool, tool_input, cwd), self.ctx)

    def assert_denied(self, decisions, what):
        self.assertEqual([(d.kind, d.rule) for d in decisions], [("deny", "token_file")], what)

    def assert_allowed(self, decisions, what):
        self.assertEqual(decisions, [], what)


class CheckAloneTest(TokenHomeCase):
    def test_registered_for_read_and_bash(self):
        self.assertEqual(token_file.CHECK, {"api": 1, "events": ["pre_read", "pre_bash"],
                                            "component": None, "order": 5})
        self.assertEqual(token_file.TOKEN_MENTION,
                         r"(?:^|/)\.config/tollgate(?:/|$)|(?:^|/)board-token$"
                         r"|(?:^|/)tollgate-telegram-(?:key|chat)(?:\.[^/]*)?$")

    def test_read_of_token_denied(self):
        cwd = self.home / "progetto"
        cwd.mkdir()
        for p in (self.token, self.tokdir / "altro", self.tokdir, "~/.config/tollgate/board-token",
                  self.config / "." / "tollgate" / "board-token",
                  "../.config/tollgate/board-token"):
            with self.subTest(path=str(p)):
                self.assert_denied(self.decide("Read", {"file_path": str(p)}, cwd), str(p))

    def test_grep_in_token_dir_denied(self):
        self.assert_denied(self.decide("Grep", {"pattern": "x", "path": str(self.tokdir)},
                                       self.home), "cartella assoluta")
        self.assert_denied(self.decide("Grep", {"pattern": "x", "path": "tollgate"},
                                       self.config), "relativo da ~/.config")
        self.assert_denied(self.decide("Grep", {"pattern": "x"}, self.tokdir), "senza path")

    def test_read_via_symlink_denied(self):
        link = self.home / "collegamento"
        link.symlink_to(self.tokdir)
        self.assert_denied(self.decide("Read", {"file_path": str(link / "board-token")},
                                       self.home), "Read dal collegamento")
        self.assert_denied(self.decide("Grep", {"pattern": "x", "path": str(link)}, self.home),
                           "Grep sul collegamento (Python lo nega; il wrapper no: D5)")

    def test_read_other_files_allowed(self):
        for p in (self.config / "git" / "config", self.home / "board-token.md",
                  self.home / "onboard-token" / "x", self.config):
            with self.subTest(path=str(p)):
                self.assert_allowed(self.decide("Read", {"file_path": str(p)}, self.home), str(p))

    def test_bash_naming_token_denied(self):
        for cmd in ("cat ~/.config/tollgate/board-token",
                    'cat "$HOME/.config/tollgate/board-token"',
                    "cat ${HOME}/.config/tollgate/board-token",
                    "cd ~/.config && cat tollgate/board-token",
                    "cat board-token", "cat < ~/.config/tollgate/board-token",
                    "cat ~/.config/./tollgate/board-token",
                    "cat ~/.config//tollgate/board-token",
                    'cat ~/.config/tollgate/board-token "',
                    "ls ~/.config/tollgate", "x=$(cat board-token)",
                    "cat ~/.config/tollgate/board-token.abc123"):
            with self.subTest(cmd=cmd):
                self.assert_denied(self.decide("Bash", {"command": cmd}, self.home), cmd)

    def test_bash_other_paths_allowed(self):
        for cmd in ("cd ~", "ls ~/progetti", "grep -r x src", "cat src/dashboard-token.ts",
                    "cat onboard-tokens.md", "ls ~/.config", "cat ~/.config/git/config",
                    "ls ~/.config/tollgate-old"):
            with self.subTest(cmd=cmd):
                self.assert_allowed(self.decide("Bash", {"command": cmd}, self.home), cmd)

    def test_bash_other_telegram_names_allowed(self):
        """C4b, decisione 27: i nomi normali di un progetto con Telegram passano."""
        for cmd in ("cat src/telegram-bot.ts", "cd telegram-bot", "python telegram-bot.py",
                    "ls tollgate-telegram", "cat tollgate-telegram-keys", "cat notes/telegram-key",
                    "cat " + KEY_NAME + "s.md/x", "grep -r telegram src"):
            with self.subTest(cmd=cmd):
                self.assert_allowed(self.decide("Bash", {"command": cmd}, self.home), cmd)
        for p in (self.home / "src" / "telegram-bot.ts", self.home / "tollgate-telegram",
                  self.home / (KEY_NAME + "s")):
            with self.subTest(read=str(p)):
                self.assert_allowed(self.decide("Read", {"file_path": str(p)}, self.home), str(p))

    def test_telegram_names_denied_anywhere(self):
        """Il nome dei due file nega ovunque, anche fuori dalla cartella vera (D11)."""
        elsewhere = self.home / "altrove"
        for name in (KEY_NAME, CHAT_NAME):
            for cmd in (f"cat {name}", f"cat {elsewhere}/{name}", f"cat ~/.config/tollgate/{name}",
                        f"cp /tmp/x/{name}.abc123 .", f'cat "{elsewhere}/{name}"'):
                with self.subTest(cmd=cmd):
                    self.assert_denied(self.decide("Bash", {"command": cmd}, self.home), cmd)
            for tool, ti in (("Read", {"file_path": str(elsewhere / name)}),
                             ("Read", {"file_path": name}),
                             ("Read", {"file_path": str(elsewhere / (name + ".abc123"))}),
                             ("Grep", {"pattern": "x", "path": str(elsewhere / name)})):
                with self.subTest(tool=tool, ti=ti):
                    ds = self.decide(tool, ti, self.home)
                    self.assert_denied(ds, str(ti))
                    self.assertIn("board telegram status", ds[0].text)
                    self.assertNotIn("board token status", ds[0].text)

    def test_declared_limits_pass(self):
        """I limiti dichiarati (decisione 10, D5): letture che non nominano il file né la sua
        cartella. Sono testo dato al controllo, mai eseguito."""
        link = self.home / "collegamento"
        link.symlink_to(self.tokdir)
        cwd = self.config / "git"
        for path in ("~", "../..", "~/.config", None):
            with self.subTest(grep=path):
                ti = {"pattern": "x"} if path is None else {"pattern": "x", "path": path}
                self.assert_allowed(self.decide("Grep", ti, cwd), str(path))
        for cmd in ("cat ~/.config/toll*/*", "grep -r x ~/.config",
                    # Fix round 1, m5: il nome relativo in due parole
                    "cd ~/.config && grep -r . tollgate", "tar -C ~/.config -c tollgate",
                    "grep -r x ~/.config/git/../tollgate", "cat ~/.Config/Tollgate/BOARD-TOKEN",
                    f"cat {link}/x", 'cat ~/.con"fig"/toll"gate"/boa"rd-tok"en',
                    "python3 -c \"import os; print(open(os.path.expanduser("
                    "'~/.con' + 'fig/toll' + 'gate/boa' + 'rd-token')).read())\"",
                    "cat /proc/1/environ"):
            with self.subTest(cmd=cmd):
                self.assert_allowed(self.decide("Bash", {"command": cmd}, cwd), cmd)
        # Task 10 (ri-revisione 2 del Task 2): con la cartella di configurazione collegata, un comando Bash che
        # nomina la cartella reale senza il nome del file passa (il controllo Bash confronta solo il testo).
        # Fix round 1, I1: con la cartella collegata Bash passa sempre anche con `..` e con un collegamento alla
        # cartella del token (i collegamenti di `Read` e `Grep` sono in `ConfigLinkTest` e in `tests/test_wrapper.py`).
        _, real_config, _ = linked_config_home(self)
        dir_link = real_config.parent / "colle-cartella"
        dir_link.symlink_to(real_config / "tollgate")
        for cmd in (f"grep -r . {real_config}/tollgate", f"cat {real_config}/tollgate/*",
                    "grep -r x ~/.config/git/../tollgate", f"cat {dir_link}/x"):
            with self.subTest(linked=cmd):
                self.assert_allowed(self.decide("Bash", {"command": cmd}, real_config), cmd)

    def test_message_names_no_value(self):
        d = self.decide("Read", {"file_path": str(self.token)}, self.home)[0]
        self.assertFalse(FAKE in d.text, "valore nel messaggio")
        self.assertIn("token delle bacheche", d.text)


class ThroughHookTest(TokenHomeCase):
    """Lo stesso controllo attraverso `run_hook`, in un repo attivo o con una sessione legata."""

    def setUp(self):
        super().setUp()
        self.lab = Lab()
        self.addCleanup(self.lab.close)

    def tool(self, tool, tool_input, cwd=None):
        return self.lab.hook(self.lab._base(f"PreToolUse-{tool}", None, cwd, tool_name=tool,
                                            tool_input=tool_input))

    def assert_vetoed(self, r, what):
        self.assertEqual(r.exit, 2, what)
        self.assertEqual(self.lab.events("veto")[-1]["rule"], "token_file", what)

    def test_read_of_token_denied(self):
        self.assert_vetoed(self.tool("Read", {"file_path": str(self.token)}), "Read")
        self.assertIn("token delle bacheche", self.tool("Read", {"file_path": str(
            self.token)}).stderr)

    def test_read_of_telegram_key_denied(self):
        """D11: il percorso di test della chiave del bot, fuori dalla cartella vera, è negato a un
        `Read`, a un `Grep` e a un Bash che lo nomina; anche la chat."""
        elsewhere = self.home / "prova-tg"
        elsewhere.mkdir()
        key = elsewhere / KEY_NAME
        key.write_text("123456" + ":" + "A" * 34)
        os.chmod(key, 0o600)
        with mock.patch.dict(os.environ, {"TOLLGATE_TG_BOT_FILE": str(key)}):
            self.assert_vetoed(self.tool("Read", {"file_path": str(key)}), "Read")
            self.assert_vetoed(self.tool("Grep", {"pattern": "x", "path": str(key)}), "Grep")
            self.assert_vetoed(self.lab.bash(f"cat {key}"), "Bash")
            self.assert_vetoed(self.lab.bash(f"cat {elsewhere}/{CHAT_NAME}"), "Bash chat")
            r = self.tool("Read", {"file_path": str(key)})
            self.assertIn("chiave del bot", r.stderr)
            self.assertFalse(key.read_text() in r.stderr + r.stdout, "valore nel messaggio")
            self.assert_vetoed(self.tool("Read", {"file_path": str(self.tokdir / KEY_NAME)}),
                               "Read nella cartella vera")

    def test_read_of_normal_file_allowed(self):
        r = self.tool("Read", {"file_path": str(self.lab.wt / "src" / "app.py")})
        self.assertEqual((r.exit, r.stdout, r.stderr), (0, "", ""))

    def test_grep_in_token_dir_denied(self):
        self.assert_vetoed(self.tool("Grep", {"pattern": "x", "path": str(self.tokdir)}),
                           "Grep dal worktree")
        # Fuori da un repo attivo il controllo gira solo con una sessione legata (D6).
        sessions.mark_bound(self.lab.ts.state, SESSION)
        self.assert_vetoed(self.tool("Grep", {"pattern": "x", "path": "tollgate"},
                                     cwd=self.config), "relativo da ~/.config")
        self.assert_vetoed(self.tool("Grep", {"pattern": "x"}, cwd=self.tokdir), "senza path")

    def test_read_via_symlink_denied(self):
        link = self.home / "collegamento"
        link.symlink_to(self.tokdir)
        self.assert_vetoed(self.tool("Read", {"file_path": str(link / "board-token")}), "link")

    def test_bash_naming_token_denied(self):
        for cmd in ("cat ~/.config/tollgate/board-token", "cd ~/.config && cat tollgate/board-token",
                    "cat < ~/.config/tollgate/board-token", 'cat ~/.config/tollgate/board-token "'):
            with self.subTest(cmd=cmd):
                self.assert_vetoed(self.lab.bash(cmd), cmd)

    def test_bash_other_paths_allowed(self):
        for cmd in ("ls ~/.config", "cat ~/.config/git/config", "cat src/dashboard-token.ts"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.lab.bash(cmd).exit, 0, cmd)

    def test_edit_token_denied_as_protected(self):
        for path in (self.token, self.tokdir / "altro"):
            with self.subTest(path=str(path)):
                r = self.lab.pre_edit(path)
                self.assertEqual(r.exit, 2)
                self.assertEqual(self.lab.events("veto")[-1]["rule"], "protected")
        self.assertTrue(self.token.read_text() == FAKE, "file cambiato")


class ConfigLinkTest(unittest.TestCase):
    """Fix round 1, I2: `~/.config` è un collegamento a un'altra cartella (dotfile): il file e la
    cartella nominati per il percorso reale sono negati come quelli per il percorso usuale."""

    def setUp(self):
        self.home, self.real_config, self.real_token = linked_config_home(self)
        self.ctx = SimpleNamespace(plugin_bin=Path("/plugin/bin/tollgate"))

    def decide(self, tool, tool_input, cwd):
        raw = sample(f"PreToolUse-{tool}", tool_name=tool, tool_input=tool_input, cwd=str(cwd))
        return token_file.decide(adapter.to_event("PreToolUse", raw), self.ctx)

    def test_real_path_denied_by_check(self):
        # Fix round 1, I1: quando Python parte (il wrapper lo fa partire se il testo contiene `/tollgate`), anche
        # `..` e i collegamenti al file o alla cartella del token sono negati: Python guarda le forme risolte.
        file_link = self.home.parent / "colle-file"
        file_link.symlink_to(self.real_token)
        dir_link = self.home.parent / "colle-cartella"
        dir_link.symlink_to(self.real_config / "tollgate")
        for tool, ti in (("Read", {"file_path": str(self.real_token)}),
                         ("Grep", {"pattern": "x", "path": str(self.real_config / "tollgate")}),
                         ("Grep", {"pattern": "x", "path": "tollgate"}),
                         ("Grep", {"pattern": "x", "path": f"{self.home}/.config/git/../tollgate"}),
                         ("Read", {"file_path": str(file_link)}),
                         ("Grep", {"pattern": "x", "path": str(dir_link)})):
            with self.subTest(tool=tool, ti=ti):
                ds = self.decide(tool, ti, self.real_config)
                self.assertEqual([(d.kind, d.rule) for d in ds], [("deny", "token_file")])

    def test_real_path_denied_by_run_hook(self):
        """`run_hook` in processo, senza wrapper: la catena intera è in
        `tests/test_wrapper.py` (`test_linked_config_real_path_denied_by_whole_chain`)."""
        lab = Lab()
        self.addCleanup(lab.close)
        r = lab.hook(lab._base("PreToolUse-Read", None, None, tool_name="Read",
                               tool_input={"file_path": str(self.real_token)}))
        self.assertEqual(r.exit, 2)
        self.assertEqual(lab.events("veto")[-1]["rule"], "token_file")
        r = lab.pre_edit(self.real_token)
        self.assertEqual(r.exit, 2)
        self.assertEqual(lab.events("veto")[-1]["rule"], "protected")
        self.assertTrue(self.real_token.read_text() == FAKE, "file cambiato")


class ProtectedRootsTest(TokenHomeCase):
    def test_token_dir_in_both_lexical_forms_without_resolving_it(self):
        from tollgate_hooks.context import Ctx
        elsewhere = self.home / "altrove"
        elsewhere.mkdir()
        shutil.rmtree(self.tokdir)
        self.tokdir.symlink_to(elsewhere)
        ctx = Ctx(event=None, state=SimpleNamespace(root=self.home / "stato"), db=None,
                  config=None, repo=None, work=None, bound=False, now=None, plugin_root=Path("/"))
        roots = ctx.protected_roots(None)
        self.assertIn(self.tokdir, roots)
        self.assertIn(self.home.resolve() / ".config" / "tollgate", roots)
        self.assertIn(self.config.resolve() / "tollgate", roots)
        self.assertNotIn(elsewhere, roots)


if __name__ == "__main__":
    unittest.main()
