import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path
from unittest import mock

from tests.flowkit import PLAN, SESSION, plan_text
from tests.helpers import BIN, board_token
from tests.hookkit import DEFAULT_TOML
from tests.test_openpr import BRANCH, SOMMA, pr
from tests.test_start import BOARD_REPO, StartCase, issue, mother_row, out, slice_row
from tollgate_analysis import prblock, waivers
from tollgate_flow import adopt
from tollgate_core import acts, clock, git as core_git, phases, scope, sessions
from tollgate_core.paths import repo_key

L0_FILES = {"src/app.py": SOMMA}
L1_FILES = {PLAN: plan_text(), "src/app.py": SOMMA, "docs/uso.md": "uso\n"}
L2_FILES = {**L1_FILES, "src/auth/login.py": "x = 1\n"}
SPEC_DOC = "docs/superpowers/specs/s.md"
SPEC_TEXT = "spec\n"


def blob(text):
    """Lo sha git del contenuto, come lo calcola `git hash-object`."""
    return subprocess.run(["git", "hash-object", "--stdin"], input=text, capture_output=True,
                          text=True, check=True).stdout.strip()


def spec_approval(sha=None, path=SPEC_DOC, slices=None):
    extra = f"slices: {slices}\n" if slices else ""
    return (f"---\nkind: spec-approval\npath: {path}\nsha: {sha or blob(SPEC_TEXT)}\n"
            f"{extra}adversarial: true\nlens: sicurezza\n---\nOK\n")


def plan_approval(sha=None, path=PLAN, spec_sha=None):
    extra = f"spec_sha: {spec_sha}\n" if spec_sha else ""
    return (f"---\nkind: plan-approval\npath: {path}\nsha: {sha or blob(plan_text())}\n"
            f"{extra}---\nOK\n")


L2_DOCS = {**L2_FILES, SPEC_DOC: SPEC_TEXT}
SPEC_FILE = "docs/superpowers/reviews/7/spec-approval.md"
PLAN_FILE = "docs/superpowers/reviews/7/plan-approval.md"


class AdoptCase(StartCase):
    def branch_lab(self, files, *, push=False, remote_only=False, worktree=True, prs=(),
                   toml=None):
        """Repo attivo con il ramo `tg/7-demo` e nessuna riga nel DB (DB perso): i `files` sono
        un commit sul ramo. `remote_only`: il ramo esiste solo su origin (altra macchina)."""
        fl = self.make(**({"toml": toml} if toml else {}))
        self.gh(fl, prs=list(prs))
        fl.git("worktree", "add", "-q", "-b", BRANCH, str(fl.wt))
        for rel, text in files.items():
            target = fl.wt / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text)
        if files:
            fl.git("add", "-A", repo=fl.wt)
            fl.git("commit", "-qm", "lavoro", repo=fl.wt)
        if push or remote_only:
            fl.git("push", "-q", "origin", BRANCH, repo=fl.wt)
        if remote_only or not worktree:
            fl.git("worktree", "remove", str(fl.wt))
        if remote_only:
            fl.git("branch", "-D", BRANCH)
        return fl

    def act(self, fl, n=7, session=SESSION):
        return acts.record_act(fl.conn, type_="adopt", target=str(n), session=session, work=None,
                               typed_text=f"/tollgate:adopt #{n}", now=clock.now(),
                               ttl_minutes=10)

    def adopt(self, fl, *, act=True, cwd=None):
        if act:
            self.act(fl)
        return fl.cli("adopt", "7", cwd=cwd)

    def adopted(self, fl, **kw):
        r = self.adopt(fl, **kw)
        self.assertEqual(r.returncode, 0, out(r))
        (row,) = self.rows(fl)
        return row

    def act_state(self, fl):
        return fl.conn.execute("SELECT state FROM acts WHERE type = 'adopt'").fetchone()[0]


