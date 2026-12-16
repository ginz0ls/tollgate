import json
import shutil
import tempfile
import unittest
from pathlib import Path

from tests.helpers import git
from tests.hookkit import DEFAULT_TOML, SESSION, USAGE, Lab, fake_transcript, sample
from tests.test_check_writes import with_scope
from tests.test_verdicts import GOOD
from tollgate_core import git as tg_git, subagents, tasks

IMPL = "tollgate:implementer"
REVIEWER = "tollgate:task-reviewer"
CODE = "c0de1234"



def make_base_root(approved: bool) -> Path:
    """Radice del plugin temporanea con una `rules-base` di prova: R-BASE-01 `[blocca]`,
    R-BASE-07 no; approvata o no. Mai la radice vera."""
    root = Path(tempfile.mkdtemp(prefix="tollgate root "))
    skill = root / "skills/rules-base/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("---\nname: rules-base\n" + ("approved: 2026-10-27\n" if approved else "")
                     + "---\n\n## Prima di scrivere\n\nR-BASE-01 [blocca] Prima regola.\n"
                     "Fonte: x\n\nR-BASE-07 Seconda regola.\n")
    return root


class Base(unittest.TestCase):
    toml = DEFAULT_TOML
    research = False

    def setUp(self):
        self.lab = Lab(toml=self.toml, research=self.research)
        with_scope(self.lab)
        c, w = self.lab.conn, self.lab.work
        tasks.task_event(c, w, 1, "start", now=self.lab.now)
        tasks.assign(c, w, 1, implementer="tg-7-t1", agent_type=IMPL, pending="launch",
                     reviewer_type=REVIEWER, now=self.lab.now)
        tasks.task_event(c, w, 1, "report_done", now=self.lab.now)
        self.sha = tg_git.head(self.lab.wt)
        tasks.set_review_prep(c, w, 1, sha=self.sha, code=CODE)
        self.start("r1", REVIEWER)

    def tearDown(self):
        self.lab.close()

    def start(self, aid, atype):
        subagents.start(self.lab.conn, agent_id=aid, type_=atype, session=SESSION,
                        work=self.lab.work, task=None, base_sha=tg_git.head(self.lab.wt),
                        fingerprint=tg_git.fingerprint(self.lab.wt, ["reports/", "coverage/"]),
                        now=self.lab.now)

    def verdict(self, **over):
        data = {"v": 1, "task": 1, "sha": self.sha, "code": CODE, "outcome": "approved",
                "spec_compliance": [], "findings": []}
        data.update(over)
        return "Verdetto.\n```json\n" + json.dumps(data) + "\n```"

    def stop(self, aid="r1", atype=REVIEWER, text=None, transcript=None):
        p = sample("SubagentStop-manual-normal", session_id=SESSION, cwd=str(self.lab.wt),
                   agent_id=aid, agent_type=atype, last_assistant_message=text,
                   agent_transcript_path=transcript or "/non/esiste.jsonl")
        if text is None:
            p.pop("last_assistant_message")
        return self.lab.hook(p)

    def minor(self):
        return self.verdict(outcome="changes", findings=[dict(GOOD, severity="minor")])

    def task(self):
        return tasks.get_task(self.lab.conn, self.lab.work, 1)

    def sub(self, aid="r1"):
        return subagents.get(self.lab.conn, aid)

    def open_blocks(self):
        return [r[0] for r in self.lab.conn.execute(
            "SELECT type FROM blocks WHERE work = ? AND closed IS NULL", (self.lab.work,))]


