"""`tests/fakegh.py` allineato alla sonda di C4a (`docs/verifiche/2026-11-25-c4-sonda.md`, fatti S1-S22) e i suoi
guasti (Task 5): 500 dopo la scrittura, limiti di frequenza, errori GraphQL a HTTP 200, rete assente, attesa, pagine,
`-X`. Ogni forma passa anche da `ghcli.call`, che le dà la classe d'errore attesa (decisione 8): un `fakegh` più gentile
di GitHub farebbe passare un doppione nei test delle operazioni, della coda e dello svuotamento."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import ROOT, TempState
from tollgate_core import ghcli, ghqueries

FAKEGH = ROOT / "tests" / "fakegh.py"
TOKEN = "PROVA-123"
OWNER, NAME = "prova", "flow"
REPO = f"repos/{OWNER}/{NAME}"
# S11, S12: i messaggi dei 422 dei POST ripetuti, copiati dal rapporto della sonda
S11_MESSAGE = ("An error occurred while adding the sub-issue to the parent issue. Issue may not contain duplicate "
               "sub-issues and Sub issue may only have one parent")
S12_MESSAGE = ("An error occurred while adding the blocking issue to the issue. Validation failed: Target issue has "
               "already been taken")


class FakeGhC4Case(unittest.TestCase):
    """`fakegh` con i dati di C4a: chiamato da `ghcli` (come il prodotto) o come processo, per l'uscita grezza."""

    def setUp(self):
        self.ts = TempState()
        self.addCleanup(self.ts.cleanup)
        self.tmp = Path(tempfile.mkdtemp(prefix="tollgate-fakegh-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.data, self.log = self.tmp / "data.json", self.tmp / "log.jsonl"
        env = mock.patch.dict(os.environ, {"TOLLGATE_GH": str(FAKEGH), "TOLLGATE_FAKEGH_DATA": str(self.data),
                                           "TOLLGATE_FAKEGH_LOG": str(self.log)})
        env.start()
        self.addCleanup(env.stop)
        for name in (*ghcli.TOKEN_ENV_DROP, ghcli.RETRY_DELAYS_ENV):
            os.environ.pop(name, None)
        self.inputs = 0
        self.set()

    def set(self, **extra):
        data = {"viewer": {"id": "U_prova", "login": "prova"}, "board_token": TOKEN, "board_scopes": "project",
                "agent_scopes": "repo, read:org, gist", "open_issues": [], "projects": []}
        data.update(extra)
        self.data.write_text(json.dumps(data))

    def read(self):
        return json.loads(self.data.read_text())

    def update(self, **extra):
        """I dati di adesso, con `extra` in più."""
        self.data.write_text(json.dumps({**self.read(), **extra}))

    def gh(self, *args, board=False, body=None):
        """`fakegh` come processo: `body` va in un file `--input` messo prima dell'ultimo argomento."""
        env = dict(os.environ)
        env.pop("GH_TOKEN", None)
        if board:
            env["GH_TOKEN"] = TOKEN
        argv = list(args)
        if body is not None:
            self.inputs += 1
            infile = self.tmp / f"input-{self.inputs}.json"
            infile.write_text(json.dumps(body))
            argv[-1:-1] = ["--input", str(infile)]
        return subprocess.run([sys.executable, "-B", str(FAKEGH), *argv], capture_output=True, text=True, env=env,
                              cwd=self.tmp, timeout=60)

    def secret(self, board):
        return ghcli.Secret(TOKEN) if board else None

    def gql(self, name, variables, *, board=True, timeout=30):
        return ghcli.graphql(self.ts.state, ghqueries.GRAPHQL[name], variables, token=self.secret(board),
                             tmpdir=self.ts.dir / "tmp", timeout=timeout)

    def rest(self, name, body=None, *, board=False, **values):
        method, template = ghqueries.REST[name]
        return self.rest_path(method, template.format(owner=OWNER, name=NAME, **values), body, board=board)

    def rest_path(self, method, path, body=None, *, board=False, timeout=30):
        return ghcli.rest(self.ts.state, method, path, body=body, token=self.secret(board),
                          tmpdir=self.ts.dir / "tmp", timeout=timeout)

    def issue(self, title="t", body="b"):
        reply = self.rest("issue_create", {"title": title, "body": body})
        self.assertEqual(reply.status, 201, reply.data)
        return reply.data

    def project(self, title="Bacheca"):
        reply = self.gql("CreateProject", {"ownerId": "U_prova", "title": title})
        self.assertIsNone(reply.error_class, reply.errors)
        return reply.data["data"]["createProjectV2"]["projectV2"]

    def split(self, stdout):
        """`(stato, intestazioni, corpo)` di un'uscita `--include`."""
        split = ghcli._split_response(stdout)
        self.assertIsNotNone(split, stdout[:200])
        return split


class FaultTest(FakeGhC4Case):
    def test_fakegh_500_after_write_applies(self):
        key = f"POST {REPO}/issues"
        self.set(api_500_after={key: 1})
        r = self.gh("api", "--method", "POST", "--include", f"{REPO}/issues", body={"title": "t", "body": "b"})
        self.assertEqual((r.returncode, r.stdout), (1, ""))
        self.assertIn("unexpected end of JSON input", r.stderr)
        data = self.read()
        self.assertEqual([i["title"] for i in data["open_issues"]], ["t"])      # la scrittura c'è
        self.assertEqual(data["api_500_after"][key], 0)
        # la stessa scrittura ripetuta crea un doppione, come su GitHub (decisione 15)
        reply = self.rest("issue_create", {"title": "t", "body": "b"})
        self.assertEqual(reply.status, 201)
        self.assertEqual(len(self.read()["open_issues"]), 2)
        # da `ghcli.call`: nessuna riga di stato, quindi `transient`
        self.set(api_500_after={key: 1})
        reply = self.rest("issue_create", {"title": "u", "body": "b"})
        self.assertEqual((reply.status, reply.data, reply.error_class), (None, None, "transient"))
        self.assertEqual([i["title"] for i in self.read()["open_issues"]], ["u"])
        # GraphQL: la mutazione è applicata, poi il 500
        self.set(api_500_after={"POST graphql": 1})
        reply = self.gql("CreateProject", {"ownerId": "U_prova", "title": "Bacheca"})
        self.assertEqual((reply.status, reply.error_class), (None, "transient"))
        self.assertEqual([p["title"] for p in self.read()["projects"]], ["Bacheca"])

    def test_500_after_comes_after_api_flaky(self):
        key = f"POST {REPO}/issues"
        self.set(api_flaky={key: ["gh: Server Error (HTTP 502)"]}, api_500_after={key: 1})
        first = self.rest("issue_create", {"title": "t", "body": "b"})
        self.assertEqual((first.error_class, self.read()["open_issues"]), ("transient", []))   # prima: niente scritto
        second = self.rest("issue_create", {"title": "t", "body": "b"})
        self.assertEqual(second.error_class, "transient")
        self.assertEqual(len(self.read()["open_issues"]), 1)                                 # poi: scritto e 500
        self.assertEqual(self.rest("issue_create", {"title": "t", "body": "b"}).status, 201)

    def test_500_after_a_rejected_write_is_the_rejection(self):
        self.set(api_500_after={f"POST {REPO}/issues": 1})
        reply = self.rest("issue_create", {"title": "", "body": "b"})
        self.assertEqual((reply.status, reply.error_class), (422, "rejected"))
        self.assertEqual(self.read()["api_500_after"][f"POST {REPO}/issues"], 1)

    def test_fakegh_rate_limit_headers(self):
        self.set(api_rate_limit={f"GET {REPO}/issues/1": {"status": 403, "retry_after": 30},
                                 f"POST {REPO}/issues": {"status": 429, "remaining": "0", "reset": 1900000000},
                                 "POST graphql": {"status": 200, "remaining": "0"}})
        r = self.gh("api", "--include", f"{REPO}/issues/1")
        status, headers, body = self.split(r.stdout)
        self.assertEqual((r.returncode, status, headers.get("retry-after")), (1, 403, "30"))
        self.assertIn("(HTTP 403)", r.stderr)
        self.assertIn("message", json.loads(body))
        r = self.gh("api", "--method", "POST", "--include", f"{REPO}/issues", body={"title": "t", "body": "b"})
        status, headers, _ = self.split(r.stdout)
        self.assertEqual((r.returncode, status, headers.get("x-ratelimit-remaining"),
                          headers.get("x-ratelimit-reset")), (1, 429, "0", "1900000000"))
        self.assertNotIn("retry-after", headers)
        self.assertEqual(self.read()["open_issues"], [])                     # un limite non scrive
        r = self.gh("api", "--method", "POST", "--include", "graphql",
                    body={"query": ghqueries.GRAPHQL["Viewer"], "variables": {}})
        status, headers, body = self.split(r.stdout)
        self.assertEqual((r.returncode, status, headers.get("x-ratelimit-remaining")), (1, 200, "0"))
        self.assertTrue(json.loads(body)["errors"])
        # da `ghcli`: tre volte `rate_limit`, con l'attesa di `retry-after` o del reset, mai sotto 60 s
        self.assertEqual(self.rest("issue_get", number=1).retry_after_s, 60)
        got = self.rest("issue_create", {"title": "t", "body": "b"})
        self.assertEqual(got.error_class, "rate_limit")
        self.assertGreater(got.retry_after_s, 60)
        self.assertEqual(self.gql("Viewer", {}).error_class, "rate_limit")

    def test_fakegh_network_down(self):
        self.set(network_down=True)
        r = self.gh("api", "--method", "POST", "--include", f"{REPO}/issues", body={"title": "t", "body": "b"})
        self.assertEqual((r.returncode, r.stdout), (1, ""))
        self.assertIn("error connecting to api.github.com", r.stderr)
        self.assertEqual(self.read()["open_issues"], [])
        for reply in (self.rest("issue_create", {"title": "t", "body": "b"}), self.gql("Viewer", {})):
            self.assertEqual((reply.status, reply.error_class), (None, "transient"))
        self.assertEqual(self.read()["open_issues"], [])

    def test_fakegh_sleep(self):
        self.set(sleep_s=0.6)
        start = time.monotonic()
        reply = self.gql("Viewer", {})
        self.assertGreaterEqual(time.monotonic() - start, 0.6)
        self.assertIsNone(reply.error_class)
        reply = self.gql("Viewer", {}, timeout=0.2)
        self.assertEqual((reply.status, reply.error_class), (None, "transient"))

    def test_fakegh_dash_x_method(self):
        r = self.gh("api", "-X", "POST", "--include", f"{REPO}/issues", body={"title": "t", "body": "b"})
        self.assertEqual((r.returncode, self.split(r.stdout)[0]), (0, 201))
        number = self.read()["open_issues"][0]["number"]
        r = self.gh("api", "-X", "PATCH", "--include", f"{REPO}/issues/{number}",
                    body={"title": "nuovo", "body": "corpo nuovo", "state": "closed"})
        self.assertEqual(r.returncode, 0, r.stderr)
        row = self.read()["open_issues"][0]
        self.assertEqual((row["title"], row["body"], row["state"]), ("nuovo", "corpo nuovo", "closed"))
        self.gh("api", "-X", "POST", "--include", f"{REPO}/issues/{number}/assignees", body={"assignees": ["prova"]})
        r = self.gh("api", "-X", "DELETE", "--include", f"{REPO}/issues/{number}/assignees",
                    body={"assignees": ["prova"]})
        self.assertEqual((r.returncode, self.split(r.stdout)[0]), (0, 200))
        self.assertEqual(self.read()["open_issues"][0]["assignees"], [])
        # le forme del gate: `-X PATCH` del corpo di una PR, come `--method PATCH`
        self.set(prs=[{"number": 5, "headRefName": "tg/7-x", "state": "OPEN", "body": "", "comments": []}])
        body = self.tmp / "corpo.md"
        body.write_text("corpo della PR")
        r = self.gh("api", "-X", "PATCH", f"{REPO}/pulls/5", "-F", f"body=@{body}")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.read()["prs"][0]["body"], "corpo della PR")
        # `api_flaky` con la chiave del metodo vale anche con `-X`
        self.set(api_flaky={f"POST {REPO}/issues": ["gh: Server Error (HTTP 500)"]})
        r = self.gh("api", "-X", "POST", "--include", f"{REPO}/issues", body={"title": "t", "body": "b"})
        self.assertEqual((r.returncode, self.read()["open_issues"]), (1, []))

    def test_fakegh_assign_ignored(self):
        number = self.issue()["number"]
        reply = self.rest("assignees_add", {"assignees": ["prova"]}, number=number)
        self.assertEqual(reply.status, 201)                                   # S13: 201 con il login
        self.assertEqual([a["login"] for a in reply.data["assignees"]], ["prova"])
        self.rest("assignees_remove", {"assignees": ["prova"]}, number=number)
        self.update(assign_ignored=["prova"])
        reply = self.rest("assignees_add", {"assignees": ["prova"]}, number=number)
        self.assertEqual((reply.status, reply.error_class), (201, None))      # 201, ignorato in silenzio
        self.assertEqual(reply.data["assignees"], [])
        self.assertEqual(self.read()["open_issues"][0]["assignees"], [])


class ProbeFormsTest(FakeGhC4Case):
    """Le forme che la sonda ha visto (S1, S5, S6, S7, S9, S11, S12, S16, S22) e quelle delle pagine (S4)."""

    def test_fakegh_graphql_error_at_200(self):
        self.set(graphql_errors={"CreateProject": [{"type": "NOT_FOUND", "message": "m"}]})
        r = self.gh("api", "--method", "POST", "--include", "graphql", board=True,
                    body={"query": ghqueries.GRAPHQL["CreateProject"], "variables": {"ownerId": "U_prova",
                                                                                    "title": "x"}})
        status, headers, body = self.split(r.stdout)
        self.assertEqual((r.returncode, status), (1, 200))
        self.assertTrue(headers)
        self.assertEqual(json.loads(body)["errors"], [{"type": "NOT_FOUND", "message": "m"}])
        self.assertIn("gh: m", r.stderr)
        self.assertEqual(self.read()["projects"], [])                   # l'operazione non è eseguita
        reply = self.gql("CreateProject", {"ownerId": "U_prova", "title": "x"})
        self.assertEqual((reply.status, reply.error_class), (200, "rejected"))

    def test_update_draft_with_item_id_like_probe(self):
        project = self.project()
        made = self.gql("AddDraft", {"projectId": project["id"], "title": "bozza", "body": "b"})
        item = made.data["data"]["addProjectV2DraftIssue"]["projectItem"]
        wrong = self.gql("UpdateDraft", {"draftIssueId": item["id"], "title": "x", "body": None})
        self.assertEqual((wrong.status, wrong.error_class), (200, "rejected"))           # S9
        self.assertEqual(wrong.errors[0]["type"], "NOT_FOUND")
        self.assertEqual(wrong.errors[0]["message"],
                         f"Could not resolve to DraftIssue node with the global id of '{item['id']}'.")
        right = self.gql("UpdateDraft", {"draftIssueId": item["content"]["id"], "title": "x", "body": None})
        self.assertIsNone(right.error_class)

    def test_field_by_name_absent_like_probe(self):
        project = self.project()
        reply = self.gql("FieldByName", {"projectId": project["id"], "name": "Fetta"})
        self.assertEqual(reply.status, 200)                                               # S1
        self.assertEqual(reply.errors[0]["message"],
                         "Could not resolve to a Unions::ProjectV2FieldConfiguration with the name Fetta")
        self.assertEqual(reply.errors[0]["type"], "NOT_FOUND")       # supposto: la sonda non l'ha registrato
        self.assertEqual(reply.data["data"], {"node": {"field": None}})
        self.assertEqual(reply.error_class, "rejected")
        found = self.gql("FieldByName", {"projectId": project["id"], "name": "Status"})
        self.assertIsNone(found.error_class)
        self.assertEqual(found.data["data"]["node"]["field"]["name"], "Status")

    def test_fakegh_validation_like_probe(self):
        """C4b S15: un `text` su un campo a scelta singola dà, a HTTP 200, `type` `VALIDATION` con il
        messaggio visto; gh esce con 1, il JSON è su stdout, le intestazioni ci sono con `--include`."""
        project = self.project()
        made = self.gql("AddDraft", {"projectId": project["id"], "title": "bozza", "body": "b"})
        item = made.data["data"]["addProjectV2DraftIssue"]["projectItem"]
        status = self.gql("FieldByName", {"projectId": project["id"], "name": "Status"})
        field = status.data["data"]["node"]["field"]
        variables = {"projectId": project["id"], "itemId": item["id"], "fieldId": field["id"],
                     "value": {"text": "In corso"}}
        reply = self.gql("SetField", variables)
        self.assertEqual((reply.status, reply.error_class), (200, "rejected"))
        self.assertEqual(reply.errors[0]["type"], "VALIDATION")
        self.assertEqual(reply.errors[0]["message"],
                         "Did not receive a single select option Id to update a field of type single_select")
        r = self.gh("api", "--method", "POST", "--include", "graphql", board=True,
                    body={"query": ghqueries.GRAPHQL["SetField"], "variables": variables})
        status_code, headers, body = self.split(r.stdout)
        self.assertEqual((r.returncode, status_code), (1, 200))
        self.assertTrue(headers)
        self.assertEqual(json.loads(body)["errors"][0]["type"], "VALIDATION")
        values = [i.get("values") for p in self.read()["projects"] for i in p["items"]]
        self.assertEqual(values, [{}])                                  # niente scritto
        option = field["options"][0]["id"]
        ok = self.gql("SetField", {**variables, "value": {"singleSelectOptionId": option}})
        self.assertIsNone(ok.error_class)

    def test_fakegh_sub_issue_repeat_like_probe(self):
        parent, child = self.issue("padre"), self.issue("figlia")
        first = self.rest("sub_issue_add", {"sub_issue_id": child["id"]}, number=parent["number"])
        self.assertEqual((first.status, first.error_class), (201, None))
        again = self.rest("sub_issue_add", {"sub_issue_id": child["id"]}, number=parent["number"])
        self.assertEqual((again.status, again.data["message"], again.error_class), (422, S11_MESSAGE, "rejected"))
        r = self.gh("api", "--method", "POST", "--include", f"{REPO}/issues/{parent['number']}/sub_issues",
                    body={"sub_issue_id": child["id"]})
        self.assertEqual(r.returncode, 1)
        self.assertIn(f"gh: {S11_MESSAGE} (HTTP 422)", r.stderr)
        listed = self.rest("sub_issues_list", number=parent["number"], page=1)
        self.assertEqual([x["id"] for x in listed.data], [child["id"]])

    def test_fakegh_dependency_repeat_like_probe(self):
        issue, blocking = self.issue("bloccata"), self.issue("bloccante")
        first = self.rest("blocked_by_add", {"issue_id": blocking["id"]}, number=issue["number"])
        self.assertEqual((first.status, first.error_class), (201, None))
        again = self.rest("blocked_by_add", {"issue_id": blocking["id"]}, number=issue["number"])
        self.assertEqual((again.status, again.data["message"], again.error_class), (422, S12_MESSAGE, "rejected"))
        listed = self.rest("blocked_by_list", number=issue["number"], page=1)
        self.assertEqual([x["id"] for x in listed.data], [blocking["id"]])

    def test_fakegh_scope_error_like_probe(self):
        # S4 non osservabile (il token della sonda aveva anche `repo`): la forma delle pagine, `INSUFFICIENT_SCOPES`
        self.set(board_scopes="repo")
        reply = self.gql("FindProject", {"query": "x", "after": None})
        self.assertEqual((reply.status, reply.error_class), (200, "auth"))
        self.assertEqual(reply.errors[0]["type"], "INSUFFICIENT_SCOPES")
        self.set(board_scopes="project")
        self.assertIsNone(self.gql("FindProject", {"query": "x", "after": None}).error_class)

    def test_find_add_draft_counts_like_probe(self):
        made = self.project("tollgate Prova Bacheca")
        for query in ("tollgate Prova Bacheca", "bacheca", "TOLLGATE PROVA"):                    # S5
            nodes = self.gql("FindProject", {"query": query, "after": None}).data["data"]["viewer"]["projectsV2"]
            self.assertEqual([n["id"] for n in nodes["nodes"]], [made["id"]], query)
        issue = self.issue()
        ids = [self.gql("AddItem", {"projectId": made["id"], "contentId": issue["node_id"]})
               .data["data"]["addProjectV2ItemById"]["item"]["id"] for _ in range(2)]
        self.assertEqual(ids[0], ids[1])                                                          # S6
        drafts = [self.gql("AddDraft", {"projectId": made["id"], "title": "uguale", "body": "b"})
                  .data["data"]["addProjectV2DraftIssue"]["projectItem"]["id"] for _ in range(2)]
        self.assertNotEqual(drafts[0], drafts[1])                                                 # S9
        nodes = self.gql("ProjectItems", {"projectId": made["id"], "after": None}).data["data"]["node"]["items"]
        creators = [n["content"]["creator"]["login"] for n in nodes["nodes"] if n["type"] == "DRAFT_ISSUE"]
        self.assertEqual(creators, ["prova", "prova"])
        self.update(open_issues=[{"number": 1, "id": 1, "state": "open"}, {"number": 2, "id": 2, "state": "closed"},
                                 {"number": 3, "id": 3, "state": "open", "pull_request": {"url": "u"}}])
        counts = self.gql("RepoCounts", {"owner": OWNER, "name": NAME}, board=False).data["data"]
        self.assertEqual((counts["repository"]["open"]["totalCount"], counts["repository"]["closed"]["totalCount"],
                          counts["rateLimit"]["cost"]), (1, 1, 1))                                 # S16


class GentlenessTest(FakeGhC4Case):
    """Dove `fakegh` era più gentile di GitHub (revisione del Task 3)."""

    def test_board_rest_is_404_on_private_repo(self):
        number = self.issue()["number"]
        for name, body, values in (("issue_get", None, {"number": number}),
                                   ("issue_create", {"title": "t", "body": "b"}, {}),
                                   ("comment_create", {"body": "c"}, {"number": number})):
            with self.subTest(name=name):
                reply = self.rest(name, body, board=True, **values)
                self.assertEqual((reply.status, reply.error_class), (404, "rejected"))
        self.assertEqual(len(self.read()["open_issues"]), 1)
        self.assertEqual(self.rest("issue_get", number=number).status, 200)          # l'agente sì
        # un repo pubblico: il token delle bacheche legge, non scrive
        self.update(repository={"private": False})
        self.assertEqual(self.rest("issue_get", board=True, number=number).status, 200)
        self.assertEqual(self.rest("issue_create", {"title": "t", "body": "b"}, board=True).status, 404)
        # con `repo` tra gli scope del token il repo privato si vede (il token della sonda, S21)
        self.update(repository={"private": True}, board_scopes="project, repo")
        self.assertEqual(self.rest("issue_get", board=True, number=number).status, 200)
        # `rate_limit` non è un percorso `repos/…`
        self.assertEqual(self.rest_path("GET", "rate_limit", board=True).status, 200)

    def test_missing_required_variable_gives_errors_without_data(self):
        project = self.project()
        r = self.gh("api", "--method", "POST", "--include", "graphql", board=True,
                    body={"query": ghqueries.GRAPHQL["AddDraft"], "variables": {"projectId": project["id"],
                                                                               "title": None}})
        _, _, body = self.split(r.stdout)
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("data", json.loads(body))
        self.assertIn("$title", json.loads(body)["errors"][0]["message"])
        reply = self.gql("AddDraft", {"projectId": project["id"]})                   # mancante
        self.assertEqual((reply.status, reply.error_class), (200, "transient"))
        reply = self.gql("CreateProject", {"ownerId": "U_prova", "title": 5})        # di tipo sbagliato
        self.assertEqual(reply.error_class, "transient")
        self.assertEqual([i for i in self.read()["projects"][0]["items"]], [])
        self.assertEqual(len(self.read()["projects"]), 1)
        # le variabili facoltative possono mancare: l'errore è quello dell'id che non c'è
        self.assertEqual(self.gql("UpdateDraft", {"draftIssueId": "DI_x"}).errors[0]["type"], "NOT_FOUND")

    def test_issue_create_rejects_empty_title(self):
        for title in ("", None):
            with self.subTest(title=title):
                reply = self.rest("issue_create", {"title": title, "body": "b"})
                self.assertEqual((reply.status, reply.error_class), (422, "rejected"))
        reply = self.rest("issue_create", {"body": "b"})
        self.assertEqual(reply.status, 422)
        self.assertEqual(self.read()["open_issues"], [])

    def test_issues_recent_newest_first_all_states_and_lag(self):
        self.set(open_issues=[{"number": 3, "id": 3, "state": "closed"}, {"number": 1, "id": 1, "state": "open"},
                              {"number": 2, "id": 2, "state": "open", "pull_request": {"url": "u"}}])
        got = self.rest("issues_recent").data
        self.assertEqual([r["number"] for r in got], [3, 2, 1])                # per creazione, decrescente
        self.assertEqual(got[0]["state"], "closed")                            # `state=all`
        # S22: un'issue appena creata non compare nella prima lettura dopo la creazione
        self.update(list_lag=True)
        made = self.issue("nuova")
        self.assertNotIn(made["number"], [r["number"] for r in self.rest("issues_recent").data])
        self.assertEqual(self.rest("issues_recent").data[0]["number"], made["number"])
        self.assertEqual(self.rest("issue_get", number=made["number"]).status, 200)   # la lettura diretta sì
        self.update(list_lag=False)
        made = self.issue("subito")
        self.assertEqual(self.rest("issues_recent").data[0]["number"], made["number"])

    def test_fakegh_pages(self):
        number = self.issue()["number"]
        data = self.read()
        data["open_issues"][0]["comments"] = [{"id": 2000 + i, "body": f"c{i}", "author": {"login": "prova"}}
                                              for i in range(101)]
        self.data.write_text(json.dumps(data))
        pages = [self.rest("comments_list", number=number, page=p).data for p in (1, 2, 3)]
        self.assertEqual([len(p) for p in pages], [100, 1, 0])
        self.assertEqual(pages[1][0]["body"], "c100")
        project = self.project()
        data = self.read()
        rows = [{"number": 500 + i, "id": 500 + i, "node_id": f"I_x{i}", "state": "open"} for i in range(101)]
        data["open_issues"] += rows
        data["projects"][0]["items"] = [{"id": f"PVTI_x{i}", "type": "ISSUE", "content": f"I_x{i}", "values": {}}
                                        for i in range(101)]
        data["projects"] += [{"id": f"PVT_x{i}", "number": 900 + i, "title": f"Bacheca {i}", "deleted": False,
                              "fields": [], "items": []} for i in range(100)]
        self.data.write_text(json.dumps(data))
        first = self.gql("ProjectItems", {"projectId": project["id"], "after": None}).data["data"]["node"]["items"]
        self.assertEqual((len(first["nodes"]), first["pageInfo"]["hasNextPage"]), (100, True))
        second = self.gql("ProjectItems", {"projectId": project["id"], "after": first["pageInfo"]["endCursor"]})
        second = second.data["data"]["node"]["items"]
        self.assertEqual((len(second["nodes"]), second["pageInfo"]["hasNextPage"]), (1, False))
        self.assertEqual(second["nodes"][0]["id"], "PVTI_x100")
        found = self.gql("FindProject", {"query": "bacheca", "after": None}).data["data"]["viewer"]["projectsV2"]
        self.assertEqual((len(found["nodes"]), found["pageInfo"]["hasNextPage"]), (100, True))
        rest = self.gql("FindProject", {"query": "bacheca", "after": found["pageInfo"]["endCursor"]})
        rest = rest.data["data"]["viewer"]["projectsV2"]
        self.assertEqual((len(rest["nodes"]), rest["pageInfo"]["hasNextPage"]), (1, False))


class OperationKeyTest(FakeGhC4Case):
    """I guasti GraphQL si puntano su un'operazione: `"POST graphql <Operazione>"`, guardata prima di `"POST graphql"`
    (revisione del Task 5, I-1: ogni operazione del Task 6 legge prima di creare)."""

    def test_500_after_on_one_mutation_spares_the_read_before(self):
        project = self.project()
        for name, variables, applied in (
                ("CreateProject", {"ownerId": "U_prova", "title": "Nuova"},
                 lambda d: [p["title"] for p in d["projects"]] == ["Bacheca", "Nuova"]),
                ("AddDraft", {"projectId": project["id"], "title": "bozza", "body": "b"},
                 lambda d: [i["draft"]["title"] for i in d["projects"][0]["items"]] == ["bozza"]),
                ("CreateField", {"projectId": project["id"], "name": "Fetta", "dataType": "TEXT"},
                 lambda d: [f["name"] for f in d["projects"][0]["fields"]] == ["Status", "Fetta"])):
            with self.subTest(name=name):
                self.update(api_500_after={f"POST graphql {name}": 1})
                self.assertIsNone(self.gql("FindProject", {"query": "x", "after": None}).error_class)
                self.assertIsNone(self.gql("FieldByName", {"projectId": project["id"],
                                                           "name": "Status"}).error_class)
                reply = self.gql(name, variables)
                self.assertEqual((reply.status, reply.error_class), (None, "transient"))
                data = self.read()
                self.assertTrue(applied(data), name)
                self.assertEqual(data["api_500_after"][f"POST graphql {name}"], 0)      # una volta sola
        again = self.gql("AddDraft", {"projectId": project["id"], "title": "seconda", "body": "b"})
        self.assertIsNone(again.error_class)

    def test_rate_limit_and_flaky_on_one_operation(self):
        project = self.project()
        self.update(api_rate_limit={"POST graphql AddDraft": {"status": 200, "remaining": "0"}})
        self.assertIsNone(self.gql("Viewer", {}).error_class)
        self.assertEqual(self.gql("AddDraft", {"projectId": project["id"], "title": "b"}).error_class, "rate_limit")
        self.assertEqual(self.read()["projects"][0]["items"], [])
        # `api_flaky` per operazione: prima della scrittura, niente applicato
        self.update(api_rate_limit={}, api_flaky={"POST graphql AddDraft": ["gh: Server Error (HTTP 502)"]})
        self.assertIsNone(self.gql("Viewer", {}).error_class)
        self.assertEqual(self.gql("AddDraft", {"projectId": project["id"], "title": "b"}).error_class, "transient")
        self.assertEqual(self.read()["projects"][0]["items"], [])
        self.assertIsNone(self.gql("AddDraft", {"projectId": project["id"], "title": "b"}).error_class)
        # la chiave per operazione vince su quella generica, che resta per ogni documento
        self.update(api_flaky={}, api_500_after={"POST graphql": 1, "POST graphql Viewer": 0})
        self.assertIsNone(self.gql("Viewer", {}).error_class)
        self.assertEqual(self.gql("FindProject", {"query": "x", "after": None}).error_class, "transient")

    def test_dash_x_attached(self):
        r = self.gh("api", "-XPOST", "--include", f"{REPO}/issues", body={"title": "t", "body": "b"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(self.read()["open_issues"]), 1)

    def test_board_viewer_differs_from_agent(self):
        self.update(board_viewer={"id": "U_bacheca", "login": "bacheca"})
        board = self.gql("Viewer", {}).data["data"]["viewer"]
        agent = self.gql("Viewer", {}, board=False).data["data"]["viewer"]
        self.assertEqual((board["login"], agent["login"]), ("bacheca", "prova"))
        self.assertEqual(self.gql("CreateProject", {"ownerId": "U_prova", "title": "x"}).error_class, "rejected")
        made = self.gql("CreateProject", {"ownerId": "U_bacheca", "title": "x"}).data["data"]["createProjectV2"]
        self.gql("AddDraft", {"projectId": made["projectV2"]["id"], "title": "b", "body": "c"})
        nodes = self.gql("ProjectItems", {"projectId": made["projectV2"]["id"], "after": None})
        self.assertEqual(nodes.data["data"]["node"]["items"]["nodes"][0]["content"]["creator"]["login"], "bacheca")
        self.assertEqual(self.issue()["user"]["login"], "prova")                  # la REST dell'agente


class C4bFormsTest(FakeGhC4Case):
    """I documenti nuovi delle bacheche (Task 4 di C4b) e le forme della sonda di C4b
    (`docs/verifiche/2026-11-30-c4b-sonda.md`): `Status` di S1, opzioni di S2, collegamento di S10, `AddItem` e
    `LinkRepo` di S6 e S10 con il solo `project`. Il token è quello scelto dall'utente: `project` e `repo`."""

    # C4b S1: le opzioni di `Status` di un Project nuovo, con colori e descrizioni
    S1_STATUS = [("Todo", "GREEN", "This item hasn't been started"),
                 ("In Progress", "YELLOW", "This is actively being worked on"),
                 ("Done", "PURPLE", "This has been completed")]

    def set(self, **extra):
        super().set(**{"board_scopes": "project, repo", **extra})

    def status(self, project):
        reply = self.gql("FieldOptions", {"projectId": project["id"], "name": "Status"})
        self.assertIsNone(reply.error_class, reply.errors)
        return reply.data["data"]["node"]["field"]

    def item_with_status(self, project, option_name):
        issue = self.issue()
        item = self.gql("AddItem", {"projectId": project["id"], "contentId": issue["node_id"]})
        item = item.data["data"]["addProjectV2ItemById"]["item"]["id"]
        field = self.status(project)
        option = next(o for o in field["options"] if o["name"] == option_name)
        done = self.gql("SetField", {"projectId": project["id"], "itemId": item, "fieldId": field["id"],
                                     "value": {"singleSelectOptionId": option["id"]}})
        self.assertIsNone(done.error_class, done.errors)
        return item, field

    def value_of(self, project, item):
        nodes = self.gql("BoardItems", {"projectId": project["id"], "after": None}).data["data"]["node"]["items"]
        node = next(n for n in nodes["nodes"] if n["id"] == item)
        return next((v.get("name") for v in node["fieldValues"]["nodes"]
                     if (v.get("field") or {}).get("name") == "Status"), None)

    def test_fakegh_default_status_like_probe(self):
        field = self.status(self.project())
        self.assertTrue(field["id"])
        self.assertEqual([(o["name"], o["color"], o["description"]) for o in field["options"]], self.S1_STATUS)
        self.assertTrue(all(o["id"] for o in field["options"]))
        # un campo che non c'è: l'errore a HTTP 200 di S1, come `FieldByName`
        missing = self.gql("FieldOptions", {"projectId": self.project("Altra")["id"], "name": "Fetta"})
        self.assertEqual((missing.status, missing.error_class), (200, "rejected"))
        self.assertEqual(missing.data["data"], {"node": {"field": None}})

    def test_fakegh_set_options_keeps_values_with_ids(self):
        project = self.project()
        item, field = self.item_with_status(project, "In Progress")
        options = [{"id": o["id"], "name": {"Todo": "Da fare", "In Progress": "In corso", "Done": "Fatto"}[o["name"]],
                    "color": o["color"], "description": o["description"]} for o in field["options"]]
        options.append({"name": "Aspetta te", "color": "RED", "description": ""})
        reply = self.gql("SetOptions", {"fieldId": field["id"], "options": options})
        self.assertIsNone(reply.error_class, reply.errors)
        out = reply.data["data"]["updateProjectV2Field"]["projectV2Field"]
        self.assertEqual(out["id"], field["id"])
        self.assertEqual([o["name"] for o in out["options"]], ["Da fare", "In corso", "Fatto", "Aspetta te"])
        self.assertEqual([o["id"] for o in out["options"][:3]], [o["id"] for o in field["options"]])
        self.assertEqual(self.value_of(project, item), "In corso")            # C4b S2: con gli `id` il valore resta

    def test_fakegh_set_options_without_ids_loses_values(self):
        project = self.project()
        item, field = self.item_with_status(project, "Todo")
        options = [{k: o[k] for k in ("name", "color", "description")} for o in field["options"]]
        reply = self.gql("SetOptions", {"fieldId": field["id"], "options": options})
        self.assertIsNone(reply.error_class, reply.errors)                    # C4b S2: nessun errore...
        self.assertIsNone(self.value_of(project, item))                       # ...e il valore è perso
        new = self.status(project)
        self.assertEqual([o["name"] for o in new["options"]], ["Todo", "In Progress", "Done"])
        self.assertFalse({o["id"] for o in new["options"]} & {o["id"] for o in field["options"]})
        # un `id` che non è del campo si rifiuta, niente cambiato
        wrong = self.gql("SetOptions", {"fieldId": field["id"], "options": [{"id": "OPT_altro", "name": "x",
                                                                              "color": "GRAY", "description": ""}]})
        self.assertIsNotNone(wrong.error_class)
        self.assertEqual(self.status(project)["options"], new["options"])

    def test_fakegh_set_options_on_text_field_is_an_error(self):
        project = self.project()
        made = self.gql("CreateField", {"projectId": project["id"], "name": "Fase", "dataType": "TEXT"})
        field = made.data["data"]["createProjectV2Field"]["projectV2Field"]
        reply = self.gql("SetOptions", {"fieldId": field["id"], "options": [{"name": "x", "color": "GRAY",
                                                                             "description": ""}]})
        self.assertEqual(reply.status, 200)                                   # un errore GraphQL, non un crollo
        self.assertTrue(reply.errors)
        self.assertNotIn("options", self.read()["projects"][0]["fields"][1])

    def test_fakegh_link_repeat_ok(self):
        project = self.project()
        for _ in range(2):                                                    # C4b S10: ripetuto, nessun errore
            reply = self.gql("LinkRepo", {"projectId": project["id"], "repositoryId": "R_prova"})
            self.assertIsNone(reply.error_class, reply.errors)
            self.assertEqual(reply.data["data"]["linkProjectV2ToRepository"]["repository"]["id"], "R_prova")
        self.assertEqual(self.read()["projects"][0]["links"], ["R_prova"])
        other = self.gql("LinkRepo", {"projectId": project["id"], "repositoryId": "R_altro"})
        self.assertEqual((other.error_class, other.errors[0]["type"]), ("rejected", "NOT_FOUND"))

    def test_fakegh_add_item_private_without_repo(self):
        """C4b S6, S10: con il solo `project` un repo privato (`private` scritto vero nei dati) non si vede, con
        `NOT_FOUND` a HTTP 200 e il messaggio visto; con `project` e `repo` sì. Senza `private` nei dati la regola
        non scatta (la lettura dei test di C4a, decisione D2)."""
        project = self.project()
        issue = self.issue()
        self.update(board_scopes="project", repository={"private": True})
        added = self.gql("AddItem", {"projectId": project["id"], "contentId": issue["node_id"]})
        self.assertEqual((added.status, added.error_class), (200, "rejected"))
        self.assertEqual(added.errors[0]["type"], "NOT_FOUND")
        self.assertEqual(added.errors[0]["message"],
                         f"Could not resolve to a node with the global id of '{issue['node_id']}'.")
        linked = self.gql("LinkRepo", {"projectId": project["id"], "repositoryId": "R_prova"})
        self.assertEqual((linked.status, linked.error_class, linked.errors[0]["type"]), (200, "rejected", "NOT_FOUND"))
        data = self.read()
        self.assertEqual((data["projects"][0]["items"], data["projects"][0]["links"]), ([], []))
        self.update(repository={})                                            # `private` non scritto: come in C4a
        self.assertIsNone(self.gql("AddItem", {"projectId": project["id"], "contentId": issue["node_id"]}).error_class)
        self.update(board_scopes="project, repo", repository={"private": True})
        self.assertIsNone(self.gql("LinkRepo", {"projectId": project["id"], "repositoryId": "R_prova"}).error_class)
        self.assertEqual(len(self.read()["projects"][0]["items"]), 1)

    def test_fakegh_repo_card(self):
        rows = [{"number": n, "id": n, "node_id": f"I_{n}", "state": "open", "assignees": []} for n in range(1, 13)]
        rows += [{"number": n, "id": n, "node_id": f"I_{n}", "state": "closed", "assignees": []}
                 for n in range(13, 31)]
        rows[0]["assignees"], rows[1]["assignees"] = ["Prova"], ["prova", "altro"]
        rows[2]["assignees"] = ["altro"]
        rows[12]["assignees"] = ["prova"]                                     # chiusa: non conta
        rows.append({"number": 31, "id": 31, "state": "open", "assignees": ["prova"], "pull_request": {"url": "u"}})
        self.update(open_issues=rows, repository={"default_branch_rollup": "SUCCESS", "owner": "prova"})
        reply = self.gql("RepoCard", {"owner": OWNER, "name": NAME, "login": "prova"}, board=False)
        self.assertIsNone(reply.error_class, reply.errors)
        out = reply.data["data"]
        repo = out["repository"]
        self.assertEqual((repo["id"], repo["open"]["totalCount"], repo["closed"]["totalCount"],
                          repo["assigned"]["totalCount"]), ("R_prova", 12, 18, 2))
        self.assertEqual(repo["defaultBranchRef"]["name"], "main")
        self.assertEqual(repo["defaultBranchRef"]["target"]["statusCheckRollup"], {"state": "SUCCESS"})
        self.assertEqual(repo["pullRequests"]["totalCount"], 1)
        self.assertEqual(out["rateLimit"], {"cost": 1})                      # C4b S16
        # S17: senza CI `statusCheckRollup` è nullo; S19: il proprietario senza maiuscole
        self.update(repository={"owner": "prova"})
        repo = self.gql("RepoCard", {"owner": "PROVA", "name": NAME, "login": "prova"}, board=False)
        self.assertIsNone(repo.data["data"]["repository"]["defaultBranchRef"]["target"]["statusCheckRollup"])
        # un altro proprietario, o un client senza `repo`: il repo non si risolve
        other = self.gql("RepoCard", {"owner": "altro", "name": NAME, "login": "prova"}, board=False)
        self.assertEqual((other.error_class, other.errors[0]["type"]), ("rejected", "NOT_FOUND"))
        self.update(agent_scopes="read:org")
        hidden = self.gql("RepoCard", {"owner": OWNER, "name": NAME, "login": "prova"}, board=False)
        self.assertEqual((hidden.error_class, hidden.data["data"]["repository"]), ("rejected", None))

    def test_fakegh_board_items_pages(self):
        project = self.project()
        parent, done, open_ = self.issue("padre"), self.issue("fatta"), self.issue("aperta")
        for child in (done, open_):
            self.rest("sub_issue_add", {"sub_issue_id": child["id"]}, number=parent["number"])
        self.rest_path("PATCH", f"{REPO}/issues/{done['number']}", {"state": "closed"})
        made = self.gql("AddItem", {"projectId": project["id"], "contentId": parent["node_id"]})
        item = made.data["data"]["addProjectV2ItemById"]["item"]["id"]
        text = self.gql("CreateField", {"projectId": project["id"], "name": "Fase", "dataType": "TEXT"})
        text = text.data["data"]["createProjectV2Field"]["projectV2Field"]
        number = self.gql("CreateField", {"projectId": project["id"], "name": "Blocchi", "dataType": "NUMBER"})
        number = number.data["data"]["createProjectV2Field"]["projectV2Field"]
        status = self.status(project)
        for field, value in ((text, {"text": "piano"}), (number, {"number": 2}),
                             (status, {"singleSelectOptionId": status["options"][1]["id"]})):
            self.gql("SetField", {"projectId": project["id"], "itemId": item, "fieldId": field["id"], "value": value})
        draft = self.gql("AddDraft", {"projectId": project["id"], "title": "flow", "body": "corpo"})
        draft = draft.data["data"]["addProjectV2DraftIssue"]["projectItem"]
        first = self.gql("BoardItems", {"projectId": project["id"], "after": None})
        self.assertIsNone(first.error_class, first.errors)
        nodes = first.data["data"]["node"]["items"]["nodes"]
        self.assertEqual([n["id"] for n in nodes], [item, draft["id"]])
        issue_node, draft_node = nodes
        self.assertEqual(issue_node["content"], {"id": parent["node_id"], "number": parent["number"], "state": "OPEN",
                                                 "subIssuesSummary": {"total": 2, "completed": 1}})
        values = {(v.get("field") or {}).get("name"): v for v in issue_node["fieldValues"]["nodes"]}
        self.assertEqual(values["Fase"]["text"], "piano")
        self.assertEqual(values["Blocchi"]["number"], 2)
        self.assertIsInstance(values["Blocchi"]["number"], float)            # `Float` di GitHub: `2.0`
        self.assertEqual((values["Status"]["name"], values["Status"]["optionId"]),
                         ("In Progress", status["options"][1]["id"]))
        self.assertEqual(values["Title"]["text"], "padre")                   # il campo incorporato (supposto)
        # i campi incorporati che il documento non chiede (il repository, gli assegnatari) arrivano come `{}`,
        # senza `field`: chi legge `v["field"]["name"]` si rompe qui come su GitHub vero
        self.assertEqual(issue_node["fieldValues"]["nodes"].count({}), 1)
        self.assertNotIn({}, draft_node["fieldValues"]["nodes"])
        self.rest("assignees_add", {"assignees": ["prova"]}, number=parent["number"])
        again = self.gql("BoardItems", {"projectId": project["id"], "after": None}).data["data"]["node"]["items"]
        self.assertEqual(again["nodes"][0]["fieldValues"]["nodes"].count({}), 2)
        self.assertEqual(draft_node["content"], {"id": draft["content"]["id"], "title": "flow", "body": "corpo",
                                                 "creator": {"login": "prova"}})
        # pagine di 100 con `after` e `pageInfo`
        data = self.read()
        data["projects"][0]["items"] += [{"id": f"PVTI_x{i}", "type": "DRAFT_ISSUE", "values": {},
                                          "draft": {"id": f"DI_x{i}", "title": "t", "body": "", "creator": "prova"}}
                                         for i in range(99)]
        self.data.write_text(json.dumps(data))
        page = self.gql("BoardItems", {"projectId": project["id"], "after": None}).data["data"]["node"]["items"]
        self.assertEqual((len(page["nodes"]), page["pageInfo"]["hasNextPage"]), (100, True))
        rest = self.gql("BoardItems", {"projectId": project["id"], "after": page["pageInfo"]["endCursor"]})
        rest = rest.data["data"]["node"]["items"]
        self.assertEqual(([n["id"] for n in rest["nodes"]], rest["pageInfo"]["hasNextPage"]), (["PVTI_x98"], False))
        # un Project cancellato o inesistente: `NOT_FOUND`
        gone = self.gql("BoardItems", {"projectId": "PVT_nessuno", "after": None})
        self.assertEqual((gone.error_class, gone.errors[0]["type"]), ("rejected", "NOT_FOUND"))


class SliceFormsTest(FakeGhC4Case):
    """Le forme delle fette di C5: la madre di una sotto-issue (`…/parent`, `parent_issue_url`), l'autore
    (`author_association`), la chiusura con `state_reason`, le letture del flusso (Task 9 e 10) e il merge con «Closes»
    (`tests.helpers.merge_pr_closing`). Mai più gentile di GitHub: 404 senza madre, chiusura solo sul ramo
    predefinito."""

    def link(self, parent, child):
        reply = self.rest("sub_issue_add", {"sub_issue_id": child["id"]}, number=parent["number"])
        self.assertEqual(reply.status, 201, reply.data)

    def parent(self, number):
        """`GET …/issues/{n}/parent` nella forma del gate (`ghcli.api` con `--include`, il `slug` vero)."""
        return ghcli.api(self.ts.state, self.tmp, f"{REPO}/issues/{number}/parent", include=True)

    def flow_issue(self, number):
        from tollgate_flow import gh as flowgh
        return flowgh.issue(self.ts.state, self.tmp, number)

    def flow_sub_issues(self, number, *, paginate=True):
        """La lista delle sotto-issue nella forma esatta del Task 10 (`gh.sub_issues`)."""
        args = ["api", *(["--paginate"] if paginate else []),
                f"repos/{{owner}}/{{repo}}/issues/{number}/sub_issues?per_page=100",
                "--jq", ".[] | {number, state, body, author: .user.login}"]
        return ghcli.run_json_lines(self.ts.state, self.tmp, args)

    def logged(self):
        return [json.loads(line)["argv"] for line in self.log.read_text().splitlines()]

    def test_parent_of_sub_issue(self):
        mother, child = self.issue("madre"), self.issue("figlia")
        self.link(mother, child)
        got = self.parent(child["number"])
        self.assertEqual((got.status, got.data["number"]), (200, mother["number"]))
        self.assertEqual(got.data["title"], "madre")
        self.assertIn(["api", "--include", f"{REPO}/issues/{child['number']}/parent"], self.logged())
        # anche dalla forma di `ghqueries` (`ghcli.rest`) e per le issue del gate in `issues`
        self.assertEqual(self.rest_path("GET", f"{REPO}/issues/{child['number']}/parent").data["number"],
                         mother["number"])
        self.update(issues={"7": {"number": 7, "title": "fetta", "state": "OPEN", "parent": 5},
                            "5": {"number": 5, "title": "lavoro", "state": "OPEN"}})
        got = self.parent(7)
        self.assertEqual((got.status, got.data["number"], got.data["title"]), (200, 5, "lavoro"))
        self.assertNotIn("parent", got.data)                    # `parent` è un dato del finto, non della REST
        # una madre in `issues` di una figlia creata dalle operazioni
        data = self.read()
        data["open_issues"][1]["parent"] = 5
        self.data.write_text(json.dumps(data))
        self.assertEqual(self.parent(child["number"]).data["number"], 5)

    def test_parent_of_plain_issue_is_404(self):
        plain = self.issue("sola")
        self.update(issues={"5": {"number": 5, "title": "lavoro", "state": "OPEN"}})
        for number in (plain["number"], 5, 999):
            with self.subTest(number=number):
                got = self.parent(number)
                self.assertEqual(got.status, 404)               # supposto: la pagina dà solo un 404 generico
        with self.assertRaises(ghcli.GhError) as caught:        # senza `--include` la forma non c'è (Task 9)
            ghcli.api(self.ts.state, self.tmp, f"{REPO}/issues/{plain['number']}/parent")
        self.assertIn("chiamata non prevista", str(caught.exception))
        # la sotto-issue tolta non ha più madre
        mother, child = self.issue("madre"), self.issue("figlia")
        self.link(mother, child)
        gone = self.gh("api", "--method", "DELETE", "--include", f"{REPO}/issues/{mother['number']}/sub_issue",
                       body={"sub_issue_id": child["id"]})
        self.assertEqual(gone.returncode, 0, gone.stderr)
        self.assertEqual(self.parent(child["number"]).status, 404)

    def test_issue_has_parent_issue_url(self):
        mother, child = self.issue("madre"), self.issue("figlia")
        self.link(mother, child)
        url = f"https://api.github.com/repos/{OWNER}/{NAME}/issues/{mother['number']}"
        self.assertEqual(self.rest("issue_get", number=child["number"]).data["parent_issue_url"], url)
        self.assertIsNone(self.rest("issue_get", number=mother["number"]).data["parent_issue_url"])
        flow = ghcli.run_json(self.ts.state, self.tmp, ["api", f"repos/{{owner}}/{{repo}}/issues/{child['number']}"])
        self.assertEqual(flow["parent_issue_url"], url)
        # le issue di `issues` (gate e flusso) con il dato `parent`
        self.update(issues={"7": {"number": 7, "state": "OPEN", "parent": 5}, "5": {"number": 5, "state": "OPEN"}})
        self.assertEqual(self.rest("issue_get", number=7).data["parent_issue_url"],
                         f"https://api.github.com/repos/{OWNER}/{NAME}/issues/5")
        self.assertIsNone(self.rest("issue_get", number=5).data["parent_issue_url"])
        self.assertNotIn("parent", self.rest("issue_get", number=7).data)

    def test_issue_author_association(self):
        mine = self.issue("mia")
        data = self.read()
        data["open_issues"].append({"number": 300, "id": 300, "node_id": "I_300", "title": "altrui", "body": "",
                                    "state": "open", "user": {"login": "altro"}, "assignees": []})
        self.data.write_text(json.dumps(data))
        self.assertEqual(self.rest("issue_get", number=mine["number"]).data["author_association"], "OWNER")
        self.assertEqual(self.rest("issue_get", number=300).data["author_association"], "NONE")
        self.assertEqual(self.flow_issue(mine["number"]).author_association, "OWNER")
        self.assertEqual(self.flow_issue(300).author_association, "NONE")
        # il proprietario è `repository.owner` se c'è (senza maiuscole, come i login), altrimenti il `viewer`
        self.update(repository={"owner": "ALTRO"})
        self.assertEqual(self.rest("issue_get", number=300).data["author_association"], "OWNER")
        self.assertEqual(self.rest("issue_get", number=mine["number"]).data["author_association"], "NONE")
        # le issue di `issues` lo dichiarano nei dati, come prima
        self.update(issues={"7": {"number": 7, "state": "OPEN", "author_association": "CONTRIBUTOR"}})
        self.assertEqual(self.flow_issue(7).author_association, "CONTRIBUTOR")

    def test_patch_state_reason(self):
        made = self.issue("da chiudere")
        path = f"{REPO}/issues/{made['number']}"
        self.assertIsNone(self.rest("issue_get", number=made["number"]).data["state_reason"])
        reply = self.rest_path("PATCH", path, {"state": "closed", "state_reason": "completed"})
        self.assertEqual((reply.status, reply.data["state"], reply.data["state_reason"]), (200, "closed", "completed"))
        got = self.rest("issue_get", number=made["number"]).data
        self.assertEqual((got["state"], got["state_reason"]), ("closed", "completed"))
        self.assertEqual(self.read()["open_issues"][0]["state_reason"], "completed")
        self.assertIn({"state": "closed", "state_reason": "completed"},
                      [json.loads(i) for line in self.log.read_text().splitlines()
                       for i in json.loads(line).get("inputs", [])])
        # un `state_reason` che GitHub non conosce: 422, niente scritto
        bad = self.rest_path("PATCH", path, {"state": "closed", "state_reason": "finita"})
        self.assertEqual((bad.status, bad.error_class), (422, "rejected"))
        self.assertEqual(self.read()["open_issues"][0]["state_reason"], "completed")
        # una PR non ha `state_reason`: la PATCH di `pulls/<n>` non lo conserva
        data = self.read()
        data["refs"] = {"tg/1": "a" * 40}
        self.data.write_text(json.dumps(data))
        pr = self.rest_path("POST", f"{REPO}/pulls", {"head": "tg/1", "base": "main", "title": "t", "body": ""}).data
        self.rest_path("PATCH", f"{REPO}/pulls/{pr['number']}", {"state": "closed", "state_reason": "completed"})
        row = next(r for r in self.read()["open_issues"] if r["number"] == pr["number"])
        self.assertEqual(row["state"], "closed")
        self.assertNotIn("state_reason", row)

    def test_flow_lists_sub_issues_paginated(self):
        mother = self.issue("madre")
        data = self.read()
        rows = [{"number": 500 + i, "id": 500 + i, "node_id": f"I_x{i}", "title": f"f{i}", "body": f"corpo {i}",
                 "state": "closed" if i == 0 else "open", "user": {"login": "altro" if i == 1 else "prova"},
                 "assignees": [], "parent": mother["number"]} for i in range(101)]
        data["open_issues"] += rows
        data["open_issues"][0]["sub_issues"] = [r["id"] for r in rows]
        self.data.write_text(json.dumps(data))
        got = self.flow_sub_issues(mother["number"])
        self.assertEqual(len(got), 101)                         # `--paginate`: tutte le pagine
        self.assertEqual(got[0], {"number": 500, "state": "closed", "body": "corpo 0", "author": "prova"})
        self.assertEqual(got[1]["author"], "altro")
        self.assertEqual(got[100]["number"], 600)
        self.assertEqual(len(self.flow_sub_issues(mother["number"], paginate=False)), 100)    # una pagina sola
        self.assertEqual(self.flow_sub_issues(500), [])         # nessuna sotto-issue
        self.assertIn(["api", "--paginate", f"repos/{{owner}}/{{repo}}/issues/{mother['number']}/sub_issues"
                       "?per_page=100", "--jq", ".[] | {number, state, body, author: .user.login}"], self.logged())
        with self.assertRaises(ghcli.GhError) as caught:        # una madre che non c'è: 404
            self.flow_sub_issues(999)
        self.assertIn("404", str(caught.exception))
        # un filtro diverso da quello del Task 10 non passa in silenzio
        r = self.gh("api", "--paginate", f"repos/{{owner}}/{{repo}}/issues/{mother['number']}/sub_issues?per_page=100",
                    "--jq", ".[] | .number")
        self.assertEqual(r.returncode, 1)

    def test_flow_sub_issues_refuse_mother_only_in_issues(self):
        """Le sotto-issue si leggono solo da `open_issues`: una madre solo in `issues` è un errore dei dati."""
        self.update(issues={"5": {"number": 5, "state": "OPEN"}})
        with self.assertRaises(ghcli.GhError) as caught:
            self.flow_sub_issues(5)
        self.assertIn("si leggono solo da open_issues", str(caught.exception))

    def test_parent_missing_mother_fails(self):
        """Un dato `parent` che punta a una madre assente dai dati è un errore dei dati, non un 404."""
        self.update(issues={"7": {"number": 7, "state": "OPEN", "parent": 5}})
        r = self.gh("api", "--include", f"{REPO}/issues/7/parent")
        self.assertEqual(r.returncode, 1)
        self.assertIn("fakegh: issue madre 5 assente dai dati", r.stderr)
        self.assertNotIn("HTTP/2.0", r.stdout)

    def test_flow_reads_queue_created_issue(self):
        made = self.issue("fetta 2", "tollgate: fetta 2/3 di #7")
        got = self.flow_issue(made["number"])
        self.assertEqual((got.number, got.title, got.body, got.state, got.author_association),
                         (made["number"], "fetta 2", "tollgate: fetta 2/3 di #7", "OPEN", "OWNER"))
        self.assertIn(["api", f"repos/{{owner}}/{{repo}}/issues/{made['number']}"], self.logged())
        # le issue di `issues` si leggono come prima, accanto a quelle create dalle operazioni
        self.update(issues={"7": {"number": 7, "title": "dal gate", "state": "CLOSED", "author_association": "OWNER"}})
        self.assertEqual(self.flow_issue(7).title, "dal gate")
        self.assertEqual(self.flow_issue(made["number"]).title, "fetta 2")
        with self.assertRaises(ghcli.GhError):                  # un'issue che non c'è resta un errore
            self.flow_issue(999)

    def test_merge_closes_issue_of_closes_line(self):
        from tests.helpers import merge_pr_closing
        made = self.issue("fetta 1")
        body = f"Lavoro.\n\nCloses #{made['number']}\n\n```\nCloses #7\n```\n"
        self.update(issues={"7": {"number": 7, "state": "OPEN"}, "8": {"number": 8, "state": "OPEN"}},
                    prs=[{"number": 3, "headRefName": "tg/7", "baseRefName": "main", "state": "OPEN",
                          "mergedAt": None, "body": body},
                         {"number": 4, "headRefName": "tg/8", "baseRefName": "rilascio", "state": "OPEN",
                          "mergedAt": None, "body": "Closes #8"}])
        self.assertEqual(merge_pr_closing(self.data, 3), made["number"])
        data = self.read()
        pr = data["prs"][0]
        self.assertEqual(pr["state"], "MERGED")
        self.assertTrue(pr["mergedAt"])
        row = data["open_issues"][0]
        self.assertEqual((row["state"], row["state_reason"]), ("closed", "completed"))
        self.assertEqual(data["issues"]["7"]["state"], "OPEN")          # nel recinto non conta
        self.assertEqual(self.flow_issue(made["number"]).state, "CLOSED")
        # una PR unita in un ramo che non è il predefinito: unita, ma l'issue resta aperta
        self.assertIsNone(merge_pr_closing(self.data, 4))
        data = self.read()
        self.assertEqual((data["prs"][1]["state"], data["issues"]["8"]["state"]), ("MERGED", "OPEN"))
        # il ramo predefinito viene dai dati come per `fakegh`; un'issue di `issues` si chiude in maiuscolo
        self.update(repository={"default_branch": "rilascio"},
                    prs=[{"number": 5, "headRefName": "tg/8", "baseRefName": "rilascio", "state": "OPEN",
                          "mergedAt": None, "body": "Prima.\ncloses #8"}])
        self.assertEqual(merge_pr_closing(self.data, 5), 8)
        self.assertEqual(self.read()["issues"]["8"]["state"], "CLOSED")
        with self.assertRaises(KeyError):                       # una PR che non c'è
            merge_pr_closing(self.data, 99)

    def test_merge_refuses_ambiguous_or_baseless_pr(self):
        """`merge_pr_closing` chiude una sola issue (D13): un corpo con più riferimenti di chiusura fuori dai recinti
        (GitHub li chiuderebbe tutti) o una PR senza base sono errori, prima di ogni scrittura."""
        from tests.helpers import merge_pr_closing
        self.update(issues={"7": {"number": 7, "state": "OPEN"}, "8": {"number": 8, "state": "OPEN"}})
        bodies = ("Closes #7\nCloses #8", "Closes #7\nVedi anche, fixes #8.", "Closes #7\nResolved #8",
                  "Closes #7 e closes #8")
        for body in bodies:
            with self.subTest(body=body):
                self.update(prs=[{"number": 3, "headRefName": "tg/7", "baseRefName": "main", "state": "OPEN",
                                  "mergedAt": None, "body": body}])
                with self.assertRaises(ValueError):
                    merge_pr_closing(self.data, 3)
                self.assertEqual(self.read()["prs"][0]["state"], "OPEN")
        self.update(prs=[{"number": 3, "headRefName": "tg/7", "state": "OPEN", "mergedAt": None,
                          "body": "Closes #7"}])
        with self.assertRaises(ValueError):
            merge_pr_closing(self.data, 3)
        data = self.read()
        self.assertEqual((data["prs"][0]["state"], data["issues"]["7"]["state"]), ("OPEN", "OPEN"))


class PageTest(unittest.TestCase):
    """`fakegh._page` importato: le regole di GitHub che i modelli di `ghqueries.REST` non raggiungono."""

    @classmethod
    def setUpClass(cls):
        import importlib.util
        spec = importlib.util.spec_from_file_location("fakegh_for_pages", FAKEGH)
        cls.fake = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.fake)

    def page(self, values, query):
        return self.fake._page(values, ["api", f"{REPO}/issues/1/comments{query}"])

    def test_page_rules(self):
        values = list(range(250))
        self.assertEqual(len(self.page(values, "")), 30)                        # senza `per_page`
        self.assertEqual(self.page(values, "?page=2")[0], 30)
        self.assertEqual(len(self.page(values, "?per_page=500")), 100)          # al più 100
        self.assertEqual(self.page(values, "?per_page=100&page=4"), [])         # oltre la fine
        exact = list(range(100))
        self.assertEqual([len(self.page(exact, f"?per_page=100&page={p}")) for p in (1, 2)], [100, 0])

    def test_default_branch_matches_helpers(self):
        from tests.helpers import FAKEGH_DEFAULT_BRANCH
        self.assertEqual(FAKEGH_DEFAULT_BRANCH, self.fake.DEFAULT_REPOSITORY["default_branch"])


class ClassifyFormsTest(FakeGhC4Case):
    def test_classify_matches_fakegh_forms(self):
        """Ogni guasto e ogni forma d'errore di `fakegh`, passati da `ghcli.call`, con la classe attesa."""
        project = self.project()
        parent, child = self.issue("padre"), self.issue("figlia")
        self.rest("sub_issue_add", {"sub_issue_id": child["id"]}, number=parent["number"])
        self.rest("blocked_by_add", {"issue_id": child["id"]}, number=parent["number"])
        draft = self.gql("AddDraft", {"projectId": project["id"], "title": "bozza", "body": "b"}) \
            .data["data"]["addProjectV2DraftIssue"]["projectItem"]
        status = self.gql("FieldByName", {"projectId": project["id"], "name": "Status"}).data["data"]["node"]["field"]
        base = self.read()
        sec = "You have exceeded a secondary rate limit"
        cases = [
            ("500 dopo la scrittura", {"api_500_after": {f"POST {REPO}/issues": 1}},
             lambda: self.rest("issue_create", {"title": "t", "body": "b"}), "transient"),
            ("rete assente", {"network_down": True}, lambda: self.gql("Viewer", {}), "transient"),
            ("limite 403 con retry-after", {"api_rate_limit": {f"GET {REPO}/issues/1": {"status": 403,
                                                                                         "retry_after": 30}}},
             lambda: self.rest("issue_get", number=1), "rate_limit"),
            ("limite 429", {"api_rate_limit": {f"POST {REPO}/issues": {"status": 429}}},
             lambda: self.rest("issue_create", {"title": "t", "body": "b"}), "rate_limit"),
            ("limite secondario 403", {"api_rate_limit": {f"POST {REPO}/issues": {"status": 403, "message": sec}}},
             lambda: self.rest("issue_create", {"title": "t", "body": "b"}), "rate_limit"),
            ("limite GraphQL a 200", {"api_rate_limit": {"POST graphql": {"status": 200, "remaining": "0"}}},
             lambda: self.gql("Viewer", {}), "rate_limit"),
            ("errore GraphQL NOT_FOUND", {"graphql_errors": {"Viewer": [{"type": "NOT_FOUND", "message": "m"}]}},
             lambda: self.gql("Viewer", {}), "rejected"),
            ("errore GraphQL che nomina il limite secondario", {"graphql_errors": {"Viewer": [{"message": sec}]}},
             lambda: self.gql("Viewer", {}), "rate_limit"),
            ("errore GraphQL senza type", {"graphql_errors": {"Viewer": [{"message": "m"}]}},
             lambda: self.gql("Viewer", {}), "transient"),
            ("scope mancante (pagine, S4)", {"board_scopes": "repo"},
             lambda: self.gql("FindProject", {"query": "x", "after": None}), "auth"),
            ("id inesistente (S7, S9)", {}, lambda: self.gql("UpdateDraft", {"draftIssueId": project["id"],
                                                                              "title": "x"}), "rejected"),
            ("campo assente (S1)", {}, lambda: self.gql("FieldByName", {"projectId": project["id"], "name": "X"}),
             "rejected"),
            ("input non valido (C4b S15)", {}, lambda: self.gql("SetField", {
                "projectId": project["id"], "itemId": draft["id"], "fieldId": status["id"], "value": {"text": "x"}}),
             "rejected"),
            ("variabile obbligatoria mancante", {}, lambda: self.gql("AddDraft", {"projectId": project["id"]}),
             "transient"),
            ("sotto-issue ripetuta (S11)", {}, lambda: self.rest("sub_issue_add", {"sub_issue_id": child["id"]},
                                                                  number=parent["number"]), "rejected"),
            ("dipendenza ripetuta (S12)", {}, lambda: self.rest("blocked_by_add", {"issue_id": child["id"]},
                                                                 number=parent["number"]), "rejected"),
            ("titolo vuoto", {}, lambda: self.rest("issue_create", {"title": "", "body": "b"}), "rejected"),
            ("REST del token delle bacheche su un repo privato", {},
             lambda: self.rest("issue_get", board=True, number=parent["number"]), "rejected"),
            ("riuscita", {}, lambda: self.rest("issue_get", number=parent["number"]), None),
        ]
        for what, extra, call, want in cases:
            with self.subTest(what=what):
                self.set(**{**base, **extra})
                self.assertEqual(call().error_class, want)


if __name__ == "__main__":
    unittest.main()