class AdoptPhaseTest(AdoptCase):
    def test_hooks_deny_on_orphan_branch_then_adopt(self):
        fl = self.branch_lab(L0_FILES)
        denied = fl.pre_edit(fl.wt / "src/app.py")
        self.assertEqual(denied.exit, 2)
        self.assertIn("/tollgate:adopt #7", denied.stderr)
        r = self.adopt(fl, cwd=fl.wt)
        self.assertEqual(r.returncode, 0, out(r))
        (row,) = self.rows(fl)
        self.assertEqual((row["issue"], row["level"], row["phase"]), (7, "L0", "execution"))
        self.assertEqual(row["branch"], BRANCH)
        self.assertEqual(Path(row["worktree"]), fl.wt.resolve())
        self.assertEqual(row["work_base_sha"], fl.lab.base)
        self.assertEqual(json.loads(row["sessions"]), [SESSION])
        self.assertTrue((fl.ts.dir / "bound" / SESSION).is_file())
        self.assertEqual(r.stdout.strip().splitlines()[-1],
                         f"prossimo passo: EnterWorktree {fl.wt.resolve()}")
        self.assertEqual(self.act_state(fl), "consumed")
        self.assertEqual(fl.events("phase_change")[-1], {"from": None, "to": "execution",
                                                         "cause": "adopt"})
        self.assertEqual(fl.pre_edit(fl.wt / "src/app.py").exit, 0)

    def test_adopted_work_has_research_on(self):
        row = self.adopted(self.branch_lab(L0_FILES))
        self.assertEqual(row["research"], 1)

    def test_start_refusal_then_adopt(self):
        fl = self.branch_lab(L0_FILES, remote_only=True)
        refused = self.refused(fl, "/tollgate:adopt #7")
        self.assertIn(BRANCH, out(refused))
        row = self.adopted(fl)
        self.assertEqual((row["level"], row["phase"], row["branch"]), ("L0", "execution", BRANCH))

    def test_l1_without_plan_goes_plan(self):
        fl = self.branch_lab({"src/app.py": SOMMA, "docs/a.md": "a\n", "docs/b.md": "b\n"})
        row = self.adopted(fl)
        self.assertEqual((row["level"], row["phase"]), ("L1", "plan"))
        self.assertIsNone(row["plan_sha"])
        self.assertEqual(scope.paths(fl.conn, row["id"]), set())

    def test_l1_with_plan_registers_scope_and_pending_tasks(self):
        fl = self.branch_lab(L1_FILES)
        row = self.adopted(fl)
        self.assertEqual((row["level"], row["phase"]), ("L1", "execution"))
        self.assertEqual(row["plan_path"], PLAN)
        self.assertEqual(row["plan_sha"], fl.git("rev-parse", f"{BRANCH}:{PLAN}"))
        self.assertEqual(scope.paths(fl.conn, row["id"]),
                         {"src/app.py", "tests/test_app.py", "docs/uso.md"})
        tasks = fl.conn.execute("SELECT number, state, source FROM tasks WHERE work = ? "
                                "ORDER BY number", (row["id"],)).fetchall()
        self.assertEqual([(t["number"], t["state"], t["source"]) for t in tasks],
                         [(1, "pending", "plan"), (2, "pending", "plan")])

    def test_l2_with_plan_approval_stays_execution(self):
        fl = self.branch_lab({**L2_DOCS, SPEC_FILE: spec_approval(),
                              PLAN_FILE: plan_approval(spec_sha=blob(SPEC_TEXT))})
        row = self.adopted(fl)
        self.assertEqual((row["level"], row["phase"]), ("L2", "execution"))
        self.assertEqual(row["spec_path"], SPEC_DOC)
        self.assertEqual(row["plan_path"], PLAN)
        self.assertEqual(len(scope.paths(fl.conn, row["id"])), 3)

    def test_l2_superseded_or_mismatched_approvals_go_back(self):
        old_plan = plan_text(task2="- Create: `docs/vecchio.md`")
        cases = {
            "piano modificato dopo l'approvazione": (
                {SPEC_FILE: spec_approval(), PLAN_FILE: plan_approval(sha=blob(old_plan))},
                "plan"),
            "approvazione del piano con un altro path": (
                {SPEC_FILE: spec_approval(), PLAN_FILE: plan_approval(path="docs/altro.md")},
                "plan"),
            "spec_sha diverso dalla spec": (
                {SPEC_FILE: spec_approval(), PLAN_FILE: plan_approval(spec_sha="0" * 40)},
                "plan"),
            "spec modificata dopo l'approvazione": (
                {SPEC_FILE: spec_approval(sha=blob("spec vecchia\n")), PLAN_FILE: plan_approval()},
                "spec_audit"),
            "spec approvata ma assente": (
                {SPEC_FILE: spec_approval(path="docs/superpowers/specs/manca.md"),
                 PLAN_FILE: plan_approval()}, "spec_audit"),
        }
        for name, (files, phase) in cases.items():
            with self.subTest(name):
                fl = self.branch_lab({**L2_DOCS, **files})
                r = self.adopt(fl)
                self.assertEqual(r.returncode, 0, out(r))
                row = self.rows(fl)[-1]
                self.assertEqual((row["level"], row["phase"]), ("L2", phase))
                self.assertIsNone(row["plan_sha"])
                self.assertEqual(scope.paths(fl.conn, row["id"]), set())

    def test_l2_without_spec_approval_goes_spec_audit(self):
        fl = self.branch_lab(L2_FILES)
        row = self.adopted(fl)
        self.assertEqual((row["level"], row["phase"]), ("L2", "spec_audit"))

    def test_pr_and_cap_lines_only_when_step_succeeded(self):
        body = prblock.render({"issue": 7, "level_cap": "L1", "level_cap_reason": "x"})
        fl = self.branch_lab(L0_FILES, push=True, prs=[pr(3, "OPEN", body=body)])
        with mock.patch.object(phases, "set_pr", side_effect=ValueError("rotto")), \
                mock.patch.object(phases, "set_level_cap",
                                  side_effect=phases.TransitionError("no")), \
                mock.patch.dict(os.environ, fl.env()):
            self.act(fl)
            sessions.note_cli_call(fl.ts.state, SESSION, str(fl.main), ["adopt", "7"],
                                   now=clock.now())
            r = adopt.adopt(fl.ts.state, fl.main, 7, argv=["adopt", "7"])
        text = "\n".join(r.lines)
        self.assertEqual(r.code, adopt.INCOMPLETE, text)
        self.assertNotIn("aperta: fase pr_open", text)
        self.assertNotIn("ripristinato dalla PR", text)
        self.assertIn("registrazione incompleta: PR", text)

    def test_approved_waivers_back_pending(self):
        wf = waivers.WaiverFile(7, BRANCH, [waivers.Waiver(
            "w-7-1", "test", "tests/test_app.py", None, ["tests.test_app::test_somma"],
            "scelta", "motivo", "costo")])
        fl = self.branch_lab({**L0_FILES, waivers.path_for(7): waivers.dumps(wf)})
        row = self.adopted(fl)
        parsed = waivers.parse((Path(row["worktree"]) / waivers.path_for(7)).read_text())
        self.assertEqual(waivers.status(parsed, approved_ids=acts.approved_waivers(
            fl.conn, row["id"]), sensitive=lambda p: False), {"w-7-1": "pending"})