class VerdictTest(Base):
    def test_approved_recorded_and_row_closed(self):
        self.assertEqual(self.stop(text=self.verdict()).exit, 0)
        t = self.task()
        self.assertEqual((t["verdict"], t["state"], json.loads(t["review_findings"])),
                         ("approved", "review", []))
        self.assertEqual((self.sub()["state"], self.sub()["declared_status"]),
                         ("done", "approved"))
        self.assertEqual(self.open_blocks(), [])

    def test_changes_recorded_with_valid_findings(self):
        text = self.verdict(outcome="changes", findings=[GOOD, {"text": "senza prova"}])
        self.assertEqual(self.stop(text=text).exit, 0)
        t = self.task()
        self.assertEqual((t["verdict"], json.loads(t["review_findings"])), ("changes", [GOOD]))

    def test_invalid_verdict_vetoes_twice_then_needs_you(self):
        bad = self.verdict(sha="altro")
        for n in (1, 2):
            r = self.stop(text=bad)
            self.assertEqual(r.exit, 2)
            self.assertIn("sha", r.stderr)
            self.assertEqual((self.sub()["state"], self.sub()["vetoes"]), ("running", n))
        self.assertEqual(self.stop(text=bad).exit, 0)
        self.assertEqual(self.sub()["state"], "done")
        self.assertEqual(self.open_blocks(), ["needs_you"])
        self.assertIsNone(self.task()["verdict"])
        reason = self.lab.conn.execute("SELECT reason FROM blocks").fetchone()[0]
        self.assertIn("verdetto del revisore non valido", reason)

    def test_standard_on_minor_only_approved(self):
        self.stop(text=self.minor())
        self.assertEqual(self.task()["verdict"], "approved")

    def test_dropped_blocker_vetoes_and_dropped_count_in_event(self):
        bad = {"severity": "blocker", "file": "src/app.py", "text": "senza riga e regola"}
        r = self.stop(text=self.verdict(outcome="changes", findings=[bad]))
        self.assertEqual(r.exit, 2)
        self.assertIn("rilievo bloccante senza file, riga o regola", r.stderr)
        self.assertIsNone(self.task()["verdict"])
        self.assertEqual(self.stop(text=self.verdict(
            outcome="changes", findings=[dict(GOOD, severity="minor"), {"severity": "minor", "text": "x"}])).exit, 0)
        changes = [e for e in self.lab.events("task_change") if e["verdict"] == "approved"]
        self.assertEqual(changes[-1]["dropped"], 1)

    def test_valid_verdict_after_a_veto(self):
        self.assertEqual(self.stop(text="approvo, tutto a posto").exit, 2)
        self.assertEqual(self.stop(text=self.verdict()).exit, 0)
        self.assertEqual(self.task()["verdict"], "approved")

    def test_tampering_reviewer_verdict_ignored(self):
        (self.lab.wt / "src/app.py").write_text("manomesso\n")
        self.assertEqual(self.stop(text=self.verdict()).exit, 0)
        self.assertEqual(self.sub()["state"], "tampered")
        self.assertEqual(self.open_blocks(), ["needs_you"])
        self.assertIsNone(self.task()["verdict"])

    def test_implementer_cannot_deliver_verdict(self):
        self.start("i1", IMPL)
        self.stop(aid="i1", atype=IMPL, text=self.verdict())
        self.assertIsNone(self.task()["verdict"])
        self.assertEqual(self.task()["state"], "review")

    def test_handback_report_used_in_auto_mode(self):
        subagents.set_report(self.lab.conn, "r1", self.verdict())
        self.assertEqual(self.stop(text=None).exit, 0)
        self.assertEqual(self.task()["verdict"], "approved")

    def test_not_awaiting_after_fix_without_new_prepare(self):
        """C10: dopo un --fix e un nuovo report_done il revisore non è in attesa."""
        c, w = self.lab.conn, self.lab.work
        tasks.set_verdict(c, w, 1, outcome="changes", findings=[GOOD], now=self.lab.now)
        tasks.task_event(c, w, 1, "fix", now=self.lab.now)
        tasks.task_event(c, w, 1, "report_done", now=self.lab.now)
        self.assertEqual(self.stop(text=self.verdict()).exit, 0)
        t = self.task()
        self.assertEqual((t["verdict"], json.loads(t["review_findings"])), ("changes", [GOOD]))
        self.assertEqual(self.sub()["state"], "done")

    def test_other_reviewer_type_is_not_awaited(self):
        self.start("r2", "tollgate:task-reviewer-other")
        self.stop(aid="r2", atype="tollgate:task-reviewer-other", text=self.verdict())
        self.assertIsNone(self.task()["verdict"])


