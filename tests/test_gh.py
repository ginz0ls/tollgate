import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.flowkit import FAKEGH
from tests.helpers import TempState
from tollgate_core import ghcli
from tollgate_flow import gh


class FakeGhCase(unittest.TestCase):
    def setUp(self):
        self.ts = TempState()
        self.addCleanup(self.ts.cleanup)
        self.tmp = Path(tempfile.mkdtemp(prefix="tollgate gh "))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.data = self.tmp / "data.json"
        self.log = self.tmp / "log"
        patch = mock.patch.dict(os.environ, {
            "TOLLGATE_GH": str(FAKEGH), "TOLLGATE_FAKEGH_DATA": str(self.data),
            "TOLLGATE_FAKEGH_LOG": str(self.log)})
        patch.start()
        self.addCleanup(patch.stop)
        self.set()

    def set(self, **data):
        self.data.write_text(json.dumps(data))

    def read(self):
        return json.loads(self.data.read_text())

    def calls(self):
        return [json.loads(x)["argv"] for x in self.log.read_text().splitlines()]

    @property
    def state(self):
        return self.ts.state

    def pr(self, number, branch="tg/7-x", state="OPEN", **kw):
        d = {"number": number, "headRefName": branch, "state": state,
             "url": f"https://github.com/o/r/pull/{number}", "headRefOid": f"sha{number}",
             "mergedAt": None, "body": "", "comments": []}
        d.update(kw)
        return d


class PrReadTest(FakeGhCase):
    def test_pr_for_branch_latest(self):
        self.set(prs=[self.pr(3, state="CLOSED"), self.pr(9, "tg/8-y"), self.pr(5),
                      self.pr(4, state="MERGED", mergedAt="2026-10-01T00:00:00Z")])
        got = gh.pr_for_branch(self.state, self.tmp, "tg/7-x")
        self.assertEqual((got["number"], got["state"], got["url"], got["headRefOid"]),
                         (5, "OPEN", "https://github.com/o/r/pull/5", "sha5"))
        self.assertIn("mergedAt", got)
        self.assertNotIn("body", got)
        self.assertIsNone(gh.pr_for_branch(self.state, self.tmp, "tg/7-assente"))
        argv = self.calls()[0]
        self.assertEqual(argv[:2], ["pr", "list"])
        self.assertEqual(argv[argv.index("--head") + 1], "tg/7-x")
        self.assertEqual(argv[argv.index("--state") + 1], "all")
        self.assertEqual(argv[argv.index("--limit") + 1], "100")
        self.assertEqual(argv[argv.index("--json") + 1],
                         "number,state,url,headRefOid,mergedAt,isCrossRepository")

    def test_pr_for_branch_skips_fork_prs(self):
        self.set(prs=[self.pr(5), self.pr(9, isCrossRepository=True)])
        self.assertEqual(gh.pr_for_branch(self.state, self.tmp, "tg/7-x")["number"], 5)
        self.set(prs=[self.pr(9, isCrossRepository=True)])
        self.assertIsNone(gh.pr_for_branch(self.state, self.tmp, "tg/7-x"))

    def test_pr_for_branch_failure_is_error_not_no_pr(self):
        self.set(prs=[], fail=["pr list"])
        with self.assertRaises(gh.GhError):
            gh.pr_for_branch(self.state, self.tmp, "tg/7-x")

    def test_pr_view_and_comments(self):
        self.set(prs=[self.pr(5, comments=[{"body": "<!-- tollgate-verdict {} -->"}])])
        got = gh.pr_view(self.state, self.tmp, 5)
        self.assertEqual((got["number"], got["state"], got["mergedAt"]), (5, "OPEN", None))
        self.assertEqual(gh.pr_comments(self.state, self.tmp, 5),
                         [{"body": "<!-- tollgate-verdict {} -->"}])
        with self.assertRaises(gh.GhError):
            gh.pr_view(self.state, self.tmp, 6)

    def test_pr_body(self):
        self.set(prs=[self.pr(5, body="corpo\n<!-- tollgate {} -->")])
        self.assertEqual(gh.pr_body(self.state, self.tmp, 5), "corpo\n<!-- tollgate {} -->")
        with self.assertRaises(gh.GhError):
            gh.pr_body(self.state, self.tmp, 6)

    def test_unknown_json_field_is_rejected_by_fake(self):
        self.set(prs=[])
        for args in (["pr", "list", "--json", "number,nonEsiste"],
                     ["pr", "view", "1", "--json", "inventato"]):
            r = subprocess.run([sys.executable, str(FAKEGH), *args], capture_output=True,
                               text=True, env={**os.environ})
            self.assertEqual(r.returncode, 1, args)
            self.assertIn("nonEsiste" if "nonEsiste" in args[-1] else "inventato", r.stderr)

    def test_prs_for_branch_prefix_paginated(self):
        prs = [self.pr(n, f"tg/{n}-z") for n in range(2, 252)]
        prs.append(self.pr(1, "tg/70-vecchia", state="CLOSED"))
        self.set(prs=prs)
        got = gh.prs_for_branch_prefix(self.state, self.tmp, "tg/70-")
        self.assertEqual([p["number"] for p in got], [70, 1])
        self.assertEqual(set(got[0]), {"number", "headRefName", "state", "url"})
        argv = self.calls()[0]
        self.assertEqual(argv[:2], ["api", "--paginate"])
        self.assertEqual(argv[2], "repos/{owner}/{repo}/pulls?state=all&per_page=100")
        self.assertEqual(argv[3], "--jq")
        self.assertEqual(argv[4], ".[] | {number, headRefName: .head.ref, state: (if .merged_at "
                         'then "MERGED" else (.state | ascii_upcase) end), url: .html_url}')
        self.assertEqual(len(gh.prs_for_branch_prefix(self.state, self.tmp, "tg/")), 251)