class AdoptEdgeTest(AdoptCase):
    def adopt_in_process(self, fl):
        self.act(fl)
        sessions.note_cli_call(fl.ts.state, SESSION, str(fl.main), ["adopt", "7"],
                               now=clock.now())
        with mock.patch.dict(os.environ, fl.env()):
            return adopt.adopt(fl.ts.state, fl.main, 7, argv=["adopt", "7"])

    def test_local_and_remote_tips_differ_warns_and_uses_local(self):
        fl = self.branch_lab(L0_FILES, push=True)
        pushed = fl.git("rev-parse", "HEAD", repo=fl.wt)
        (fl.wt / "src" / "extra.py").write_text("y = 2\n")
        fl.git("add", "-A", repo=fl.wt)
        fl.git("commit", "-qm", "solo locale", repo=fl.wt)
        local = fl.git("rev-parse", "HEAD", repo=fl.wt)
        self.assertNotEqual(local, pushed)
        r = self.adopt_in_process(fl)
        text = "\n".join(r.lines)
        self.assertEqual(r.code, adopt.OK, text)
        self.assertIn(f"avviso: ramo locale e remoto diversi: uso la punta locale {local[:12]}",
                      text)
        self.assertEqual(fl.git("rev-parse", "HEAD", repo=fl.wt), local)

    def test_same_tips_no_warning(self):
        fl = self.branch_lab(L0_FILES, push=True)
        r = self.adopt_in_process(fl)
        self.assertEqual(r.code, adopt.OK, "\n".join(r.lines))
        self.assertNotIn("ramo locale e remoto diversi", "\n".join(r.lines))

    def test_consume_sqlite_error_after_create_work_is_incomplete(self):
        fl = self.branch_lab(L0_FILES)
        with mock.patch.object(acts, "consume", side_effect=sqlite3.OperationalError("disco pieno")):
            r = self.adopt_in_process(fl)
        text = "\n".join(r.lines)
        self.assertEqual(r.code, adopt.INCOMPLETE, text)
        self.assertIn("avviso: lavoro creato, atto non consumato: disco pieno", text)
        self.assertNotIn("rifiuto:", text)
        (row,) = self.rows(fl)          # il lavoro esiste e il resto della registrazione è fatto
        self.assertEqual((row["issue"], row["phase"]), (7, "execution"))
        self.assertEqual(r.work, row["id"])
        self.assertTrue((fl.ts.dir / "bound" / SESSION).is_file())
        self.assertEqual(self.act_state(fl), "pending")


class AdoptIssueTest(AdoptCase):
    def test_external_issue_author_gives_at_least_l2(self):
        fl = self.branch_lab(L0_FILES)
        self.gh(fl, issues={"7": {"number": 7, "title": "Aggiungi export CSV", "body": "b",
                                  "state": "open", "labels": [], "author_association": "NONE"}})
        r = self.adopt(fl)
        self.assertEqual(r.returncode, 0, out(r))
        self.assertIn("autore dell'issue esterno al repo", r.stdout)
        (row,) = self.rows(fl)
        self.assertEqual(row["level"], "L2")

    def test_unreadable_issue_refuses(self):
        fl = self.branch_lab(L0_FILES)
        self.gh(fl, issues={"99": {"number": 99}})
        r = self.adopt(fl)
        self.assertEqual(r.returncode, 1, out(r))
        self.assertEqual(self.rows(fl), [])


class AdoptPrTest(AdoptCase):
    def test_open_pr_gives_pr_open_and_cap_from_block(self):
        body = prblock.render({"issue": 7, "level": "L2", "level_cap": "L1",
                               "level_cap_reason": "solo documentazione"})
        fl = self.branch_lab(L2_FILES, push=True, prs=[pr(3, "OPEN", body=body)])
        row = self.adopted(fl)
        self.assertEqual(row["phase"], "pr_open")
        self.assertEqual((row["pr_number"], row["pr_url"]),
                         (3, "https://github.com/prova/flow/pull/3"))
        self.assertEqual((row["level_cap"], row["level_cap_reason"], row["level"]),
                         ("L1", "solo documentazione", "L1"))
        self.assertEqual(json.loads(row["level_cap_paths"]), ["src/auth/login.py"])
        self.assertEqual(row["plan_path"], PLAN)
        self.assertEqual(len(scope.paths(fl.conn, row["id"])), 3)       # livello L1 dopo il tetto

    def test_fork_pr_with_same_branch_is_not_ours(self):
        body = prblock.render({"issue": 7, "level": "L2", "level_cap": "L0",
                               "level_cap_reason": "di un altro"})
        fl = self.branch_lab(L2_FILES, push=True,
                             prs=[pr(3, "OPEN", body=body, isCrossRepository=True)])
        row = self.adopted(fl)
        self.assertEqual((row["pr_number"], row["level_cap"], row["level"]), (None, None, "L2"))

    def test_invalid_cap_in_block_is_ignored_with_warning(self):
        for name, block in {"livello": {"issue": 7, "level_cap": "L9"},
                            "issue": {"issue": 8, "level_cap": "L0", "level_cap_reason": "x"}
                            }.items():
            with self.subTest(name):
                fl = self.branch_lab(L0_FILES, push=True,
                                     prs=[pr(3, "OPEN", body=prblock.render(block))])
                r = self.adopt(fl)
                self.assertEqual(r.returncode, 0, out(r))
                self.assertIn("tetto di livello non valido", r.stdout)
                self.assertIsNone(self.rows(fl)[-1]["level_cap"])

    def test_open_pr_without_block_has_no_cap(self):
        fl = self.branch_lab(L0_FILES, push=True, prs=[pr(3, "OPEN", body="solo testo")])
        row = self.adopted(fl)
        self.assertEqual((row["phase"], row["level_cap"], row["pr_number"]), ("pr_open", None, 3))

    def test_closed_pr_is_ignored_with_warning(self):
        body = prblock.render({"issue": 7, "level_cap": "L0", "level_cap_reason": "x"})
        fl = self.branch_lab(L0_FILES, push=True, prs=[pr(3, "CLOSED", body=body)])
        r = self.adopt(fl)
        self.assertEqual(r.returncode, 0, out(r))
        self.assertIn("PR #3 chiusa senza merge: ignorata, finish open-pr ne aprirà una nuova",
                      r.stdout)
        (row,) = self.rows(fl)
        self.assertEqual((row["phase"], row["pr_number"], row["level_cap"]),
                         ("execution", None, None))


