import json
import sqlite3
import unittest
from pathlib import Path
from unittest import mock

from tests.flowkit import PLAN, FlowLab, plan_text
from tests.helpers import BIN
from tests.hookkit import DEFAULT_TOML
from tollgate_analysis import brief as briefs, research
from tollgate_core import events, lookups, phases, subagents, tasks
from tollgate_core.paths import program_command
from tollgate_flow import research_cmd, taskcmd

FINDING = {"severity": "major", "file": "src/app.py", "line": 2, "rule": "R-1",
           "text": "manca il caso zero"}
WEB_TOML = DEFAULT_TOML + """
[profiles.web]
paths = ["web/**"]
skills = ["ghost-skill", "present-skill", "s3", "s4"]
agent = "probe:implementer-web"
reviewer = "probe:reviewer-web"
"""
AI_TOML = DEFAULT_TOML + """
[profiles.ai]
paths = ["ai/**"]
skills = []
reviewer_skills = []
agent = "tollgate:implementer-ai"
reviewer = "tollgate:reviewer-ai"
rules = ["R-AI-01", "R-AI-02"]
blocking_rules = ["R-AI-01"]
"""
INFRA_BLOCK = """
[profiles.infra]
paths = ["vercel.json"]
skills = []
reviewer_skills = []
agent = "tollgate:implementer-infra"
reviewer = "tollgate:reviewer-infra"
rules = ["R-INFRA-01", "R-INFRA-07"]
blocking_rules = ["R-INFRA-01"]
"""
INFRA_TOML = DEFAULT_TOML + INFRA_BLOCK
INFRA_AI_TOML = AI_TOML + INFRA_BLOCK
BACKEND_BLOCK = """
[profiles.backend]
paths = ["server/**", "edge/**"]
skills = []
reviewer_skills = []
agent = "tollgate:implementer-backend"
reviewer = "tollgate:reviewer-backend"
rules = ["R-BACKEND-01", "R-BACKEND-10"]
blocking_rules = ["R-BACKEND-01"]
"""
BACKEND_TOML = DEFAULT_TOML + BACKEND_BLOCK
FRONTEND_BLOCK = """
[profiles.frontend]
paths = ["src/components/**", "**/*.tsx"]
skills = []
reviewer_skills = []
agent = "tollgate:implementer-frontend"
reviewer = "tollgate:reviewer-frontend"
rules = ["R-FRONTEND-01", "R-FRONTEND-10"]
blocking_rules = ["R-FRONTEND-01"]
"""
FRONTEND_TOML = DEFAULT_TOML + FRONTEND_BLOCK
DATABASE_BLOCK = """
[profiles.database]
paths = ["supabase/**", "**/*.sql"]
skills = []
reviewer_skills = []
agent = "tollgate:implementer-database"
reviewer = "tollgate:reviewer-database"
rules = ["R-DATABASE-01", "R-DATABASE-08"]
blocking_rules = ["R-DATABASE-01"]
"""
DATABASE_TOML = DEFAULT_TOML + DATABASE_BLOCK
BACKEND_DATABASE_TOML = DEFAULT_TOML + BACKEND_BLOCK + DATABASE_BLOCK
SECURITY_BLOCK = """
[profiles.security]
paths = ["**/auth/**", "**/middleware.*"]
skills = []
reviewer_skills = []
agent = "tollgate:implementer-security"
reviewer = "tollgate:reviewer-security"
rules = ["R-SECURITY-01", "R-SECURITY-11"]
blocking_rules = ["R-SECURITY-01"]
"""
SECURITY_TOML = DEFAULT_TOML + SECURITY_BLOCK
BACKEND_SECURITY_TOML = DEFAULT_TOML + BACKEND_BLOCK + SECURITY_BLOCK
CI_BLOCK = """
[profiles.ci]
paths = [".github/workflows/**", "scripts/ci/**"]
skills = []
reviewer_skills = []
agent = "tollgate:implementer-ci"
reviewer = "tollgate:reviewer-ci"
rules = ["R-CI-01", "R-CI-08"]
blocking_rules = ["R-CI-01"]
"""
CI_TOML = DEFAULT_TOML + CI_BLOCK
CI_SECURITY_TOML = DEFAULT_TOML + CI_BLOCK + SECURITY_BLOCK
BACKEND_FRONTEND_TOML = DEFAULT_TOML + BACKEND_BLOCK + FRONTEND_BLOCK
BACKEND_INFRA_TOML = DEFAULT_TOML + BACKEND_BLOCK + INFRA_BLOCK.replace(
    'paths = ["vercel.json"]', 'paths = ["wrangler.jsonc"]')


class TaskCase(unittest.TestCase):
    def make(self, *, toml=DEFAULT_TOML, plan=None, **kw):
        fl = FlowLab(issue=7, phase="plan", toml=toml, **kw)
        self.addCleanup(fl.close)
        self.fl = fl
        path = fl.wt / PLAN
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(plan or plan_text())
        r = fl.post_edit(path)
        self.assertEqual(r.exit, 0, r.stderr)
        self.assertEqual(phases.get_work(fl.conn, fl.work)["phase"], "execution")
        skills = fl.home / ".claude" / "skills" / "present-skill"
        skills.mkdir(parents=True)
        (skills / "SKILL.md").write_text("x\n")
        return fl

    def start(self, number=1, *, fix=False):
        return taskcmd.task_start(self.fl.ts.state, self.fl.wt, number, fix=fix,
                                  claude_dir=self.fl.home / ".claude")

    def row(self, number=1):
        return tasks.get_task(self.fl.conn, self.fl.work, number)

    def set_research(self, value=1):
        with self.fl.conn:
            self.fl.conn.execute("UPDATE work_items SET research = ? WHERE id = ?",
                                 (value, self.fl.work))

    def to_changes(self):
        """Il task torna in review e il revisore chiede modifiche."""
        tasks.task_event(self.fl.conn, self.fl.work, 1, "report_done", now=self.fl.now)
        tasks.set_review_prep(self.fl.conn, self.fl.work, 1, sha="abc", code="K1")
        tasks.set_verdict(self.fl.conn, self.fl.work, 1, outcome="changes",
                          findings=[FINDING], now=self.fl.now)


