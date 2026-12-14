import io
import json
import os
import re
import shlex
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import timedelta
from pathlib import Path
from unittest import mock

from tests.flowkit import ORIGIN_URL, SESSION, SPEC, FlowLab, spec_text
from tests.helpers import BIN, board_token, no_network
from tests.hookkit import DEFAULT_TOML
from tollgate_analysis import approvals
from tollgate_core import (VERSION, cli, clock, effects, events, intents, lookups, phases, sessions,
                           subagents, tasks)
from tollgate_flow import gitw, housekeeping, models_check, modelsfetch, start as flow_start

SENTINEL_TITLE = "tollgate: merge non verificato"


def issue(n=7, title="Aggiungi export CSV", **kw):
    data = {"number": n, "title": title, "body": "corpo dell'issue", "state": "open",
            "labels": [], "author_association": "OWNER"}
    data.update(kw)
    return data


def slice_row(number, k, n, *, mother=3, state="open", login="prova", body=None):
    """Una sotto-issue di tollgate in `open_issues` (C5): il corpo con la riga `tollgate: fetta k/n di #N`."""
    text = body if body is not None else (f"Fetta {k} di {n} del lavoro #{mother}.\n\n"
                                          f"tollgate: fetta {k}/{n} di #{mother}\n\n<!-- tollgate:issue:ab -->")
    return {"number": number, "id": 8000 + number, "title": f"Fetta {k}", "body": text, "state": state,
            "user": {"login": login}, "assignees": [], "parent": mother}


def mother_row(number, kids):
    """La madre in `open_issues`, con le sotto-issue `kids` (le righe di `slice_row`)."""
    return {"number": number, "id": 8000 + number, "title": "Madre", "body": "", "state": "open",
            "user": {"login": "prova"}, "assignees": [], "sub_issues": [kid["id"] for kid in kids]}


def blob(text):
    """Lo sha git del contenuto, come lo calcola `git hash-object`."""
    return subprocess.run(["git", "hash-object", "--stdin"], input=text, capture_output=True,
                          text=True, check=True).stdout.strip()


def out(r):
    return r.stdout + r.stderr


class StartCase(unittest.TestCase):
    def make(self, **kw):
        fl = FlowLab(**kw)
        self.addCleanup(fl.close)
        self.gh(fl)
        return fl

    def gh(self, fl, issues=None, ctx_state="success", **extra):
        sha = fl.git("rev-parse", "origin/main")
        data = {"auth": True,
                "issues": issues or {"7": issue(7), "8": issue(8, "Altro lavoro"),
                                     "9": issue(9, "Terzo")},
                "prs": [], "issue_list": [],
                "statuses": {sha: {"statuses": [
                    {"context": "tollgate/guard", "state": ctx_state},
                    {"context": "tollgate/verdict", "state": "success"}]}}}
        data.update(extra)
        fl.set_gh(**data)

    def rows(self, fl):
        return fl.conn.execute("SELECT * FROM work_items ORDER BY id").fetchall()

    def refused(self, fl, text, *args):
        r = fl.cli("start", *(args or ("7",)))
        self.assertEqual(r.returncode, 1, out(r))
        self.assertIn(text, out(r))
        self.assertEqual(self.rows(fl), [])
        return r


class SetConfigTest(StartCase):
    """`gitw.set_config` non scrive se il valore c'è già: nella sandbox degli eval `.git/config.lock`
    è bloccato e anche una scrittura dello stesso valore fallirebbe."""

    def test_same_value_is_not_written_even_with_the_config_locked(self):
        fl = self.make()
        self.assertEqual(fl.git("config", "--local", "--get", "tollgate.defaultBranch"), "main")
        (fl.main / ".git" / "config.lock").mkdir()
        gitw.set_config(fl.main, "tollgate.defaultBranch", "main")
        self.assertEqual(fl.git("config", "--get", "tollgate.defaultBranch"), "main")

    def test_a_value_set_only_in_the_global_config_does_not_skip_the_local_write(self):
        fl = self.make()
        home = Path(tempfile.mkdtemp(prefix="tollgate-home-"))
        self.addCleanup(shutil.rmtree, home, True)
        (home / ".gitconfig").write_text("[tollgate]\n\tglobalOnly = x\n")
        env = {"HOME": str(home), "XDG_CONFIG_HOME": str(home / "xdg"), "GIT_CONFIG_NOSYSTEM": "1"}
        with mock.patch.dict(os.environ, env):
            gitw.set_config(fl.main, "tollgate.globalOnly", "x")
            self.assertEqual(fl.git("config", "--local", "--get", "tollgate.globalOnly"), "x")

    def test_different_or_missing_value_is_written(self):
        fl = self.make()
        gitw.set_config(fl.main, "tollgate.defaultBranch", "main")
        gitw.set_config(fl.main, "tollgate.defaultBranch", "trunk")
        self.assertEqual(fl.git("config", "--get", "tollgate.defaultBranch"), "trunk")
        gitw.set_config(fl.main, "tollgate.altro", "x")
        self.assertEqual(fl.git("config", "--get", "tollgate.altro"), "x")

    def test_locked_config_still_fails_when_the_value_changes(self):
        fl = self.make()
        gitw.set_config(fl.main, "tollgate.defaultBranch", "main")
        (fl.main / ".git" / "config.lock").mkdir()
        with self.assertRaises(gitw.GitWriteError):
            gitw.set_config(fl.main, "tollgate.defaultBranch", "trunk")

    def test_multiple_values_are_rewritten_as_before(self):
        fl = self.make()
        fl.git("config", "--add", "tollgate.multi", "a")
        fl.git("config", "--add", "tollgate.multi", "b")
        with self.assertRaises(gitw.GitWriteError):
            gitw.set_config(fl.main, "tollgate.multi", "a")


