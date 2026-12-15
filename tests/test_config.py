import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import TempState, git, make_repo
from tollgate_core.config import (
    ConfigError, ConfigNotFound, MODELS_MAX_FILES, load_config, load_config_at, load_config_text,
)

MIN = 'schema_version = 1\n[gate]\nmode = "detect"\n'


class LoadTextTest(unittest.TestCase):
    def test_minimal_gets_defaults(self):
        c = load_config_text(MIN)
        self.assertEqual(c.get("gate.mode"), "detect")
        self.assertEqual(c.get("tasks.max_turns"), 60)
        self.assertEqual(c.get("tasks.max_tokens"), {"L0": 0, "L1": 400000, "L2": 800000})
        self.assertEqual(c.get("acts.ttl_minutes"), 10)
        self.assertEqual(c.get("review.stale_minutes"), 30)
        self.assertEqual(c.get("retention.events_days"), 0)
        self.assertEqual(c.get("retention.lookups_days"), 180)
        self.assertTrue(c.get("components.must_have_tests"))
        self.assertEqual(c.warnings, [])
        self.assertEqual(c.profiles, {})

    def test_ci_globs_default_has_actions(self):
        # C3, decisione 8: una modifica a un'azione del progetto chiede la deroga `ci`.
        from tollgate_core.config import DEFAULTS
        self.assertEqual(DEFAULTS["test_guard"]["ci_globs"],
                         [".github/workflows/**", ".github/actions/**"])
        self.assertEqual(load_config_text(MIN).get("test_guard.ci_globs"),
                         [".github/workflows/**", ".github/actions/**"])

    def test_retention_days_out_of_range_is_config_error(self):
        for key in ("events_days", "lookups_days", "retention_days"):
            for value in (-1, 36501):
                with self.subTest(key=key, value=value):
                    with self.assertRaisesRegex(ConfigError, f"retention.{key}"):
                        load_config_text(f"{MIN}[retention]\n{key} = {value}\n")
            for value in (0, 36500):
                with self.subTest(key=key, ok=value):
                    c = load_config_text(f"{MIN}[retention]\n{key} = {value}\n")
                    self.assertEqual(c.get(f"retention.{key}"), value)

    def test_missing_schema_version(self):
        with self.assertRaisesRegex(ConfigError, "schema_version"):
            load_config_text('[gate]\nmode = "detect"\n')

    def test_newer_schema_version(self):
        with self.assertRaisesRegex(ConfigError, "aggiornare"):
            load_config_text('schema_version = 2\n[gate]\nmode = "detect"\n')

    def test_missing_mode(self):
        with self.assertRaisesRegex(ConfigError, "gate.mode"):
            load_config_text("schema_version = 1\n")

    def test_bad_mode(self):
        with self.assertRaisesRegex(ConfigError, "gate.mode"):
            load_config_text('schema_version = 1\n[gate]\nmode = "strict"\n')

    def test_invalid_toml(self):
        with self.assertRaisesRegex(ConfigError, "TOML non valido"):
            load_config_text("schema_version = \n")

    def test_unknown_section_and_key_warn(self):
        c = load_config_text(MIN + "[nuova]\nx = 1\n[tasks]\nfoo = 2\nmax_turns = 40\n")
        self.assertIn("sezione sconosciuta: nuova", c.warnings)
        self.assertIn("chiave sconosciuta: tasks.foo", c.warnings)
        self.assertEqual(c.get("tasks.max_turns"), 40)

    def test_wrong_type_is_error(self):
        with self.assertRaisesRegex(ConfigError, "tasks.max_turns"):
            load_config_text(MIN + '[tasks]\nmax_turns = "60"\n')

    def test_bool_where_int_is_error(self):
        with self.assertRaisesRegex(ConfigError, "tasks.max_turns"):
            load_config_text(MIN + "[tasks]\nmax_turns = true\n")

    def test_int_where_bool_is_error(self):
        with self.assertRaisesRegex(ConfigError, "project.allow_no_tests"):
            load_config_text(MIN + "[project]\nallow_no_tests = 1\n")

    def test_list_of_wrong_items_is_error(self):
        with self.assertRaisesRegex(ConfigError, "commands.gate"):
            load_config_text(MIN + "[commands]\ngate = [1]\n")

    def test_open_commands_and_components(self):
        c = load_config_text(MIN + '[commands]\nlint = "npm run lint"\n'
                                   "[components]\nnuovo = false\n")
        self.assertEqual(c.get("commands.lint"), "npm run lint")
        self.assertIs(c.get("components.nuovo"), False)
        with self.assertRaisesRegex(ConfigError, "commands.lint"):
            load_config_text(MIN + "[commands]\nlint = 3\n")
        with self.assertRaisesRegex(ConfigError, "components.nuovo"):
            load_config_text(MIN + '[components]\nnuovo = "no"\n')

    def test_board_enabled_default_true(self):
        c = load_config_text(MIN)
        self.assertIs(c.get("board.enabled"), True)
        self.assertIs(load_config_text(MIN + "[board]\nenabled = false\n").get("board.enabled"),
                      False)
        self.assertEqual(c.warnings, [])

    def test_board_enabled_not_bool_error(self):
        for value in ("1", '"sì"', "[]"):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ConfigError, "board.enabled"):
                    load_config_text(MIN + f"[board]\nenabled = {value}\n")
        c = load_config_text(MIN + "[board]\nnuova = 1\n")
        self.assertIn("chiave sconosciuta: board.nuova", c.warnings)

    def test_project_board_key(self):
        # C4b, decisione 17: `[board] project_board`, vero per difetto; un valore non booleano è un errore.
        c = load_config_text(MIN)
        self.assertIs(c.get("board.project_board"), True)
        self.assertIs(load_config_text(MIN + "[board]\nproject_board = false\n").get("board.project_board"), False)
        self.assertEqual(c.warnings, [])
        for value in ("1", '"no"', "[]"):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ConfigError, "board.project_board"):
                    load_config_text(MIN + f"[board]\nproject_board = {value}\n")

    def test_review_models_non_alias_warns(self):
        c = load_config_text(MIN + '[review]\nmodels = {"tollgate:implementer" = '
                                   '"claude-opus-5-5"}\n')
        self.assertEqual(c.get("review.models"), {"tollgate:implementer": "claude-opus-5-5"})
        self.assertEqual(len(c.warnings), 1)
        self.assertIn("review.models", c.warnings[0])
        self.assertIn("claude-opus-5-5", c.warnings[0])
        self.assertNotIn("\n", c.warnings[0])
        for alias in ("fable", "opus", "sonnet", "haiku"):
            with self.subTest(alias=alias):
                c = load_config_text(MIN + f'[review]\nmodels = {{"tollgate:implementer" = '
                                           f'"{alias}"}}\n')
                self.assertEqual(c.warnings, [])
        # valore lungo che finisce con un a capo (l'escape `\\n` di TOML)
        c = load_config_text(MIN + '[review]\nmodels = {"a" = "' + "x" * 500 + '\\n"}\n')
        self.assertTrue(c.get("review.models")["a"].endswith("\n"))
        self.assertLess(len(c.warnings[0]), 300)
        self.assertNotIn("\n", c.warnings[0])

    def test_research_note_component_default_true(self):
        self.assertIs(load_config_text(MIN).get("components.research_note"), True)

    def test_report_string_or_map(self):
        a = load_config_text(MIN + '[commands]\nreport = "junit:r.xml"\n')
        self.assertEqual(a.get("commands.report"), "junit:r.xml")
        b = load_config_text(MIN + '[commands]\nreport = { verify = "junit:r.xml" }\n')
        self.assertEqual(b.get("commands.report"), {"verify": "junit:r.xml"})
        with self.assertRaisesRegex(ConfigError, "commands.report"):
            load_config_text(MIN + "[commands]\nreport = { verify = 1 }\n")

    def test_max_tokens_map_of_ints(self):
        with self.assertRaisesRegex(ConfigError, "tasks.max_tokens"):
            load_config_text(MIN + '[tasks]\nmax_tokens = { L1 = "molti" }\n')

    def test_profiles(self):
        c = load_config_text(MIN + '[profiles]\nactive = ["web"]\n'
                                   '[profiles.web]\npaths = ["web/**"]\nskills = ["ui-ux-pro-max"]\nextra = 1\n')
        self.assertEqual(c.get("profiles.active"), ["web"])
        web = c.profiles["web"]
        self.assertEqual(web["paths"], ["web/**"])
        self.assertEqual(web["kind"], "vertical")
        self.assertEqual(web["min_level"], "L0")
        self.assertIn("chiave sconosciuta: profiles.web.extra", c.warnings)
        with self.assertRaisesRegex(ConfigError, "profiles.web.kind"):
            load_config_text(MIN + '[profiles.web]\nkind = "orizzontale"\n')
        with self.assertRaisesRegex(ConfigError, "profiles.web.min_level"):
            load_config_text(MIN + '[profiles.web]\nmin_level = "L3"\n')
        with self.assertRaisesRegex(ConfigError, "profiles.web"):
            load_config_text(MIN + "[profiles]\nweb = 3\n")

    def test_active_profile_not_declared_warns(self):
        cfg = load_config_text(
            'schema_version = 1\n[gate]\nmode = "protected"\n'
            '[profiles]\nactive = ["web"]\n')
        self.assertIn("profilo attivo non dichiarato: web", cfg.warnings)

    def test_active_profile_declared_gives_no_warning(self):
        cfg = load_config_text(
            'schema_version = 1\n[gate]\nmode = "protected"\n'
            '[profiles]\nactive = ["web"]\n[profiles.web]\npaths = ["web/**"]\n')
        self.assertEqual(cfg.warnings, [])