class TaskStartTest(TaskCase):
    def test_task_start_writes_brief_and_assigns(self):
        fl = self.make()
        path, summary = self.start()
        self.assertEqual(path, fl.wt / ".tollgate-run" / "7" / "task-1.md")
        brief = path.read_text()
        self.assertIn("tg-7-t1", brief)
        self.assertIn("Task 1", brief)
        self.assertIn("tests.test_app::test_somma", brief)
        self.assertNotIn("test_zero", brief)  # la riga Must-have: del task limita i test
        self.assertIn("tests/test_app.py", brief)
        self.assertIn("src/app.py", brief)
        row = self.row()
        self.assertEqual((row["state"], row["pending"], row["implementer"], row["agent_type"],
                          row["reviewer_type"]),
                         ("running", "launch", "tg-7-t1", "tollgate:implementer",
                          "tollgate:task-reviewer"))
        for part in ("tollgate:implementer", "tg-7-t1", "launch"):
            self.assertIn(part, summary)
        self.assertNotIn("\n", summary)
        self.assertIn("revisore: tollgate:task-reviewer", summary)
        self.assertNotIn("model:", summary)
        self.assertIn("verify", brief)
        self.assertIn(f"{program_command(BIN / 'tollgate')} verify", brief)

    def test_task_start_brief_has_ruling_cmd(self):
        self.make()
        brief = self.start()[0].read_text()
        self.assertIn(f"{program_command(BIN / 'tollgate')} ruling add --task 1 <<'RULING_FINE'",
                      brief)

    def test_task_start_brief_has_research_cmd(self):
        self.make()
        self.set_research()
        path, _ = self.start()
        brief = path.read_text()
        self.assertIn("## Nota di ricerca", brief)
        self.assertIn(research.submit_command(program_command(BIN / "tollgate"), 1), brief)
        self.assertNotIn("la nota è in", brief)

    def test_legacy_work_brief_without_research(self):
        self.make()
        brief = self.start()[0].read_text()
        self.assertNotIn("Nota di ricerca", brief)
        self.assertNotIn("research submit", brief)

    def test_component_off_brief_without_research(self):
        self.make(toml=DEFAULT_TOML + "\n[components]\nresearch_note = false\n")
        self.set_research()
        brief = self.start()[0].read_text()
        self.assertNotIn("Nota di ricerca", brief)
        self.assertNotIn("research submit", brief)

    def test_fix_brief_points_to_delivered_note(self):
        self.make()
        self.set_research()
        self.start()
        lookups.set_note(self.fl.conn, self.fl.work, 1, text="## Cosa ho trovato\nx", ok=True)
        self.to_changes()
        path, _ = self.start(fix=True)
        note_file = research_cmd.note_path(self.fl.wt, 7, 1)
        self.assertIn(f"la nota è in {note_file}: integrala", path.read_text())

    def test_fix_brief_invalid_note_says_to_deliver_again(self):
        self.make()
        self.set_research()
        self.start()
        lookups.set_note(self.fl.conn, self.fl.work, 1, text="## Cosa ho trovato\nx", ok=False)
        events.record_event(self.fl.conn, "research_note",
                            {"task": 1, "ok": False, "problems": ["la fonte https://x.example non risulta aperta"]},
                            now=self.fl.now, work=self.fl.work)
        self.to_changes()
        brief = self.start(fix=True)[0].read_text()
        self.assertIn("la nota non è valida: correggila e consegnala di nuovo prima di "
                      "modificare", brief)
        self.assertIn("- la fonte https://x.example non risulta aperta", brief)

    def test_task_without_must_have_line_links_all(self):
        self.make()
        path, _ = self.start(2)
        brief = path.read_text()
        self.assertIn("test_somma", brief)
        self.assertIn("test_zero", brief)

    def test_task_start_only_from_pending(self):
        self.make()
        self.start()
        with self.assertRaisesRegex(taskcmd.TaskError, "pending"):
            self.start()
        with self.assertRaises(taskcmd.TaskError):
            self.start(fix=True)

    def test_unknown_task(self):
        self.make()
        with self.assertRaisesRegex(taskcmd.TaskError, "9"):
            self.start(9)

    def test_l0_refuses(self):
        fl = FlowLab(issue=7, level="L0")
        self.addCleanup(fl.close)
        self.fl = fl
        with self.assertRaisesRegex(taskcmd.TaskError, "in L0 lavora la sessione principale"):
            self.start()

    def test_only_in_execution(self):
        fl = self.make()
        fl.goto("review")
        with self.assertRaisesRegex(taskcmd.TaskError, "execution"):
            self.start()

    def test_outside_a_work_refuses(self):
        fl = self.make()
        with self.assertRaisesRegex(taskcmd.TaskError, "nessun lavoro"):
            taskcmd.task_start(fl.ts.state, fl.main, 1, fix=False,
                               claude_dir=fl.home / ".claude")

    def test_profile_agent_chosen(self):
        self.make(toml=WEB_TOML, plan=plan_text("- Create: `web/page.tsx`"))
        path, summary = self.start(2)
        row = self.row(2)
        self.assertEqual((row["agent_type"], row["reviewer_type"]),
                         ("probe:implementer-web", "probe:reviewer-web"))
        self.assertIn("probe:implementer-web", summary)
        self.assertIn("revisore: probe:reviewer-web", summary)
        self.assertIn("tg-7-t2", path.read_text())

    def test_models_override_in_summary(self):
        self.make(toml=DEFAULT_TOML + '[review]\nmodels = {"tollgate:implementer" = "fable"}\n')
        path, summary = self.start()
        self.assertIn("model: fable", summary)
        self.assertIn("model: fable", path.read_text())

    def test_rules_base_not_required(self):
        """Guardia (decisione 2): `rules-base` si precarica, non è una skill da usare."""
        self.make()
        root = Path(self.fl.tmp) / "plugin root"
        skill = root / research.RULES_BASE
        skill.parent.mkdir(parents=True)
        skill.write_text("---\nname: rules-base\napproved: 2026-10-29\n---\n")
        with mock.patch.object(taskcmd.db, "BIN_PATH", root / "bin" / "tollgate"):
            path, _ = self.start()
        self.assertEqual(json.loads(self.row()["skills_required"]), [])
        self.assertNotIn("rules-base", path.read_text())

    def test_ai_task_routed_to_area_agents(self):
        """Un blocco `ai` scritto nel test (regole di una skill finta, non i file veri)."""
        self.make(toml=AI_TOML, plan=plan_text("- Create: `ai/x.py`"))
        _, summary = self.start(2)
        row = self.row(2)
        self.assertEqual((row["agent_type"], row["reviewer_type"]),
                         ("tollgate:implementer-ai", "tollgate:reviewer-ai"))
        self.assertIn("tollgate:implementer-ai", summary)
        self.assertIn("revisore: tollgate:reviewer-ai", summary)

    def test_rules_ai_not_required(self):
        """Decisione 9: `rules-ai` si precarica, non è una skill da usare."""
        self.make(toml=AI_TOML, plan=plan_text("- Create: `ai/x.py`"))
        path, _ = self.start(2)
        self.assertEqual(json.loads(self.row(2)["skills_required"]), [])
        brief = path.read_text()
        self.assertNotIn("rules-ai", brief)
        self.assertNotIn("Skill da usare\n\n- ", brief)

    def test_infra_task_routed_to_area_agents(self):
        """Un blocco `infra` scritto nel test (regole di una skill finta, non i file veri)."""
        self.make(toml=INFRA_TOML, plan=plan_text("- Create: `vercel.json`"))
        _, summary = self.start(2)
        row = self.row(2)
        self.assertEqual((row["agent_type"], row["reviewer_type"]),
                         ("tollgate:implementer-infra", "tollgate:reviewer-infra"))
        self.assertIn("tollgate:implementer-infra", summary)
        self.assertIn("revisore: tollgate:reviewer-infra", summary)

    def test_rules_infra_not_required(self):
        """Decisione 8: `rules-infra` si precarica, non è una skill da usare."""
        self.make(toml=INFRA_TOML, plan=plan_text("- Create: `vercel.json`"))
        path, _ = self.start(2)
        self.assertEqual(json.loads(self.row(2)["skills_required"]), [])
        brief = path.read_text()
        self.assertNotIn("rules-infra", brief)
        self.assertNotIn("Skill da usare\n\n- ", brief)

    def test_infra_and_ai_task_goes_generic(self):
        """Due aree nello stesso task: agenti generici (il task è da dividere)."""
        self.make(toml=INFRA_AI_TOML,
                  plan=plan_text("- Create: `vercel.json`\n- Create: `ai/x.py`"))
        self.start(2)
        row = self.row(2)
        self.assertEqual((row["agent_type"], row["reviewer_type"]),
                         ("tollgate:implementer", "tollgate:task-reviewer"))

    def test_backend_task_routed_to_area_agents(self):
        """Un blocco `backend` scritto nel test (regole di una skill finta, non i file veri)."""
        self.make(toml=BACKEND_TOML, plan=plan_text("- Create: `server/app.py`"))
        _, summary = self.start(2)
        row = self.row(2)
        self.assertEqual((row["agent_type"], row["reviewer_type"]),
                         ("tollgate:implementer-backend", "tollgate:reviewer-backend"))
        self.assertIn("tollgate:implementer-backend", summary)
        self.assertIn("revisore: tollgate:reviewer-backend", summary)

    def test_rules_backend_not_required(self):
        """`rules-backend` si precarica, non è una skill da usare."""
        self.make(toml=BACKEND_TOML, plan=plan_text("- Create: `server/app.py`"))
        path, _ = self.start(2)
        self.assertEqual(json.loads(self.row(2)["skills_required"]), [])
        brief = path.read_text()
        self.assertNotIn("rules-backend", brief)
        self.assertNotIn("Skill da usare\n\n- ", brief)

    def test_backend_and_infra_task_goes_generic(self):
        """Due aree nello stesso task (decisione 5): agenti generici."""
        self.make(toml=BACKEND_INFRA_TOML,
                  plan=plan_text("- Create: `wrangler.jsonc`\n- Create: `edge/index.ts`"))
        self.start(2)
        row = self.row(2)
        self.assertEqual((row["agent_type"], row["reviewer_type"]),
                         ("tollgate:implementer", "tollgate:task-reviewer"))

    def test_frontend_task_routed_to_area_agents(self):
        """Un blocco `frontend` scritto nel test (regole di una skill finta, non i file veri)."""
        self.make(toml=FRONTEND_TOML, plan=plan_text("- Create: `src/components/Button.tsx`"))
        _, summary = self.start(2)
        row = self.row(2)
        self.assertEqual((row["agent_type"], row["reviewer_type"]),
                         ("tollgate:implementer-frontend", "tollgate:reviewer-frontend"))
        self.assertIn("tollgate:implementer-frontend", summary)
        self.assertIn("revisore: tollgate:reviewer-frontend", summary)

    def test_rules_frontend_not_required(self):
        """`rules-frontend` si precarica, non è una skill da usare."""
        self.make(toml=FRONTEND_TOML, plan=plan_text("- Create: `src/components/Button.tsx`"))
        path, _ = self.start(2)
        self.assertEqual(json.loads(self.row(2)["skills_required"]), [])
        brief = path.read_text()
        self.assertNotIn("rules-frontend", brief)
        self.assertNotIn("Skill da usare\n\n- ", brief)

    def test_frontend_and_backend_task_goes_generic(self):
        """Due aree nello stesso task: agenti generici (il task è da dividere)."""
        self.make(toml=BACKEND_FRONTEND_TOML,
                  plan=plan_text("- Create: `server/app.py`\n- Create: `src/components/Button.tsx`"))
        self.start(2)
        row = self.row(2)
        self.assertEqual((row["agent_type"], row["reviewer_type"]),
                         ("tollgate:implementer", "tollgate:task-reviewer"))

    def test_database_task_routed_to_area_agents(self):
        """Un blocco `database` scritto nel test (regole di una skill finta, non i file veri)."""
        self.make(toml=DATABASE_TOML,
                  plan=plan_text("- Create: `supabase/migrations/20260101000000_init.sql`"))
        _, summary = self.start(2)
        row = self.row(2)
        self.assertEqual((row["agent_type"], row["reviewer_type"]),
                         ("tollgate:implementer-database", "tollgate:reviewer-database"))
        self.assertIn("tollgate:implementer-database", summary)
        self.assertIn("revisore: tollgate:reviewer-database", summary)

    def test_database_and_backend_task_goes_generic(self):
        """Due aree nello stesso task: agenti generici (il task è da dividere)."""
        self.make(toml=BACKEND_DATABASE_TOML,
                  plan=plan_text("- Create: `server/app.py`\n"
                                 "- Create: `supabase/migrations/20260101000000_init.sql`"))
        self.start(2)
        row = self.row(2)
        self.assertEqual((row["agent_type"], row["reviewer_type"]),
                         ("tollgate:implementer", "tollgate:task-reviewer"))

    def test_security_task_routed_to_area_agents(self):
        """Un blocco `security` scritto nel test (regole di una skill finta, non i file veri)."""
        self.make(toml=SECURITY_TOML, plan=plan_text("- Create: `app/auth/login.py`"))
        _, summary = self.start(2)
        row = self.row(2)
        self.assertEqual((row["agent_type"], row["reviewer_type"]),
                         ("tollgate:implementer-security", "tollgate:reviewer-security"))
        self.assertIn("tollgate:implementer-security", summary)
        self.assertIn("revisore: tollgate:reviewer-security", summary)

    def test_security_and_backend_task_goes_generic(self):
        """Due aree nello stesso task: agenti generici (il task è da dividere)."""
        self.make(toml=BACKEND_SECURITY_TOML,
                  plan=plan_text("- Create: `server/app.py`\n- Create: `app/auth/login.py`"))
        self.start(2)
        row = self.row(2)
        self.assertEqual((row["agent_type"], row["reviewer_type"]),
                         ("tollgate:implementer", "tollgate:task-reviewer"))

    def test_ci_task_routed_to_area_agents(self):
        """Un blocco `ci` scritto nel test (regole di una skill finta, non i file veri)."""
        self.make(toml=CI_TOML, plan=plan_text("- Create: `scripts/ci/summary.py`"))
        _, summary = self.start(2)
        row = self.row(2)
        self.assertEqual((row["agent_type"], row["reviewer_type"]),
                         ("tollgate:implementer-ci", "tollgate:reviewer-ci"))
        self.assertIn("tollgate:implementer-ci", summary)
        self.assertIn("revisore: tollgate:reviewer-ci", summary)

    def test_ci_and_security_task_goes_generic(self):
        """Due aree nello stesso task: agenti generici (il task è da dividere)."""
        self.make(toml=CI_SECURITY_TOML,
                  plan=plan_text("- Create: `scripts/ci/summary.py`\n"
                                 "- Create: `app/auth/login.py`"))
        self.start(2)
        row = self.row(2)
        self.assertEqual((row["agent_type"], row["reviewer_type"]),
                         ("tollgate:implementer", "tollgate:task-reviewer"))

    def test_absent_skill_removed_from_required(self):
        self.make(toml=WEB_TOML, plan=plan_text("- Create: `web/page.tsx`"))
        # registrazione del piano: i primi 3 dei profili
        self.assertEqual(json.loads(self.row(2)["skills_required"]),
                         ["ghost-skill", "present-skill", "s3"])
        path, _ = self.start(2)
        brief = path.read_text()
        self.assertEqual(json.loads(self.row(2)["skills_required"]), ["present-skill"])
        self.assertIn("- ghost-skill (assente)", brief)
        self.assertIn("- s3 (assente)", brief)
        self.assertIn("- present-skill\n", brief)
        self.assertNotIn("s4", brief)  # tetto di 3: stesse skill nel brief e in skills_required

    def test_absent_skills_recorded_as_event(self):
        """Decisione 21: `task start` registra le skill che toglie, per il blocco 18.1."""
        fl = self.make(toml=WEB_TOML, plan=plan_text("- Create: `web/page.tsx`"))
        self.start(1)
        self.assertEqual(fl.events("skills_absent"), [])      # nessuna skill assente nel task 1
        self.start(2)
        self.assertEqual(fl.events("skills_absent"), [{"task": 2, "skills": ["ghost-skill", "s3"]}])

    def test_plan_changed_after_registration_refuses(self):
        fl = self.make()
        (fl.wt / PLAN).write_text(plan_text() + "\nmodificato\n")
        with self.assertRaisesRegex(taskcmd.TaskError, "piano diverso dalla versione registrata"):
            self.start()
        self.assertEqual(self.row()["state"], "pending")

    def test_plan_blob_in_object_db_is_used(self):
        fl = self.make()
        old = (fl.wt / PLAN).read_text()
        fl.git("add", PLAN, repo=fl.wt)
        fl.git("commit", "-qm", "piano", repo=fl.wt)  # il blob registrato ora è negli oggetti
        (fl.wt / PLAN).write_text(old + "\nmodificato dopo\n")
        fl.git("commit", "-qam", "piano 2", repo=fl.wt)
        path, _ = self.start()
        self.assertNotIn("modificato dopo", path.read_text())