class StartNewTest(StartCase):
    def test_start_creates_work_in_path_with_spaces(self):
        fl = self.make()
        r = fl.cli("start", "7")
        self.assertEqual(r.returncode, 0, out(r))
        last = r.stdout.strip().splitlines()[-1]
        self.assertTrue(last.startswith("prossimo passo: EnterWorktree "), last)
        (row,) = self.rows(fl)
        self.assertRegex(row["branch"], r"^tg/7-aggiungi-export-csv$")
        wt = Path(row["worktree"])
        self.assertEqual(last, f"prossimo passo: EnterWorktree {wt}")
        self.assertEqual(wt.parent, fl.main / ".claude" / "worktrees")
        self.assertIn(" ", str(wt.parent.parent.parent))
        self.assertEqual(fl.git("rev-parse", "--abbrev-ref", "HEAD", repo=wt), row["branch"])
        self.assertEqual((row["level"], row["phase"]), ("L0", "execution"))
        self.assertEqual(row["work_base_sha"], fl.git("rev-parse", "origin/main"))
        self.assertEqual(row["gate_mode"], "protected")
        self.assertEqual(json.loads(row["sessions"]), [SESSION])
        self.assertTrue((fl.ts.dir / "bound" / SESSION).is_file())
        active = "\n".join(p.read_text() for p in (fl.ts.dir / "active").iterdir())
        self.assertIn(str(wt), active.splitlines())
        self.assertTrue(list((fl.ts.dir / "backup").glob("*-start.db")))
        self.assertEqual(fl.git("config", "--get", "tollgate.defaultBranch"), "main")

    def test_start_new_work_has_size_line(self):
        fl = self.make()
        r = fl.cli("start", "7")
        self.assertEqual(r.returncode, 0, out(r))
        (row,) = self.rows(fl)
        self.assertEqual((row["size"], row["size_by"]), ("small", "rules"))
        lines = r.stdout.strip().splitlines()
        self.assertTrue(lines[-2].startswith("taglia: piccolo — "), lines)
        self.assertTrue(lines[-1].startswith("prossimo passo: "), lines)
        (ev,) = fl.events("size_decided")
        self.assertEqual((ev["cause"], ev["applied"], ev["previous"]), ("start", "small", None))
        # la ripresa non decide una seconda volta
        self.assertEqual(fl.cli("start", "7").returncode, 0)
        self.assertEqual(len(fl.events("size_decided")), 1)

    def test_start_l2_work_is_medium(self):
        fl = self.make()
        self.gh(fl, issues={"7": issue(7, labels=[{"name": "security"}])})
        r = fl.cli("start", "7")
        self.assertEqual(r.returncode, 0, out(r))
        (row,) = self.rows(fl)
        self.assertEqual((row["level"], row["size"]), ("L2", "medium"))
        self.assertIn("taglia: medio — livello L2", r.stdout)

    def test_size_failure_is_incomplete_registration(self):
        fl = self.make()
        with mock.patch.object(flow_start.sizes, "decide", side_effect=sqlite3.Error("rotto")):
            r = self.start_direct(fl)
        text = "\n".join(r.lines)
        self.assertEqual(r.code, flow_start.INCOMPLETE, text)
        self.assertIn("registrazione incompleta: taglia", text)
        self.assertTrue(r.lines[-1].startswith("prossimo passo: EnterWorktree "), text)

    def test_new_work_has_research_on(self):
        fl = self.make()
        r = fl.cli("start", "7")
        self.assertEqual(r.returncode, 0, out(r))
        (row,) = self.rows(fl)
        self.assertEqual(row["research"], 1)

    def test_worktree_branch_has_no_upstream(self):
        fl = self.make()
        self.assertEqual(fl.cli("start", "7").returncode, 0)
        (row,) = self.rows(fl)
        r = subprocess.run(["git", "-C", str(fl.main), "config", "--get",
                            f"branch.{row['branch']}.merge"], capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(r.stdout, "")

    def test_second_start_keeps_excludes_once_and_level_l1(self):
        fl = self.make()
        self.assertEqual(fl.cli("start", "7").returncode, 0)
        r = fl.cli("start", "#8", "--level", "L1")
        self.assertEqual(r.returncode, 0, out(r))
        row = self.rows(fl)[1]
        self.assertEqual((row["issue"], row["level"], row["phase"]), (8, "L1", "plan"))
        exclude = Path(fl.git("rev-parse", "--git-common-dir"))
        exclude = (fl.main / exclude if not exclude.is_absolute() else exclude) / "info" / "exclude"
        lines = exclude.read_text().splitlines()
        for want in (".claude/worktrees/", ".tollgate-run/",
                     "docs/superpowers/reviews/*/checkpoint.md"):
            self.assertEqual(lines.count(want), 1, lines)
        self.assertEqual(fl.git("status", "--porcelain"), "")

    def test_start_from_a_linked_worktree_uses_main_checkout(self):
        fl = self.make()
        self.assertEqual(fl.cli("start", "7").returncode, 0)
        wt = Path(self.rows(fl)[0]["worktree"])
        r = fl.cli("start", "8", cwd=wt)
        self.assertEqual(r.returncode, 0, out(r))
        self.assertEqual(Path(self.rows(fl)[1]["worktree"]).parent, fl.main / ".claude" / "worktrees")

    def test_outside_a_git_repo_refuses(self):
        fl = self.make()
        with tempfile.TemporaryDirectory() as d:
            r = fl.cli("start", "7", cwd=d)
        self.assertEqual(r.returncode, 1, out(r))
        self.assertIn("repo git", out(r))

    def test_refusals(self):
        def not_active(fl):
            fl.git("rm", "-q", "tollgate.toml")
            fl.git("commit", "-qm", "senza toml")
            fl.git("push", "-q", "origin", "main")

        def superpowers(version):
            def f(fl):
                reg = fl.home / ".claude/plugins/installed_plugins.json"
                data = json.loads(reg.read_text())
                data["plugins"]["superpowers@claude-plugins-official"][0]["version"] = version
                reg.write_text(json.dumps(data))
            return f

        def no_auth(fl):
            self.gh(fl, auth=False)

        def not_github(fl):
            fl.git("config", "remote.origin.url", "https://gitlab.com/prova/flow.git")
            fl.git("config", f"url.{fl.origin}.insteadOf", "https://gitlab.com/prova/flow.git")

        def offline(fl):
            fl.git("config", "remote.origin.url", str(fl.tmp / "non-esiste.git"))

        cases = [
            ("non attivo", dict(), not_active),
            ("tollgate-run.yml", dict(gate=False), None),
            ("6.3.0", dict(), superpowers("6.3.0")),
            ("8.0.0", dict(), superpowers("8.0.0")),
            ("gh non è autenticato (gh auth status fallisce)", dict(), no_auth),
            ("github.com", dict(), not_github),
            ("senza rete non si avvia un lavoro nuovo", dict(), offline),
        ]
        for text, kw, setup in cases:
            with self.subTest(text):
                fl = self.make(**kw)
                if setup:
                    setup(fl)
                self.refused(fl, text)
                self.assertFalse((fl.main / ".claude" / "worktrees").exists())
                self.assertEqual([b for b in fl.git("branch", "--list", "tg/*").split()], [])

    def test_superpowers_missing_refuses(self):
        fl = self.make()
        (fl.home / ".claude/plugins/installed_plugins.json").unlink()
        self.refused(fl, "Superpowers")

    def test_refusals_are_collected(self):
        fl = self.make(gate=False)
        reg = fl.home / ".claude/plugins/installed_plugins.json"
        data = json.loads(reg.read_text())
        data["plugins"]["superpowers@claude-plugins-official"][0]["version"] = "6.3.0"
        reg.write_text(json.dumps(data))
        r = fl.cli("start", "7")
        self.assertEqual(r.returncode, 1, out(r))
        self.assertIn("6.3.0", out(r))
        self.assertIn("tollgate-run.yml", out(r))

    def test_confirmations(self):
        fl = self.make()
        self.gh(fl, issues={"7": issue(7, state="closed")})
        r = fl.cli("start", "7")
        self.assertEqual(r.returncode, 3, out(r))
        self.assertIn("conferma", out(r))
        self.assertIn("--confirm", out(r))
        self.assertEqual(self.rows(fl), [])
        self.assertFalse((fl.main / ".claude" / "worktrees").exists())
        self.assertEqual(fl.git("branch", "--list", "tg/*"), "")
        r = fl.cli("start", "7", "--confirm")
        self.assertEqual(r.returncode, 0, out(r))
        self.assertEqual(len(self.rows(fl)), 1)

    def test_default_branch_status_not_green_asks_confirmation(self):
        for bad in ("failure", "pending", "error"):
            with self.subTest(bad):
                fl = self.make()
                self.gh(fl, ctx_state=bad)
                r = fl.cli("start", "7")
                self.assertEqual(r.returncode, 3, out(r))
                self.assertIn("tollgate/guard", out(r))
                self.assertEqual(self.rows(fl), [])
                self.assertEqual(fl.cli("start", "7", "--confirm").returncode, 0)

    def test_warnings_do_not_block(self):
        fl = self.make()
        (fl.main / ".github/tollgate/VERSION").write_text("0.0.9\n")
        fl.git("add", "-A")
        fl.git("commit", "-qm", "versione vecchia")
        fl.git("push", "-q", "origin", "main")
        (fl.main / "sporco.txt").write_text("x")
        self.gh(fl, statuses={fl.git("rev-parse", "origin/main"): {"statuses": []}})
        r = fl.cli("start", "7")
        self.assertEqual(r.returncode, 0, out(r))
        o = out(r)
        self.assertIn("0.0.9", o)
        self.assertIn(VERSION, o)
        self.assertIn("modifiche non committate", o)
        self.assertIn("stati di tollgate assenti", o)

    def test_unreadable_statuses_are_a_warning(self):
        fl = self.make()
        self.gh(fl, statuses={})
        r = fl.cli("start", "7")
        self.assertEqual(r.returncode, 0, out(r))
        self.assertIn("non leggibili", out(r))

    def test_status_other_contexts_only_is_a_warning(self):
        fl = self.make()
        sha = fl.git("rev-parse", "origin/main")
        self.gh(fl, statuses={sha: {"statuses": [{"context": "ci/altro", "state": "failure"}]}})
        r = fl.cli("start", "7")
        self.assertEqual(r.returncode, 0, out(r))
        self.assertIn("stati di tollgate assenti", out(r))

    def test_branch_without_row_proposes_adopt(self):
        fl = self.make()
        fl.git("branch", "tg/7-x")
        r = self.refused(fl, "/tollgate:adopt #7")
        self.assertEqual(fl.git("branch", "--list", "tg/7-*").split(), ["tg/7-x"])
        fl = self.make()
        fl.git("push", "-q", "origin", "main:refs/heads/tg/7-y")
        self.refused(fl, "/tollgate:adopt #7")
        self.assertEqual(fl.git("branch", "--list", "tg/7-*"), "")
        fl = self.make()
        self.gh(fl, prs=[{"headRefName": "tg/7-z", "number": 3, "state": "OPEN"},
                         {"headRefName": "tg/70-altro", "number": 4, "state": "OPEN"}])
        self.refused(fl, "/tollgate:adopt #7")
        fl = self.make()
        self.gh(fl, prs=[{"headRefName": "tg/70-altro", "number": 4, "state": "OPEN"}])
        self.assertEqual(fl.cli("start", "7").returncode, 0)

    def test_branch_refusal_comes_before_confirmation(self):
        fl = self.make()
        self.gh(fl, issues={"7": issue(7, state="closed")})
        fl.git("branch", "tg/7-x")
        self.refused(fl, "/tollgate:adopt #7")

    def test_level_from_labels_and_author(self):
        fl = self.make()
        self.gh(fl, issues={"7": issue(7, labels=[{"name": "security"}]),
                            "8": issue(8, author_association="NONE"),
                            "9": issue(9, labels=[{"name": "ui"}]),
                            "10": issue(10, author_association="CONTRIBUTOR")})
        levels = {}
        for n, extra in ((7, ()), (8, ()), (9, ("--level", "L2")), (10, ())):
            r = fl.cli("start", str(n), *extra)
            self.assertEqual(r.returncode, 0, out(r))
        for row in self.rows(fl):
            levels[row["issue"]] = (row["level"], row["phase"])
        self.assertEqual(levels, {7: ("L2", "spec_audit"), 8: ("L2", "spec_audit"),
                                  9: ("L2", "spec_audit"), 10: ("L2", "spec_audit")})

    def test_level_trusted_authors_keep_l0(self):
        fl = self.make()
        self.gh(fl, issues={"7": issue(7, author_association="MEMBER"),
                            "8": issue(8, author_association="COLLABORATOR"),
                            "9": issue(9, labels=[{"name": "ui"}])})
        for n in (7, 8, 9):
            self.assertEqual(fl.cli("start", str(n)).returncode, 0)
        self.assertEqual({r["level"] for r in self.rows(fl)}, {"L0"})

    def test_detect_mode_warning(self):
        fl = self.make(toml=DEFAULT_TOML.replace("protected", "detect"))
        self.gh(fl, open_issues=[{"number": 3, "title": SENTINEL_TITLE, "url": "https://x/3"},
                                 {"number": 4, "title": "Altra issue qualunque"},
                                 {"number": 5, "title": SENTINEL_TITLE, "pull_request": {}}])
        r = fl.cli("start", "7")
        self.assertEqual(r.returncode, 0, out(r))
        self.assertIn("modalità rilevazione: il merge non è impedito", out(r))
        self.assertIn(SENTINEL_TITLE, out(r))
        self.assertNotIn("Altra issue qualunque", out(r))
        self.assertEqual(self.rows(fl)[0]["gate_mode"], "detect")

    def test_protected_mode_has_no_detect_warning(self):
        fl = self.make()
        r = fl.cli("start", "7")
        self.assertNotIn("rilevazione", out(r))

    def test_hostile_issue_title_and_body(self):
        pwned = Path("/tmp/PWNED")
        if pwned.exists():
            self.skipTest("/tmp/PWNED esiste già")
        fl = self.make()
        title = "`$(touch /tmp/PWNED)` \";rm -rf ~\""
        body = "testo\n```\nrm -rf ~\n````\n@utente\n"
        self.gh(fl, issues={"7": issue(7, title, body=body, labels=[{"name": "ui`x"}])})
        r = fl.cli("start", "7")
        self.assertEqual(r.returncode, 0, out(r))
        self.assertFalse(pwned.exists())
        (row,) = self.rows(fl)
        self.assertRegex(row["branch"], r"^tg/7-[a-z0-9-]+$")
        self.assertRegex(Path(row["worktree"]).name, r"^tg-7-[a-z0-9-]+$")
        text = (Path(row["worktree"]) / ".tollgate-run" / "7" / "issue.md").read_text()
        longest = max(len(x) for x in re.findall(r"`+", body + title + "ui`x"))
        fences = [m for m in re.finditer(r"^(`{3,})\s*$", text, re.M)]
        self.assertGreater(len(fences[0].group(1)), longest)
        fences = [m for m in fences if m.group(1) == fences[0].group(1)]
        self.assertEqual(len(fences), 2, text)
        self.assertLess(text.index("DATO NON FIDATO"), fences[0].start())
        between = text[fences[0].end():fences[1].start()]
        self.assertIn("@utente", between)
        self.assertIn("rm -rf ~", between)
        self.assertIn(title, between)
        for call in fl.gh_calls():
            self.assertNotIn("touch", json.dumps(call))
            self.assertNotIn(title, json.dumps(call))
        self.assertFalse(pwned.exists())

    def test_no_session_signal_refuses(self):
        fl = self.make()
        r = subprocess.run([sys.executable, "-B", str(BIN / "tollgate"), "start", "7"],
                           cwd=fl.main, env=fl.env(), capture_output=True, text=True)
        self.assertEqual(r.returncode, 1, out(r))
        self.assertIn("sessione non riconosciuta", out(r))
        self.assertEqual(self.rows(fl), [])

    def test_stale_signal_refuses(self):
        fl = self.make()
        sessions.note_cli_call(fl.ts.state, SESSION, str(fl.main), ["start", "7"],
                               now=clock.now() - timedelta(seconds=300))
        r = subprocess.run([sys.executable, "-B", str(BIN / "tollgate"), "start", "7"],
                           cwd=fl.main, env=fl.env(), capture_output=True, text=True)
        self.assertEqual(r.returncode, 1, out(r))
        self.assertIn("sessione non riconosciuta", out(r))

    def test_invalid_issue_number(self):
        fl = self.make()
        r = fl.cli("start", "sette")
        self.assertEqual(r.returncode, 2)

    def test_failed_add_never_deletes_a_preexisting_branch(self):
        """Corsa: il ramo compare dopo local_branches, worktree add fallisce perché esiste."""
        fl = self.make()
        base = fl.git("rev-parse", "origin/main")
        fl.git("branch", "tg/7-aggiungi-export-csv", base)
        fl.git("checkout", "-q", "tg/7-aggiungi-export-csv")
        (fl.main / "mio.txt").write_text("lavoro altrui\n")
        fl.git("add", "mio.txt")
        fl.git("commit", "-qm", "commit proprio")
        fl.git("checkout", "-q", "main")
        mine = fl.git("rev-parse", "tg/7-aggiungi-export-csv")
        wt = fl.main / ".claude" / "worktrees" / "tg-7-aggiungi-export-csv"
        with self.assertRaises(gitw.GitWriteError):
            gitw.worktree_add(fl.main, wt, branch="tg/7-aggiungi-export-csv",
                              start_point=base, new_branch=True)
        self.assertFalse(gitw.delete_branch(fl.main, "tg/7-aggiungi-export-csv", base))
        self.assertEqual(fl.git("rev-parse", "tg/7-aggiungi-export-csv"), mine)

    def start_direct(self, fl):
        from unittest import mock
        from tollgate_flow import start as flow_start
        sessions.note_cli_call(fl.ts.state, SESSION, str(fl.main), ["start", "7"],
                               now=clock.now())
        with mock.patch.dict(os.environ, fl.env()):
            return flow_start.start(fl.ts.state, fl.main, 7, level=None, confirm=False,
                                    reopen_execution=False, claude_dir=fl.home / ".claude")

    def other_session_takes_the_branch(self, fl, *, with_worktree):
        """Corsa: tra i controlli e la creazione del ramo (la prima scrittura di git di
        `_create`) un'altra sessione crea `tg/7-aggiungi-export-csv`."""
        from unittest import mock
        branch = "tg/7-aggiungi-export-csv"
        base = fl.git("rev-parse", "origin/main")
        other = fl.main / ".claude" / "worktrees" / "altra-sessione"
        real, done = gitw._run, []

        def run(repo, *args, **kw):
            if not done and args[0] in ("worktree", "update-ref") and "-d" not in args:
                done.append(1)
                if with_worktree:
                    fl.git("worktree", "add", "-q", "-b", branch, str(other), base)
                else:
                    fl.git("branch", branch, base)
            return real(repo, *args, **kw)

        with mock.patch.object(gitw, "_run", side_effect=run):
            r = self.start_direct(fl)
        self.assertEqual(done, [1])
        self.assertEqual(r.code, 1, r.lines)
        self.assertEqual(fl.git("rev-parse", branch), base)
        self.assertIn("ramo locale", "\n".join(r.lines))
        self.assertIn("/tollgate:adopt #7", "\n".join(r.lines))
        self.assertEqual(self.rows(fl), [])
        return other, base

    def test_branch_taken_by_another_session_with_its_worktree_is_never_deleted(self):
        fl = self.make()
        other, base = self.other_session_takes_the_branch(fl, with_worktree=True)
        self.assertEqual(fl.git("-C", str(other), "rev-parse", "HEAD"), base)

    def test_branch_taken_by_another_session_without_worktree_is_never_deleted(self):
        fl = self.make()
        self.other_session_takes_the_branch(fl, with_worktree=False)

    def test_create_work_database_error_names_branch_and_worktree(self):
        import sqlite3
        from unittest import mock
        fl = self.make()
        with mock.patch.object(phases, "create_work", side_effect=sqlite3.OperationalError("locked")):
            r = self.start_direct(fl)
        text = "\n".join(r.lines)
        self.assertEqual(r.code, 1, text)
        self.assertIn("tg/7-aggiungi-export-csv", text)
        self.assertIn("rimuovili a mano", text)
        self.assertIn("locked", text)

    def test_delete_branch_removes_branch_still_at_start_point(self):
        fl = self.make()
        base = fl.git("rev-parse", "origin/main")
        fl.git("branch", "tg/7-x", base)
        self.assertTrue(gitw.delete_branch(fl.main, "tg/7-x", base))
        self.assertEqual(fl.git("branch", "--list", "tg/*"), "")

    def test_mkdir_failure_never_deletes_branches(self):
        fl = self.make(files={".claude/worktrees": "un file dove serve una cartella\n"})
        from unittest import mock
        from tollgate_flow import start as flow_start
        sessions.note_cli_call(fl.ts.state, SESSION, str(fl.main), ["start", "7"],
                               now=clock.now())
        with mock.patch.dict(os.environ, fl.env()), \
                mock.patch.object(gitw, "delete_branch") as delete:
            r = flow_start.start(fl.ts.state, fl.main, 7, level=None, confirm=False,
                                 reopen_execution=False, claude_dir=fl.home / ".claude")
        self.assertEqual(r.code, 1, r.lines)
        self.assertIn("creazione del worktree", "\n".join(r.lines))
        delete.assert_not_called()

    def test_worktree_add_failure_refuses(self):
        fl = self.make()
        base = fl.main / ".claude" / "worktrees"
        base.mkdir(parents=True)
        base.chmod(0o555)
        self.addCleanup(base.chmod, 0o755)
        if os.access(base, os.W_OK):
            self.skipTest("la cartella resta scrivibile (utente privilegiato)")
        self.refused(fl, "creazione del worktree")
        self.assertEqual(fl.git("branch", "--list", "tg/*"), "")

    def test_git_config_failure_refuses(self):
        fl = self.make()
        fl.git("config", "--unset", "tollgate.defaultBranch")        # assente: la scrittura serve
        (fl.main / ".git" / "config.lock").write_text("")
        self.refused(fl, "configurazione git")

    def test_locked_config_with_the_value_already_set_does_not_refuse(self):
        fl = self.make()
        self.assertEqual(fl.git("config", "--get", "tollgate.defaultBranch"), "main")
        (fl.main / ".git" / "config.lock").write_text("")
        r = fl.cli("start", "7")
        self.assertEqual(r.returncode, 0, out(r))

    def test_issue_file_failure_is_incomplete_registration(self):
        fl = self.make(files={".tollgate-run": "un file dove serve una cartella\n"})
        r = fl.cli("start", "7")
        self.assertEqual(r.returncode, 4, out(r))
        self.assertIn("registrazione incompleta: testo dell'issue", r.stdout)
        self.assertTrue(r.stdout.strip().splitlines()[-1].startswith(
            "prossimo passo: EnterWorktree "))
        (row,) = self.rows(fl)
        self.assertTrue((fl.ts.dir / "bound" / SESSION).is_file())
        self.assertTrue(list((fl.ts.dir / "backup").glob("*-start.db")))
        self.assertTrue(Path(row["worktree"]).is_dir())

    def test_exclude_failure_does_not_skip_issue_file(self):
        fl = self.make()
        exclude = fl.main / ".git" / "info" / "exclude"
        exclude.unlink(missing_ok=True)
        exclude.parent.mkdir(exist_ok=True)
        exclude.parent.chmod(0o555)
        self.addCleanup(exclude.parent.chmod, 0o755)
        if os.access(exclude.parent, os.W_OK):
            self.skipTest("la cartella resta scrivibile (utente privilegiato)")
        r = fl.cli("start", "7")
        self.assertEqual(r.returncode, 4, out(r))
        self.assertIn("registrazione incompleta: info/exclude", r.stdout)
        (row,) = self.rows(fl)
        self.assertTrue((Path(row["worktree"]) / ".tollgate-run" / "7" / "issue.md").is_file())


class StartSpecTest(StartCase):
    """`start #M --spec <percorso>` (5, 6.1, decisione 14, criterio 24): fetta successiva di una
    spec già approvata sul ramo predefinito dall'issue 3."""
    SPEC_PATH = SPEC
    APPROVAL = approvals.approval_paths(3)[0]

    def spec_lab(self, *, approval="current", slices=3, **kw):
        """Repo il cui predefinito ha la spec e, secondo `approval`, la sua approvazione con lo
        `sha` attuale (`current`), con uno `sha` vecchio (`stale`) o nessuna (`none`)."""
        text = spec_text(slices)
        files = {self.SPEC_PATH: text}
        if approval != "none":
            sha = blob(text) if approval == "current" else "0" * 40
            files[self.APPROVAL] = approvals.render_approval(
                {"kind": "spec-approval", "path": self.SPEC_PATH, "sha": sha, "slices": slices,
                 "adversarial": "closed", "lens": "closed"})
        return self.make(files=files, **kw)

    def start(self, fl, *extra, issue="9", spec=None):
        return fl.cli("start", issue, "--spec", spec or self.SPEC_PATH, *extra)

    def test_approved_spec_starts_in_plan(self):
        fl = self.spec_lab()
        r = self.start(fl)
        self.assertEqual(r.returncode, 0, out(r))
        (row,) = self.rows(fl)
        self.assertEqual((row["issue"], row["level"], row["phase"], row["spec_path"]),
                         (9, "L2", "plan", self.SPEC_PATH))
        self.assertIn(f"spec approvata: {self.SPEC_PATH} (approvazione in "
                      "docs/superpowers/reviews/3/)", r.stdout)
        self.assertEqual(fl.events("phase_change")[-1], {"from": None, "to": "plan",
                                                         "cause": "start"})
        self.assertEqual(fl.git("status", "--porcelain", repo=Path(row["worktree"])), "")
        self.assertTrue((Path(row["worktree"]) / self.SPEC_PATH).is_file())

    def test_spec_forces_l2_even_for_a_trusted_plain_issue(self):
        fl = self.spec_lab()
        r = self.start(fl, "--level", "L1")
        self.assertEqual(r.returncode, 0, out(r))
        self.assertEqual(self.rows(fl)[0]["level"], "L2")

    def test_without_approval_refused(self):
        fl = self.spec_lab(approval="none")
        r = self.start(fl)
        self.assertEqual(r.returncode, 1, out(r))
        self.assertIn("approvazione", out(r))
        self.assertIn(self.SPEC_PATH, out(r))
        self.assertEqual(self.rows(fl), [])
        self.assertEqual(fl.git("branch", "--list", "tg/9-*"), "")

    def test_approval_only_on_the_local_disk_is_not_enough(self):
        """Conta il ramo predefinito (la punta di origin), non il disco del checkout."""
        fl = self.spec_lab(approval="none")
        target = fl.main / self.APPROVAL
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(approvals.render_approval(
            {"kind": "spec-approval", "path": self.SPEC_PATH, "sha": blob(spec_text(3))}))
        r = self.start(fl)
        self.assertEqual(r.returncode, 1, out(r))
        self.assertEqual(self.rows(fl), [])

    def test_changed_spec_needs_confirm_then_spec_audit(self):
        fl = self.spec_lab(approval="stale")
        r = self.start(fl)
        self.assertEqual(r.returncode, 3, out(r))
        self.assertIn("la spec è cambiata dopo l'approvazione", out(r))
        self.assertIn("con --confirm il lavoro parte da spec_audit", out(r))
        self.assertEqual(self.rows(fl), [])
        r = self.start(fl, "--confirm")
        self.assertEqual(r.returncode, 0, out(r))
        (row,) = self.rows(fl)
        self.assertEqual((row["level"], row["phase"], row["spec_path"]),
                         ("L2", "spec_audit", self.SPEC_PATH))
        self.assertIn("spec_audit", r.stdout)
        self.assertNotIn("spec approvata:", r.stdout)

    def test_bad_path_refused(self):
        fl = self.spec_lab()
        for name, path in {
                "assoluto": "/etc/passwd",
                "assoluto sotto specs": "/" + self.SPEC_PATH,
                "con ..": "docs/superpowers/specs/../specs/" + self.SPEC_PATH.rpartition("/")[2],
                "risale": "../" + self.SPEC_PATH,
                "fuori da specs": "docs/superpowers/plans/x.md",
                "radice": "README.md",
                "con a capo": self.SPEC_PATH + "\nrm -rf /",
                "con ./": "docs/superpowers/./specs/" + self.SPEC_PATH.rpartition("/")[2],
                "assente sul predefinito": "docs/superpowers/specs/non-esiste.md"}.items():
            with self.subTest(name):
                r = self.start(fl, spec=path)
                self.assertEqual(r.returncode, 1, out(r))
                self.assertTrue(out(r).startswith("rifiuto:"), out(r))
                self.assertEqual(self.rows(fl), [])
        self.assertEqual(fl.git("branch", "--list", "tg/9-*"), "")

    def test_spec_ignored_on_resume_with_warning(self):
        fl = self.spec_lab()
        self.assertEqual(fl.cli("start", "9").returncode, 0)
        before = self.rows(fl)[0]
        self.assertEqual((before["level"], before["phase"], before["spec_path"]),
                         ("L0", "execution", None))
        r = self.start(fl)
        self.assertEqual(r.returncode, 0, out(r))
        self.assertIn("avviso: --spec ignorato", r.stdout)
        after = self.rows(fl)
        self.assertEqual(len(after), 1)
        self.assertEqual((after[0]["level"], after[0]["phase"], after[0]["spec_path"]),
                         ("L0", "execution", None))

    def test_cli_passes_spec(self):
        fl = self.spec_lab()
        seen = {}

        def fake(state, cwd, issue, **kw):
            seen.update(issue=issue, **kw)
            return flow_start.StartResult(0, ["fatto"])

        with mock.patch.dict(os.environ, fl.ts.env()), \
                mock.patch.object(flow_start, "start", side_effect=fake), \
                redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["start", "9", "--spec", self.SPEC_PATH]), 0)
            self.assertEqual(seen["spec"], self.SPEC_PATH)
            self.assertEqual(cli.main(["start", "9"]), 0)
            self.assertIsNone(seen["spec"])

    # --- C5, decisione 11: la fetta riconosciuta da GitHub e le sue dipendenze -----------------------------------
    # La madre è l'issue 3 (l'approvazione della spec è in `reviews/3/`); l'issue 9 è la fetta che
    # parte. La madre e le sotto-issue stanno in `open_issues` (un numero in un solo deposito di
    # `fakegh`); `start` gira nel processo del test con il `repo_key` di github.com, il cui
    # proprietario è il `viewer` del finto (`prova`).

    def slice_lab(self, kids, *, k=3, n=3, spec=None, files=None, body=None, login="prova", toml=None,
                  **gh_extra):
        """Il banco con la spec (`spec`, o `spec_text(n)`) approvata in `reviews/3/` (o con `files` al posto della
        spec e dell'approvazione), la madre 3 con le sotto-issue `kids` e l'issue 9, fetta `k`/`n` di #3."""
        text = spec if spec is not None else spec_text(n)
        files = files or {self.SPEC_PATH: text, self.APPROVAL: approvals.render_approval(
            {"kind": "spec-approval", "path": self.SPEC_PATH, "sha": blob(text), "slices": n,
             "adversarial": "closed", "lens": "closed"})}
        fl = self.make(files=files, **({"toml": toml} if toml else {}))
        me = slice_row(9, k, n, body=body, login=login)
        listed = [me if kid == "me" else kid for kid in kids]
        rows = [mother_row(3, [kid for kid in listed]), *listed]
        if me not in listed:
            rows.append(me)
        self.gh(fl, issues={"7": issue(7), "8": issue(8, "Altro lavoro")}, open_issues=rows, **gh_extra)
        return fl

    def start_here(self, fl, *, token=True, confirm=False, github=True):
        """`github` falso: il `repo_key` vero dell'`origin` del banco, che non è di github.com."""
        if token:
            board_token(self)
        argv = ["start", "9", "--spec", self.SPEC_PATH]
        sessions.note_cli_call(fl.ts.state, SESSION, str(fl.main), argv, now=clock.now())
        key = (lambda url: BOARD_REPO) if github else flow_start.repo_key
        with mock.patch.dict(os.environ, fl.env()), mock.patch.object(flow_start, "repo_key", key):
            return flow_start.start(fl.ts.state, fl.main, 9, level=None, confirm=confirm,
                                    reopen_execution=False, claude_dir=fl.home / ".claude",
                                    argv=argv, spec=self.SPEC_PATH)

    def started(self, fl, **kw):
        r = self.start_here(fl, **kw)
        self.assertEqual(r.code, flow_start.OK, r.lines)
        (row,) = self.rows(fl)
        self.assertEqual((row["issue"], row["spec_path"]), (9, self.SPEC_PATH))
        return r, row

    def refused_here(self, fl, *texts):
        r = self.start_here(fl)
        self.assertEqual(r.code, flow_start.REFUSED, r.lines)
        for text in texts:
            self.assertIn(f"rifiuto: {text}", r.lines)
        self.assertEqual(self.rows(fl), [])
        self.assertEqual(fl.git("branch", "--list", "tg/9-*"), "")
        return r

    def slice_of(self, fl, row):
        raw = fl.conn.execute("SELECT value FROM meta WHERE key = ?", (f"slice_of:{row['id']}",)).fetchone()
        return None if raw is None else json.loads(raw[0])

    def assert_null_slice_of(self, fl, row):
        self.assertEqual(self.slice_of(fl, row), {"v": 1, "mother": None, "k": None, "n": None, "deps": [],
                                                  "close_sent": False})

    def sub_issue_reads(self, fl):
        return [c for c in fl.gh_calls() if any("/sub_issues" in a for a in c["argv"])]

    def test_start_spec_refuses_open_dependency(self):
        fl = self.slice_lab([slice_row(21, 1, 3, state="closed"), slice_row(22, 2, 3), "me"])
        self.refused_here(fl, "la fetta 3 dipende dalla fetta 2 (#22), non ancora unita: avviala dopo il merge "
                              "della fetta 2")

    def test_start_spec_refuses_every_open_dependency(self):
        spec = spec_text(4).replace("4. Fetta 4", "4. Fetta 4 (dopo 2, 3)")
        fl = self.slice_lab([slice_row(21, 1, 4, state="closed"), slice_row(22, 2, 4), slice_row(23, 3, 4), "me"],
                            k=4, n=4, spec=spec)
        self.refused_here(fl, *[f"la fetta 4 dipende dalla fetta {j} (#{20 + j}), non ancora unita: avviala dopo "
                                f"il merge della fetta {j}" for j in (2, 3)])

    def test_start_spec_accepts_closed_dependencies(self):
        fl = self.slice_lab([slice_row(21, 1, 3, state="closed"), slice_row(22, 2, 3, state="closed"), "me"])
        r, row = self.started(fl)
        self.assertEqual((row["level"], row["phase"]), ("L2", "plan"))
        self.assertFalse([line for line in r.lines if "dipendenz" in line], r.lines)
        self.assertEqual(len(self.sub_issue_reads(fl)), 1)

    def test_start_spec_works_without_local_plan(self):
        """Su un computer nuovo: nessun lavoro madre né piano nello stato, le dipendenze le dice la spec del ramo
        predefinito (la fetta 3 dopo la 1: la 2 aperta non conta) e le sotto-issue le dice GitHub."""
        spec = spec_text(3).replace("3. Fetta 3", "3. Fetta 3 (dopo 1)")
        fl = self.slice_lab([slice_row(21, 1, 3, state="closed"), slice_row(22, 2, 3), "me"], spec=spec)
        self.assertEqual(fl.conn.execute("SELECT count(*) FROM meta WHERE key LIKE 'slice_%'").fetchone()[0], 0)
        _, row = self.started(fl)
        self.assertEqual(self.slice_of(fl, row)["deps"], [1])

    def test_start_spec_finds_mother_after_reapproval_by_later_slice(self):
        """L'approvazione corrente è in `reviews/22/` (la fetta 2 ha riapprovato la spec): la madre resta 3, letta
        dalla riga della sotto-issue, non dalla cartella dell'approvazione."""
        text = spec_text(3)
        fl = self.slice_lab([slice_row(21, 1, 3, state="closed"), slice_row(22, 2, 3, state="closed"), "me"],
                            files={self.SPEC_PATH: text, approvals.approval_paths(22)[0]: approvals.render_approval(
                                {"kind": "spec-approval", "path": self.SPEC_PATH, "sha": blob(text), "slices": 3,
                                 "adversarial": "closed", "lens": "closed"})})
        r, row = self.started(fl)
        self.assertIn(f"spec approvata: {self.SPEC_PATH} (approvazione in docs/superpowers/reviews/22/)", r.lines)
        self.assertEqual(self.slice_of(fl, row)["mother"], 3)

    def test_start_spec_refuses_slice_one(self):
        fl = self.slice_lab(["me", slice_row(22, 2, 3)], k=1)
        self.refused_here(fl, "la fetta 1 è il lavoro #3: riprendilo con /tollgate:start #3")

    def test_start_spec_no_line_warns(self):
        fl = self.slice_lab([slice_row(21, 1, 3, state="closed"), slice_row(22, 2, 3)], body="Issue scritta a mano.")
        r, row = self.started(fl)
        self.assertIn("avviso: #9 non porta la riga delle fette di tollgate (issue creata a mano o spec approvata "
                      "prima delle fette): dipendenze non controllate", r.lines)
        self.assertEqual(self.sub_issue_reads(fl), [])
        self.assert_null_slice_of(fl, row)

    def test_start_spec_warns_without_sub_issues(self):
        fl = self.slice_lab([])
        r, row = self.started(fl)
        self.assertIn("avviso: #3 non ha sotto-issue di tollgate: dipendenze non controllate", r.lines)
        self.assert_null_slice_of(fl, row)

    def test_start_spec_missing_dependency_issue(self):
        """La sotto-issue della fetta 2 non è mai stata creata: la fetta 3 (dopo la 2) avvisa e parte."""
        fl = self.slice_lab([slice_row(21, 1, 3, state="closed"), "me"])
        r, row = self.started(fl)
        self.assertIn("avviso: la sotto-issue della fetta 2 non c'è su GitHub: la dipendenza della fetta 3 non è "
                      "controllata", r.lines)
        self.assertEqual(self.slice_of(fl, row), {"v": 1, "mother": 3, "k": 3, "n": 3, "deps": [1, 2],
                                                  "close_sent": False})

    def test_start_spec_warns_on_unreadable_spec(self):
        """La spec del ramo predefinito non si legge per le dipendenze (qui la numerazione pigra, decisione 2, o la
        fetta che la spec non elenca più): avviso e avanti, con la sola fetta 1 per dipendenza (decisione 2)."""
        lazy = spec_text(3).replace("2. Fetta 2", "1. Fetta 2").replace("3. Fetta 3", "1. Fetta 3")
        for name, spec, warning in (
                ("numerazione", lazy, "la spec non si legge per le dipendenze (numerazione delle fette: la voce 2 "
                                      "non ha il numero 2 (le voci vanno numerate da 1 a n, in ordine))"),
                ("senza la fetta", spec_text(2), "la spec non elenca la fetta 3")):
            with self.subTest(name):
                fl = self.slice_lab([slice_row(21, 1, 3, state="closed"), slice_row(22, 2, 3), "me"], spec=spec)
                r, row = self.started(fl)
                self.assertIn(f"avviso: {warning}: dipendenze della fetta 3 non controllate", r.lines)
                self.assertEqual(self.slice_of(fl, row)["deps"], [1])

    def test_start_spec_refuses_when_github_fails(self):
        """La lista delle sotto-issue della madre non risponde (un 500, la rete caduta dopo la lettura dell'issue):
        rifiuto, nessun lavoro."""
        path = "repos/{owner}/{repo}/issues/3/sub_issues?per_page=100"
        kids = [slice_row(21, 1, 3, state="closed"), "me"]
        fl = self.slice_lab(kids, api_status={path: {"status": 500, "message": "Server Error"}})
        r = self.refused_here(fl)
        self.assertTrue([line for line in r.lines if line.startswith("rifiuto: lettura da GitHub non riuscita: ")],
                        r.lines)
        fl = self.slice_lab(kids)
        with mock.patch.object(flow_start.gh, "sub_issues", side_effect=flow_start.gh.GhError("rete assente")):
            self.refused_here(fl, "lettura da GitHub non riuscita: rete assente")

    def test_start_spec_slice_with_abandoned_link(self):
        """`not_listed`: la voce `sub_issue` è stata abbandonata, GitHub non elenca #9 fra le sotto-issue di #3."""
        fl = self.slice_lab([slice_row(21, 1, 3, state="closed"), slice_row(22, 2, 3, state="closed")])
        self.refused_here(fl, "#9 dice di essere la fetta 3 di #3, ma GitHub non la elenca fra le sue "
                              "sotto-issue: lancia /tollgate:board retry e poi /tollgate:board sync dalla "
                              "cartella del repo, oppure collegala a mano su GitHub sotto l'issue #3; se è "
                              "un doppione di una fetta già collegata, chiudila; poi riprova")

    def test_start_spec_not_owner_warns(self):
        fl = self.slice_lab([slice_row(21, 1, 3, state="closed"), slice_row(22, 2, 3), "me"], login="altro")
        r, row = self.started(fl)
        self.assertIn("avviso: #9 porta la riga delle fette ma non l'ha scritta il proprietario del repo: "
                      "dipendenze non controllate", r.lines)
        self.assertEqual(self.sub_issue_reads(fl), [])
        self.assert_null_slice_of(fl, row)

    def test_start_spec_off_skips_dependency_check(self):
        """D7: con la coda spenta (senza token, `[board] enabled = false` con il token, repo non di github.com)
        nessuna lettura delle sotto-issue né una seconda dell'issue, la nota e `slice_of:` a madre nulla, anche con
        una dipendenza aperta."""
        for name, toml, kw in (("senza token", None, {"token": False}),
                               ("spenta", DEFAULT_TOML + "[board]\nenabled = false\n", {}),
                               ("non github.com", None, {"github": False})):
            with self.subTest(name):
                fl = self.slice_lab([slice_row(21, 1, 3, state="closed"), slice_row(22, 2, 3), "me"], toml=toml)
                r, row = self.started(fl, **kw)
                self.assertIn("avviso: bacheche spente: dipendenze non controllate", r.lines)
                self.assertEqual(self.sub_issue_reads(fl), [])
                issue_reads = [c for c in fl.gh_calls() if c["argv"] == ["api", "repos/{owner}/{repo}/issues/9"]]
                self.assertEqual(len(issue_reads), 1)
                self.assert_null_slice_of(fl, row)

    def test_start_spec_records_slice_of(self):
        fl = self.slice_lab([slice_row(21, 1, 3, state="closed"), slice_row(22, 2, 3, state="closed"), "me"])
        _, row = self.started(fl)
        self.assertEqual(self.slice_of(fl, row), {"v": 1, "mother": 3, "k": 3, "n": 3, "deps": [1, 2],
                                                  "close_sent": False})
        from tollgate_core import slicing
        self.assertEqual(slicing.slice_info(fl.conn, row),
                         {"slice_of": {"mother": 3, "k": 3, "n": 3}, "depends_on": [1, 2]})

    def test_start_spec_records_max_n_of_siblings(self):
        """F2 della revisione finale: dopo una riapprovazione da 3 a 5 fette le sotto-issue vecchie tengono la riga
        `k/3`; la fetta 3 vecchia scrive n = 5, il massimo fra la sua riga e quelle delle sorelle (decisione 18)."""
        fl = self.slice_lab([slice_row(21, 1, 3, state="closed"), slice_row(22, 2, 3, state="closed"), "me",
                             slice_row(24, 4, 5)])
        _, row = self.started(fl)
        self.assertEqual(self.slice_of(fl, row), {"v": 1, "mother": 3, "k": 3, "n": 5, "deps": [1, 2],
                                                  "close_sent": False})

    def test_start_without_spec_records_no_slice_of(self):
        fl = self.slice_lab([slice_row(21, 1, 3, state="closed"), slice_row(22, 2, 3), "me"])
        board_token(self)
        sessions.note_cli_call(fl.ts.state, SESSION, str(fl.main), ["start", "9"], now=clock.now())
        with mock.patch.dict(os.environ, fl.env()), \
                mock.patch.object(flow_start, "repo_key", lambda url: BOARD_REPO):
            r = flow_start.start(fl.ts.state, fl.main, 9, level=None, confirm=False, reopen_execution=False,
                                 claude_dir=fl.home / ".claude", argv=["start", "9"])
        self.assertEqual(r.code, flow_start.OK, r.lines)
        self.assertIsNone(self.slice_of(fl, self.rows(fl)[0]))
        self.assertEqual(self.sub_issue_reads(fl), [])