class AdoptWorktreeTest(AdoptCase):
    def worktrees(self, fl):
        return core_git.worktrees(fl.main)

    def test_branch_in_existing_worktree_reused(self):
        fl = self.branch_lab(L0_FILES)
        before = self.worktrees(fl)
        self.assertEqual(len(before), 2)
        r = self.adopt(fl, cwd=fl.main)
        self.assertEqual(r.returncode, 0, out(r))
        (row,) = self.rows(fl)
        self.assertEqual(Path(row["worktree"]), fl.wt.resolve())
        self.assertEqual(self.worktrees(fl), before)
        self.assertFalse((fl.main / ".claude" / "worktrees").exists())
        self.assertEqual(sorted(b for b in core_git.local_branches(fl.main) if b.startswith("tg/")),
                         [BRANCH])
        self.assertIn(f"worktree esistente riusato: {fl.wt.resolve()}", r.stdout)

    def test_remote_only_branch(self):
        fl = self.branch_lab(L0_FILES, remote_only=True)
        self.assertNotIn(BRANCH, core_git.local_branches(fl.main))
        row = self.adopted(fl)
        wt = Path(row["worktree"])
        self.assertEqual(wt, fl.main / ".claude" / "worktrees" / BRANCH.replace("/", "-"))
        self.assertTrue(wt.is_dir())
        self.assertEqual(core_git.branch(wt), BRANCH)
        self.assertEqual(sorted(b for b in core_git.local_branches(fl.main) if b.startswith("tg/")),
                         [BRANCH])
        self.assertEqual(fl.git("rev-parse", "HEAD", repo=wt),
                         fl.git("rev-parse", f"origin/{BRANCH}"))
        no_upstream = subprocess.run(
            ["git", "-C", str(fl.main), "config", "--get", f"branch.{BRANCH}.merge"],
            capture_output=True, text=True)
        self.assertNotEqual(no_upstream.returncode, 0)
        self.assertTrue((wt / ".tollgate-run" / "7" / "issue.md").is_file())

    def test_local_branch_without_worktree_gets_one(self):
        fl = self.branch_lab(L0_FILES, worktree=False)
        row = self.adopted(fl)
        wt = Path(row["worktree"])
        self.assertEqual(wt.parent, fl.main / ".claude" / "worktrees")
        self.assertEqual(core_git.branch(wt), BRANCH)

    def test_branch_in_main_checkout_refused(self):
        fl = self.branch_lab(L0_FILES, worktree=False)
        fl.git("switch", "-q", BRANCH)
        r = self.adopt(fl)
        self.assertEqual(r.returncode, 1, out(r))
        self.assertIn("checkout principale", out(r))
        self.assertEqual(self.rows(fl), [])

    def test_missing_registered_worktree_refused_without_force(self):
        fl = self.branch_lab(L0_FILES)
        subprocess.run(["rm", "-rf", str(fl.wt)], check=True)
        r = self.adopt(fl)
        self.assertEqual(r.returncode, 1, out(r))
        self.assertIn("git worktree prune", out(r))
        self.assertEqual(self.rows(fl), [])


class AdoptRefusalTest(AdoptCase):
    def active_work(self, fl):
        phases.create_work(fl.conn, repo_key=repo_key(core_git.origin_url(fl.main)), issue=7,
                           level="L0", now=clock.now(), branch=BRANCH, worktree=str(fl.wt))

    def second_branch(self, fl):
        fl.git("branch", "tg/7-altro")

    def test_refused_without_act(self):
        fl = self.branch_lab(L0_FILES)
        r = self.adopt(fl, act=False)
        self.assertEqual(r.returncode, 1, out(r))
        self.assertIn("/tollgate:adopt #7", out(r))
        self.assertEqual(self.rows(fl), [])

    def test_refused_with_active_work_or_merged_pr_or_two_branches(self):
        cases = {
            "lavoro attivo": (lambda fl: self.active_work(fl), {}, "lavoro attivo"),
            "PR unita": (lambda fl: None, {"prs": [pr(2, "MERGED", mergedAt="2026-10-19T00:00:00Z")]},
                         "PR #2"),
            "due rami": (lambda fl: self.second_branch(fl), {}, "tg/7-altro"),
        }
        for name, (prepare, gh, text) in cases.items():
            with self.subTest(name):
                fl = self.branch_lab(L0_FILES, push=bool(gh), **gh)
                prepare(fl)
                before = len(self.rows(fl))
                r = self.adopt(fl)
                self.assertEqual(r.returncode, 1, out(r))
                self.assertIn(text, out(r))
                self.assertEqual(len(self.rows(fl)), before)
                self.assertEqual(self.act_state(fl), "pending")
                if name == "PR unita":
                    self.assertEqual(self.rows(fl), [])

    def test_no_branch_refused(self):
        fl = self.make()
        r = self.adopt(fl)
        self.assertEqual(r.returncode, 1, out(r))
        self.assertIn("tg/7-", out(r))

    def test_act_of_another_issue_does_not_count(self):
        fl = self.branch_lab(L0_FILES)
        self.act(fl, n=8)
        r = fl.cli("adopt", "7")
        self.assertEqual(r.returncode, 1, out(r))
        self.assertEqual(self.rows(fl), [])

    def test_unreadable_pr_state_refuses(self):
        fl = self.branch_lab(L0_FILES)
        self.gh(fl, fail=["pr list"])
        r = self.adopt(fl)
        self.assertEqual(r.returncode, 1, out(r))
        self.assertEqual(self.rows(fl), [])

    def test_cli_usage_without_signal_does_not_adopt(self):
        fl = self.branch_lab(L0_FILES)
        self.act(fl)
        r = subprocess.run([sys.executable, "-B", str(BIN / "tollgate"), "adopt", "7"],
                           cwd=str(fl.main), env=fl.env(), capture_output=True, text=True)
        self.assertEqual(r.returncode, 1, out(r))
        self.assertEqual(self.rows(fl), [])
        self.assertEqual(sessions.bound_work(fl.conn, SESSION), None)