class SubIssuesTest(FakeGhCase):
    """`gh.sub_issues` (C5, decisione 11): tutte le pagine delle sotto-issue, una riga JSON per sotto-issue."""

    def rows(self, count):
        mother = {"number": 5, "id": 5005, "user": {"login": "prova"},
                  "sub_issues": [6000 + k for k in range(1, count + 1)]}
        kids = [{"number": 100 + k, "id": 6000 + k, "body": f"corpo {k}", "state": "closed" if k == 2 else "open",
                 "user": {"login": "prova" if k != 3 else "altro"}, "parent": 5} for k in range(1, count + 1)]
        return [mother, *kids]

    def test_sub_issues_paginated(self):
        self.set(open_issues=self.rows(120))
        got = gh.sub_issues(self.state, self.tmp, 5)
        self.assertEqual(len(got), 120)
        self.assertEqual(got[0], gh.SubIssue(number=101, state="OPEN", body="corpo 1", author="prova"))
        self.assertEqual((got[1].state, got[2].author), ("CLOSED", "altro"))
        [argv] = self.calls()
        self.assertEqual(argv, ["api", "--paginate", "repos/{owner}/{repo}/issues/5/sub_issues?per_page=100",
                                "--jq", ".[] | {number, state, body, author: .user.login}"])

    def test_sub_issues_without_children(self):
        self.set(open_issues=[{"number": 5, "id": 5005}])
        self.assertEqual(gh.sub_issues(self.state, self.tmp, 5), [])

    def test_sub_issues_failure_is_gh_error(self):
        path = "repos/{owner}/{repo}/issues/5/sub_issues?per_page=100"
        for name, data in {"404": {"open_issues": []},
                           "403": {"open_issues": self.rows(2),
                                   "api_status": {path: {"status": 403, "message": "Forbidden"}}},
                           "rete": {"open_issues": self.rows(2), "network_down": True}}.items():
            with self.subTest(name):
                self.set(**data)
                with self.assertRaises(gh.GhError):
                    gh.sub_issues(self.state, self.tmp, 5)

    def test_sub_issues_shape(self):
        """Corpo e autore nulli (issue senza testo, utente cancellato) restano dati; una riga senza numero intero è
        una risposta inattesa."""
        with mock.patch.object(gh, "run_json_lines", return_value=[
                {"number": 8, "state": "open", "body": None, "author": None}]):
            self.assertEqual(gh.sub_issues(self.state, self.tmp, 5),
                             [gh.SubIssue(number=8, state="OPEN", body="", author=None)])
        for row in ({"number": "8"}, {"number": True}, [8], {}):
            with self.subTest(row=row), mock.patch.object(gh, "run_json_lines", return_value=[row]), \
                    self.assertRaises(gh.GhError):
                gh.sub_issues(self.state, self.tmp, 5)