class ProtectionTest(StartCase):
    """Protezione del ramo e Actions letti da `start` (9.3, 9.6, decisione 19)."""
    PROTECTION = "repos/{owner}/{repo}/branches/main/protection"
    PERMISSIONS = "repos/{owner}/{repo}/actions/permissions"

    def reads(self, fl, path):
        return [c for c in fl.gh_calls() if path in c["argv"]]

    def api(self, fl, protection=None, actions=True, **extra):
        entries = {}
        if protection is not None:
            entries[self.PROTECTION] = protection
        if actions is not None:
            entries[self.PERMISSIONS] = {"status": 200, "body": {"enabled": actions}}
        self.gh(fl, api_status=entries, **extra)

    @staticmethod
    def complete():
        return {"required_pull_request_reviews": {},
                "required_status_checks": {"strict": True, "contexts": [], "checks": [
                    {"context": "tollgate/guard", "app_id": 15368},
                    {"context": "tollgate/verdict", "app_id": 15368}]},
                "enforce_admins": {"enabled": True}, "allow_force_pushes": {"enabled": False},
                "allow_deletions": {"enabled": False}}

    def test_protected_missing_fields_warned(self):
        fl = self.make()
        data = self.complete()
        data["required_status_checks"]["strict"] = False
        data["required_status_checks"]["checks"][1]["app_id"] = -1
        self.api(fl, {"status": 200, "body": data})
        r = fl.cli("start", "7")
        self.assertEqual(r.returncode, 0, out(r))
        self.assertIn("strict", out(r))
        self.assertIn("tollgate/verdict", out(r))
        self.assertEqual(len(self.rows(fl)), 1)

    def test_complete_protection_has_no_warning(self):
        fl = self.make()
        self.api(fl, {"status": 200, "body": self.complete()})
        r = fl.cli("start", "7")
        self.assertEqual(r.returncode, 0, out(r))
        self.assertNotIn("protezione", out(r))
        self.assertNotIn("Actions", out(r))

    def test_unreadable_protection_continues(self):
        for entry in ({"status": 403, "message": "Must have admin rights to Repository.",
                       "body": {"message": "Must have admin rights to Repository."}}, None):
            with self.subTest(entry):
                fl = self.make()
                self.api(fl, entry)
                r = fl.cli("start", "7")
                self.assertEqual(r.returncode, 0, out(r))
                self.assertIn("protezione non leggibile con queste credenziali: proseguo",
                              out(r))
                self.assertEqual(len(self.rows(fl)), 1)

    def test_unprotected_branch_is_warned(self):
        fl = self.make()
        self.api(fl, {"status": 404, "message": "Branch not protected",
                      "body": {"message": "Branch not protected"}})
        r = fl.cli("start", "7")
        self.assertEqual(r.returncode, 0, out(r))
        self.assertIn("senza protezione", out(r))

    def test_detect_does_not_read_protection(self):
        fl = self.make(toml=DEFAULT_TOML.replace("protected", "detect"))
        self.api(fl, {"status": 200, "body": {}})
        r = fl.cli("start", "7")
        self.assertEqual(r.returncode, 0, out(r))
        self.assertEqual(self.reads(fl, self.PROTECTION), [])
        self.assertEqual(len(self.reads(fl, self.PERMISSIONS)), 1)
        self.assertNotIn("protezione", out(r))

    def test_actions_disabled_warned(self):
        for mode in ("protected", "detect"):
            with self.subTest(mode):
                fl = self.make(toml=DEFAULT_TOML.replace("protected", mode))
                self.api(fl, {"status": 200, "body": self.complete()}, actions=False)
                r = fl.cli("start", "7")
                self.assertEqual(r.returncode, 0, out(r))
                self.assertIn("GitHub Actions spente: il gate non gira", out(r))

    def test_unreadable_actions_is_only_a_note(self):
        fl = self.make()
        self.api(fl, {"status": 200, "body": self.complete()}, actions=None)
        r = fl.cli("start", "7")
        self.assertEqual(r.returncode, 0, out(r))
        self.assertIn("impostazioni di GitHub Actions non leggibili", out(r))
        self.assertNotIn("spente", out(r))
        self.assertEqual(len(self.rows(fl)), 1)

    def test_resume_checks_too(self):
        fl = self.make(issue=7)
        self.api(fl, None, actions=False)
        r = fl.cli("start", "7")
        self.assertEqual(r.returncode, 0, out(r))
        self.assertIn("GitHub Actions spente: il gate non gira", out(r))
        self.assertIn("protezione non leggibile", out(r))