class AdoptL2Test(AdoptCase):
    """`adopt` di L2 (12.4, decisione 16): fette successive e fase `plan` o `approval`."""
    OTHER_SPEC_FILE = "docs/superpowers/reviews/3/spec-approval.md"
    PLAN_ADV_OFF = DEFAULT_TOML + "[components]\nplan_adversary = false\n"

    def test_later_slice_with_plan_approval_goes_execution(self):
        fl = self.branch_lab({**L2_DOCS, self.OTHER_SPEC_FILE: spec_approval(),
                              PLAN_FILE: plan_approval(spec_sha=blob(SPEC_TEXT))})
        row = self.adopted(fl)
        self.assertEqual((row["level"], row["phase"]), ("L2", "execution"))
        self.assertEqual(row["spec_path"], SPEC_DOC)
        self.assertEqual(row["plan_path"], PLAN)
        self.assertEqual(len(scope.paths(fl.conn, row["id"])), 3)

    def test_later_slice_without_plan_approval_goes_spec_audit(self):
        fl = self.branch_lab({**L2_DOCS, self.OTHER_SPEC_FILE: spec_approval()})
        row = self.adopted(fl)
        self.assertEqual((row["level"], row["phase"]), ("L2", "spec_audit"))
        self.assertIsNone(row["plan_sha"])

    def test_later_slice_with_spec_changed_after_the_first_approval_goes_spec_audit(self):
        fl = self.branch_lab({**L2_DOCS, self.OTHER_SPEC_FILE: spec_approval(sha=blob("vecchia\n")),
                              PLAN_FILE: plan_approval(spec_sha=blob("vecchia\n"))})
        row = self.adopted(fl)
        self.assertEqual((row["level"], row["phase"]), ("L2", "spec_audit"))

    def test_plan_without_approval_goes_plan_with_adversary_on(self):
        fl = self.branch_lab({**L2_DOCS, SPEC_FILE: spec_approval()})
        row = self.adopted(fl)
        self.assertEqual((row["level"], row["phase"]), ("L2", "plan"))
        self.assertEqual(row["plan_path"], PLAN)
        self.assertIsNone(row["plan_sha"])
        self.assertEqual(scope.paths(fl.conn, row["id"]), set())

    def test_plan_without_approval_goes_approval_with_adversary_off(self):
        fl = self.branch_lab({**L2_DOCS, SPEC_FILE: spec_approval()}, toml=self.PLAN_ADV_OFF)
        row = self.adopted(fl)
        self.assertEqual((row["level"], row["phase"]), ("L2", "approval"))
        self.assertEqual(row["plan_path"], PLAN)
        self.assertIsNone(row["plan_sha"])


class AdoptSizeTest(AdoptCase):
    """La taglia di un lavoro adottato (C1, decisione 2)."""
    OTHER_SPEC_FILE = "docs/superpowers/reviews/3/spec-approval.md"

    def sized(self, fl, files):
        fl2 = self.branch_lab(files) if fl is None else fl
        r = self.adopt(fl2)
        self.assertEqual(r.returncode, 0, out(r))
        (row,) = self.rows(fl2)
        return fl2, row, r

    def test_adopt_decides_size_at_start(self):
        fl, row, r = self.sized(None, L0_FILES)
        self.assertEqual((row["size"], row["size_by"]), ("small", "rules"))
        self.assertEqual([e["cause"] for e in fl.events("size_decided")], ["start"])
        lines = r.stdout.strip().splitlines()
        (size_at,) = [i for i, x in enumerate(lines) if x.startswith("taglia: piccolo")]
        self.assertLess(size_at, len(lines) - 1)
        self.assertTrue(lines[-1].startswith("prossimo passo: EnterWorktree "), lines)

    def test_size_at_start_is_decided_after_the_level_cap(self):
        """Riga 7: con un tetto che abbassa il livello la taglia «start» legge il livello dal DB."""
        body = prblock.render({"issue": 7, "level": "L2", "level_cap": "L1",
                               "level_cap_reason": "solo documentazione"})
        fl = self.branch_lab(L2_FILES, push=True, prs=[pr(3, "OPEN", body=body)])
        row = self.adopted(fl)
        self.assertEqual(row["level"], "L1")
        start = fl.events("size_decided")[0]
        self.assertEqual((start["cause"], start["signals"]["level"]), ("start", "L1"))
        self.assertEqual((row["size"], row["size_by"]), ("small", "rules"))

    def test_adopt_with_registered_plan_decides_again(self):
        fl, row, r = self.sized(None, L1_FILES)
        self.assertEqual([e["cause"] for e in fl.events("size_decided")], ["start", "plan"])
        self.assertEqual(row["size"], "small")
        lines = r.stdout.strip().splitlines()
        self.assertEqual(len([x for x in lines if x.startswith("taglia:")]), 1)
        self.assertTrue(lines[-1].startswith("prossimo passo: EnterWorktree "), lines)

    def test_l1_plan_with_three_slices_adopts_medium(self):
        text = plan_text() + "\n## Fette previste\n1. a\n2. b\n3. c\n"
        fl, row, r = self.sized(None, {**L1_FILES, PLAN: text})
        self.assertEqual(row["size"], "medium")
        self.assertIsNone(row["slices"])
        self.assertIn("/tollgate:approve spec", r.stdout)

    def test_own_spec_approval_with_three_slices_is_a_yes(self):
        fl, row, r = self.sized(None, {
            **L2_DOCS, SPEC_FILE: spec_approval(slices=3),
            PLAN_FILE: plan_approval(spec_sha=blob(SPEC_TEXT))})
        self.assertEqual((row["slices"], row["size"], row["size_by"]), (3, "large", "rules"))
        events = fl.events("size_decided")
        self.assertEqual([e["cause"] for e in events], ["start", "approve_spec", "plan"])
        self.assertIs(events[1]["confirmed"], True)
        self.assertEqual(events[2]["signals"]["slices"], 3)

    def test_later_slice_keeps_slices_null_and_medium(self):
        fl, row, r = self.sized(None, {
            **L2_DOCS, self.OTHER_SPEC_FILE: spec_approval(slices=3),
            PLAN_FILE: plan_approval(spec_sha=blob(SPEC_TEXT))})
        self.assertEqual((row["level"], row["slices"], row["size"]), ("L2", None, "medium"))
        causes = [e["cause"] for e in fl.events("size_decided")]
        self.assertNotIn("approve_spec", causes)

    def test_size_failure_is_incomplete_registration(self):
        fl = self.branch_lab(L0_FILES)
        with mock.patch.object(adopt.sizes, "decide", side_effect=sqlite3.Error("rotto")), \
                mock.patch.dict(os.environ, fl.env()):
            self.act(fl)
            sessions.note_cli_call(fl.ts.state, SESSION, str(fl.main), ["adopt", "7"],
                                   now=clock.now())
            r = adopt.adopt(fl.ts.state, fl.main, 7, argv=["adopt", "7"])
        text = "\n".join(r.lines)
        self.assertEqual(r.code, adopt.INCOMPLETE, text)
        self.assertIn("registrazione incompleta: taglia", text)
        self.assertTrue(r.lines[-1].startswith("prossimo passo: EnterWorktree "), text)