class ModelsSectionTest(unittest.TestCase):
    def test_models_files_default_empty(self):
        c = load_config_text(MIN)
        self.assertEqual(c.get("models.files"), [])
        self.assertEqual(c.warnings, [])

    def test_models_check_component_default_true(self):
        self.assertTrue(load_config_text(MIN).get("components.models_check"))
        c = load_config_text(MIN + "[components]\nmodels_check = false\n")
        self.assertFalse(c.get("components.models_check"))

    def test_models_files_type_checked(self):
        with self.assertRaisesRegex(ConfigError, "models.files"):
            load_config_text(MIN + "[models]\nfiles = 3\n")
        with self.assertRaisesRegex(ConfigError, "models.files"):
            load_config_text(MIN + '[models]\nfiles = "src/m.py"\n')
        with self.assertRaisesRegex(ConfigError, "components.models_check"):
            load_config_text(MIN + '[components]\nmodels_check = "no"\n')

    def test_bad_paths_dropped_with_warning(self):
        bad = ["/etc/x", "../x", "src/*.py", "a\nb.py", "a;b.py", "src/m?.py", "a/../b.py",
               "x\x1b[0m.py", "a$b.py"]
        good = ["src/ai/models.py", "app/[id]/models.ts", "my dir/m.py", "a@b+c/m-1.py"]
        items = ", ".join(json.dumps(x) for x in bad + good)
        c = load_config_text(MIN + f"[models]\nfiles = [{items}]\n")
        self.assertEqual(c.get("models.files"), good)
        self.assertEqual(len(c.warnings), len(bad))
        for entry, warning in zip(bad, c.warnings):
            self.assertNotIn("\n", warning)
            self.assertIn(repr(entry), warning)
            self.assertTrue(warning.startswith("models.files:"), warning)

    def test_dot_and_empty_segments_dropped(self):
        bad = ["./x.py", "a//b.py", "src/", "", ".", "a/./b.py"]
        items = ", ".join(json.dumps(x) for x in bad + ["ok.py"])
        c = load_config_text(MIN + f"[models]\nfiles = [{items}]\n")
        self.assertEqual(c.get("models.files"), ["ok.py"])
        self.assertEqual(len(c.warnings), len(bad))
        for entry, warning in zip(bad, c.warnings):
            self.assertIn(repr(entry), warning)

    def test_models_files_capped(self):
        items = ", ".join(json.dumps(f"m{i}.py") for i in range(25))
        c = load_config_text(MIN + f"[models]\nfiles = [{items}]\n")
        self.assertEqual(c.get("models.files"), [f"m{i}.py" for i in range(MODELS_MAX_FILES)])
        self.assertEqual(MODELS_MAX_FILES, 20)
        self.assertEqual(len(c.warnings), 1)
        self.assertNotIn("\n", c.warnings[0])

    def test_cap_counts_only_valid_entries(self):
        items = ", ".join(json.dumps(x) for x in ["../a.py"] + [f"m{i}.py" for i in range(20)])
        c = load_config_text(MIN + f"[models]\nfiles = [{items}]\n")
        self.assertEqual(len(c.get("models.files")), 20)
        self.assertEqual(len(c.warnings), 1)

    def test_long_bad_entry_is_shortened_in_warning(self):
        c = load_config_text(MIN + f'[models]\nfiles = ["{"*" * 5000}"]\n')
        self.assertLess(len(c.warnings[0]), 300)