class BlockingRulesTest(Base):
    toml = DEFAULT_TOML + """
[profiles]
active = ["web"]
[profiles.web]
paths = ["**"]
rules = ["R-WEB-1", "R-WEB-2"]
blocking_rules = ["R-WEB-1"]
"""

    def test_profile_rule_not_blocking(self):
        f = dict(GOOD, rule="R-WEB-2")
        self.assertEqual(self.stop(text=self.verdict(outcome="changes", findings=[f])).exit, 0)
        self.assertEqual(self.task()["verdict"], "approved")

    def test_profile_blocking_rule_blocks(self):
        f = dict(GOOD, rule="R-WEB-1")
        self.stop(text=self.verdict(outcome="approved", findings=[f]))
        self.assertEqual(self.task()["verdict"], "changes")


class AiProfileTest(Base):
    """Il blocco `ai` (regole di una skill finta, scritto nel test): solo le `[blocca]` fermano il
    task (con il passo di ricerca attivo nel lavoro)."""
    research = True
    toml = DEFAULT_TOML + """
[profiles]
active = ["ai"]
[profiles.ai]
paths = ["**"]
rules = ["R-AI-01", "R-AI-02", "R-AI-07"]
blocking_rules = ["R-AI-01"]
"""

    def outcome(self, rule):
        self.stop(text=self.verdict(outcome="approved", findings=[dict(GOOD, rule=rule)]))
        return self.task()["verdict"]

    def test_ai_profile_blocking_rule_changes(self):
        self.assertEqual(self.outcome("R-AI-01"), "changes")

    def test_ai_profile_non_blocking_rule_approves(self):
        self.assertEqual(self.outcome("R-AI-07"), "approved")


class AiProfileNoStepTest(AiProfileTest):
    """Senza il passo (nessuna nota) le `[blocca]` di `ai` fermano comunque: si giudicano sul diff
    o sul report, che ci sono anche senza passo."""
    research = False

    def test_ai_blocking_rule_without_step(self):
        self.assertEqual(self.outcome("R-AI-01"), "changes")

    def test_ai_non_blocking_rule_without_step(self):
        self.assertEqual(self.outcome("R-AI-07"), "approved")


class InfraProfileTest(Base):
    """Il blocco `infra` (regole di una skill finta, scritto nel test): solo le `[blocca]` fermano
    il task."""
    research = True
    toml = DEFAULT_TOML + """
[profiles]
active = ["infra"]
[profiles.infra]
paths = ["**"]
rules = ["R-INFRA-01", "R-INFRA-02", "R-INFRA-07"]
blocking_rules = ["R-INFRA-01"]
"""

    def outcome(self, rule):
        self.stop(text=self.verdict(outcome="approved", findings=[dict(GOOD, rule=rule)]))
        return self.task()["verdict"]

    def test_infra_profile_blocking_rule_changes(self):
        self.assertEqual(self.outcome("R-INFRA-01"), "changes")

    def test_infra_profile_non_blocking_rule_approves(self):
        self.assertEqual(self.outcome("R-INFRA-07"), "approved")


class InfraProfileNoStepTest(InfraProfileTest):
    """Senza il passo (nessuna nota) le `[blocca]` di `infra` fermano comunque."""
    research = False

    def test_infra_blocking_rule_without_step(self):
        self.assertEqual(self.outcome("R-INFRA-01"), "changes")


class BackendProfileTest(Base):
    """Il blocco `backend` (regole di una skill finta, scritto nel test): solo le `[blocca]`
    fermano il task."""
    research = True
    toml = DEFAULT_TOML + """
[profiles]
active = ["backend"]
[profiles.backend]
paths = ["**"]
rules = ["R-BACKEND-01", "R-BACKEND-02", "R-BACKEND-10"]
blocking_rules = ["R-BACKEND-01"]
"""

    def outcome(self, rule):
        self.stop(text=self.verdict(outcome="approved", findings=[dict(GOOD, rule=rule)]))
        return self.task()["verdict"]

    def test_backend_profile_blocking_rule_changes(self):
        self.assertEqual(self.outcome("R-BACKEND-01"), "changes")

    def test_backend_profile_non_blocking_rule_approves(self):
        self.assertEqual(self.outcome("R-BACKEND-10"), "approved")