class AdoptSliceTest(AdoptCase):
    """C5, decisioni 11 e 18: `adopt` riconosce le fette da GitHub (più computer). Il lavoro
    adottato è l'issue 7; la madre e le sotto-issue stanno in `open_issues` (anche la 7: un numero
    in un solo deposito di `fakegh`). `adopt` gira nel processo del test con il `repo_key` di
    github.com, il cui proprietario è il `viewer` del finto (`prova`)."""
    OTHER_SPEC_FILE = "docs/superpowers/reviews/3/spec-approval.md"
    SLICED_SPEC = "spec\n\n## Fette previste\n1. Uno\n2. Due\n3. Tre (dopo 1)\n"
    BOARD_OFF = DEFAULT_TOML + "[board]\nenabled = false\n"

    def lab(self, files, rows, *, toml=None, **gh_extra):
        fl = self.branch_lab(files, toml=toml)
        self.gh(fl, issues={"8": issue(8, "Altro lavoro")}, open_issues=rows, **gh_extra)
        return fl

    def adopt_here(self, fl, *, token=True):
        if token:
            board_token(self)
        self.act(fl)
        sessions.note_cli_call(fl.ts.state, SESSION, str(fl.main), ["adopt", "7"], now=clock.now())
        with mock.patch.dict(os.environ, fl.env()), mock.patch.object(adopt, "repo_key", lambda url: BOARD_REPO):
            return adopt.adopt(fl.ts.state, fl.main, 7, argv=["adopt", "7"])

    def adopted_here(self, fl, **kw):
        r = self.adopt_here(fl, **kw)
        self.assertEqual(r.code, adopt.OK, r.lines)
        (row,) = self.rows(fl)
        return r, row

    def meta(self, fl, row, prefix):
        raw = fl.conn.execute("SELECT value FROM meta WHERE key = ?", (f"{prefix}{row['id']}",)).fetchone()
        return None if raw is None else json.loads(raw[0])

    def reads(self, fl):
        """(letture dell'issue 7, letture di sotto-issue) nel registro di `fakegh`."""
        calls = [c["argv"] for c in fl.gh_calls()]
        return (len([a for a in calls if a == ["api", "repos/{owner}/{repo}/issues/7"]]),
                len([a for a in calls if any("/sub_issues" in x for x in a)]))

    def as_slice(self, k=2, n=3, **kw):
        """La 7 fetta `k`/`n` della madre 3, con la fetta 1 chiusa."""
        me = slice_row(7, k, n, **kw)
        return [mother_row(3, [slice_row(21, 1, n, state="closed"), me]), slice_row(21, 1, n, state="closed"), me]

    def plain_seven(self):
        """La 7 scritta a mano, senza sotto-issue."""
        return {"number": 7, "id": 8007, "title": "Aggiungi export CSV", "body": "Issue scritta a mano.",
                "state": "open", "user": {"login": "prova"}, "assignees": []}

    def foreign(self, spec=SPEC_TEXT):
        """Fetta successiva (decisione 16): la spec approvata dall'issue 3 e il piano approvato su quella spec."""
        return {**L2_DOCS, SPEC_DOC: spec, self.OTHER_SPEC_FILE: spec_approval(sha=blob(spec)),
                PLAN_FILE: plan_approval(spec_sha=blob(spec))}

    def test_adopt_records_slice_of(self):
        fl = self.lab(self.foreign(self.SLICED_SPEC), self.as_slice(k=3))
        r, row = self.adopted_here(fl)
        self.assertEqual(self.meta(fl, row, "slice_of:"), {"v": 1, "mother": 3, "k": 3, "n": 3, "deps": [1],
                                                           "close_sent": False})
        self.assertIsNone(self.meta(fl, row, "slice_plan:"))
        self.assertIn("fetta 3 di 3 di #3, riconosciuta da GitHub", r.lines)
        self.assertEqual(self.reads(fl), (3, 1))     # una lettura dell'issue in più, una delle sotto-issue

    def test_adopt_records_max_n_of_siblings(self):
        """F2 della revisione finale: la 7 porta la riga `3/3`, una sorella `4/5` (riapprovazione a 5 fette): n = 5."""
        me = slice_row(7, 3, 3)
        kids = [slice_row(21, 1, 3, state="closed"), me, slice_row(24, 4, 5)]
        fl = self.lab(self.foreign(self.SLICED_SPEC), [mother_row(3, kids), *kids])
        r, row = self.adopted_here(fl)
        self.assertEqual(self.meta(fl, row, "slice_of:"), {"v": 1, "mother": 3, "k": 3, "n": 5, "deps": [1],
                                                           "close_sent": False})
        self.assertIn("fetta 3 di 5 di #3, riconosciuta da GitHub", r.lines)

    def test_adopt_rebuilds_plan_of_mother(self):
        """La 7 è la madre: fette 1 e 3 di tollgate (la 3 dopo una nuova approvazione a 3 fette, la 1 ancora col
        corpo «1/2»), una sotto-issue d'altri; la 2 non è mai stata creata. Il piano ricostruito, campo per campo."""
        kids = [slice_row(21, 1, 2, mother=7, state="closed"), slice_row(23, 3, 3, mother=7),
                slice_row(24, 2, 3, mother=7, login="altro")]
        rows = [{**mother_row(7, kids), "title": "Aggiungi export CSV"}, *kids]
        fl = self.lab({**L2_DOCS, SPEC_DOC: self.SLICED_SPEC, SPEC_FILE: spec_approval(
            sha=blob(self.SLICED_SPEC), slices=3)}, rows)
        r, row = self.adopted_here(fl)
        self.assertEqual(self.meta(fl, row, "slice_plan:"), {
            "v": 1, "repo_key": BOARD_REPO, "mother": 7, "spec": SPEC_DOC, "n": 3,
            "deps": {"1": [], "2": [1], "3": [1]}, "fallback": [], "issues": {"1": 21, "3": 23}, "failed": [2],
            "linked": [1, 3], "blocked": ["2:1", "3:1"], "cards": [1, 3], "close_sent": False, "complete": True})
        self.assertIsNone(self.meta(fl, row, "slice_of:"))
        self.assertIn("piano a fette ricostruito da GitHub: 2 sotto-issue su 3 fette", r.lines)

    def test_adopt_rebuilds_plan_without_own_spec(self):
        """Senza la spec del lavoro (L0 qui) le dipendenze del piano ricostruito restano vuote."""
        kids = [slice_row(21, 1, 2, mother=7), slice_row(22, 2, 2, mother=7)]
        fl = self.lab(L0_FILES, [{**mother_row(7, kids), "title": "Aggiungi export CSV"}, *kids])
        _, row = self.adopted_here(fl)
        plan = self.meta(fl, row, "slice_plan:")
        self.assertEqual((plan["spec"], plan["n"], plan["deps"], plan["blocked"], plan["issues"]),
                         (None, 2, {}, [], {"1": 21, "2": 22}))

    def test_adopt_github_error_is_a_warning(self):
        path = "repos/{owner}/{repo}/issues/7/sub_issues?per_page=100"
        fl = self.lab(self.foreign(), [self.plain_seven()],
                      api_status={path: {"status": 500, "message": "Server Error"}})
        r, row = self.adopted_here(fl)
        self.assertTrue([x for x in r.lines if x.startswith("avviso: fette non riconosciute da GitHub: ")], r.lines)
        # I1: l'approvazione è di un'altra issue (decisioni 4 e 16): la chiave a madre nulla anche con l'errore
        self.assertEqual(self.meta(fl, row, "slice_of:"), {"v": 1, "mother": None, "k": None, "n": None,
                                                           "deps": [], "close_sent": False})
        self.assertIsNone(self.meta(fl, row, "slice_plan:"))
        for error in (adopt.sqlite3.OperationalError("disco pieno"), adopt.db.DbError("meta rotto"),
                      ValueError("piano già scritto")):
            with self.subTest(error=error):
                fl = self.lab(L0_FILES, self.as_slice())
                with mock.patch.object(adopt.slicing, "record_slice_of", side_effect=error):
                    r, _ = self.adopted_here(fl)
                self.assertIn(f"avviso: fette non riconosciute da GitHub: {error}", r.lines)

    def test_adopt_github_error_without_foreign_approval_records_nothing(self):
        """Un errore di GitHub (qui la lettura dell'issue o un timeout di `git show`) senza un'approvazione d'altri: un
        avviso, nessuna chiave, adozione `OK` (D10, M1)."""
        path = "repos/{owner}/{repo}/issues/7/sub_issues?per_page=100"
        fl = self.lab(L0_FILES, [self.plain_seven()],
                      api_status={path: {"status": 500, "message": "Server Error"}})
        r, row = self.adopted_here(fl)
        self.assertTrue([x for x in r.lines if x.startswith("avviso: fette non riconosciute da GitHub: ")], r.lines)
        self.assertIsNone(self.meta(fl, row, "slice_of:"))
        self.assertIsNone(self.meta(fl, row, "slice_plan:"))
        real = adopt.git.text_at
        for error in (adopt.git.GitError("git show: tempo scaduto"), OSError("disco")):
            def text_at(repo, ref, path, error=error):     # solo la spec letta per le dipendenze
                if path == SPEC_DOC:
                    raise error
                return real(repo, ref, path)

            with self.subTest(error=error):
                # Minore 36 della revisione finale: la spec che non si legge non toglie la madre a una fetta
                # riconosciuta; le dipendenze sono la sola fetta 1, con l'avviso (come `start --spec`).
                fl = self.lab(self.foreign(self.SLICED_SPEC), self.as_slice(k=3))
                with mock.patch.object(adopt.git, "text_at", side_effect=text_at):
                    r, row = self.adopted_here(fl)
                self.assertFalse([x for x in r.lines if "fette non riconosciute" in x], r.lines)
                self.assertIn("avviso: la spec non si legge per le dipendenze: per la fetta 3 vale la sola fetta 1",
                              r.lines)
                self.assertEqual(self.meta(fl, row, "slice_of:"), {"v": 1, "mother": 3, "k": 3, "n": 3,
                                                                   "deps": [1], "close_sent": False})
                self.assertIn("fetta 3 di 3 di #3, riconosciuta da GitHub", r.lines)

    def test_adopt_warns_not_owner_and_not_listed(self):
        """M7: la riga c'è ma non l'ha scritta il proprietario, o GitHub non elenca la 7 fra le sotto-issue della
        madre: un avviso con soli numeri, e la fetta non è riconosciuta."""
        not_listed = [mother_row(3, [slice_row(21, 1, 3, state="closed")]), slice_row(21, 1, 3, state="closed"),
                      {**slice_row(7, 2, 3), "title": "CANARINO-TITOLO"}]
        for name, rows, warning in (
                ("not_owner", self.as_slice(login="altro"),
                 "#7 porta la riga delle fette ma non l'ha scritta il proprietario del repo: fetta non "
                 "riconosciuta"),
                ("not_listed", not_listed,
                 "#7 dice di essere la fetta 2 di #3, ma GitHub non la elenca fra le sue sotto-issue: fetta non "
                 "riconosciuta (collegala sotto l'issue #3 con /tollgate:board retry e /tollgate:board sync, "
                 "oppure a mano su GitHub)")):
            with self.subTest(name):
                fl = self.lab(self.foreign(), rows)
                r, row = self.adopted_here(fl)
                self.assertIn(f"avviso: {warning}", r.lines)
                self.assertNotIn("CANARINO", "\n".join(r.lines))
                self.assertEqual(self.meta(fl, row, "slice_of:")["mother"], None)

    def test_adopt_off_reads_nothing(self):
        """D10: con la coda spenta (`[board] enabled = false` con il token) le letture sono quelle di un'adozione
        senza token: nessuna lista delle sotto-issue, nessuna seconda lettura dell'issue. Con la coda accesa una
        lettura dell'issue in più e una delle sotto-issue."""
        counts = {}
        for name, toml, token in (("senza token", None, False), ("spenta", self.BOARD_OFF, True),
                                  ("accesa", None, True)):
            fl = self.lab(L0_FILES, self.as_slice(), toml=toml)
            _, row = self.adopted_here(fl, token=token)
            counts[name] = self.reads(fl)
            self.assertEqual(self.meta(fl, row, "slice_of:") is not None, name == "accesa", name)
        self.assertEqual(counts["senza token"], (2, 0))
        self.assertEqual(counts["spenta"], counts["senza token"])
        self.assertEqual(counts["accesa"], (3, 1))

    def test_adopt_foreign_approval_records_null_slice_of(self):
        """L'approvazione della spec è di un'altra issue (fetta successiva) e GitHub non riconosce la fetta (coda
        spenta, o la 7 senza riga e senza sotto-issue): `slice_of:` a madre nulla."""
        files = self.foreign()
        for name, token in (("spenta", False), ("non riconosciuta", True)):
            with self.subTest(name):
                fl = self.lab(files, [self.plain_seven()])
                _, row = self.adopted_here(fl, token=token)
                self.assertEqual(self.meta(fl, row, "slice_of:"), {"v": 1, "mother": None, "k": None, "n": None,
                                                                   "deps": [], "close_sent": False})

    def test_adopt_without_spec_approval_records_no_slice_of(self):
        """L1, L2 senza approvazione e L2 con l'approvazione propria (la madre senza fette): nessuna chiave."""
        for name, files in (("L1", L1_FILES), ("L2 senza approvazione", L2_DOCS),
                            ("L2 con la propria", {**L2_DOCS, SPEC_FILE: spec_approval()})):
            for token in (False, True):
                with self.subTest(name, token=token):
                    fl = self.lab(files, [self.plain_seven()])
                    _, row = self.adopted_here(fl, token=token)
                    self.assertIsNone(self.meta(fl, row, "slice_of:"))
                    self.assertIsNone(self.meta(fl, row, "slice_plan:"))