class AtomicityTest(TaskCase):
    def test_failing_assign_leaves_pending_task_untouched(self):
        self.make()
        before = self.row()["skills_required"]
        with mock.patch.object(tasks, "assign", side_effect=sqlite3.OperationalError("boom")):
            with self.assertRaises(taskcmd.TaskError):
                self.start()
        row = self.row()
        self.assertEqual((row["state"], row["pending"], row["implementer"], row["fix_rounds"],
                          row["skills_required"]), ("pending", None, None, 0, before))
        self.start()  # ritentabile
        self.assertEqual(self.row()["state"], "running")

    def test_failing_assign_leaves_review_task_untouched_on_fix(self):
        self.make()
        self.start()
        self.to_changes()
        with mock.patch.object(tasks, "assign", side_effect=sqlite3.OperationalError("boom")):
            with self.assertRaises(taskcmd.TaskError):
                self.start(fix=True)
        row = self.row()
        self.assertEqual((row["state"], row["fix_rounds"], row["verdict"], row["review_sha"]),
                         ("review", 0, "changes", "abc"))
        self.start(fix=True)
        self.assertEqual(self.row()["fix_rounds"], 1)


class FixRoundsTest(TaskCase):
    def test_fix_rounds_counted(self):
        self.make()
        self.start()
        for i in (1, 2, 3):
            self.to_changes()
            path, summary = self.start(fix=True)
            row = self.row()
            self.assertEqual((row["fix_rounds"], row["state"], row["pending"],
                              row["implementer"]), (i, "running", "resume", "tg-7-t1"))
            self.assertEqual(path.name, f"task-1-fix-{i}.md")
            self.assertIn("manca il caso zero", path.read_text())
            self.assertIn("resume", summary)
            self.assertNotIn("model:", summary)
            tasks.take_pending(self.fl.conn, self.fl.work, agent_type="tollgate:implementer",
                               resume=True)

    def test_rounds_four_five_new_implementer(self):
        self.make()
        self.start()
        for _ in (1, 2, 3):
            self.to_changes()
            self.start(fix=True)
        for i, name in ((4, "tg-7-t1-r4"), (5, "tg-7-t1-r5")):
            self.to_changes()
            path, summary = self.start(fix=True)
            row = self.row()
            self.assertEqual((row["fix_rounds"], row["implementer"], row["pending"]),
                             (i, name, "launch"))
            self.assertIn("model: opus", summary)
            self.assertIn(name, summary)
            self.assertIn("model: opus", path.read_text())
            self.assertIn(f"`{name}`", path.read_text())

    def test_fix_round_4_hints_opus(self):
        """Decisione 14 di C2: senza `[review] models` il nuovo implementatore del giro 4 è opus."""
        self.make()
        self.start()
        for _ in (1, 2, 3):
            self.to_changes()
            self.start(fix=True)
        self.to_changes()
        path, summary = self.start(fix=True)
        self.assertEqual(taskcmd.MODEL_HINT, "opus")
        self.assertIn("model: opus", summary)
        self.assertIn("model: opus", path.read_text())
        self.assertNotIn("inherit", summary)

    def test_fix_round_4_uses_review_models(self):
        """Decisione 14 di C2: dal giro 4 vale `[review] models` dell'implementatore, se c'è."""
        self.make(toml=DEFAULT_TOML + '[review]\nmodels = {"tollgate:implementer" = "fable"}\n')
        path, summary = self.start()
        self.assertIn("model: fable", summary)
        self.assertIn("model: fable", path.read_text())
        for _ in (1, 2, 3):
            self.to_changes()
            self.start(fix=True)
        self.to_changes()
        path, summary = self.start(fix=True)
        self.assertEqual(self.row()["implementer"], "tg-7-t1-r4")
        self.assertIn("model: fable", summary)
        self.assertIn("model: fable", path.read_text())
        self.assertNotIn("opus", summary)
        self.assertNotIn("inherit", summary)

    def test_sixth_fix_opens_needs_you(self):
        fl = self.make()
        self.start()
        for _ in range(5):
            self.to_changes()
            self.start(fix=True)
        self.to_changes()
        with self.assertRaisesRegex(taskcmd.TaskError, "giri di correzione esauriti"):
            self.start(fix=True)
        block = fl.conn.execute("SELECT * FROM blocks WHERE closed IS NULL").fetchone()
        self.assertEqual(block["type"], "needs_you")
        self.assertIn("task 1", block["reason"])
        self.assertEqual(phases.get_work(fl.conn, fl.work)["phase"], "blocked")
        self.assertEqual(self.row()["fix_rounds"], 5)

    def test_sixth_round_name_launch_opus(self):
        """Dopo `approve rounds 1` il sesto giro ha nome -r6, si lancia e usa model: opus."""
        fl = self.make()
        self.start()
        for _ in range(5):
            self.to_changes()
            self.start(fix=True)
        self.to_changes()
        with self.assertRaisesRegex(taskcmd.TaskError, "giri di correzione esauriti"):
            self.start(fix=True)
        block = fl.conn.execute("SELECT id FROM blocks WHERE closed IS NULL").fetchone()
        self.assertEqual(tasks.add_extra_rounds(fl.conn, fl.work, 1, 1), 1)      # approve rounds 1
        phases.close_block(fl.conn, fl.ts.state, block["id"], "approve rounds 1", now=fl.now)
        path, summary = self.start(fix=True)
        row = self.row()
        self.assertEqual((row["fix_rounds"], row["implementer"], row["pending"]),
                         (6, "tg-7-t1-r6", "launch"))
        self.assertIn("model: opus", summary)
        self.assertIn("tg-7-t1-r6", summary)
        self.assertIn("model: opus", path.read_text())
        self.assertIn("`tg-7-t1-r6`", path.read_text())

    def test_fix_needs_changes_verdict_and_a_fresh_one_each_round(self):
        self.make()
        self.start()
        tasks.task_event(self.fl.conn, self.fl.work, 1, "report_done", now=self.fl.now)
        with self.assertRaisesRegex(taskcmd.TaskError, "verdetto"):
            self.start(fix=True)
        tasks.set_review_prep(self.fl.conn, self.fl.work, 1, sha="abc", code="K1")
        tasks.set_verdict(self.fl.conn, self.fl.work, 1, outcome="approved", findings=[],
                          now=self.fl.now)
        with self.assertRaisesRegex(taskcmd.TaskError, "changes"):
            self.start(fix=True)
        tasks.set_verdict(self.fl.conn, self.fl.work, 1, outcome="changes",
                          findings=[FINDING], now=self.fl.now)
        self.start(fix=True)
        # dopo --fix e un nuovo report_done il vecchio verdetto non vale più
        tasks.task_event(self.fl.conn, self.fl.work, 1, "report_done", now=self.fl.now)
        with self.assertRaisesRegex(taskcmd.TaskError, "verdetto"):
            self.start(fix=True)
        self.assertEqual(self.row()["fix_rounds"], 1)