class BackendProfileNoStepTest(BackendProfileTest):
    """Senza il passo (nessuna nota) le `[blocca]` di `backend` fermano comunque."""
    research = False

    def test_backend_blocking_rule_without_step(self):
        self.assertEqual(self.outcome("R-BACKEND-01"), "changes")


class FrontendProfileTest(Base):
    """Il blocco `frontend` (regole di una skill finta, scritto nel test): solo le `[blocca]`
    fermano il task."""
    research = True
    toml = DEFAULT_TOML + """
[profiles]
active = ["frontend"]
[profiles.frontend]
paths = ["**"]
rules = ["R-FRONTEND-01", "R-FRONTEND-02", "R-FRONTEND-10"]
blocking_rules = ["R-FRONTEND-01"]
"""

    def outcome(self, rule):
        self.stop(text=self.verdict(outcome="approved", findings=[dict(GOOD, rule=rule)]))
        return self.task()["verdict"]

    def test_frontend_profile_blocking_rule_changes(self):
        self.assertEqual(self.outcome("R-FRONTEND-01"), "changes")

    def test_frontend_profile_non_blocking_rule_approves(self):
        self.assertEqual(self.outcome("R-FRONTEND-10"), "approved")


class FrontendProfileNoStepTest(FrontendProfileTest):
    """Senza il passo (nessuna nota) le `[blocca]` di `frontend` fermano comunque."""
    research = False

    def test_frontend_blocking_rule_without_step(self):
        self.assertEqual(self.outcome("R-FRONTEND-01"), "changes")


class DatabaseProfileTest(Base):
    """Il blocco `database` (regole di una skill finta, scritto nel test): solo le `[blocca]`
    fermano il task."""
    research = True
    toml = DEFAULT_TOML + """
[profiles]
active = ["database"]
[profiles.database]
paths = ["**"]
rules = ["R-DATABASE-01", "R-DATABASE-02", "R-DATABASE-08"]
blocking_rules = ["R-DATABASE-01"]
"""

    def outcome(self, rule):
        self.stop(text=self.verdict(outcome="approved", findings=[dict(GOOD, rule=rule)]))
        return self.task()["verdict"]

    def test_database_profile_blocking_rule_changes(self):
        self.assertEqual(self.outcome("R-DATABASE-01"), "changes")

    def test_database_profile_non_blocking_rule_approves(self):
        self.assertEqual(self.outcome("R-DATABASE-08"), "approved")


class DatabaseProfileNoStepTest(DatabaseProfileTest):
    """Senza il passo (nessuna nota) le `[blocca]` di `database` fermano comunque."""
    research = False

    def test_database_blocking_rule_without_step(self):
        self.assertEqual(self.outcome("R-DATABASE-01"), "changes")


class SecurityProfileTest(Base):
    """Il blocco `security` (regole di una skill finta, scritto nel test): solo le `[blocca]`
    fermano il task."""
    research = True
    toml = DEFAULT_TOML + """
[profiles]
active = ["security"]
[profiles.security]
paths = ["**"]
rules = ["R-SECURITY-01", "R-SECURITY-03", "R-SECURITY-11"]
blocking_rules = ["R-SECURITY-01", "R-SECURITY-03"]
"""

    def outcome(self, rule):
        self.stop(text=self.verdict(outcome="approved", findings=[dict(GOOD, rule=rule)]))
        return self.task()["verdict"]

    def test_security_profile_blocking_rule_changes(self):
        self.assertEqual(self.outcome("R-SECURITY-03"), "changes")

    def test_security_profile_non_blocking_rule_approves(self):
        self.assertEqual(self.outcome("R-SECURITY-11"), "approved")


class SecurityProfileNoStepTest(SecurityProfileTest):
    """Senza il passo (nessuna nota) le `[blocca]` di `security` fermano comunque."""
    research = False

    def test_security_blocking_rule_without_step(self):
        self.assertEqual(self.outcome("R-SECURITY-01"), "changes")