class RunJsonLinesTest(unittest.TestCase):
    def test_decodes_lines_and_multiline_objects(self):
        text = '{"a":1}\n{"b": 2}\n\n{\n  "c": 3\n}  {"d": 4}'
        self.assertEqual(gh.decode_json_values(text), [{"a": 1}, {"b": 2}, {"c": 3}, {"d": 4}])
        self.assertEqual(gh.decode_json_values(""), [])
        self.assertEqual(gh.decode_json_values("  \n"), [])

    def test_garbage_is_error(self):
        for text in ("non json", '{"a":1}\nerrore', '[1, 2]', '{"a":1} 5'):
            with self.assertRaises(gh.GhError, msg=text):
                gh.decode_json_values(text)


class PrWriteTest(FakeGhCase):
    def test_pr_create_and_edit_roundtrip(self):
        self.set(prs=[])
        body = self.tmp / "corpo con spazi.md"
        body.write_text("Closes #7\n")
        gh.pr_create(self.state, self.tmp, branch="tg/7-x", base="main", title="#7 x",
                     body_file=body)
        (created,) = self.read()["prs"]
        self.assertEqual((created["number"], created["headRefName"], created["state"],
                          created["body"]), (1, "tg/7-x", "OPEN", "Closes #7\n"))
        found = gh.pr_for_branch(self.state, self.tmp, "tg/7-x")
        self.assertEqual((found["number"], found["state"]), (1, "OPEN"))
        self.assertTrue(found["url"].endswith("/pull/1"))
        argv = [a for a in self.calls() if a[:2] == ["pr", "create"]][0]
        self.assertEqual(argv[argv.index("--head") + 1], "tg/7-x")
        self.assertEqual(argv[argv.index("--base") + 1], "main")
        self.assertEqual(argv[argv.index("--title") + 1], "#7 x")
        self.assertEqual(argv[argv.index("--body-file") + 1], str(body))
        body.write_text("Closes #7\nnuovo\n")
        gh.pr_edit(self.state, self.tmp, 1, body_file=body)
        (edited,) = self.read()["prs"]
        self.assertEqual(edited["body"], "Closes #7\nnuovo\n")
        edit = [a for a in self.calls() if a[:3] == ["api", "--method", "PATCH"]]
        self.assertEqual(edit, [["api", "--method", "PATCH", "repos/{owner}/{repo}/pulls/1", "-F",
                                 f"body=@{body}"]])
        self.assertEqual([a for a in self.calls() if a[:2] == ["pr", "edit"]], [])

    def test_injected_failure_leaves_no_pr(self):
        self.set(prs=[], fail=["pr create"])
        body = self.tmp / "b.md"
        body.write_text("x")
        with self.assertRaises(gh.GhError):
            gh.pr_create(self.state, self.tmp, branch="tg/7-x", base="main", title="#7 x",
                         body_file=body)
        self.assertEqual(self.read()["prs"], [])

    def test_edit_failure_is_a_gh_error_and_leaves_the_body(self):
        self.set(prs=[{"number": 1, "headRefName": "tg/7-x", "baseRefName": "main", "state": "OPEN",
                       "body": "vecchio", "comments": []}], fail=["pr edit"])
        body = self.tmp / "b.md"
        body.write_text("nuovo")
        with self.assertRaises(gh.GhError):
            gh.pr_edit(self.state, self.tmp, 1, body_file=body)
        self.assertEqual(self.read()["prs"][0]["body"], "vecchio")

    def test_flow_gh_error_redacted(self):
        """C4b-2, sicurezza: lo stderr di `gh` entra nel messaggio dell'errore del flusso (e da lì in un log o in
        un'uscita) solo redatto: una forma di token di GitHub o di chiave del bot diventa `[token]`."""
        shapes = ("gh" + "p_" + "A" * 36, "123456" + ":" + "A" * 34)
        for shape in shapes:
            with self.subTest(size=len(shape)):
                failed = subprocess.CompletedProcess(["gh"], 1, "", f"HTTP 401: credenziali {shape} rifiutate\n")
                with mock.patch.object(gh, "_run", lambda state, repo, args: failed):
                    with self.assertRaises(gh.GhError) as caught:
                        gh.pr_edit(self.state, self.tmp, 1, body_file=self.tmp / "b.md")
                text = str(caught.exception)
                self.assertFalse(shape in text, "una forma di segreto nel messaggio dell'errore")
                self.assertIn(ghcli.REDACTED, text)
                self.assertIn("HTTP 401", text)

    def test_edit_number_must_be_an_integer(self):
        body = self.tmp / "b.md"
        body.write_text("x")
        with self.assertRaises(ValueError):
            gh.pr_edit(self.state, self.tmp, "1; rm", body_file=body)

    def test_edit_unknown_pr_is_error(self):
        self.set(prs=[])
        body = self.tmp / "b.md"
        body.write_text("x")
        with self.assertRaises(gh.GhError):
            gh.pr_edit(self.state, self.tmp, 4, body_file=body)


