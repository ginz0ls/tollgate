import tempfile
import unittest
from pathlib import Path

from tests.helpers import ROOT
from tollgate_analysis import tomlout
from tollgate_core import config, fragments

GOOD = '''[profile]
paths = ["**/ai/**", "**/llm/**"]
min_level = "L1"
agent = "tollgate:implementer-ai"
reviewer = "tollgate:reviewer-ai"
skills = []

[detect]
content = ["from anthropic import", "api.openai.com"]
'''


class FragmentsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dir = self.root / "templates" / "profiles"

    @staticmethod
    def q(s):
        return tomlout.table("x", {"v": s}).splitlines()[-1].split(" = ", 1)[1]

    def put(self, name, text):
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / name).write_text(text, encoding="utf-8")

    def skill(self, area, text):
        d = self.root / "skills" / f"rules-{area}"
        d.mkdir(parents=True, exist_ok=True)
        (d / "SKILL.md").write_text(text, encoding="utf-8")

    def test_load_reads_profile_and_detect(self):
        self.put("zeta.toml", GOOD)
        self.put("ai.toml", GOOD)
        self.put("note.txt", "ignorato")
        frs = fragments.load(self.root)
        self.assertEqual([f.area for f in frs], ["ai", "zeta"])
        f = frs[0]
        self.assertEqual(f.profile["min_level"], "L1")
        self.assertEqual(f.profile["paths"], ["**/ai/**", "**/llm/**"])
        self.assertEqual(f.detect, ("from anthropic import", "api.openai.com"))
        self.assertEqual(f.skill_path, self.root / "skills" / "rules-ai" / "SKILL.md")
        self.assertEqual(f.source, self.dir / "ai.toml")

    def test_load_rejects_wrong_value_types(self):
        for line in ("paths = \"x\"", "min_level = 1", "skills = [1]", "min_level = \"L9\"", "agent = 3"):
            with self.subTest(line=line):
                body = line if line.startswith("paths") else f'paths = ["**/ai/**"]\n{line}'
                self.put("ai.toml", f"[profile]\n{body}\n")
                with self.assertRaises(fragments.FragmentError) as cm:
                    fragments.load(self.root)
                self.assertIn("ai.toml", str(cm.exception))

    def test_load_missing_dir_is_empty(self):
        self.assertEqual(fragments.load(self.root), [])

    def test_load_without_detect_is_empty_tuple(self):
        self.put("ai.toml", '[profile]\npaths = ["**/ai/**"]\n')
        self.assertEqual(fragments.load(self.root)[0].detect, ())

    def test_load_rejects_unknown_key(self):
        self.put("ai.toml", '[profile]\nbogus = "x"\n')
        with self.assertRaises(fragments.FragmentError) as cm:
            fragments.load(self.root)
        self.assertIn("ai.toml", str(cm.exception))

    def test_load_rejects_rules_in_fragment(self):
        for key in ("rules", "blocking_rules"):
            with self.subTest(key=key):
                self.put("ai.toml", f'[profile]\n{key} = ["R-AI-01"]\n')
                with self.assertRaises(fragments.FragmentError):
                    fragments.load(self.root)

    def test_load_rejects_reserved_and_invalid_names(self):
        for name in ("base.toml", "active.toml", "Ai.toml", "a_b.toml", "a b.toml"):
            with self.subTest(name=name):
                for old in self.dir.glob("*.toml") if self.dir.exists() else []:
                    old.unlink()
                self.put(name, GOOD)
                with self.assertRaises(fragments.FragmentError) as cm:
                    fragments.load(self.root)
                self.assertIn(name, str(cm.exception))

    def test_load_rejects_other_pattern_forms(self):
        for pat in ("**/a/b/**", "**/**", "!**/ai/**", "**/a*/**", "", "src/*/x/**",
                    "/src/x/**", "src//x/**", "a/../b/**", "./a/b/**"):
            with self.subTest(pat=pat):
                self.put("ai.toml", f'[profile]\npaths = [{self.q(pat)}]\n')
                with self.assertRaises(fragments.FragmentError):
                    fragments.load(self.root)

    def test_load_rejects_missing_or_empty_paths(self):
        for text in ('[profile]\nmin_level = "L1"\n', '[profile]\npaths = []\n', ''):
            with self.subTest(text=text):
                self.put("ai.toml", text)
                with self.assertRaises(fragments.FragmentError) as cm:
                    fragments.load(self.root)
                self.assertIn("ai.toml", str(cm.exception))

    def test_load_rejects_dot_folders(self):
        for pat in ("**/./**", "**/../**"):
            with self.subTest(pat=pat):
                self.put("ai.toml", f'[profile]\npaths = [{self.q(pat)}]\n')
                with self.assertRaises(fragments.FragmentError):
                    fragments.load(self.root)

    def test_load_rejects_unreadable(self):
        self.put("ai.toml", "[profile\nnon valido")
        with self.assertRaises(fragments.FragmentError) as cm:
            fragments.load(self.root)
        self.assertIn("ai.toml", str(cm.exception))

    def test_load_rejects_bad_shape(self):
        for text in ('[other]\nx = 1\n', '[detect]\ncontent = "x"\n',
                     '[detect]\ncontent = [1]\n', '[detect]\nother = []\n', 'profile = 3\n'):
            with self.subTest(text=text):
                self.put("ai.toml", text)
                with self.assertRaises(fragments.FragmentError):
                    fragments.load(self.root)

    def test_exclude_parsed(self):
        self.put("ai.toml", '[profile]\npaths = ["**/ai/**"]\n'
                            '[detect]\nexclude = ["supabase/", "a/b/"]\n')
        self.assertEqual(fragments.load(self.root)[0].exclude, ("supabase/", "a/b/"))
        self.put("ai.toml", GOOD)
        self.assertEqual(fragments.load(self.root)[0].exclude, ())

    def test_exclude_rejects_bad_forms(self):
        for value in ('["supabase"]', '["/supabase/"]', '["supa*/"]', '["../x/"]', '["./x/"]',
                      '["a//b/"]', '[""]', '3', '[1]', '"supabase/"'):
            with self.subTest(value=value):
                self.put("ai.toml", f'[profile]\npaths = ["**/ai/**"]\n[detect]\nexclude = {value}\n')
                with self.assertRaises(fragments.FragmentError) as cm:
                    fragments.load(self.root)
                self.assertIn("ai.toml", str(cm.exception))
                self.assertIn("exclude", str(cm.exception))
                self.assertNotIn("sconosciuta", str(cm.exception))

    def test_detect_unknown_key_still_rejected(self):
        self.put("ai.toml", '[profile]\npaths = ["**/ai/**"]\n[detect]\nother = []\n')
        with self.assertRaises(fragments.FragmentError) as cm:
            fragments.load(self.root)
        self.assertIn("ai.toml", str(cm.exception))
        self.assertIn("sconosciuta", str(cm.exception))

    def test_keep_paths_default_false(self):
        self.put("ai.toml", GOOD)
        self.assertIs(fragments.load(self.root)[0].keep_paths, False)

    def test_keep_paths_true_read(self):
        self.put("ai.toml", '[profile]\npaths = ["**/ai/**"]\n[detect]\nkeep_paths = true\n')
        self.assertIs(fragments.load(self.root)[0].keep_paths, True)
        self.put("ai.toml", '[profile]\npaths = ["**/ai/**"]\n[detect]\nkeep_paths = false\n')
        self.assertIs(fragments.load(self.root)[0].keep_paths, False)

    def test_keep_paths_not_bool_rejected(self):
        # `1 == True` in Python: il controllo è sul tipo, non sul valore (D7).
        for value in ('"sì"', '1', '0', '"true"', '[true]'):
            with self.subTest(value=value):
                self.put("ai.toml", f'[profile]\npaths = ["**/ai/**"]\n[detect]\n'
                                    f'keep_paths = {value}\n')
                with self.assertRaises(fragments.FragmentError) as cm:
                    fragments.load(self.root)
                self.assertIn("ai.toml", str(cm.exception))
                self.assertIn("keep_paths", str(cm.exception))
                self.assertNotIn("sconosciuta", str(cm.exception))

    def test_approved_needs_approved_skill(self):
        self.put("ai.toml", GOOD)
        f = fragments.load(self.root)[0]
        self.assertFalse(fragments.approved(f))
        self.skill("ai", "---\nname: rules-ai\n---\nR-AI-01 x\n")
        self.assertFalse(fragments.approved(f))
        self.skill("ai", "---\nname: rules-ai\napproved: 2026-11-01\n---\nR-AI-01 x\n")
        self.assertTrue(fragments.approved(f))

    def test_rules_from_skill(self):
        self.put("ai.toml", GOOD)
        f = fragments.load(self.root)[0]
        with self.assertRaises(fragments.FragmentError):
            fragments.rules(f)
        self.skill("ai", "---\nname: rules-ai\n---\nR-AI-02 b\nR-AI-01 [blocca] a\n")
        self.assertEqual(fragments.rules(f), (["R-AI-01", "R-AI-02"], ["R-AI-01"]))

    def test_parse_pattern_forms(self):
        P = fragments.Pattern
        for pat, want in (("**/ai/**", P("folder", "ai")), ("infra/**", P("root_folder", "infra")),
                          ("**/vercel.json", P("name", "vercel.json")),
                          ("**/Dockerfile*", P("name", "Dockerfile*")),
                          ("**/.dockerignore", P("name", ".dockerignore")),
                          ("**/ai", P("name", "ai")), ("**/ab*", P("name", "ab*"))):
            with self.subTest(pat=pat):
                self.assertEqual(fragments.parse_pattern(pat), want)

    def test_parse_pattern_rejects(self):
        for pat in ("**/*", "**/**", "**", "**/a*b",
                    "**/a*", "**/Dockerfile**", "**/x", "**/a/b", "/infra/**", "src/*/x/**",
                    "/src/x/**", "src//x/**", "a/../b/**", "./a/b/**", "a/./b/**", "a/b/../**",
                    "vercel.json", "**/.", "**/..", "**/./**", "**/a?b", "**/a[b]", "**/a\\b",
                    "!**/x/**", "**/*.{tsx,jsx}", "**/", "**/ x", "**/\u00e8.json", "**/a*/**"):
            with self.subTest(pat=pat):
                self.assertIsNone(fragments.parse_pattern(pat))

    def test_parse_pattern_root_path(self):
        # C3, decisione 2: una cartella alla radice con più livelli; `name` è il tratto intero.
        P = fragments.Pattern
        for pat, want in ((".github/workflows/**", P("root_path", ".github/workflows")),
                          ("scripts/ci/**", P("root_path", "scripts/ci")),
                          ("src/x/**", P("root_path", "src/x")),
                          ("a/b/c/**", P("root_path", "a/b/c")),
                          ("server/**", P("root_folder", "server"))):
            with self.subTest(pat=pat):
                self.assertEqual(fragments.parse_pattern(pat), want)
        self.put("ci.toml", '[profile]\npaths = [".github/workflows/**", "src/ai/**"]\n')
        (f,) = fragments.load(self.root)
        self.assertEqual(f.patterns, (P("root_path", ".github/workflows"),
                                      P("root_path", "src/ai")))

    def test_allow_prefixes_default_empty(self):
        self.put("ai.toml", GOOD)
        self.assertEqual(fragments.load(self.root)[0].allow_prefixes, ())

    def test_allow_prefixes_loaded(self):
        self.put("ci.toml", '[profile]\npaths = [".github/workflows/**"]\n'
                            '[detect]\nallow_prefixes = [".github/workflows/"]\n')
        self.assertEqual(fragments.load(self.root)[0].allow_prefixes, (".github/workflows/",))
        self.put("ci.toml", '[profile]\npaths = [".github/workflows/**"]\n[detect]\n'
                            'allow_prefixes = [".github/workflows/", ".github/actions/"]\n')
        self.assertEqual(fragments.load(self.root)[0].allow_prefixes,
                         (".github/workflows/", ".github/actions/"))

    def test_allow_prefixes_rejects_other_prefixes(self):
        from tollgate_flow import init
        for value in ('[".claude/"]', '[".github/tollgate/"]', '["docs/"]',
                      f'["{init.FOLDER}/"]', '[".github/workflows"]',
                      '".github/workflows/"', '[1]', '3'):
            with self.subTest(value=value):
                self.put("ci.toml", '[profile]\npaths = [".github/workflows/**"]\n'
                                    f'[detect]\nallow_prefixes = {value}\n')
                with self.assertRaises(fragments.FragmentError) as cm:
                    fragments.load(self.root)
                self.assertIn("ci.toml", str(cm.exception))
                self.assertIn("allow_prefixes", str(cm.exception))
                self.assertNotIn("sconosciuta", str(cm.exception))

    def test_allowable_prefixes_are_excluded_by_init(self):
        # Decisione 3: si può ammettere solo un prefisso che `init` altrimenti scarta.
        from tollgate_flow import init
        self.assertEqual(fragments.ALLOWABLE_PREFIXES, (".github/workflows/", ".github/actions/"))
        self.assertLessEqual(set(fragments.ALLOWABLE_PREFIXES), set(init.EXCLUDED_PREFIXES))

    def test_ext_pattern_parsed(self):
        P = fragments.Pattern
        for pat, want in (("**/*.tsx", P("ext", "tsx")), ("**/*.CSS", P("ext", "CSS")),
                          ("**/*.sql", P("ext", "sql")), ("**/*.json", P("ext", "json")),
                          ("**/*.Dockerfile", P("ext", "Dockerfile"))):
            with self.subTest(pat=pat):
                self.assertEqual(fragments.parse_pattern(pat), want)
        self.put("ai.toml", '[profile]\npaths = ["**/*.tsx", "**/components/**"]\n')
        (f,) = fragments.load(self.root)
        self.assertEqual(f.patterns, (P("ext", "tsx"), P("folder", "components")))

    def test_ext_rejects_bad_forms(self):
        for pat in ("**/*.", "**/*.module.css", "**/*.ts*", "**/x*.tsx", "*.tsx",
                    "src/**/*.tsx", "**/*.{tsx,jsx}", "**/**.tsx", "**/*.t-x"):
            with self.subTest(pat=pat):
                self.assertIsNone(fragments.parse_pattern(pat))
                self.put("ai.toml", f'[profile]\npaths = [{self.q(pat)}]\n')
                with self.assertRaises(fragments.FragmentError) as cm:
                    fragments.load(self.root)
                self.assertIn("ai.toml", str(cm.exception))
                self.assertIn("**/*.<estensione>", str(cm.exception))

    def test_parse_error_message(self):
        self.put("ai.toml", '[profile]\npaths = ["src/**/x"]\n')
        with self.assertRaises(fragments.FragmentError) as cm:
            fragments.load(self.root)
        self.assertEqual(str(cm.exception),
                         "ai.toml: i pattern di paths devono avere la forma **/<cartella>/**, "
                         "<cartella>/**, <cartella>/<cartella>/**, **/<nome-file> o "
                         "**/*.<estensione>")

    def test_load_accepts_three_forms(self):
        self.put("infra.toml", '[profile]\npaths = ["**/ai/**", "infra/**", "**/vercel.json"]\n')
        (f,) = fragments.load(self.root)
        P = fragments.Pattern
        self.assertEqual(f.patterns, (P("folder", "ai"), P("root_folder", "infra"),
                                      P("name", "vercel.json")))

    def test_load_approved_filters_unapproved(self):
        self.put("ai.toml", GOOD)
        self.put("zeta.toml", GOOD)
        self.skill("zeta", "---\nname: rules-zeta\napproved: 2026-11-01\n---\nR-ZETA-01 x\n")
        self.assertEqual([f.area for f in fragments.load_approved(self.root)], ["zeta"])

    def test_rules_unreadable_skill_raises(self):
        self.put("ai.toml", GOOD)
        f = fragments.load(self.root)[0]
        with self.assertRaises(fragments.FragmentError) as cm:
            fragments.rules(f)
        self.assertIn("rules-ai/SKILL.md", str(cm.exception))

    def test_fragment_profile_validates(self):
        self.put("ai.toml", GOOD)
        self.skill("ai", "---\nname: rules-ai\napproved: 2026-11-01\n---\n"
                         "R-AI-01 [blocca] a\nR-AI-02 b\n")
        f = fragments.load(self.root)[0]
        known, blocking = fragments.rules(f)
        profile = dict(f.profile, rules=known, blocking_rules=blocking)
        text = ('schema_version = 1\n\n[gate]\nmode = "protected"\n\n'
                + tomlout.table("profiles.ai", profile))
        cfg = config.load_config_text(text)
        self.assertEqual(cfg.warnings, [])
        self.assertEqual(cfg.get("profiles.ai.rules"), ["R-AI-01", "R-AI-02"])