class CiProfileTest(Base):
    """Il blocco `ci` (regole di una skill finta, scritto nel test): solo le `[blocca]` fermano il
    task."""
    research = True
    toml = DEFAULT_TOML + """
[profiles]
active = ["ci"]
[profiles.ci]
paths = ["**"]
rules = ["R-CI-01", "R-CI-03", "R-CI-08"]
blocking_rules = ["R-CI-01", "R-CI-03"]
"""

    def outcome(self, rule):
        self.stop(text=self.verdict(outcome="approved", findings=[dict(GOOD, rule=rule)]))
        return self.task()["verdict"]

    def test_ci_profile_blocking_rule_changes(self):
        self.assertEqual(self.outcome("R-CI-03"), "changes")

    def test_ci_profile_non_blocking_rule_approves(self):
        self.assertEqual(self.outcome("R-CI-08"), "approved")

    def test_security_rule_with_only_ci_active_is_blocking(self):
        """Decisione 10 di C3: con il solo `ci` attivo un `R-SECURITY-…` non è tra le regole note
        e conta come bloccante; per questo gli agenti di `ci` non citano le regole di
        `security` (e `final-security` le cita solo con `security` attivo)."""
        self.assertEqual(self.outcome("R-SECURITY-11"), "changes")


class BaseRulesTest(Base):
    """Le `R-BASE-…` di `rules-base`: note sempre, bloccanti solo se `[blocca]`, con l'interruttore
    acceso e il passo di ricerca attivo nel lavoro."""
    approved = True
    research = True

    def setUp(self):
        super().setUp()
        self.root = make_base_root(self.approved)
        self.lab.plugin_root = self.root
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)

    def outcome(self, rule):
        self.stop(text=self.verdict(outcome="approved", findings=[dict(GOOD, rule=rule)]))
        return self.task()["verdict"]

    def test_base_rule_not_blocca_does_not_block(self):
        self.assertEqual(self.outcome("R-BASE-07"), "approved")

    def test_base_rule_blocca_blocks_when_enforced(self):
        self.assertEqual(self.outcome("R-BASE-01"), "changes")

    def test_unknown_base_rule_blocks(self):
        self.assertEqual(self.outcome("R-BASE-99"), "changes")


class BaseRulesUnreadableTest(BaseRulesTest):
    def test_missing_skill_keeps_old_behaviour(self):
        (self.root / "skills/rules-base/SKILL.md").unlink()
        self.assertEqual(self.outcome("R-BASE-07"), "changes")      # ignota: fail-closed


class BaseRulesSwitchOffTest(BaseRulesTest):
    approved = False

    def test_base_rule_blocca_blocks_when_enforced(self):
        self.assertEqual(self.outcome("R-BASE-01"), "approved")


class BaseRulesNoStepTest(BaseRulesTest):
    """Un lavoro senza il passo (nato prima di B1): le `R-BASE-…` restano note, nessuna blocca."""
    research = False

    def test_base_rule_blocca_blocks_when_enforced(self):
        self.assertEqual(self.outcome("R-BASE-01"), "approved")

    def test_unknown_base_rule_still_blocks(self):
        self.assertEqual(self.outcome("R-BASE-99"), "changes")


class BaseRulesComponentOffTest(BaseRulesNoStepTest):
    """Lavoro con il passo, ma `research_note = false`: come senza il passo."""
    research = True
    toml = DEFAULT_TOML + "[components]\nresearch_note = false\n"