class SentinelIssuesTest(FakeGhCase):
    def test_sentinel_issues_paginated(self):
        rows = [{"number": n, "title": f"issue {n}", "url": f"https://x/{n}"}
                for n in range(1, 111)]
        rows[104] = {"number": 105, "title": gh.SENTINEL_TITLE, "url": "https://x/105"}
        rows[10] = {"number": 11, "title": gh.SENTINEL_TITLE, "url": "https://x/11",
                    "pull_request": {}}
        self.set(open_issues=rows)
        self.assertEqual(gh.sentinel_issues(self.state, self.tmp),
                         [{"number": 105, "title": gh.SENTINEL_TITLE, "url": "https://x/105"}])
        [argv] = self.calls()
        self.assertEqual(argv[0], "api")
        self.assertIn("--paginate", argv)
        self.assertNotIn("--limit", argv)
        self.assertTrue(argv[-1].startswith("repos/{owner}/{repo}/issues?state=open"), argv)

    def test_fake_pages_like_github(self):
        """Il `gh` finto dà una pagina sola senza `--paginate`: la sentinella oltre la prima
        pagina si trova solo se il codice pagina davvero."""
        rows = [{"number": n, "title": f"issue {n}", "url": f"https://x/{n}"}
                for n in range(1, 111)]
        self.set(open_issues=rows)
        path = "repos/{owner}/{repo}/issues?state=open&per_page=100"
        first = ghcli.run(self.state, self.tmp, ["api", "--jq", ".", path])
        everything = ghcli.run(self.state, self.tmp, ["api", "--paginate", "--jq", ".", path])
        self.assertEqual(len(first.stdout.splitlines()), 100)
        self.assertEqual(len(everything.stdout.splitlines()), 110)
        short = ghcli.run(self.state, self.tmp, ["api", "--jq", ".",
                                              "repos/{owner}/{repo}/issues?state=open"])
        self.assertEqual(len(short.stdout.splitlines()), 30)


if __name__ == "__main__":
    unittest.main()