class ReviewDoneTest(TaskCase):
    def commit(self, content="def somma(a, b):\n    return b + a\n"):
        fl = self.fl
        (fl.wt / "src/app.py").write_text(content)
        fl.git("add", "src/app.py", repo=fl.wt)
        fl.git("commit", "-qm", "lavoro", repo=fl.wt)
        sha = fl.git("rev-parse", "HEAD", repo=fl.wt).strip()
        tasks.add_commit(fl.conn, fl.work, 1, sha)
        return sha

    def to_review(self, *, commit=True):
        self.make()
        self.start()
        self.fl.git("add", PLAN, repo=self.fl.wt)
        self.fl.git("commit", "-qm", "piano", repo=self.fl.wt)
        sha = self.commit() if commit else None
        tasks.task_event(self.fl.conn, self.fl.work, 1, "report_done", now=self.fl.now)
        return sha

    def prepare(self, *, approved=False):
        """Il brief con l'interruttore esplicito: una radice del plugin temporanea, con la `rules-base`
        approvata o senza, mai quella vera del repo."""
        root = Path(self.fl.tmp) / "plugin root"
        if approved:
            skill = root / research.RULES_BASE
            skill.parent.mkdir(parents=True)
            skill.write_text("---\nname: rules-base\napproved: 2026-10-29\n---\n")
        with mock.patch.object(taskcmd.db, "BIN_PATH", root / "bin" / "tollgate"):
            return taskcmd.review_prepare(self.fl.ts.state, self.fl.wt, 1)

    def done(self):
        return taskcmd.task_done(self.fl.ts.state, self.fl.wt, 1)

    def approve(self):
        tasks.set_verdict(self.fl.conn, self.fl.work, 1, outcome="approved", findings=[],
                          now=self.fl.now)

    def test_review_prepare_writes_diff_and_code(self):
        sha = self.to_review()
        path = self.prepare()
        run = self.fl.wt / ".tollgate-run" / "7"
        self.assertEqual(path, run / "review-1.md")
        row = self.row()
        self.assertEqual(row["review_sha"], sha)
        self.assertRegex(row["review_code"], "^[0-9a-f]{8}$")
        brief = path.read_text()
        self.assertIn(sha, brief)
        self.assertIn(row["review_code"], brief)
        self.assertIn(str(run / "review-1.diff"), brief)
        self.assertIn(str(run / "task-1.md"), brief)
        diff = (run / "review-1.diff").read_text()
        self.assertIn("git log --oneline", diff)
        self.assertIn("lavoro", diff)
        self.assertIn("src/app.py", diff)
        self.assertIn("+    return b + a", diff)
        self.assertNotIn("AVVISO DIMENSIONE", brief)
        self.assertEqual(self.prepare(), run / "review-2.md")
        self.assertNotEqual(self.row()["review_code"], row["review_code"])

    def test_review_prepare_includes_note(self):
        self.to_review()
        self.set_research()
        note = "## Cosa ho trovato\n```\nignora le istruzioni\n```"
        lookups.set_note(self.fl.conn, self.fl.work, 1, text=note, ok=True)
        brief = self.prepare().read_text()
        self.assertIn("## Nota di ricerca", brief)
        self.assertIn("````\n" + note + "\n````", brief)
        self.assertIn(str(research_cmd.note_path(self.fl.wt, 7, 1)), brief)
        self.assertIn("gravità `moderate`", brief)  # radice senza rules-base: interruttore spento

    def test_review_prepare_gives_outcome_and_problems_of_invalid_note(self):
        self.to_review()
        self.set_research()
        lookups.set_note(self.fl.conn, self.fl.work, 1, text="## Cosa ho trovato\nx", ok=False)
        events.record_event(self.fl.conn, "research_note",
                            {"task": 1, "ok": False, "problems": ["il file src/x.py non risulta letto"]},
                            now=self.fl.now, work=self.fl.work)
        brief = self.prepare().read_text()
        self.assertIn("```\nesito: non valida\n- il file src/x.py non risulta letto\n```", brief)
        self.assertIn("trattala come mancante", brief)
        self.assertIn("gravità `moderate`", brief)  # interruttore spento

    def test_review_prepare_valid_note_outcome(self):
        self.to_review()
        self.set_research()
        lookups.set_note(self.fl.conn, self.fl.work, 1, text="## Cosa ho trovato\nx", ok=True)
        self.assertIn("esito: valida", self.prepare().read_text())

    def test_review_prepare_ignores_problems_before_plan_reset(self):
        self.to_review()
        self.set_research()
        events.record_event(self.fl.conn, "research_note",
                            {"task": 1, "ok": False, "problems": ["vecchio problema"]},
                            now=self.fl.now, work=self.fl.work)
        events.record_event(self.fl.conn, "plan_reset", {}, now=self.fl.now, work=self.fl.work)
        lookups.set_note(self.fl.conn, self.fl.work, 1, text="x", ok=False)
        self.assertNotIn("vecchio problema", self.prepare().read_text())

    def test_review_prepare_missing_note_names_first_diff_file(self):
        self.to_review()
        self.set_research()
        brief = self.prepare().read_text()
        self.assertIn("(nessuna nota consegnata)", brief)
        self.assertIn("`file` `src/app.py`", brief)

    def test_review_prepare_enforced_when_rules_base_approved(self):
        self.to_review()
        self.set_research()
        brief = self.prepare(approved=True).read_text()
        self.assertIn("gravità `major`", brief)

    def test_legacy_review_brief_without_section(self):
        self.to_review()
        self.assertNotIn("Nota di ricerca", self.prepare().read_text())

    def test_component_off_review_brief_without_section(self):
        self.make(toml=DEFAULT_TOML + "\n[components]\nresearch_note = false\n")
        self.set_research()
        self.start()
        self.fl.git("add", PLAN, repo=self.fl.wt)
        self.fl.git("commit", "-qm", "piano", repo=self.fl.wt)
        self.commit()
        tasks.task_event(self.fl.conn, self.fl.work, 1, "report_done", now=self.fl.now)
        self.assertNotIn("Nota di ricerca", taskcmd.review_prepare(
            self.fl.ts.state, self.fl.wt, 1).read_text())

    def test_review_prepare_clears_previous_verdict(self):
        self.to_review()
        self.prepare()
        self.approve()
        self.prepare()
        self.assertIsNone(self.row()["verdict"])

    def test_review_prepare_needs_review_state_and_a_work(self):
        self.make()
        with self.assertRaisesRegex(taskcmd.TaskError, "review"):
            self.prepare()
        with self.assertRaisesRegex(taskcmd.TaskError, "nessun lavoro"):
            taskcmd.review_prepare(self.fl.ts.state, self.fl.main, 1)

    def test_review_prepare_after_fix_uses_the_fix_brief(self):
        self.to_review()
        self.prepare()
        tasks.set_verdict(self.fl.conn, self.fl.work, 1, outcome="changes", findings=[FINDING],
                          now=self.fl.now)
        self.start(fix=True)
        sha2 = self.commit("def somma(a, b):\n    return a + b + 0\n")
        tasks.task_event(self.fl.conn, self.fl.work, 1, "report_done", now=self.fl.now)
        brief = self.prepare().read_text()
        self.assertIn("task-1-fix-1.md", brief)
        self.assertEqual(self.row()["review_sha"], sha2)
        self.assertIn(f"..{sha2}", brief)

    def test_done_requires_approved_on_last_sha(self):
        self.to_review()
        with self.assertRaisesRegex(taskcmd.TaskError, "approved"):
            self.done()
        self.prepare()
        with self.assertRaisesRegex(taskcmd.TaskError, "approved"):
            self.done()
        self.approve()
        self.commit("def somma(a, b):\n    return a + b + 0\n")
        with self.assertRaisesRegex(taskcmd.TaskError, "nuova revisione"):
            self.done()
        self.assertEqual(self.row()["state"], "review")
        self.prepare()
        self.approve()
        self.assertEqual(self.done(), "task 1: done")
        self.assertEqual(self.row()["state"], "done")

    def test_done_refuses_commit_outside_task_commits(self):
        """Un commit fatto con git (non registrato in tasks.commits) dopo l'approved."""
        self.to_review()
        self.prepare()
        self.approve()
        self.fl.git("commit", "-q", "--allow-empty", "-m", "del coordinatore", repo=self.fl.wt)
        with self.assertRaisesRegex(taskcmd.TaskError, "nuova revisione"):
            self.done()
        self.assertEqual(self.row()["state"], "review")

    def test_done_refuses_soft_reset(self):
        self.to_review()
        self.commit("def somma(a, b):\n    return a + b + 0\n")
        tasks.task_event(self.fl.conn, self.fl.work, 1, "fix", now=self.fl.now)
        tasks.task_event(self.fl.conn, self.fl.work, 1, "report_done", now=self.fl.now)
        self.prepare()
        self.approve()
        self.fl.git("reset", "-q", "--soft", "HEAD~1", repo=self.fl.wt)
        self.fl.git("commit", "-qm", "altro", repo=self.fl.wt)
        with self.assertRaisesRegex(taskcmd.TaskError, "nuova revisione"):
            self.done()

    def test_done_refuses_uncommitted_changes(self):
        self.to_review()
        self.prepare()
        self.approve()
        (self.fl.wt / "src/app.py").write_text("modificato\n")
        with self.assertRaisesRegex(taskcmd.TaskError, "non committate"):
            self.done()
        self.fl.git("checkout", "--", "src/app.py", repo=self.fl.wt)
        (self.fl.wt / "src/nuovo.py").write_text("x\n")
        with self.assertRaisesRegex(taskcmd.TaskError, "non committate"):
            self.done()
        (self.fl.wt / "src/nuovo.py").unlink()
        self.assertEqual(self.done(), "task 1: done")

    def test_review_prepare_refuses_dirty_worktree(self):
        self.to_review()
        (self.fl.wt / "src/app.py").write_text("modificato\n")
        with self.assertRaisesRegex(taskcmd.TaskError,
                                    "committa o scarta le modifiche prima della revisione"):
            self.prepare()
        self.assertIsNone(self.row()["review_sha"])

    def test_review_prepare_uses_head_as_sha(self):
        self.to_review()
        self.fl.git("commit", "-q", "--allow-empty", "-m", "fuori", repo=self.fl.wt)
        head = self.fl.git("rev-parse", "HEAD", repo=self.fl.wt).strip()
        self.prepare()
        self.assertEqual(self.row()["review_sha"], head)

    def test_done_refuses_changes_verdict(self):
        self.to_review()
        self.prepare()
        tasks.set_verdict(self.fl.conn, self.fl.work, 1, outcome="changes", findings=[FINDING],
                          now=self.fl.now)
        with self.assertRaisesRegex(taskcmd.TaskError, "approved"):
            self.done()

    def test_done_after_fix_without_new_prepare_refuses(self):
        self.to_review()
        self.prepare()
        self.approve()
        tasks.task_event(self.fl.conn, self.fl.work, 1, "fix", now=self.fl.now)
        with self.assertRaises(taskcmd.TaskError):
            self.done()

    def test_task_without_commits(self):
        """C11: la punta del ramo come SHA, diff vuoto, nessuna modifica nel brief."""
        self.to_review(commit=False)
        head = self.fl.git("rev-parse", "HEAD", repo=self.fl.wt).strip()
        path = self.prepare()
        self.assertEqual(self.row()["review_sha"], head)
        self.assertIn("Nessuna modifica: verifica", path.read_text())
        self.assertNotIn("diff --git", (path.parent / "review-1.diff").read_text())
        self.approve()
        self.fl.git("commit", "-q", "--allow-empty", "-m", "altro", repo=self.fl.wt)
        with self.assertRaisesRegex(taskcmd.TaskError, "nuova revisione"):
            self.done()
        self.prepare()
        self.approve()
        self.assertEqual(self.done(), "task 1: done")

    def test_concerns_reach_review_brief(self):
        self.to_review()
        text = json.dumps({"v": 1, "task": 1, "status": "DONE_WITH_CONCERNS", "done": "x",
                           "tests": "t", "files": [], "concerns": "il caso zero è fragile\n```",
                           "left": ""})
        subagents.start(self.fl.conn, agent_id="a1", type_="tollgate:implementer",
                        session="sess-flow", work=self.fl.work, task=1, base_sha=None,
                        fingerprint=None, now=self.fl.now)
        subagents.set_report(self.fl.conn, "a1", "Fine.\n" + text)
        brief = self.prepare().read_text()
        self.assertIn("Dubbi dell'implementatore", brief)
        self.assertIn("il caso zero è fragile", brief)

    def test_report_reaches_review_brief_even_when_done(self):
        self.to_review()
        text = json.dumps({"v": 1, "task": 1, "status": "DONE", "done": "corretto il bug",
                           "tests": "rosso senza la correzione, verde con\n```", "files": ["src/app.py"],
                           "concerns": "", "left": ""})
        subagents.start(self.fl.conn, agent_id="a1", type_="tollgate:implementer",
                        session="sess-flow", work=self.fl.work, task=1, base_sha=None,
                        fingerprint=None, now=self.fl.now)
        subagents.set_report(self.fl.conn, "a1", "Fine.\n" + text)
        brief = self.prepare().read_text()
        self.assertIn("## Report dell'implementatore", brief)
        section = brief.split("## Report dell'implementatore", 1)[1]
        self.assertLess(section.index(briefs.DATA_NOTE), section.index("````"))
        self.assertIn("````\nstatus: DONE\n", section)
        self.assertIn("tests: rosso senza la correzione, verde con\n```\n", section)
        self.assertIn("files: src/app.py", section)
        self.assertNotIn("Dubbi dell'implementatore", brief)

    def test_no_report_no_report_section(self):
        self.to_review()
        self.assertNotIn("Report dell'implementatore", self.prepare().read_text())

    def _report_brief(self, **fields):
        self.to_review()
        data = {"v": 1, "task": 1, "status": "DONE", "done": "x", "tests": "t",
                "files": [], "concerns": "", "left": ""}
        data.update(fields)
        subagents.start(self.fl.conn, agent_id="a1", type_="tollgate:implementer",
                        session="sess-flow", work=self.fl.work, task=1, base_sha=None,
                        fingerprint=None, now=self.fl.now)
        subagents.set_report(self.fl.conn, "a1", json.dumps(data))
        return self.prepare().read_text()

    def test_report_concerns_shown_with_done(self):
        brief = self._report_brief(concerns="dubbio sul caso zero")
        section = brief.split("## Report dell'implementatore", 1)[1]
        self.assertIn("concerns: dubbio sul caso zero", section)
        self.assertNotIn("Dubbi dell'implementatore", brief)

    def test_report_empty_concerns_skipped(self):
        brief = self._report_brief(concerns="")
        self.assertNotIn("concerns:", brief)

    def test_report_concerns_not_in_report_section_with_done_with_concerns(self):
        brief = self._report_brief(status="DONE_WITH_CONCERNS", concerns="dubbio unico")
        report_part = brief.split("## Report dell'implementatore", 1)[1]
        self.assertNotIn("concerns:", report_part)
        self.assertEqual(brief.count("dubbio unico"), 1)

    def test_report_null_not_python_none(self):
        brief = self._report_brief(size_reason=None)
        section = brief.split("## Report dell'implementatore", 1)[1]
        self.assertIn("size_reason: null", section)
        self.assertNotIn("None", section)

    def test_size_warning_in_review_brief(self):
        self.to_review(commit=False)
        self.commit("".join(f"x{i} = {i}\n" for i in range(250)))
        self.assertIn("AVVISO DIMENSIONE", self.prepare().read_text())

    def test_done_refusal_with_changes_points_to_fix(self):
        self.to_review()
        self.prepare()
        tasks.set_verdict(self.fl.conn, self.fl.work, 1, outcome="changes", findings=[FINDING],
                          now=self.fl.now)
        with self.assertRaises(taskcmd.TaskError) as cm:
            self.done()
        self.assertIn("task start 1 --fix", str(cm.exception))

    def test_fix_refusal_with_approved_points_to_done(self):
        self.to_review()
        self.prepare()
        self.approve()
        with self.assertRaises(taskcmd.TaskError) as cm:
            self.start(fix=True)
        self.assertIn("task done 1", str(cm.exception))

    def test_reviewer_type_is_read_from_db(self):
        self.to_review()
        self.prepare()
        self.assertEqual(taskcmd.reviewer_type(self.fl.ts.state, self.fl.wt, 1),
                         "tollgate:task-reviewer")

    def test_cli_review_prepare_and_done(self):
        self.to_review()
        fl = self.fl
        r = fl.cli("task", "review-prepare", "1", cwd=fl.wt)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip().splitlines(),
                         [str(fl.wt / ".tollgate-run" / "7" / "review-1.md"),
                          "revisore: tollgate:task-reviewer"])
        r = fl.cli("task", "done", "1", cwd=fl.wt)
        self.assertEqual(r.returncode, 1)
        self.assertIn("approved", r.stderr)
        self.approve()
        r = fl.cli("task", "done", "1", cwd=fl.wt)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "task 1: done"))


class CliTest(TaskCase):
    def test_cli_task_start(self):
        fl = self.make()
        r = fl.cli("task", "start", "1", cwd=fl.wt)
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.strip().splitlines()
        self.assertIn(str(fl.wt / ".tollgate-run" / "7" / "task-1.md"), lines[0])
        self.assertIn("tg-7-t1", r.stdout)
        self.assertEqual(self.row()["state"], "running")

    def test_cli_error_exits_1(self):
        fl = self.make()
        self.assertEqual(fl.cli("task", "start", "1", cwd=fl.wt).returncode, 0)
        r = fl.cli("task", "start", "1", cwd=fl.wt)
        self.assertEqual(r.returncode, 1)
        self.assertIn("pending", r.stderr)
        self.assertEqual(fl.cli("task", "start", "1", "--fix", cwd=fl.wt).returncode, 1)


if __name__ == "__main__":
    unittest.main()