class TaskFilesTest(Base):
    """`_task_files`: i profili si attivano dal diff del task, non solo da `profiles.active`."""
    toml = DEFAULT_TOML + """
[profiles.web]
paths = ["web/**"]
rules = ["R-WEB-1", "R-WEB-2"]
blocking_rules = ["R-WEB-1"]
"""

    def commit_web(self):
        """Un commit su web/ registrato come commit del task, con la revisione sulla sua punta."""
        wt = self.lab.wt
        (wt / "web").mkdir()
        (wt / "web" / "a.ts").write_text("export const a = 1;\n")
        git(wt, "add", "-A")
        git(wt, "commit", "-qm", "web")
        self.sha = tg_git.head(wt)
        tasks.add_commit(self.lab.conn, self.lab.work, 1, self.sha)
        tasks.set_review_prep(self.lab.conn, self.lab.work, 1, sha=self.sha, code=CODE)
        self.start("r2", REVIEWER)

    def stop_with(self, rule, aid="r2"):
        f = dict(GOOD, rule=rule)
        self.stop(aid=aid, text=self.verdict(outcome="approved", findings=[f]))
        return self.task()["verdict"]

    def test_profile_activated_only_by_paths_on_task_diff(self):
        self.commit_web()
        self.assertEqual(self.stop_with("R-WEB-2"), "approved")      # nota e non bloccante

    def test_blocking_rule_of_profile_activated_by_paths(self):
        self.commit_web()
        self.assertEqual(self.stop_with("R-WEB-1"), "changes")

    def test_profile_not_activated_without_matching_files(self):
        self.assertEqual(self.stop_with("R-WEB-2", aid="r1"), "changes")   # ignota: fail-closed

    def test_unreadable_diff_blocks_every_r_rule(self):
        self.commit_web()
        self.sha = "0" * 40                                  # la revisione non esiste nel repo
        tasks.set_review_prep(self.lab.conn, self.lab.work, 1, sha=self.sha, code=CODE)
        self.assertEqual(self.stop_with("R-WEB-2"), "changes")


class StandardOffTest(Base):
    toml = DEFAULT_TOML + "[components]\nreviewer_standard = false\n"

    def test_reviewer_standard_component_off(self):
        self.stop(text=self.minor())
        self.assertEqual(self.task()["verdict"], "changes")


class UsageTest(Base):
    def costs(self):
        return self.lab.events("cost")

    def test_reviewers_pass_usage(self):
        tr = fake_transcript(self)
        self.assertEqual(self.stop(text=self.verdict(), transcript=tr).exit, 0)       # valido
        [c] = self.costs()
        self.assertEqual((c["agent"], c["tokens"], c["by_model"]),
                         ("r1", 20, USAGE))

    def test_cost_carries_the_reviewed_task(self):
        """F1: il revisore parte senza task, ma il suo `cost` porta quello rivisto; la riga del
        subagente e `subagent_stop` restano senza task."""
        tr = fake_transcript(self)
        for _ in range(2):
            self.stop(text="niente json", transcript=tr)
        self.stop(text="niente json", transcript=tr)                      # veti esauriti
        self.start("r2", REVIEWER)
        self.stop(aid="r2", text=self.verdict(), transcript=tr)
        self.assertEqual([c["task"] for c in self.costs()], [1, 1])
        self.assertIsNone(subagents.get(self.lab.conn, "r2")["task"])
        stops = [e for e in self.lab.events("subagent_stop")]
        self.assertEqual([e["task"] for e in stops], [None, None])

    def test_reviewers_pass_usage_vetoes_exhausted_and_tampered(self):
        tr = fake_transcript(self)
        for _ in range(2):
            self.assertEqual(self.stop(text="niente json", transcript=tr).exit, 2)
        self.assertEqual(self.costs(), [])
        self.assertEqual(self.stop(text="niente json", transcript=tr).exit, 0)
        self.assertEqual([c["agent"] for c in self.costs()], ["r1"])
        self.start("r2", REVIEWER)
        (self.lab.wt / "src/app.py").write_text("manomesso\n")
        self.stop(aid="r2", text=self.verdict(), transcript=tr)
        self.assertEqual(subagents.get(self.lab.conn, "r2")["state"], "tampered")
        self.assertEqual([c["agent"] for c in self.costs()], ["r1", "r2"])
        self.assertEqual([c["task"] for c in self.costs()], [1, 1])


class ReadonlyOffTest(Base):
    toml = DEFAULT_TOML + "[components]\nreadonly_check = false\n"

    def test_tampering_ignored_when_component_off(self):
        (self.lab.wt / "src/app.py").write_text("manomesso\n")
        self.assertEqual(self.stop(text=self.verdict()).exit, 0)
        self.assertEqual(self.task()["verdict"], "approved")
        self.assertEqual(self.sub()["state"], "done")


if __name__ == "__main__":
    unittest.main()