class ProfileNamesTest(unittest.TestCase):
    def prof(self, body):
        return load_config_text(MIN + "[profiles.web]\n" + body)

    def test_bad_reviewer_name_falls_back_with_warning(self):
        c = self.prof('reviewer = "acme:code-review"\n')
        self.assertEqual(c.profiles["web"]["reviewer"], "")
        self.assertIn("profilo web: reviewer «acme:code-review» non ha la forma "
                      "<plugin>:reviewer-<area>: uso l'agente generico", c.warnings)

    def test_trailing_newline_name_falls_back(self):
        c = self.prof('reviewer = "acme:reviewer-web\\n"\n')
        self.assertEqual(c.profiles["web"]["reviewer"], "")
        self.assertEqual(len(c.warnings), 1)

    def test_each_key_has_its_own_form(self):
        c = self.prof('agent = "acme:reviewer-web"\nfinal_specialist = "acme:implementer-web"\n')
        self.assertEqual((c.profiles["web"]["agent"], c.profiles["web"]["final_specialist"]),
                         ("", ""))
        self.assertEqual(len(c.warnings), 2)

    def test_good_names_kept(self):
        c = self.prof('agent = "acme:implementer-web"\nreviewer = "acme:reviewer-web-ui"\n'
                      'final_specialist = "acme:final-web"\n')
        w = c.profiles["web"]
        self.assertEqual((w["agent"], w["reviewer"], w["final_specialist"]),
                         ("acme:implementer-web", "acme:reviewer-web-ui", "acme:final-web"))
        self.assertEqual(c.warnings, [])

    def test_blocking_rules_type(self):
        with self.assertRaisesRegex(ConfigError, "profiles.web.blocking_rules"):
            self.prof('blocking_rules = "R-WEB-1"\n')

    def test_blocking_rule_must_be_known(self):
        with self.assertRaisesRegex(ConfigError, "R-X-1"):
            self.prof('blocking_rules = ["R-X-1"]\n')
        c = self.prof('rules = ["R-X-1", "R-X-2"]\nblocking_rules = ["R-X-1"]\n')
        self.assertEqual(c.profiles["web"]["blocking_rules"], ["R-X-1"])