class AdoptBoardTest(AdoptCase):
    """C4b-2, decisione 25: chi adotta un lavoro lo prende (la macchina che l'ha adottato per ultima lo possiede)."""

    def test_adopt_on_fresh_machine_takes_over(self):
        """Una macchina nuova adotta un lavoro la cui scheda porta `Macchina` di un'altra: `adopt` (il comando vero)
        mette in coda la scheda con il suo id e l'allineamento; `board sync` manda lo `SetField` di `Macchina` prima
        di leggere la scheda (`BoardItems`), quindi nessun `other_machine` e il lavoro non è ceduto."""
        import io
        from tests.helpers import board_token
        from tests.test_boards import card_then_align, github
        from tollgate_analysis import boardview
        from tollgate_core import board_cli, boards, ghops
        board_token(self)
        fl = self.branch_lab(L2_FILES)
        with mock.patch.dict(os.environ, {"GIT_ALLOW_PROTOCOL": "file"}):
            github(fl.lab)              # l'origin di github.com: il fetch di `adopt` fallisce senza rete
            data = json.loads(fl.gh_data.read_text())
            data["issues"]["7"].update(id=9007, node_id="I_9007")
            status = [{"id": f"O_{i}", "name": c.name, "color": c.color, "description": c.description}
                      for i, c in enumerate(boardview.COLUMN_OPTIONS)]
            data.update(viewer={"id": "U_prova", "login": "prova"}, board_token="PROVA-123", board_scopes="project",
                        agent_scopes="repo",
                        open_issues=[{**data["issues"]["7"], "user": {"login": "prova"}, "assignees": []}],
                        projects=[{"id": "PVT_41", "number": 41, "title": "flow · tollgate", "public": False,
                                   "deleted": False, "links": ["R_prova"], "n": 1,
                                   "fields": [{"id": "F_status", "name": "Status", "dataType": "SINGLE_SELECT",
                                               "options": status},
                                              {"id": "F_macchina", "name": "Macchina", "dataType": "TEXT"}],
                                   "items": [{"id": "PVTI_7", "type": "ISSUE", "content": "I_9007",
                                              "values": {"F_status": {"singleSelectOptionId": "O_1"},
                                                         "F_macchina": {"text": "ffff0000"}}}]}])
            fl.set_gh(**data)
            row = self.adopted(fl)
            self.assertEqual(row["size"], "medium")
            align = fl.conn.execute("SELECT payload FROM gh_queue WHERE kind = 'align'").fetchone()
            mine = boards.machine_id(fl.conn)
            self.assertEqual(json.loads(align["payload"])["machine"], mine)
            fl.gh_log.unlink(missing_ok=True)
            out_, err_ = io.StringIO(), io.StringIO()
            with mock.patch.dict(os.environ, fl.env()), mock.patch.object(ghops, "_sleep", lambda s: None):
                code = board_cli.sync(fl.ts.state, out=out_, err=err_)
        self.assertEqual(code, 0, out_.getvalue() + err_.getvalue())
        sets, read = card_then_align(fl.gh_log, fl.gh_data)
        lines = fl.gh_log.read_text().splitlines()
        self.assertTrue([i for i in sets if mine in lines[i]])
        self.assertLess(max(sets), read)
        differences = [json.loads(d[0]).get("differences") for d in fl.conn.execute(
            "SELECT data FROM events WHERE type = 'sync' AND data LIKE '%\"align\"%'")]
        self.assertEqual(differences, [[]])
        self.assertEqual(boards.reported(fl.conn), {})
        item = json.loads(fl.gh_data.read_text())["projects"][0]["items"][0]
        self.assertEqual(item["values"]["F_macchina"], {"text": mine})