class ResumeTest(StartCase):
    def make(self, **kw):
        return super().make(issue=7, **kw)

    def ago(self, minutes):
        return clock.now() - timedelta(minutes=minutes)

    def implementer(self, fl, session, agent="a1"):
        tasks.add_task(fl.conn, fl.work, 1, source="plan", now=clock.now())
        tasks.task_event(fl.conn, fl.work, 1, "start", now=clock.now())
        subagents.start(fl.conn, agent_id=agent, type_="tollgate:implementer", session=session,
                        work=fl.work, task=1, base_sha=None, fingerprint=None, now=clock.now())

    def resume(self, fl, *args, code=0):
        r = fl.cli("start", "7", *args)
        self.assertEqual(r.returncode, code, out(r))
        return r

    def test_resume_recreates_missing_worktree(self):
        """Crash: la cartella sparisce ma la registrazione di git resta."""
        fl = self.make()
        shutil.rmtree(fl.wt)
        r = self.resume(fl)
        self.assertEqual(fl.git("rev-parse", "--abbrev-ref", "HEAD", repo=fl.wt), "tg/7-demo")
        self.assertIn("ricreato sul ramo tg/7-demo", out(r))
        self.assertEqual(r.stdout.strip().splitlines()[-1],
                         f"prossimo passo: EnterWorktree {fl.wt}")
        self.assertEqual(len(self.rows(fl)), 1)
        self.assertTrue((fl.ts.dir / "bound" / SESSION).is_file())

    def test_resume_recreates_worktree_with_registration_removed(self):
        fl = self.make()
        fl.git("worktree", "remove", "--force", str(fl.wt))
        self.resume(fl)
        self.assertEqual(fl.git("rev-parse", "--abbrev-ref", "HEAD", repo=fl.wt), "tg/7-demo")

    def test_resume_keeps_other_missing_worktrees_registered(self):
        fl = self.make()
        other = fl.tmp / "altro wt"
        fl.git("worktree", "add", "-q", "-b", "altro-ramo", str(other))
        other.rename(fl.tmp / "altro wt spostato")
        shutil.rmtree(fl.wt)
        self.resume(fl)
        self.assertIn(str(other), fl.git("worktree", "list", "--porcelain"))

    def test_resume_recreated_worktree_rewrites_issue_file(self):
        fl = self.make()
        shutil.rmtree(fl.wt)
        self.resume(fl)
        text = (fl.wt / ".tollgate-run" / "7" / "issue.md").read_text()
        self.assertIn("DATO NON FIDATO", text)
        self.assertIn("corpo dell'issue", text)

    def test_resume_recreated_worktree_without_gh_warns_about_issue_file(self):
        fl = self.make()
        self.gh(fl, issues={"1": issue(1)})
        shutil.rmtree(fl.wt)
        r = self.resume(fl)
        self.assertIn("issue.md non ricreato", out(r))

    def test_resume_existing_worktree_leaves_issue_file_alone(self):
        fl = self.make()
        r = self.resume(fl)
        self.assertNotIn("issue.md", out(r))
        self.assertFalse((fl.wt / ".tollgate-run").exists())

    def test_resume_failed_recreation_refuses_with_warnings(self):
        fl = self.make()
        (fl.main / "blocco").write_text("x")
        fl.conn.execute("UPDATE work_items SET worktree = ?",
                        (str(fl.main / "blocco" / "wt"),))
        fl.conn.commit()
        shutil.rmtree(fl.wt)
        (fl.main / "sporco.txt").write_text("x\n")
        r = self.resume(fl, code=1)
        self.assertIn("rifiuto: ricreazione del worktree", out(r))
        self.assertIn("il checkout principale ha modifiche non committate", out(r))

    def linked(self, fl, state, **kw):
        """Il lavoro ha la PR #1 e il finto gh la conosce nello stato `state`."""
        phases.set_pr(fl.conn, fl.work, 1, "https://github.com/prova/flow/pull/1",
                      now=clock.now())
        self.gh(fl, prs=[{"number": 1, "headRefName": "tg/7-demo", "state": state,
                          "url": "https://github.com/prova/flow/pull/1", "headRefOid": "x",
                          "mergedAt": None, "body": "", "comments": [], **kw}])

    def test_merged_pr_closes_work(self):
        fl = self.make()
        self.linked(fl, "MERGED", mergedAt="2026-10-19T10:00:00Z")
        r = self.resume(fl)
        self.assertIn("lavoro #7 chiuso: la PR è stata unita", out(r))
        self.assertNotIn("EnterWorktree", out(r))
        row = phases.get_work(fl.conn, fl.work)
        self.assertEqual((row["phase"], row["closed_reason"]), ("closed", "merged"))
        self.assertEqual(fl.events("merge_detected")[-1]["pr"], 1)
        self.assertEqual(fl.events("phase_change")[-1]["cause"], "merged")
        # chiuso, non si riprende più: un secondo start avvia un lavoro nuovo (o rifiuta)
        self.assertIsNone(phases.find_active(fl.conn, row["repo_key"], 7))

    def test_closed_pr_asks_and_confirm_clears_pr(self):
        fl = self.make()
        self.linked(fl, "CLOSED")
        asked = self.resume(fl, code=3)
        self.assertIn("PR #1 chiusa senza merge", out(asked))
        self.assertIn("/tollgate:abandon", out(asked))
        self.assertIn("--confirm", out(asked))
        self.assertNotIn("EnterWorktree", out(asked))
        self.assertEqual(phases.get_work(fl.conn, fl.work)["pr_number"], 1)
        done = self.resume(fl, "--confirm")
        row = phases.get_work(fl.conn, fl.work)
        self.assertEqual((row["pr_number"], row["pr_url"], row["phase"]),
                         (None, None, "execution"))
        self.assertEqual(done.stdout.strip().splitlines()[-1],
                         f"prossimo passo: EnterWorktree {fl.wt.resolve()}")

    def test_open_pr_resumes_normally(self):
        fl = self.make()
        self.linked(fl, "OPEN")
        r = self.resume(fl)
        self.assertEqual(phases.get_work(fl.conn, fl.work)["pr_number"], 1)
        self.assertIn("EnterWorktree", out(r))

    def test_unreadable_pr_state_warns_and_resumes(self):
        fl = self.make()
        self.linked(fl, "MERGED")
        self.gh(fl, prs=[], fail=["pr view"])
        r = self.resume(fl)
        self.assertIn("avviso: PR #1: stato non letto", out(r))
        self.assertEqual(phases.get_work(fl.conn, fl.work)["phase"], "execution")

    def test_resume_runs_housekeeping(self):
        fl = self.make()
        sessions.mark_bound(fl.ts.state, "morta")
        self.assertTrue((fl.ts.dir / "bound" / "morta").exists())
        self.resume(fl)
        self.assertFalse((fl.ts.dir / "bound" / "morta").exists())
        self.assertTrue((fl.ts.dir / "bound" / SESSION).exists())

    def test_resume_without_branch_starts_from_base(self):
        fl = self.make()
        fl.git("worktree", "remove", "--force", str(fl.wt))
        fl.git("branch", "-D", "tg/7-demo")
        r = self.resume(fl)
        base = self.rows(fl)[0]["work_base_sha"]
        self.assertEqual(fl.git("rev-parse", "tg/7-demo"), base)
        self.assertEqual(fl.git("rev-parse", "HEAD", repo=fl.wt), base)
        self.assertIn("ricreati dalla base", out(r))

    def test_resume_updates_changed_worktree_path(self):
        fl = self.make()
        fl.conn.execute("UPDATE work_items SET worktree = NULL")
        fl.conn.commit()
        fl.git("worktree", "remove", "--force", str(fl.wt))
        self.resume(fl)
        new = Path(self.rows(fl)[0]["worktree"])
        self.assertEqual(new, fl.main / ".claude" / "worktrees" / "tg-7-demo")
        self.assertEqual(fl.git("rev-parse", "--abbrev-ref", "HEAD", repo=new), "tg/7-demo")

    def test_resume_dirty_worktree_proposes_commit(self):
        fl = self.make()
        (fl.wt / "src" / "nuovo.py").write_text("x = 1\n")
        r = self.resume(fl)
        self.assertIn("modifiche non committate", out(r))
        self.assertIn("commit di lavoro in corso", out(r))
        self.assertIn("?? src/nuovo.py", fl.git("status", "--porcelain", repo=fl.wt))

    def test_resume_offline_and_dirty_main_are_warnings(self):
        fl = self.make()
        fl.origin.rename(fl.origin.with_name(fl.origin.name + "-gone"))
        (fl.main / "sporco.txt").write_text("x\n")
        r = self.resume(fl)
        self.assertIn("senza rete", out(r))
        self.assertIn("il checkout principale ha modifiche non committate", out(r))

    def test_resume_prerequisites_and_default_states_are_warnings(self):
        fl = self.make()
        (fl.home / ".claude" / "plugins" / "installed_plugins.json").unlink()
        self.gh(fl, ctx_state="failure", auth=False)
        r = self.resume(fl)
        self.assertIn("Superpowers non risulta installato", out(r))
        self.assertIn("gh non è autenticato", out(r))
        self.assertIn("tollgate/guard sul predefinito è failure", out(r))

    def test_two_live_sessions_need_confirmation(self):
        fl = self.make()
        phases.bind_session(fl.conn, fl.work, "sess-B", now=clock.now())
        sessions.touch(fl.conn, "sess-B", now=self.ago(1))
        r = self.resume(fl, code=3)
        self.assertIn("sess-B", out(r))
        self.assertIn("--confirm", out(r))
        self.resume(fl, "--confirm")
        self.assertEqual(json.loads(self.rows(fl)[0]["sessions"]), [SESSION, "sess-B"])

    def test_dead_other_session_needs_no_confirmation(self):
        fl = self.make()
        phases.bind_session(fl.conn, fl.work, "sess-B", now=clock.now())
        sessions.touch(fl.conn, "sess-B", now=self.ago(180))
        self.resume(fl)

    def test_second_session_does_not_interrupt_live_implementer(self):
        fl = self.make()
        phases.bind_session(fl.conn, fl.work, "sess-B", now=clock.now())
        sessions.touch(fl.conn, "sess-B", now=self.ago(1))
        self.implementer(fl, "sess-B")
        self.resume(fl, "--confirm")
        self.assertEqual(subagents.get(fl.conn, "a1")["state"], "running")
        self.assertEqual(tasks.get_task(fl.conn, fl.work, 1)["state"], "running")

    def test_dead_session_implementer_interrupted_task_pending(self):
        fl = self.make()
        sessions.touch(fl.conn, "sess-B", now=self.ago(180))
        self.implementer(fl, "sess-B")
        r = self.resume(fl)
        self.assertEqual(subagents.get(fl.conn, "a1")["state"], "interrupted")
        self.assertEqual(tasks.get_task(fl.conn, fl.work, 1)["state"], "pending")
        self.assertIn("a1", out(r))

    def test_pending_intent_needs_confirmation(self):
        fl = self.make()
        effects.request(fl.conn, key=effects.effect_key("gh issue comment 7", fl.work, None),
                        command="gh issue comment 7", work=fl.work, sha=None, now=clock.now())
        r = self.resume(fl, code=3)
        self.assertIn("intento e-", out(r))
        self.assertIn("--confirm", out(r))
        self.resume(fl, "--confirm")
        self.assertEqual(fl.conn.execute("SELECT state FROM intents").fetchone()[0],
                         "requested")

    def test_reopen_execution_from_review(self):
        fl = self.make()
        fl.goto("review")
        r = self.resume(fl)
        self.assertIn("fase review: per correggere rilancia con --reopen-execution", out(r))
        self.assertEqual(self.rows(fl)[0]["phase"], "review")
        self.resume(fl, "--reopen-execution")
        self.assertEqual(self.rows(fl)[0]["phase"], "execution")
        last = fl.conn.execute("SELECT data FROM events WHERE type = 'phase_change' "
                               "ORDER BY seq DESC LIMIT 1").fetchone()
        self.assertEqual(json.loads(last["data"])["cause"], "start")

    def test_reopen_execution_from_pr_open(self):
        fl = self.make()
        fl.goto("pr_open")
        r = self.resume(fl)
        self.assertIn("fase pr_open: per correggere rilancia con --reopen-execution", out(r))
        self.resume(fl, "--reopen-execution")
        self.assertEqual(self.rows(fl)[0]["phase"], "execution")

    def test_rebase_in_progress_warns(self):
        fl = self.make()
        wt = fl.wt
        app = wt / "src" / "app.py"
        app.write_text("def somma(a, b):\n    return 1\n")
        fl.git("commit", "-q", "-am", "ramo", repo=wt)
        fl.git("checkout", "-q", "-b", "altro", "HEAD~1", repo=wt)
        app.write_text("def somma(a, b):\n    return 2\n")
        fl.git("commit", "-q", "-am", "altro", repo=wt)
        fl.git("checkout", "-q", "tg/7-demo", repo=wt)
        r = subprocess.run(["git", "-C", str(wt), "-c", "user.name=t",
                            "-c", "user.email=t@example.com", "rebase", "altro"],
                           capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        r = self.resume(fl)
        self.assertIn(" ", str(wt))
        self.assertIn(f"git -C {shlex.quote(str(wt))} rebase --abort", out(r))
        self.assertTrue(gitw.rebase_in_progress(wt))


    def interrupted_sync(self, fl, *, conflict=False):
        """Un `sync` che si è fermato dopo l'intento: il predefinito è avanzato (con un conflitto
        sul file del lavoro, se `conflict`) e il rebase è già partito."""
        fl.git("config", "user.name", "t")
        fl.git("config", "user.email", "t@example.com")
        fl.commit("src/app.py", "def somma(a, b):\n    return b + a\n", "lavoro")
        old_head, old_base = fl.git("rev-parse", "HEAD", repo=fl.wt), self.rows(fl)[0][
            "work_base_sha"]
        path, text = (("src/app.py", "def somma(a, b):\n    return a + b + 0\n") if conflict
                      else ("docs/nuovo.md", "nuovo\n"))
        (fl.main / path).write_text(text)
        fl.git("add", "--", path)
        fl.git("commit", "-qm", "avanza")
        fl.git("push", "-q", "origin", "main")
        self.gh(fl)
        tip = fl.git("rev-parse", "origin/main")
        intents.request(fl.conn, work=fl.work, action="sync", key=f"sync:{fl.work}:a-1",
                        data={"branch": "tg/7-demo", "from": old_head, "to": tip,
                              "base": old_base}, now=clock.now())
        done = subprocess.run(["git", "-C", str(fl.wt), "rebase", tip], capture_output=True,
                              text=True)
        self.assertEqual(done.returncode != 0, conflict, done.stderr)
        return old_head, old_base, tip

    def test_interrupted_sync_completed_by_start(self):
        fl = self.make()
        fl.goto("pr_open")
        old_head, old_base, tip = self.interrupted_sync(fl)
        new_head = fl.git("rev-parse", "HEAD", repo=fl.wt)
        self.assertNotEqual(new_head, old_head)
        r = self.resume(fl)                     # nessuna conferma: il sync è completato
        self.assertIn("sync interrotto completato senza ripetere il rebase", out(r))
        self.assertNotIn("--confirm", out(r))
        (row,) = self.rows(fl)
        self.assertEqual(row["work_base_sha"], tip)
        self.assertEqual(row["phase"], "execution")
        self.assertNotIn("--reopen-execution", out(r))
        self.assertEqual(fl.events("base_realigned"),
                         [{"from": old_base, "to": tip, "cause": "sync"}])
        self.assertIn({"sha": new_head}, fl.events("commit"))
        self.assertEqual(fl.git("rev-parse", "HEAD", repo=fl.wt), new_head)    # niente rebase di nuovo
        self.assertEqual(fl.conn.execute("SELECT state FROM intents").fetchone()[0], "executed")
        self.resume(fl)                         # la seconda ripresa non ha più nulla da fare
        self.assertEqual(len(fl.events("base_realigned")), 1)

    def test_interrupted_sync_with_rebase_in_progress_proposes_abort(self):
        fl = self.make()
        old_head, old_base, tip = self.interrupted_sync(fl, conflict=True)
        self.assertTrue(gitw.rebase_in_progress(fl.wt))
        r = self.resume(fl, code=3)
        self.assertIn("(sync) richiesto", out(r))
        self.assertIn("--confirm", out(r))
        r = self.resume(fl, "--confirm")
        self.assertIn(f"git -C {shlex.quote(str(fl.wt))} rebase --abort", out(r))
        self.assertNotIn("sync interrotto completato", out(r))
        self.assertTrue(gitw.rebase_in_progress(fl.wt))             # tollgate non lo annulla
        self.assertEqual(self.rows(fl)[0]["work_base_sha"], old_base)
        self.assertEqual(fl.conn.execute("SELECT state FROM intents").fetchone()[0], "requested")


RETENTION_TOML = DEFAULT_TOML + "[retention]\nevents_days = 180\n"


class HousekeepingTest(StartCase):
    def age(self, path, hours):
        t = (clock.now() - timedelta(hours=hours)).timestamp()
        os.utime(path, (t, t))

    def test_housekeeping(self):
        fl = self.make(issue=9, toml=RETENTION_TOML)
        state = fl.ts.state
        now = clock.now()
        sessions.mark_bound(state, SESSION)
        sessions.mark_bound(state, "morta")
        sessions.mark_bound(state, "viva")
        sessions.touch(fl.conn, "viva", now=now)
        old_event = events.record_event(fl.conn, "off", {}, now=now - timedelta(days=200))
        new_event = events.record_event(fl.conn, "on", {}, now=now)
        d = fl.ts.dir
        for rel, hours in (("backup/.tmp-x", 2), ("backup/.tmp-fresco", 0),
                           ("backup/tollgate-vecchia.db", 5000),
                           ("ctx/vecchio.json", 24 * 40), ("ctx/nuovo.json", 1),
                           ("logs/vecchio.log", 24 * 40), ("logs/nuovo.log", 1),
                           ("cli/vecchio.json", 30), ("cli/nuovo.json", 1)):
            p = d / rel
            p.parent.mkdir(exist_ok=True)
            p.write_text("x")
            self.age(p, hours)
        cfg = self.cfg(fl)
        warnings = housekeeping.run(fl.conn, state, cfg, now=now)
        self.assertEqual(warnings, [])
        bound = sorted(p.name for p in (d / "bound").iterdir())
        self.assertEqual(bound, sorted([SESSION, "viva"]))
        self.assertFalse((d / "backup/.tmp-x").exists())
        self.assertTrue((d / "backup/.tmp-fresco").exists())
        self.assertTrue((d / "backup/tollgate-vecchia.db").exists())
        self.assertFalse((d / "ctx/vecchio.json").exists())
        self.assertTrue((d / "ctx/nuovo.json").exists())
        self.assertFalse((d / "logs/vecchio.log").exists())
        self.assertTrue((d / "logs/nuovo.log").exists())
        self.assertFalse((d / "cli/vecchio.json").exists())
        self.assertTrue((d / "cli/nuovo.json").exists())
        seqs = [r[0] for r in fl.conn.execute("SELECT seq FROM events")]
        self.assertNotIn(old_event, seqs)
        self.assertIn(new_event, seqs)
        self.assertEqual([p.name for p in (d / events.ARCHIVE_DIR).iterdir()],
                         [f"events-{old_event}-{old_event}.jsonl"])

    def test_prune_lookups_of_closed_works(self):
        fl = self.make(issue=9)
        now = clock.now()
        old = clock.fmt(now - timedelta(days=200))
        (live,) = [r["id"] for r in fl.conn.execute("SELECT id FROM work_items")]
        closed = phases.create_work(fl.conn, repo_key="github.com/o/altro", issue=3, level="L1",
                                    now=now, research=True)
        fl.conn.execute("UPDATE work_items SET phase = 'closed', updated = ? WHERE id = ?",
                        (old, closed))
        for w in (live, closed):
            lookups.record(fl.conn, work=w, task=1, agent_id="ag", session="s", kind="read",
                           target="src/a.py", now=now)
        warnings = housekeeping.run(fl.conn, fl.ts.state, self.cfg(fl), now=now)
        self.assertEqual(warnings, [])
        self.assertEqual([r[0] for r in fl.conn.execute("SELECT work FROM lookups")], [live])

    def test_housekeeping_without_directories(self):
        fl = self.make(issue=9)
        self.assertEqual(housekeeping.run(fl.conn, fl.ts.state, self.cfg(fl), now=clock.now()),
                         [])

    def cfg(self, fl):
        from tollgate_core import config
        return config.load_config(fl.ts.state, fl.main, "origin/main")

    def test_malformed_sessions_do_not_skip_other_cleanups(self):
        fl = self.make(issue=9, toml=RETENTION_TOML)
        state = fl.ts.state
        now = clock.now()
        old_event = events.record_event(fl.conn, "off", {}, now=now - timedelta(days=200))
        fl.conn.execute("UPDATE work_items SET sessions = 'non è json'")
        fl.conn.commit()
        sessions.mark_bound(state, "morta")
        tmp = fl.ts.dir / "backup" / ".tmp-x"
        tmp.parent.mkdir(exist_ok=True)
        tmp.write_text("x")
        self.age(tmp, 2)
        warnings = housekeeping.run(fl.conn, state, self.cfg(fl), now=now)
        self.assertEqual(len(warnings), 1, warnings)
        self.assertIn("segnalini delle sessioni", warnings[0])
        self.assertFalse(tmp.exists())
        seqs = [r[0] for r in fl.conn.execute("SELECT seq FROM events")]
        self.assertNotIn(old_event, seqs)
        self.assertEqual(len(list((fl.ts.dir / events.ARCHIVE_DIR).iterdir())), 1)

    def test_housekeeping_never_prunes_with_zero(self):
        fl = self.make(issue=9)
        now = clock.now()
        old_event = events.record_event(fl.conn, "off", {}, now=now - timedelta(days=400))
        cfg = self.cfg(fl)
        self.assertEqual(cfg.get("retention.events_days"), 0)
        self.assertEqual(housekeeping.run(fl.conn, fl.ts.state, cfg, now=now), [])
        seqs = [r[0] for r in fl.conn.execute("SELECT seq FROM events")]
        self.assertIn(old_event, seqs)
        self.assertFalse((fl.ts.dir / events.ARCHIVE_DIR).exists())

    def test_lookups_use_lookups_days(self):
        fl = self.make(issue=9, toml=RETENTION_TOML + "lookups_days = 7\n")
        now = clock.now()
        with mock.patch.object(lookups, "prune", return_value=0) as prune:
            housekeeping.run(fl.conn, fl.ts.state, self.cfg(fl), now=now)
        self.assertEqual(prune.call_args.kwargs["days"], 7)

    def test_prune_events_error_does_not_skip_prune_bound(self):
        fl = self.make(issue=9, toml=RETENTION_TOML)
        state = fl.ts.state
        sessions.mark_bound(state, "morta")
        with mock.patch.object(events, "archive_and_prune", side_effect=OSError("disco")):
            warnings = housekeeping.run(fl.conn, state, self.cfg(fl), now=clock.now())
        self.assertEqual(len(warnings), 1, warnings)
        self.assertIn("eventi", warnings[0])
        self.assertFalse((fl.ts.dir / "bound" / "morta").exists())

    def test_prune_bound_keeps_sessions_of_active_work_only(self):
        fl = self.make(issue=9)
        state = fl.ts.state
        sessions.mark_bound(state, SESSION)
        w = phases.get_work(fl.conn, fl.work)
        phases.set_phase(fl.conn, state, w["id"], "closed", "abandoned", now=clock.now())
        sessions.prune_bound(fl.conn, state, now=clock.now(), stale_minutes=30)
        self.assertFalse((fl.ts.dir / "bound" / SESSION).exists())


class StartModelsTest(StartCase):
    """Gli avvisi sui modelli all'avvio (B3-bis, decisione 6). Tutto nel processo del test, sotto
    `no_network()`, con la radice del plugin su host `.invalid`."""
    TOML = DEFAULT_TOML + '[models]\nfiles = ["src/ai/models.py"]\n'
    FILES = {"src/ai/models.py": 'MODEL = "claude-old-4-20250101"\n'}

    def setUp(self):
        from tests.test_models_check import providers_toml
        self.enterContext(no_network())
        plugin = Path(tempfile.mkdtemp(prefix="tollgate-plugin-"))
        self.addCleanup(shutil.rmtree, plugin, True)
        (plugin / "templates").mkdir()
        (plugin / "templates" / "models.toml").write_text(providers_toml())
        self.enterContext(mock.patch.object(models_check, "PLUGIN_ROOT", plugin))

    def lab(self, **kw):
        return self.make(toml=self.TOML, files=self.FILES, **kw)

    def start_direct(self, fl):
        sessions.note_cli_call(fl.ts.state, SESSION, str(fl.main), ["start", "7"],
                               now=clock.now())
        with mock.patch.dict(os.environ, fl.env()):
            return flow_start.start(fl.ts.state, fl.main, 7, level=None, confirm=False,
                                    reopen_execution=False, claude_dir=fl.home / ".claude")

    def test_start_appends_model_warnings(self):
        fl = self.lab()
        calls = []

        def fake(state, repo, ref, cfg, **kw):
            calls.append((ref, kw["environ"], kw.get("show_cache")))
            return ["modelli: x"]

        with mock.patch.object(models_check, "check", fake):
            r = self.start_direct(fl)
        self.assertEqual(r.code, 0, r.lines)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "origin/main")
        self.assertTrue(calls[0][1] is os.environ, "environ non è os.environ")
        self.assertIs(calls[0][2], False)
        at = r.lines.index("avviso: modelli: x")
        self.assertTrue(r.lines[at + 1].startswith("lavoro #7 avviato"), r.lines)

    def test_start_succeeds_when_check_fails(self):
        fl = self.lab()
        calls = []

        def fetch(provider, key, *, deadline):
            calls.append(provider.name)
            raise modelsfetch.FetchError("rete non raggiungibile")

        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-PROVA-123"}), \
                mock.patch("tollgate_flow.modelsfetch.fetch_pages", fetch):
            r = self.start_direct(fl)
        self.assertEqual(r.code, 0, r.lines)
        self.assertEqual(calls, ["anthropic"])
        self.assertEqual(sum("elenco non letto" in l for l in r.lines), 1, r.lines)
        self.assertNotIn("sk-PROVA-123", "\n".join(r.lines))

    def test_resume_does_not_check(self):
        fl = self.lab(issue=7)
        fake = mock.Mock(return_value=["modelli: x"])
        with mock.patch.object(models_check, "check", fake):
            r = self.start_direct(fl)
        self.assertEqual(r.code, 0, r.lines)
        self.assertEqual(fake.call_count, 0)
        self.assertFalse([l for l in r.lines if l.startswith("avviso: modelli")])

    def test_start_without_models_section_no_model_lines(self):
        fl = self.make()
        r = self.start_direct(fl)
        self.assertEqual(r.code, 0, r.lines)
        self.assertFalse([l for l in r.lines if l.startswith("avviso: modelli")], r.lines)


