import json
import os
import re
import shutil
import subprocess
import tempfile
import textwrap
import time
import unittest
from pathlib import Path

from tests.helpers import ROOT, TempState, make_origin_repo

FAKE_BIN = textwrap.dedent('''\
    #!/usr/bin/env python3
    import os, sys, time
    sys.stdin.read()
    if os.environ.get("FAKE_SIGNAL"):
        open(os.environ["FAKE_SIGNAL"], "w").close()
    m = os.environ.get("FAKE_MODE", "0")
    if m == "sleep":
        time.sleep(30)
    if m == "nap":
        time.sleep(2)
        m = "0"
    if m == "raise":
        raise RuntimeError("guasto")
    print("OUT")
    sys.stderr.write("ERR\\n")
    sys.exit(int(m))
''')
TOML = 'schema_version = 1\n[gate]\nmode = "protected"\n[hooks]\ntimeout_s = 1\n'
TOOLS = ["bash", "git", "sed", "tr", "head", "cat", "date", "mkdir", "rm", "mktemp", "sleep",
         "awk", "dirname", "kill", "env", "grep"]


class WrapperTest(unittest.TestCase):
    def setUp(self):
        self.ts = TempState()
        self.tmp = Path(tempfile.mkdtemp(prefix="tollgate wrapper "))
        self.plugin = self.tmp / "plugin"
        (self.plugin / "hooks").mkdir(parents=True)
        (self.plugin / "bin").mkdir()
        shutil.copy(ROOT / "hooks" / "run", self.plugin / "hooks" / "run")
        (self.plugin / "bin" / "tollgate").write_text(FAKE_BIN)
        (self.plugin / "bin" / "tollgate").chmod(0o755)
        self.repo, _, _ = make_origin_repo(self.tmp / "r", {"a.txt": "a\n"}, TOML)
        self.plain = self.tmp / "plain"
        self.plain.mkdir()

    def tearDown(self):
        self.ts.cleanup()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_wrapper(self, event, payload=None, *, cwd=None, mode="0", path=None):
        payload = payload or {"hook_event_name": event, "session_id": "s1",
                              "cwd": str(cwd or self.repo), "tool_name": "Bash",
                              "tool_input": {"command": "ls"}}
        env = self.ts.env()
        env["FAKE_MODE"] = mode
        if path is not None:
            env["PATH"] = path
        t0 = time.monotonic()
        r = subprocess.run([str(self.plugin / "hooks" / "run"), event],
                           input=json.dumps(payload), capture_output=True, text=True, env=env,
                           cwd=str(cwd or self.repo), timeout=30)
        return r, time.monotonic() - t0

    def repo_with(self, toml):
        self.n = getattr(self, "n", 0) + 1
        repo, _, _ = make_origin_repo(self.tmp / f"r{self.n}", {"a.txt": "a\n"}, toml)
        return repo

    def proc_alive(self, pattern):
        return subprocess.run(["pgrep", "-f", pattern], capture_output=True).returncode == 0

    def wait_gone(self, pattern, seconds=3.0):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if not self.proc_alive(pattern):
                return True
            time.sleep(0.05)
        return False

    def wait_alive(self, pattern, seconds=10.0):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if self.proc_alive(pattern):
                return True
            time.sleep(0.05)
        return False

    def json_msg(self, r):
        """stdout dei rami off/on: un solo oggetto JSON con i due campi di UserPromptExpansion."""
        out = json.loads(r.stdout)
        hso = out["hookSpecificOutput"]
        self.assertEqual(hso["hookEventName"], "UserPromptExpansion")
        self.assertEqual(out["systemMessage"], hso["additionalContext"])
        return out["systemMessage"]

    def off_payload(self, args, cwd=None):
        return {"hook_event_name": "UserPromptExpansion", "session_id": "s1",
                "cwd": str(cwd or self.repo), "command_name": "tollgate:off",
                "command_args": args, "expansion_type": "slash_command"}

    def test_control_errors_become_2(self):
        for mode in ("1", "127", "raise"):
            with self.subTest(mode=mode):
                r, _ = self.run_wrapper("PreToolUse", mode=mode)
                self.assertEqual(r.returncode, 2)
                self.assertIn(f"touch {self.ts.dir}/OFF", r.stderr)
                self.assertIn(str(self.plugin / "bin" / "tollgate"), r.stderr)

    def test_ask_user_question_never_denied_by_failure(self):
        ask = {"hook_event_name": "PreToolUse", "session_id": "s1", "cwd": str(self.repo),
               "tool_name": "AskUserQuestion", "tool_input": {"questions": []}}
        bash = dict(ask, tool_name="Bash", tool_input={"command": "ls"})
        for mode in ("1", "127", "raise", "sleep"):
            with self.subTest(mode=mode):
                r, elapsed = self.run_wrapper("PreToolUse", ask, mode=mode)
                self.assertEqual(r.returncode, 0)
                self.assertIn("avviso", r.stderr)
                self.assertLess(elapsed, 10)
                self.assertEqual(self.run_wrapper("PreToolUse", bash, mode=mode)[0].returncode, 2)
        path = self._path_without_python()
        r, _ = self.run_wrapper("PreToolUse", ask, path=path)
        self.assertEqual(r.returncode, 0)
        self.assertIn("Python", r.stderr)
        self.assertEqual(self.run_wrapper("PreToolUse", bash, path=path)[0].returncode, 2)
        # un'uscita 2 del programma passa com'è (la parte di runner la rende mai 2)
        self.assertEqual(self.run_wrapper("PreToolUse", ask, mode="2")[0].returncode, 2)

    def test_timeout_becomes_2(self):
        r, elapsed = self.run_wrapper("PreToolUse", mode="sleep")
        self.assertEqual(r.returncode, 2)
        self.assertLess(elapsed, 10)

    def test_informative_errors_become_0(self):
        for event in ("PostToolUse", "SubagentStop", "SessionStart", "UserPromptExpansion"):
            with self.subTest(event=event):
                self.assertEqual(self.run_wrapper(event, mode="1")[0].returncode, 0)

    def test_zero_and_two_pass_through(self):
        r, _ = self.run_wrapper("PreToolUse", mode="2")
        self.assertEqual((r.returncode, r.stdout.strip()), (2, "OUT"))
        self.assertEqual(self.run_wrapper("SubagentStop", mode="2")[0].returncode, 2)
        self.assertEqual(self.run_wrapper("PreToolUse", mode="0")[0].returncode, 0)

    def test_inactive_repo_exits_0_without_running(self):
        r, _ = self.run_wrapper("PreToolUse", cwd=self.plain, mode="2")
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_bound_marker_makes_any_dir_active(self):
        (self.ts.dir / "bound").mkdir()
        (self.ts.dir / "bound" / "s1").touch()
        r, _ = self.run_wrapper("PreToolUse", cwd=self.plain, mode="2")
        self.assertEqual(r.returncode, 2)

    def register_active(self, *paths):
        d = self.ts.dir / "active"
        d.mkdir(exist_ok=True)
        (d / "0123456789abcdef").write_text("\n".join(str(p) for p in paths) + "\n")

    def test_active_root_named_in_input_starts_python(self):
        self.register_active(self.repo)
        payload = {"hook_event_name": "PreToolUse", "session_id": "s9", "cwd": str(self.plain),
                   "tool_name": "Bash",
                   "tool_input": {"command": f"git -C '{self.repo}' push origin main"}}
        r, _ = self.run_wrapper("PreToolUse", payload, cwd=self.plain, mode="2")
        self.assertEqual(r.returncode, 2)

    def test_non_empty_registry_starts_python_even_if_no_root_is_named(self):
        # Fix round 2: percorsi relativi, `~` e `cd` non nominano la radice nell'input.
        self.register_active(self.repo)
        payload = {"hook_event_name": "PreToolUse", "session_id": "s9", "cwd": str(self.plain),
                   "tool_name": "Bash", "tool_input": {"command": "cd r && git push"}}
        r, _ = self.run_wrapper("PreToolUse", payload, cwd=self.plain, mode="2")
        self.assertEqual(r.returncode, 2)

    def test_empty_or_missing_registry_never_starts_python(self):
        payload = {"hook_event_name": "PreToolUse", "session_id": "s9", "cwd": str(self.plain),
                   "tool_name": "Bash", "tool_input": {"command": "ls /tmp"}}
        r, _ = self.run_wrapper("PreToolUse", payload, cwd=self.plain, mode="2")
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        (self.ts.dir / "active").mkdir()
        r, _ = self.run_wrapper("PreToolUse", payload, cwd=self.plain, mode="2")
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_active_root_only_matters_for_pre_tool_use(self):
        self.register_active(self.repo)
        payload = {"hook_event_name": "PostToolUse", "session_id": "s9", "cwd": str(self.plain),
                   "tool_name": "Bash", "tool_input": {"command": f"ls '{self.repo}'"}}
        r, _ = self.run_wrapper("PostToolUse", payload, cwd=self.plain, mode="2")
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_empty_registry_line_matches_nothing(self):
        self.register_active("")
        payload = {"hook_event_name": "PreToolUse", "session_id": "s9", "cwd": str(self.plain),
                   "tool_name": "Bash", "tool_input": {"command": "ls"}}
        r, _ = self.run_wrapper("PreToolUse", payload, cwd=self.plain, mode="2")
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_json_str_takes_first_occurrence(self):
        # cwd di primo livello non attivo; un `cwd` annidato in tool_input punterebbe al repo.
        payload = {"hook_event_name": "PreToolUse", "session_id": "s1",
                   "cwd": str(self.plain),
                   "tool_input": {"command": "ls", "cwd": str(self.repo)}}
        r, _ = self.run_wrapper("PreToolUse", payload, cwd=self.plain, mode="2")
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_user_prompt_submit_without_notification_never_starts_python(self):
        payload = {"hook_event_name": "UserPromptSubmit", "session_id": "s1",
                   "cwd": str(self.repo), "prompt": "ciao"}
        r, _ = self.run_wrapper("UserPromptSubmit", payload, mode="0")
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def test_user_prompt_submit_with_notification_runs_engine(self):
        payload = {"hook_event_name": "UserPromptSubmit", "session_id": "s1",
                   "cwd": str(self.repo), "prompt": "<task-notification>x</task-notification>"}
        r, _ = self.run_wrapper("UserPromptSubmit", payload, mode="0")
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "OUT"))

    def post(self, tool, **extra):
        payload = {"hook_event_name": "PostToolUse", "session_id": "s1", "cwd": str(self.repo),
                   "tool_name": tool, "tool_input": {"file_path": "a.txt"}}
        payload.update(extra)
        return self.run_wrapper("PostToolUse", payload, mode="0")[0]

    def test_main_session_read_exits_early(self):
        # con uno stato che farebbe fallire Python (uscita 7): l'uscita anticipata la nasconde
        for tool in ("Read", "Grep", "WebFetch", "mcp__plugin_context7_context7__query-docs"):
            with self.subTest(tool=tool):
                r, _ = self.run_wrapper("PostToolUse", {
                    "hook_event_name": "PostToolUse", "session_id": "s1", "cwd": str(self.repo),
                    "tool_input": {"file_path": "a.txt"}, "tool_name": tool}, mode="7")
                self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))
        self.assertFalse((self.ts.dir / "hook-errors.log").exists())

    def test_main_session_websearch_exits_early(self):
        r = self.post("WebSearch", tool_input={"query": "x"})
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def test_subagent_read_reaches_python(self):
        for tool in ("Read", "WebSearch", "mcp__srv__x"):
            with self.subTest(tool=tool):
                r = self.post(tool, agent_id="a1", agent_type="tollgate:implementer")
                self.assertEqual((r.returncode, r.stdout.strip()), (0, "OUT"))

    def wrapper_readonly_types(self):
        text = (ROOT / "hooks" / "run").read_text()
        m = re.search(r'^READONLY_TYPES="([^"]*)"$', text, re.M)
        self.assertIsNotNone(m)
        return m.group(1).split()

    def test_readonly_tollgate_subagent_read_exits_early(self):
        for agent_type in self.wrapper_readonly_types():
            for tool in ("Read", "WebFetch"):
                with self.subTest(agent_type=agent_type, tool=tool):
                    r, _ = self.run_wrapper("PostToolUse", {
                        "hook_event_name": "PostToolUse", "session_id": "s1",
                        "cwd": str(self.repo), "tool_input": {"file_path": "a.txt"},
                        "tool_name": tool, "agent_id": "a1", "agent_type": agent_type}, mode="7")
                    self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def test_other_agent_types_reach_python(self):
        """Niente esclusione per prefisso: un tipo non in elenco passa da Python."""
        for agent_type in ("tollgate:implementer", "tollgate:reviewer-web", "tollgate:futuro",
                           "tollgate:", "Explore", "general-purpose", ""):
            with self.subTest(agent_type=agent_type):
                r = self.post("Read", agent_id="a1", agent_type=agent_type)
                self.assertEqual((r.returncode, r.stdout.strip()), (0, "OUT"))
        self.assertEqual(self.post("Read", agent_id="a1").stdout.strip(), "OUT")

    def test_readonly_list_matches_config_and_agents(self):
        from tollgate_core import config
        listed = sorted(self.wrapper_readonly_types())
        in_config = sorted(t for t in config.DEFAULTS["review"]["readonly_agents"]
                           if t.startswith("tollgate:"))
        self.assertEqual(listed, in_config)
        # il revisore di `ci` è nei due elenchi (decisione 11 di C3)
        self.assertIn("tollgate:reviewer-ci", listed)
        readonly = []
        for path in sorted((ROOT / "agents").glob("*.md")):
            fm = {}
            for line in path.read_text().split("\n")[1:]:
                if line == "---":
                    break
                key, _, value = line.partition(": ")
                fm[key] = value
            tools = {t.strip() for t in fm["tools"].split(",")}
            if not tools & {"Edit", "Write", "NotebookEdit"}:
                readonly.append(f"tollgate:{fm['name']}")
        self.assertEqual(listed, sorted(readonly))

    def test_other_post_tools_without_agent_id_still_reach_python(self):
        for tool in ("Bash", "Edit"):
            with self.subTest(tool=tool):
                self.assertEqual(self.post(tool).stdout.strip(), "OUT")

    def test_early_exit_list_matches_unnamed_tools_constant(self):
        from tollgate_analysis import research
        text = (ROOT / "hooks" / "run").read_text()
        m = re.search(r'^UNNAMED_TOOLS="([^"]*)"$', text, re.M)
        self.assertIsNotNone(m)
        self.assertEqual(frozenset(m.group(1).split()), research.ATTRIBUTE_UNNAMED_TOOLS)

    def test_unnamed_tool_in_list_reaches_python(self):
        # copia del wrapper con WebFetch tra gli strumenti attribuiti senza agent_id
        run = self.plugin / "hooks" / "run"
        run.write_text(run.read_text().replace('UNNAMED_TOOLS=""', 'UNNAMED_TOOLS="WebFetch"'))
        self.assertEqual(self.post("WebFetch").stdout.strip(), "OUT")
        self.assertEqual(self.post("Read").stdout.strip(), "")

    # Uscita rapida di PreToolUse per Read e Grep (C4a, decisione 10 (c), D5, D7). La cartella
    # personale è temporanea: i percorsi del token sono solo testo nell'input.
    def pre_read(self, tool, tool_input, *, mode="2", cwd=None, extra_env=None):
        home = self.tmp / "casa"
        signal = self.tmp / "segnale"
        signal.unlink(missing_ok=True)
        payload = {"hook_event_name": "PreToolUse", "session_id": "s1",
                   "cwd": str(cwd or self.repo), "tool_name": tool, "tool_input": tool_input}
        env = self.ts.env()
        env.update(FAKE_MODE=mode, FAKE_SIGNAL=str(signal), HOME=str(home))
        env.update(extra_env or {})
        r = subprocess.run([str(self.plugin / "hooks" / "run"), "PreToolUse"],
                           input=json.dumps(payload), capture_output=True, text=True, env=env,
                           cwd=str(cwd or self.repo), timeout=30)
        return r, signal.exists()

    def test_pretool_read_exits_before_python(self):
        for tool, ti in (("Read", {"file_path": str(self.repo / "a.txt")}),
                         ("Read", {"file_path": "a.txt"}),
                         ("Grep", {"pattern": "x", "path": str(self.repo)}),
                         ("Grep", {"pattern": "x"}),
                         ("Grep", {"pattern": '"path": "/x/.config/tollgate"'})):
            with self.subTest(tool=tool, ti=ti):
                r, ran = self.pre_read(tool, ti)
                self.assertEqual((r.returncode, r.stdout, r.stderr, ran), (0, "", "", False))

    def test_pretool_read_naming_token_runs_python(self):
        home = self.tmp / "casa"
        for path in (f"{home}/.config/tollgate/board-token",
                     f"{home}/.config/./tollgate/board-token",
                     f"{home}/.config//tollgate/board-token", "../tollgate/board-token"):
            with self.subTest(path=path):
                r, ran = self.pre_read("Read", {"file_path": path})
                self.assertEqual((r.returncode, ran), (2, True))
        for path in (f"{home}/.config/tollgate", f"{home}/.config//tollgate/"):
            with self.subTest(grep=path):
                r, ran = self.pre_read("Grep", {"pattern": "x", "path": path})
                self.assertEqual((r.returncode, ran), (2, True))
        # prosegue nei passi normali: con OFF attivo nessun controllo
        (self.ts.dir / "OFF").touch()
        r, ran = self.pre_read("Read", {"file_path": f"{home}/.config/tollgate/board-token"})
        self.assertEqual((r.returncode, ran), (0, False))

    def test_pretool_read_naming_telegram_runs_python(self):
        """C4b, decisione 27 e D11: un percorso con `tollgate-telegram-` fa partire Python anche
        fuori dalla cartella del token; un nome vicino no."""
        from tollgate_core import boardtoken
        for name in (boardtoken.TG_BOT.name, boardtoken.TG_CHAT.name,
                     boardtoken.TG_BOT.name + ".abc123"):
            for tool, ti in (("Read", {"file_path": str(self.tmp / "altrove" / name)}),
                             ("Read", {"file_path": name}),
                             ("Grep", {"pattern": "x", "path": str(self.tmp / name)})):
                with self.subTest(name=name, tool=tool, ti=ti):
                    r, ran = self.pre_read(tool, ti)
                    self.assertEqual((r.returncode, ran), (2, True))
        for path in (str(self.repo / "src" / "telegram-bot.ts"), "telegram-key",
                     str(self.tmp / "tollgate-telegram")):
            with self.subTest(other=path):
                r, ran = self.pre_read("Read", {"file_path": path})
                self.assertEqual((r.returncode, r.stdout, r.stderr, ran), (0, "", "", False))

    def test_pretool_read_relative_to_cwd(self):
        """Un percorso relativo si unisce alla cartella corrente prima del confronto."""
        cfg = self.repo / ".config"
        cfg.mkdir()
        r, ran = self.pre_read("Grep", {"pattern": "x", "path": "tollgate"}, cwd=cfg)
        self.assertEqual((r.returncode, ran), (2, True))
        r, ran = self.pre_read("Grep", {"pattern": "x"}, cwd=cfg)
        self.assertEqual((r.returncode, ran), (0, False))

    def test_pretool_compression_with_old_bash_semantics(self):
        """Fix round 1, I1: con la semantica di bash 3.2 (il bash di serie di macOS) la
        compressione di `/./` e `//` non lascia barre rovesciate e Python parte lo stesso."""
        home = self.tmp / "casa"
        cfg = self.repo / ".config"
        cfg.mkdir()
        old = {"BASH_COMPAT": "3.2"}
        for path in (f"{home}/.config/tollgate/board-token", f"{home}/.config/./tollgate/board-token",
                     f"{home}/.config//tollgate/board-token", "../tollgate/board-token"):
            with self.subTest(read=path):
                r, ran = self.pre_read("Read", {"file_path": path}, extra_env=old)
                self.assertEqual((r.returncode, ran), (2, True))
        for path, cwd in ((f"{home}/.config/./tollgate", None), (f"{home}/.config//tollgate", None),
                          ("./tollgate", cfg), (".//tollgate", cfg)):
            with self.subTest(grep=path):
                r, ran = self.pre_read("Grep", {"pattern": "x", "path": path}, cwd=cwd,
                                       extra_env=old)
                self.assertEqual((r.returncode, ran), (2, True))

    def test_pretool_grep_parent_exits_before_python(self):
        """Limiti dichiarati: un Grep da una cartella che contiene quella del token, un `..` che
        passa da un'altra cartella, un collegamento alla cartella del token (D5)."""
        home = self.tmp / "casa"
        tokdir = home / ".config" / "tollgate"
        tokdir.mkdir(parents=True)
        link = self.tmp / "collegamento"
        link.symlink_to(tokdir)
        for path in (str(home), "/", f"{home}/.config/git/../tollgate", str(link)):
            with self.subTest(path=path):
                r, ran = self.pre_read("Grep", {"pattern": "x", "path": path})
                self.assertEqual((r.returncode, r.stdout, ran), (0, "", False))
        # Fix round 1, m5: altri limiti del wrapper (il testo non nomina file né cartella):
        # un collegamento al file, uno alla cartella di configurazione, la cartella corrente
        # raggiunta da un collegamento. Python li negherebbe, ma non parte.
        (tokdir / "board-token").write_text("x")
        file_link = self.tmp / "colle-file"
        file_link.symlink_to(tokdir / "board-token")
        cfg_link = self.tmp / "colle-config"
        cfg_link.symlink_to(home / ".config")
        for tool, ti, cwd in (("Read", {"file_path": str(file_link)}, None),
                              ("Grep", {"pattern": "x", "path": f"{cfg_link}/tollgate"}, None),
                              ("Grep", {"pattern": "x"}, link)):
            with self.subTest(tool=tool, ti=ti, cwd=cwd):
                r, ran = self.pre_read(tool, ti, cwd=cwd)
                self.assertEqual((r.returncode, r.stdout, ran), (0, "", False))

    def linked_config_home(self):
        """Fix round 2, I2: una `HOME` temporanea la cui `.config` è un collegamento a una
        cartella di dotfile, con dentro la cartella del token."""
        home = self.tmp / "casa-collegata"
        home.mkdir()
        dotfile = self.tmp / "dotfile"
        (dotfile / "tollgate").mkdir(parents=True)
        (dotfile / "tollgate" / "board-token").write_text("x")
        (home / ".config").symlink_to(dotfile)
        return home, dotfile

    def test_pretool_linked_config_real_path_runs_python(self):
        """Con `~/.config` collegamento, un percorso che contiene `/tollgate` passa a Python, che
        conosce il percorso reale della cartella del token. Anche con la semantica di bash 3.2."""
        home, dotfile = self.linked_config_home()
        real = dotfile / "tollgate"
        self.register_active(self.repo)     # così una cartella corrente fuori dal repo prosegue
        for compat in ({}, {"BASH_COMPAT": "3.2"}):
            env = {"HOME": str(home), **compat}
            for tool, ti, cwd in (("Grep", {"pattern": "x", "path": str(real)}, None),
                                  ("Grep", {"pattern": "x", "path": "tollgate"}, dotfile),
                                  ("Grep", {"pattern": "x"}, real),
                                  ("Read", {"file_path": str(real / "altro")}, None),
                                  ("Grep", {"pattern": "x", "path": f"{dotfile}/./tollgate"},
                                   None)):
                with self.subTest(compat=compat, tool=tool, ti=ti, cwd=str(cwd)):
                    r, ran = self.pre_read(tool, ti, cwd=cwd, extra_env=env)
                    self.assertTrue(ran, "Python non è partito")

    def test_pretool_linked_config_link_without_tollgate_text_exits(self):
        """Fix round 1, I1 (limite dichiarato): con `~/.config` collegamento il wrapper guarda solo il testo. Un
        percorso che non contiene `/tollgate` (per esempio un collegamento con un altro nome alla cartella del
        token) esce prima di Python, qualunque cosa sia; uno con `..` che contiene `/tollgate` fa partire Python,
        che lo nega. I percorsi qui sotto sono solo testo: le cartelle temporanee dei test contengono già
        `/tollgate` nel nome, quindi il collegamento si scrive come testo fuori da esse."""
        home, _ = self.linked_config_home()
        self.register_active(self.repo)
        for compat in ({}, {"BASH_COMPAT": "3.2"}):
            env = {"HOME": str(home), **compat}
            for tool, ti in (("Read", {"file_path": "/collegamento-altrove/board"}),
                             ("Grep", {"pattern": "x", "path": "/collegamento-altrove"})):
                with self.subTest(compat=compat, tool=tool):
                    r, ran = self.pre_read(tool, ti, extra_env=env)
                    self.assertEqual((r.returncode, r.stdout, ran), (0, "", False))
            r, ran = self.pre_read("Grep", {"pattern": "x", "path": f"{home}/.config/git/../tollgate"},
                                   extra_env=env)
            self.assertTrue(ran, "Python non è partito")

    def test_pretool_tollgate_dir_costs_nothing_without_linked_config(self):
        """Controllo opposto: con `.config` cartella vera, un percorso con `/tollgate/` (per
        esempio un checkout che si chiama così) esce dal wrapper senza Python."""
        home = self.tmp / "casa"
        (home / ".config").mkdir(parents=True)
        for compat in ({}, {"BASH_COMPAT": "3.2"}):
            for tool, ti in (("Read", {"file_path": str(self.tmp / "tollgate" / "src" / "a.py")}),
                             ("Grep", {"pattern": "x", "path": str(self.tmp / "tollgate")})):
                with self.subTest(compat=compat, tool=tool):
                    r, ran = self.pre_read(tool, ti, extra_env=compat)
                    self.assertEqual((r.returncode, r.stdout, ran), (0, "", False))

    def test_pretool_linked_home_needs_nothing_more(self):
        """Un collegamento più su (la cartella personale stessa): il percorso reale contiene
        ancora `.config/tollgate`, quindi Python parte senza il controllo di `-L`."""
        real_home = self.tmp / "casa-vera"
        (real_home / ".config" / "tollgate").mkdir(parents=True)
        home = self.tmp / "casa-link"
        home.symlink_to(real_home)
        r, ran = self.pre_read("Grep", {"pattern": "x",
                                        "path": str(real_home / ".config" / "tollgate")},
                               extra_env={"HOME": str(home)})
        self.assertTrue(ran, "Python non è partito")

    def test_pretool_without_home_is_a_declared_limit(self):
        """Limite dichiarato: un ambiente degli hook senza `HOME`. Il wrapper si ferma già alla
        riga dello stato (`set -u`) con un'uscita che non è 2, prima di ogni controllo."""
        signal = self.tmp / "segnale"
        payload = {"hook_event_name": "PreToolUse", "session_id": "s1", "cwd": str(self.repo),
                   "tool_name": "Read",
                   "tool_input": {"file_path": "/x/.config/tollgate/board-token"}}
        env = {k: v for k, v in self.ts.env().items() if k != "HOME"}
        env.update(FAKE_MODE="2", FAKE_SIGNAL=str(signal))
        r = subprocess.run([str(self.plugin / "hooks" / "run"), "PreToolUse"],
                           input=json.dumps(payload), capture_output=True, text=True, env=env,
                           cwd=str(self.repo), timeout=30)
        self.assertNotEqual(r.returncode, 2)
        self.assertFalse(signal.exists())

    def test_linked_config_real_path_denied_by_whole_chain(self):
        """La catena intera (wrapper vero, programma vero) nega il `Grep` sulla cartella reale e
        il `Read` del file reale, con `~/.config` collegamento. Nulla viene letto davvero."""
        home, dotfile = self.linked_config_home()
        real = dotfile / "tollgate"
        plugin = self.tmp / "vero"
        (plugin / "hooks").mkdir(parents=True)
        shutil.copy(ROOT / "hooks" / "run", plugin / "hooks" / "run")
        (plugin / "bin").symlink_to(ROOT / "bin")
        env = self.ts.env()
        env["HOME"] = str(home)
        for tool, ti in (("Grep", {"pattern": "x", "path": str(real), "output_mode": "content"}),
                         ("Read", {"file_path": str(real / "board-token")})):
            with self.subTest(tool=tool):
                payload = {"hook_event_name": "PreToolUse", "session_id": "s1",
                           "cwd": str(self.repo), "tool_name": tool, "tool_input": ti}
                r = subprocess.run([str(plugin / "hooks" / "run"), "PreToolUse"],
                                   input=json.dumps(payload), capture_output=True, text=True,
                                   env={**env, "PYTHONDONTWRITEBYTECODE": "1"},
                                   cwd=str(self.repo), timeout=60)
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn("token delle bacheche", r.stderr)

    def _path_without_python(self):
        d = self.tmp / "nopy"
        d.mkdir(exist_ok=True)
        for t in TOOLS:
            src = shutil.which(t)
            if src and not (d / t).exists():
                os.symlink(src, d / t)
        return str(d)

    def test_without_python(self):
        path = self._path_without_python()
        self.assertEqual(self.run_wrapper("PreToolUse", path=path)[0].returncode, 2)
        self.assertEqual(self.run_wrapper("PostToolUse", path=path)[0].returncode, 0)
        r, _ = self.run_wrapper("PreToolUse", cwd=self.plain, path=path)
        self.assertEqual(r.returncode, 0)
        prompt = {"hook_event_name": "UserPromptSubmit", "session_id": "s1",
                  "cwd": str(self.repo), "prompt": "ciao"}
        r, _ = self.run_wrapper("UserPromptSubmit", prompt, path=path)
        self.assertEqual((r.returncode, r.stderr), (0, ""))

    def test_off_on_and_expiry(self):
        off = self.off_payload("2")
        r, _ = self.run_wrapper("UserPromptExpansion", off, mode="2")
        self.assertEqual(r.returncode, 0)
        self.assertIn("until=", (self.ts.dir / "OFF").read_text())
        r, _ = self.run_wrapper("PreToolUse", mode="2")
        self.assertEqual(r.returncode, 0)
        self.assertIn("spento", r.stderr)
        self.assertIn("PreToolUse", (self.ts.dir / "skipped.log").read_text())
        on = dict(off, command_name="tollgate:on", command_args="")
        self.run_wrapper("UserPromptExpansion", on)
        self.assertFalse((self.ts.dir / "OFF").exists())
        log = (self.ts.dir / "off.log").read_text().splitlines()
        self.assertRegex(log[0], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.000000Z off \d+$")
        self.assertRegex(log[1], r"Z on$")
        (self.ts.dir / "OFF").write_text(f"until={int(time.time()) - 60}\n")
        self.assertEqual(self.run_wrapper("PreToolUse", mode="2")[0].returncode, 2)
        self.assertFalse((self.ts.dir / "OFF").exists())

    def test_off_without_hours(self):
        off = self.off_payload("", cwd=self.plain)
        r, _ = self.run_wrapper("UserPromptExpansion", off, cwd=self.plain)
        self.assertEqual((self.ts.dir / "OFF").read_text(), "")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(self.json_msg(r), "tollgate spento. Per riaccenderlo: /tollgate:on")
        self.assertRegex((self.ts.dir / "off.log").read_text(), r"Z off\n$")

    def test_off_hours_with_non_ascii_digits_is_rejected(self):
        # Triage 13: in una locale UTF-8 `[0-9]` e `10#` potevano accettare cifre non ASCII.
        for locale in ("it_IT.UTF-8", "C.UTF-8"):
            with self.subTest(locale=locale):
                env = self.ts.env()
                env.update(LC_ALL=locale, FAKE_MODE="0")
                (self.ts.dir / "OFF").unlink(missing_ok=True)
                payload = json.dumps(self.off_payload("٣"), ensure_ascii=False)
                r = subprocess.run([str(self.plugin / "hooks" / "run"), "UserPromptExpansion"],
                                   input=payload.encode(), capture_output=True, env=env,
                                   timeout=30)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual((self.ts.dir / "OFF").read_text(), "")
                self.assertIn("non è un numero intero di ore",
                              json.loads(r.stdout.decode())["systemMessage"])

    def test_off_hours_with_leading_zero_is_decimal(self):
        now = int(time.time())
        r, _ = self.run_wrapper("UserPromptExpansion", self.off_payload("08"), mode="2")
        self.assertEqual(r.returncode, 0)
        until = int((self.ts.dir / "OFF").read_text().split("=")[1])
        self.assertLess(abs(until - (now + 8 * 3600)), 60)
        self.assertIn("spento per 08 ore", self.json_msg(r))

    def test_off_invalid_hours_means_no_expiry_and_warns(self):
        r, _ = self.run_wrapper("UserPromptExpansion", self.off_payload("0.5"), mode="2")
        self.assertEqual(r.returncode, 0)
        self.assertEqual((self.ts.dir / "OFF").read_text(), "")
        self.assertIn("non è un numero intero di ore (1-9999)", self.json_msg(r))
        self.assertRegex((self.ts.dir / "off.log").read_text(), r"Z off\n$")

    def test_off_and_on_answer_on_stdout_as_json(self):
        r, _ = self.run_wrapper("UserPromptExpansion", self.off_payload("2"), mode="2")
        self.assertEqual(r.returncode, 0)
        self.assertIn("spento per 2 ore", self.json_msg(r))
        self.assertEqual(r.stderr, "")
        on = dict(self.off_payload(""), command_name="tollgate:on")
        r, _ = self.run_wrapper("UserPromptExpansion", on)
        self.assertEqual(r.returncode, 0)
        self.assertIn("acceso", self.json_msg(r))

    def test_off_hours_validation_warns_without_expiry(self):
        for args in ("0", "0000", "99999999999999999999", "2h", "-1"):
            with self.subTest(args=args):
                r, _ = self.run_wrapper("UserPromptExpansion", self.off_payload(args), mode="2")
                self.assertEqual(r.returncode, 0)
                self.assertEqual((self.ts.dir / "OFF").read_text(), "")
                self.assertIn("non è un numero intero di ore (1-9999)", self.json_msg(r))
                self.run_wrapper("UserPromptExpansion", dict(self.off_payload(""),
                                                             command_name="tollgate:on"))

    def test_off_hours_range_edges_are_accepted(self):
        now = int(time.time())
        for args, hours in (("1", 1), ("9999", 9999)):
            with self.subTest(args=args):
                self.run_wrapper("UserPromptExpansion", self.off_payload(args), mode="2")
                until = int((self.ts.dir / "OFF").read_text().split("=")[1])
                self.assertLess(abs(until - (now + hours * 3600)), 60)
                self.run_wrapper("UserPromptExpansion", dict(self.off_payload(""),
                                                             command_name="tollgate:on"))

    def test_off_message_is_escaped_json(self):
        args = 'a"b\\c'
        r, _ = self.run_wrapper("UserPromptExpansion", self.off_payload(args), mode="2")
        self.assertEqual(r.returncode, 0)
        self.assertIn('«a"b\\c» non è un numero intero', self.json_msg(r))

    def test_timeout_s_reads_number_ignoring_comment(self):
        repo = self.repo_with('schema_version = 1\n[hooks]\ntimeout_s = 5 # max 30\n')
        t0 = time.monotonic()
        r, _ = self.run_wrapper("PreToolUse", cwd=repo, mode="sleep")
        self.assertEqual(r.returncode, 2)
        self.assertLess(time.monotonic() - t0, 15)

    def test_watchdog_is_capped_at_85(self):
        repo = self.repo_with('schema_version = 1\n[hooks]\ntimeout_s = 900\n')
        env = self.ts.env()
        env["FAKE_MODE"] = "nap"
        payload = {"hook_event_name": "PreToolUse", "session_id": "s1", "cwd": str(repo),
                   "tool_input": {"command": "ls"}}
        with subprocess.Popen([str(self.plugin / "hooks" / "run"), "PreToolUse"],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, env=env, cwd=str(repo)) as p:
            p.stdin.write(json.dumps(payload))
            p.stdin.close()
            alive = self.wait_alive("^sleep 87$")
            p.wait(timeout=30)
        self.assertTrue(alive)
        self.assertFalse(self.proc_alive("^sleep 902$"))

    def test_watchdog_sleep_dies_with_fast_hook(self):
        repo = self.repo_with('schema_version = 1\n[hooks]\ntimeout_s = 37\n')
        r, _ = self.run_wrapper("PreToolUse", cwd=repo, mode="0")
        self.assertEqual(r.returncode, 0)
        self.assertTrue(self.wait_gone("^sleep 39$"))

    def test_fast_hook_closes_pipes_quickly(self):
        r, elapsed = self.run_wrapper("PreToolUse", mode="0")
        self.assertEqual(r.returncode, 0)
        self.assertLess(elapsed, 2)


if __name__ == "__main__":
    unittest.main()