class LoadFromGitTest(unittest.TestCase):
    def setUp(self):
        self.repo = make_repo(Path(tempfile.mkdtemp()) / "r")
        (self.repo / "tollgate.toml").write_text(MIN + "[tasks]\nmax_turns = 41\n")
        git(self.repo, "add", "tollgate.toml")
        git(self.repo, "commit", "-qm", "c")
        (self.repo / "tollgate.toml").write_text(MIN + "[tasks]\nmax_turns = 99\n")

    def test_reads_ref_not_working_tree(self):
        self.assertEqual(load_config_at(self.repo, "HEAD").get("tasks.max_turns"), 41)

    def test_missing_file(self):
        git(self.repo, "rm", "-q", "--cached", "tollgate.toml")
        git(self.repo, "commit", "-qm", "rm")
        with self.assertRaises(ConfigNotFound):
            load_config_at(self.repo, "HEAD")

    def test_accented_text_round_trips(self):
        (self.repo / "tollgate.toml").write_text(
            MIN + '[severity]\nminor = "redazionalità"\n', encoding="utf-8")
        git(self.repo, "commit", "-qam", "accenti")
        self.assertEqual(load_config_at(self.repo, "HEAD").get("severity.minor"), "redazionalità")

    def test_invalid_utf8_committed_is_config_error(self):
        (self.repo / "tollgate.toml").write_bytes(MIN.encode() + b'[severity]\nminor = "\xff\xfe"\n')
        git(self.repo, "commit", "-qam", "bytes")
        with self.assertRaises(ConfigError):
            load_config_at(self.repo, "HEAD")

    def test_unknown_ref_is_plain_config_error(self):
        with self.assertRaises(ConfigError) as cm:
            load_config_at(self.repo, "nonesiste")
        self.assertIs(type(cm.exception), ConfigError)

    def test_git_missing_is_config_error(self):
        with mock.patch("tollgate_core.config.subprocess.run", side_effect=FileNotFoundError("git")):
            with self.assertRaisesRegex(ConfigError, "git non disponibile"):
                load_config_at(self.repo, "HEAD")

    def test_invalid_utf8_override_is_config_error(self):
        t = TempState()
        try:
            f = t.dir / "test.toml"
            f.write_bytes(MIN.encode() + b'[severity]\nminor = "\xff\xfe"\n')
            env = {"TOLLGATE_STATE": str(t.dir), "TOLLGATE_TEST_CONFIG": str(f)}
            with self.assertRaises(ConfigError):
                load_config(t.state, self.repo, "HEAD", env)
        finally:
            t.cleanup()

    def test_missing_override_is_config_error(self):
        t = TempState()
        try:
            f = t.dir / "non-esiste.toml"
            env = {"TOLLGATE_STATE": str(t.dir), "TOLLGATE_TEST_CONFIG": str(f)}
            with self.assertRaisesRegex(ConfigError, "non-esiste.toml"):
                load_config(t.state, self.repo, "HEAD", env)
        finally:
            t.cleanup()

    def test_test_config_override_only_in_test_mode(self):
        t = TempState()
        try:
            f = t.dir / "test.toml"
            f.write_text(MIN + "[tasks]\nmax_turns = 7\n")
            env = {"TOLLGATE_STATE": str(t.dir), "TOLLGATE_TEST_CONFIG": str(f)}
            self.assertEqual(load_config(t.state, self.repo, "HEAD", env).get("tasks.max_turns"), 7)
            from tollgate_core.paths import State
            real = State(t.dir, False)
            self.assertEqual(load_config(real, self.repo, "HEAD", env).get("tasks.max_turns"), 41)
        finally:
            t.cleanup()