BOARD_REPO = "github.com/prova/flow"


class StartBoardTest(StartCase):
    """C4b-2, decisioni 25 e 26: `start` rivendica il lavoro (`boards.claim`): la scheda con `Macchina` e la voce
    `align` in coda, senza rete; l'allineamento parte nello stesso svuotamento, dopo le scritture della scheda.
    `start` gira nel processo del test con il `repo_key` di github.com (l'`origin` del banco è locale)."""

    def setUp(self):
        board_token(self)

    def board_data(self, fl):
        """I dati del finto anche per le bacheche: `id` e `node_id` delle issue, il `Viewer`, nessun Project."""
        data = json.loads(fl.gh_data.read_text())
        for n, row in data["issues"].items():
            row.update(id=9000 + int(n), node_id=f"I_{9000 + int(n)}")
        data.update(viewer={"id": "U_prova", "login": "prova"}, board_token="PROVA-123", board_scopes="project",
                    agent_scopes="repo", projects=[],
                    open_issues=[{**data["issues"]["7"], "user": {"login": "prova"}, "assignees": []}])
        fl.set_gh(**data)

    def start_here(self, fl, level=None):
        sessions.note_cli_call(fl.ts.state, SESSION, str(fl.main), ["start", "7"], now=clock.now())
        with mock.patch.dict(os.environ, fl.env()), \
                mock.patch.object(flow_start, "repo_key", lambda url: BOARD_REPO):
            return flow_start.start(fl.ts.state, fl.main, 7, level=level, confirm=True, reopen_execution=False,
                                    claude_dir=fl.home / ".claude")

    def align(self, fl):
        row = fl.conn.execute("SELECT payload, state FROM gh_queue WHERE kind = 'align'").fetchone()
        return None if row is None else (json.loads(row["payload"]), row["state"])

    def test_start_requests_align_without_network(self):
        fl = self.make()
        with no_network():
            r = self.start_here(fl)
        self.assertEqual(r.code, 0, r.lines)
        payload, state = self.align(fl)
        machine = fl.conn.execute("SELECT value FROM meta WHERE key = 'board_machine'").fetchone()[0]
        # Un lavoro piccolo non ha scheda: l'allineamento guarda solo l'issue, con la macchina che lo possiede.
        self.assertEqual((set(payload), payload["issue"], state), ({"issue", "tick", "machine"}, 7, "pending"))
        self.assertEqual(payload["machine"], json.loads(machine))
        self.assertEqual([c for c in fl.gh_calls() if c["argv"][-1] == "graphql"], [])
        self.assertFalse([line for line in r.lines if "bacheca" in line], r.lines)

    def test_claim_board_unexpected_error_is_a_note(self):
        """Decisione 20 di C5: un errore qualunque della bacheca (qui un `KeyError`) è una nota,
        mai un'interruzione di `start`: il lavoro è creato e `start` finisce `OK`."""
        fl = self.make()
        with mock.patch.object(flow_start.boards, "claim", side_effect=KeyError("scheda")):
            r = self.start_here(fl)
        self.assertEqual(r.code, flow_start.OK, r.lines)
        self.assertEqual([w["issue"] for w in self.rows(fl)], [7])
        # Minore 2 della revisione finale: il tipo dell'eccezione davanti (un `KeyError` da solo dice «'scheda'»).
        self.assertTrue([line for line in r.lines if "bacheca non aggiornata: KeyError: 'scheda'" in line],
                        r.lines)

    def test_start_new_work_no_fake_difference(self):
        """Un lavoro nuovo con la scheda: nello stesso svuotamento prima le scritture della scheda (che creano la
        bacheca), poi l'allineamento, che non trova differenze finte (`board_missing`, `card_missing`)."""
        from tests.test_boards import card_then_align
        from tollgate_core import boards, ghdrain, ghops
        fl = self.make()
        self.board_data(fl)
        r = self.start_here(fl, level="L2")
        self.assertEqual(r.code, 0, r.lines)
        self.assertEqual(self.rows(fl)[0]["size"], "medium")
        payload, _ = self.align(fl)
        from tollgate_analysis import boardview
        self.assertEqual(payload["project"], "flow · tollgate")
        self.assertIn(payload["status"], boardview.COLUMNS)
        with mock.patch.dict(os.environ, fl.env()), mock.patch.object(ghops, "_sleep", lambda s: None):
            result = ghdrain.drain(fl.ts.state, budget=ghdrain.SYNC_BUDGET_S, force=True)
        self.assertEqual(result.abandoned + result.retry, 0)
        differences = [json.loads(d[0]).get("differences") for d in fl.conn.execute(
            "SELECT data FROM events WHERE type = 'sync' AND data LIKE '%\"align\"%'")]
        self.assertEqual(differences, [[]])
        self.assertEqual(boards.reported(fl.conn), {})
        sets, read = card_then_align(fl.gh_log, fl.gh_data)
        self.assertTrue(sets)
        self.assertLess(max(sets), read)


if __name__ == "__main__":
    unittest.main()