class RealFragmentsTest(unittest.TestCase):
    """I frammenti veri del plugin (`templates/profiles/`)."""

    def test_real_fragments_load(self):
        found = {f.area: f for f in fragments.load(ROOT)}
        self.assertIn("ai", found)
        self.assertEqual(found["ai"].profile["agent"], "tollgate:implementer-ai")
        self.assertTrue(found["ai"].detect)
        self.assertIn("infra", found)
        self.assertEqual(found["infra"].profile["agent"], "tollgate:implementer-infra")
        self.assertFalse(found["infra"].detect)
        self.assertIn("backend", found)
        self.assertEqual(found["backend"].profile["agent"], "tollgate:implementer-backend")
        self.assertTrue(found["backend"].detect)
        self.assertEqual(found["backend"].exclude, ("supabase/",))
        self.assertIn("frontend", found)
        self.assertEqual(found["frontend"].profile["agent"], "tollgate:implementer-frontend")
        self.assertTrue(found["frontend"].detect)
        self.assertEqual(found["frontend"].patterns[2], fragments.Pattern("ext", "tsx"))
        self.assertIn("database", found)
        self.assertEqual(found["database"].profile["agent"], "tollgate:implementer-database")
        self.assertEqual(found["database"].profile["final_specialist"], "tollgate:final-database")
        self.assertTrue(found["database"].detect)
        self.assertEqual(found["database"].exclude, ())
        self.assertEqual(found["database"].patterns[3], fragments.Pattern("ext", "sql"))
        self.assertIn("security", found)
        self.assertEqual(found["security"].profile["agent"], "tollgate:implementer-security")
        self.assertEqual(found["security"].profile["final_specialist"], "tollgate:final-security")
        self.assertTrue(found["security"].detect)
        self.assertEqual(found["security"].exclude, ("supabase/",))
        self.assertTrue(found["security"].keep_paths)
        self.assertEqual(found["security"].patterns[1], fragments.Pattern("name", "middleware.*"))
        # C3: `ci` si riconosce dal percorso (decisione 6), vede i due prefissi di GitHub
        # (decisione 3) e tiene i suoi percorsi anche per i file trovati da altri (decisione 6).
        self.assertIn("ci", found)
        self.assertEqual(found["ci"].profile["agent"], "tollgate:implementer-ci")
        self.assertEqual(found["ci"].profile["final_specialist"], "tollgate:final-security")
        self.assertFalse(found["ci"].detect)
        self.assertEqual(found["ci"].exclude, ())
        self.assertTrue(found["ci"].keep_paths)
        self.assertEqual(found["ci"].allow_prefixes, fragments.ALLOWABLE_PREFIXES)
        self.assertEqual(found["ci"].patterns[0],
                         fragments.Pattern("root_path", ".github/workflows"))
        for area in ("ai", "infra", "backend", "frontend", "database", "security"):
            with self.subTest(area=area):
                self.assertEqual(found[area].allow_prefixes, ())
        for area in ("ai", "infra", "backend", "frontend", "database"):
            with self.subTest(area=area):
                self.assertFalse(found[area].keep_paths)

    def test_real_ai_fragment_approved(self):
        found = {f.area: f for f in fragments.load(ROOT)}
        self.assertTrue(fragments.approved(found["ai"]))

    def test_real_infra_fragment_approved(self):
        found = {f.area: f for f in fragments.load(ROOT)}
        self.assertTrue(fragments.approved(found["infra"]))

    def test_real_backend_fragment_approved(self):
        found = {f.area: f for f in fragments.load(ROOT)}
        self.assertTrue(fragments.approved(found["backend"]))

    def test_real_frontend_fragment_approved(self):
        found = {f.area: f for f in fragments.load(ROOT)}
        self.assertTrue(fragments.approved(found["frontend"]))

    def test_real_database_fragment_approved(self):
        found = {f.area: f for f in fragments.load(ROOT)}
        self.assertTrue(fragments.approved(found["database"]))

    def test_real_security_fragment_approved(self):
        found = {f.area: f for f in fragments.load(ROOT)}
        self.assertTrue(fragments.approved(found["security"]))

    def test_real_ci_fragment_approved(self):
        found = {f.area: f for f in fragments.load(ROOT)}
        self.assertTrue(fragments.approved(found["ci"]))


if __name__ == "__main__":
    unittest.main()
