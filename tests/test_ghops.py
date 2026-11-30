"""`tollgate_core.ghops`: le operazioni verso GitHub (C4a, Task 6), su `tests/fakegh.py`. Il rischio da chiudere: un
doppione dopo un 500 a corpo vuoto e l'adozione di un'issue, un commento o una bozza di un altro autore (decisione 15,
tabella «Le scritture verso GitHub»); poi il client giusto per ogni chiamata, i documenti solo da `ghqueries`, i titoli
solo nel file `--input`."""
import hashlib
import json
import os
import re
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import ROOT, TempState
from tollgate_core import ghcli, ghops, ghqueries

FAKEGH = ROOT / "tests" / "fakegh.py"
TOKEN = "PROVA-123"
OWNER, NAME = "prova", "flow"
REPO_KEY = f"github.com/{OWNER}/{NAME}"
REPO = f"repos/{OWNER}/{NAME}"
BOARD = "Bacheca"
BOARD_VIEWER = {"id": "U_bacheca", "login": "bacheca"}
_GQL_NAME = re.compile(r"\s*(?:query|mutation)\s+([A-Za-z0-9_]+)")
# S1: il messaggio visto per un campo che non c'è, copiato dal rapporto della sonda
S1_MESSAGE = "Could not resolve to a Unions::ProjectV2FieldConfiguration with the name Fetta"
TABLE = {"project": ("board", "check_first"), "field": ("board", "check_first"), "item": ("board", "safe"),
         "draft": ("board", "check_first"), "field_value": ("board", "safe"), "assignee": ("agent", "safe"),
         "issue": ("agent", "check_first"), "sub_issue": ("agent", "read_first"),
         "blocked_by": ("agent", "read_first"), "comment": ("agent", "check_first")}


def _row(number, **extra):
    return {"number": number, "id": 9000 + number, "node_id": f"I_{9000 + number}", "title": f"issue {number}",
            "body": "", "state": "open", "user": {"login": "prova"}, "assignees": [], "sub_issues": [],
            "blocked_by": [], "comments": [], **extra}


def _template_re(template):
    """Il modello di un percorso di `ghqueries.REST` come espressione, con il repo dei test."""
    out = ""
    for literal, hole in re.findall(r"([^{]*)(?:\{(\w+)\})?", template):
        out += re.escape(literal)
        if hole:
            out += {"owner": re.escape(OWNER), "name": re.escape(NAME)}.get(hole, r"\d+")
    return re.compile(out)


REST_RE = {name: (method, _template_re(template)) for name, (method, template) in ghqueries.REST.items()}


class GhOpsCase(unittest.TestCase):
    def setUp(self):
        self.ts = TempState()
        self.addCleanup(self.ts.cleanup)
        self.tmp = Path(tempfile.mkdtemp(prefix="tollgate-ghops-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.data, self.log = self.tmp / "data.json", self.tmp / "log.jsonl"
        env = mock.patch.dict(os.environ, {"TOLLGATE_GH": str(FAKEGH), "TOLLGATE_FAKEGH_DATA": str(self.data),
                                           "TOLLGATE_FAKEGH_LOG": str(self.log)})
        env.start()
        self.addCleanup(env.stop)
        for name in (*ghcli.TOKEN_ENV_DROP, ghcli.RETRY_DELAYS_ENV):
            os.environ.pop(name, None)
        self.sleeps = []
        sleep = mock.patch.object(ghops, "_sleep", self.sleeps.append)     # l'attesa tra le scritture non dorme
        sleep.start()
        self.addCleanup(sleep.stop)
        self.set()

    def set(self, **extra):
        data = {"viewer": {"id": "U_prova", "login": "prova"}, "board_token": TOKEN, "board_scopes": "project",
                "agent_scopes": "repo, read:org, gist", "open_issues": [_row(7), _row(8)], "projects": []}
        data.update(extra)
        self.data.write_text(json.dumps(data))

    def read(self):
        return json.loads(self.data.read_text())

    def update(self, **extra):
        self.data.write_text(json.dumps({**self.read(), **extra}))

    def clients(self, board=True):
        return ghops.Clients(self.ts.state, ghcli.Secret(TOKEN) if board else None, self.ts.dir / "tmp", 30, {})

    def target(self, kind, *, issue=7, ref_key=None, slot="x"):
        return ghops.Target(OWNER, NAME, REPO_KEY, issue, f"{kind}|{REPO_KEY}|{issue}|{slot}", ref_key)

    def run_op(self, kind, payload, cl=None, **target):
        return ghops.OPS[kind].run(cl or self.clients(), self.target(kind, **target), payload)

    def failed(self, kind, payload, cl=None, **target):
        with self.assertRaises(ghops.CallFailed) as caught:
            self.run_op(kind, payload, cl, **target)
        return caught.exception

    def calls(self):
        if not self.log.exists():
            return []
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def clear_log(self):
        self.log.unlink(missing_ok=True)

    def name(self, entry):
        """Il nome di `ghqueries` di una chiamata del registro (documento o percorso)."""
        argv = entry["argv"]
        if argv[-1] == "graphql":
            return _GQL_NAME.match(json.loads(entry["inputs"][0])["query"]).group(1)
        method = argv[argv.index("--method") + 1] if "--method" in argv else "GET"
        found = [n for n, (m, rx) in REST_RE.items() if m == method and rx.fullmatch(argv[-1])]
        self.assertEqual(len(found), 1, f"{method} {argv[-1]}")
        return found[0]

    def names(self):
        return [self.name(e) for e in self.calls()]

    def project(self):
        return next(p for p in self.read()["projects"] if p["title"] == BOARD)

    def add_draft_item(self, body, creator, title="Bozza", n=None):
        """Una scheda bozza scritta nei dati, con `creator` come autore."""
        data = self.read()
        project = next(p for p in data["projects"] if p["title"] == BOARD)
        n = n if n is not None else len(project["items"]) + 1
        item = {"id": f"PVTI_x{n}", "type": "DRAFT_ISSUE", "values": {},
                "draft": {"id": f"DI_x{n}", "title": title, "body": body, "creator": creator}}
        project["items"].append(item)
        self.data.write_text(json.dumps(data))
        return item


def _all_payloads():
    return [("project", {"title": BOARD}, {}),
            ("field", {"project": BOARD, "name": "Fetta", "data_type": "SINGLE_SELECT", "options": ["uno", "due"]},
             {}),
            ("item", {"project": BOARD, "issue": 7}, {}),
            ("draft", {"project": BOARD, "title": "Bozza", "body": "corpo"}, {}),
            ("field_value", {"project": BOARD, "target": "issue", "issue": 7, "field": "Fetta",
                             "value": {"option": "due"}}, {}),
            ("field_value", {"project": BOARD, "target": "draft", "field": "Status", "value": {"option": "Done"}},
             {"ref_key": f"draft|{REPO_KEY}|7|x"}),
            ("assignee", {"issue": 7, "on": "yes"}, {}),
            ("issue", {"title": "Titolo", "body": "Corpo", "slot": "s1"}, {}),
            ("sub_issue", {"parent": 7, "child": 8}, {}),
            ("blocked_by", {"issue": 7, "blocking": 8}, {}),
            ("comment", {"issue": 7, "body": "Commento", "slot": "c1"}, {})]


class TableTest(GhOpsCase):
    def run_all(self):
        cl = self.clients()
        for kind, payload, target in _all_payloads():
            with self.subTest(kind=kind):
                self.assertIsInstance(self.run_op(kind, payload, cl, **target), dict)

    def test_ops_cover_table(self):
        self.assertEqual(set(ghops.OPS), set(TABLE))
        for kind, (client, repeat) in TABLE.items():
            with self.subTest(kind=kind):
                self.assertEqual((ghops.OPS[kind].client, ghops.OPS[kind].repeat), (client, repeat))
                self.assertIn(ghops.OPS[kind].repeat, ("safe", "check_first", "read_first"))

    def test_ops_use_declared_client(self):
        # `board_scopes` di base (`project`, senza `repo`): una REST col token delle bacheche darebbe 404
        self.run_all()
        seen = set()
        for entry in self.calls():
            name = self.name(entry)
            with self.subTest(name=name):
                self.assertIn(ghqueries.CLIENT[name], (entry["auth"], "any"))
            seen.add(entry["auth"])
        self.assertEqual(seen, {"board", "agent"})

    def test_ops_use_only_ghqueries(self):
        self.run_all()
        documents = set(ghqueries.GRAPHQL.values())
        for entry in self.calls():
            argv = entry["argv"]
            if argv[-1] == "graphql":
                self.assertEqual(len(entry["inputs"]), 1)
                self.assertIn(json.loads(entry["inputs"][0])["query"], documents)
            else:
                self.name(entry)            # un solo modello di `ghqueries.REST`, con il suo metodo

    def test_titles_only_in_input_file(self):
        texts = {"title": "TITOLO-UNICO-1", "body": "CORPO-UNICO-2", "board": "BACHECA-UNICA-3",
                 "draft": "BOZZA-UNICA-4", "dbody": "CORPO-BOZZA-5", "comment": "COMMENTO-UNICO-6",
                 "field": "CAMPO-UNICO-7", "option": "OPZIONE-UNICA-8", "value": "VALORE-UNICO-9",
                 "select": "SCELTA-UNICA-10"}
        cl = self.clients()
        self.run_op("project", {"title": texts["board"]}, cl)
        self.run_op("field", {"project": texts["board"], "name": texts["field"], "data_type": "TEXT"}, cl)
        self.run_op("field", {"project": texts["board"], "name": texts["select"], "data_type": "SINGLE_SELECT",
                              "options": [texts["option"]]}, cl)
        self.run_op("field_value", {"project": texts["board"], "target": "issue", "issue": 7,
                                    "field": texts["field"], "value": {"text": texts["value"]}}, cl)
        self.run_op("field_value", {"project": texts["board"], "target": "issue", "issue": 7,
                                    "field": texts["select"], "value": {"option": texts["option"]}}, cl)
        self.run_op("draft", {"project": texts["board"], "title": texts["draft"], "body": texts["dbody"]}, cl)
        self.run_op("issue", {"title": texts["title"], "body": texts["body"], "slot": "s"}, cl)
        self.run_op("comment", {"issue": 7, "body": texts["comment"], "slot": "c"}, cl)
        calls = self.calls()
        for label, text in texts.items():
            with self.subTest(text=label):
                self.assertFalse(any(text in a for e in calls for a in e["argv"]), label)
                self.assertTrue(any(text in i for e in calls for i in e.get("inputs", [])), label)


class ClientTest(GhOpsCase):
    def test_call_failed_names_client(self):
        self.set(api_status={f"{REPO}/issues/7": {"status": 401, "message": "Bad credentials",
                                                  "body": {"message": "Bad credentials"}}})
        failed = self.failed("item", {"project": BOARD, "issue": 7})
        self.assertEqual((failed.error_class, failed.client, failed.status), ("auth", "agent", 401))
        self.assertEqual(self.read()["projects"], [])           # il node_id si legge prima di creare

    def test_board_op_without_token_is_auth_board(self):
        failed = self.failed("project", {"title": BOARD}, self.clients(board=False))
        self.assertEqual((failed.error_class, failed.client, failed.status), ("auth", "board", None))
        self.assertEqual(self.calls(), [])

    def test_errors_raise_call_failed(self):
        self.set(api_rate_limit={f"GET {REPO}/issues": {"status": 403, "retry_after": 120}})
        failed = self.failed("issue", {"title": "t", "body": "b", "slot": "s"})
        self.assertEqual((failed.error_class, failed.retry_after_s, failed.status, failed.client),
                         ("rate_limit", 120, 403, "agent"))
        recent = ghqueries.REST["issues_recent"][1].format(owner=OWNER, name=NAME)
        self.set(api_status={recent: {"status": 502, "message": "Server Error", "body": {"message": "Server Error"}}})
        failed = self.failed("issue", {"title": "t", "body": "b", "slot": "s"})
        self.assertEqual((failed.error_class, failed.status, failed.retry_after_s), ("transient", 502, None))
        self.set(network_down=True)
        failed = self.failed("issue", {"title": "t", "body": "b", "slot": "s"})
        self.assertEqual((failed.error_class, failed.status), ("transient", None))
        self.assertEqual(len(self.read()["open_issues"]), 2)               # nessuna creazione

    def test_viewer_and_repo_counts(self):
        self.update(board_viewer=BOARD_VIEWER)
        cl = self.clients()
        self.assertEqual(ghops.viewer(cl, "board"), ghops.Viewer("U_bacheca", "bacheca"))
        self.assertEqual(ghops.viewer(cl, "agent"), ghops.Viewer("U_prova", "prova"))
        ghops.viewer(cl, "board")
        self.assertEqual(self.names().count("Viewer"), 2)                   # una lettura per client (cache)
        self.update(open_issues=[_row(1), _row(2, state="closed"), _row(3, pull_request={"url": "u"})])
        self.assertEqual(ghops.repo_counts(cl, OWNER, NAME), ghops.Counts(1, 1))
        self.assertEqual(self.calls()[-1]["auth"], "agent")


class WriteGapTest(GhOpsCase):
    def test_write_gap_inside_op(self):
        clock = [100.0]

        def sleep(seconds):
            self.sleeps.append(seconds)
            clock[0] += seconds
        writes = []
        real = ghcli.graphql

        def spy(state, query, variables, **kw):
            if query.lstrip().startswith("mutation"):
                writes.append((_GQL_NAME.match(query).group(1), clock[0]))
            return real(state, query, variables, **kw)
        with mock.patch.object(ghops, "_clock", lambda: clock[0]), mock.patch.object(ghops, "_sleep", sleep), \
                mock.patch.object(ghcli, "graphql", spy):
            self.run_op("field", {"project": BOARD, "name": "Fetta", "data_type": "TEXT"})
        self.assertEqual([w[0] for w in writes], ["CreateProject", "CreateField"])
        self.assertGreaterEqual(writes[1][1] - writes[0][1], ghops.WRITE_GAP_S)
        self.assertEqual(self.sleeps, [ghops.WRITE_GAP_S])          # prima della prima scrittura nessuna attesa


class MarkerTest(GhOpsCase):
    def test_marker_has_no_names(self):
        key = f"issue|{REPO_KEY}|4321|Titolo segreto"
        made = ghops.marker("issue", key)
        self.assertEqual(made, "<!-- tollgate:issue:" + hashlib.sha256(key.encode()).hexdigest()[:16] + " -->")
        self.assertRegex(made, r"^<!-- tollgate:issue:[0-9a-f]{16} -->$")
        for name in (REPO_KEY, OWNER, NAME, "Titolo segreto", "Titolo"):
            self.assertNotIn(name, made)
        self.assertEqual(made, ghops.marker("issue", key))                        # stabile
        self.assertNotEqual(made, ghops.marker("comment", key))
        self.assertNotEqual(made, ghops.marker("issue", key + "x"))

    def test_marker_from_other_author_is_ignored(self):
        self.update(board_viewer=BOARD_VIEWER)
        # issue: il marcatore giusto, ma l'autore è il login del token delle bacheche, non dell'agente
        mark = ghops.marker("issue", self.target("issue").key)
        self.update(open_issues=[_row(7), _row(8), _row(50, body="x\n\n" + mark, user={"login": "bacheca"}),
                                 _row(51, body="x\n\n" + mark, user={"login": "altro"})])
        made = self.run_op("issue", {"title": "t", "body": "b", "slot": "x"})
        self.assertNotIn(made["number"], (50, 51))
        self.assertEqual(self.read()["open_issues"][-1]["user"]["login"], "prova")
        # commento: lo stesso
        mark = ghops.marker("comment", self.target("comment").key)
        data = self.read()
        data["open_issues"][0]["comments"] = [
            {"id": 5, "node_id": "IC_5", "author": {"login": "bacheca"}, "body": "x\n\n" + mark},
            {"id": 6, "node_id": "IC_6", "author": {"login": "altro"}, "body": "x\n\n" + mark}]
        self.data.write_text(json.dumps(data))
        made = self.run_op("comment", {"issue": 7, "body": "c", "slot": "x"})
        self.assertNotIn(made["id"], (5, 6))
        self.assertEqual(len(self.read()["open_issues"][0]["comments"]), 3)
        # bozza: l'autore è il login dell'agente, non del token delle bacheche che scrive
        self.run_op("project", {"title": BOARD})
        mark = ghops.marker("draft", self.target("draft").key)
        other = self.add_draft_item("corpo\n\n" + mark, "prova")
        made = self.run_op("draft", {"project": BOARD, "title": "Bozza", "body": "corpo"})
        self.assertNotIn(made["id"], (other["id"],))
        drafts = [i["draft"] for i in self.project()["items"]]
        self.assertEqual([d["creator"] for d in drafts], ["prova", "bacheca"])
        self.assertEqual(drafts[0]["title"], "Bozza")                 # quella dell'altro non è toccata


class CreateAfter500Test(GhOpsCase):
    """Una creazione applicata da GitHub e seguita da un 500 a corpo vuoto: la seconda esecuzione (lo svuotamento
    dopo, con un `Clients` nuovo) trova ciò che c'è e non crea un doppione (decisione 15)."""

    def twice(self, kind, payload, fault):
        self.update(api_500_after={fault: 1})
        failed = self.failed(kind, payload)
        self.assertEqual((failed.error_class, failed.status), ("transient", None))
        self.assertEqual(self.read()["api_500_after"][fault], 0)            # la creazione c'è stata
        return self.run_op(kind, payload)

    def test_project_after_500_does_not_duplicate(self):
        made = self.twice("project", {"title": BOARD}, "POST graphql CreateProject")
        self.assertEqual([p["title"] for p in self.read()["projects"]], [BOARD])
        self.assertEqual(made["id"], self.project()["id"])
        self.assertEqual(self.names().count("CreateProject"), 1)

    def test_field_after_500_does_not_duplicate(self):
        payload = {"project": BOARD, "name": "Fetta", "data_type": "SINGLE_SELECT", "options": ["uno", "due"]}
        made = self.twice("field", payload, "POST graphql CreateField")
        fields = [f for f in self.project()["fields"] if f["name"] == "Fetta"]
        self.assertEqual(len(fields), 1)
        self.assertEqual(made["id"], fields[0]["id"])
        self.assertEqual([(o["name"], o["color"], o["description"]) for o in fields[0]["options"]],
                         [("uno", "GRAY", ""), ("due", "GRAY", "")])
        self.assertEqual(len(self.read()["projects"]), 1)

    def test_draft_after_500_does_not_duplicate(self):
        made = self.twice("draft", {"project": BOARD, "title": "Bozza", "body": "corpo"}, "POST graphql AddDraft")
        items = self.project()["items"]
        self.assertEqual(len(items), 1)
        self.assertEqual(made["id"], items[0]["id"])
        mark = ghops.marker("draft", self.target("draft").key)
        self.assertEqual(items[0]["draft"]["body"], "corpo\n\n" + mark)

    def test_issue_after_500_does_not_duplicate(self):
        made = self.twice("issue", {"title": "Titolo", "body": "Corpo", "slot": "x"}, f"POST {REPO}/issues")
        rows = [r for r in self.read()["open_issues"] if r["title"] == "Titolo"]
        self.assertEqual(len(rows), 1)
        self.assertEqual((made["number"], made["id"], made["node_id"]), (rows[0]["number"], rows[0]["id"],
                                                                         rows[0]["node_id"]))
        self.assertTrue(rows[0]["body"].endswith(ghops.marker("issue", self.target("issue").key)))

    def test_issue_after_500_with_list_lag_is_the_declared_limit(self):
        # S22: la lista può non mostrare subito un'issue appena creata. Subito dopo il 500 una seconda esecuzione non
        # la vede e crea il doppione (limite dichiarato, decisione 15); in coda la copre la prima attesa di 60 s.
        payload = {"title": "Titolo", "body": "Corpo", "slot": "x"}
        self.update(list_lag=1, api_500_after={f"POST {REPO}/issues": 1})
        self.failed("issue", payload)
        self.update(list_lag=0)
        self.run_op("issue", payload)
        self.assertEqual(len([r for r in self.read()["open_issues"] if r["title"] == "Titolo"]), 2)
        # con la lista aggiornata, no
        self.set(list_lag=1, api_500_after={f"POST {REPO}/issues": 1})
        self.failed("issue", payload)
        data = self.read()
        for row in data["open_issues"]:
            row.pop("lag", None)                # la lista si è aggiornata
        data["list_lag"] = 0
        self.data.write_text(json.dumps(data))
        self.run_op("issue", payload)
        self.assertEqual(len([r for r in self.read()["open_issues"] if r["title"] == "Titolo"]), 1)

    def test_comment_after_500_does_not_duplicate(self):
        made = self.twice("comment", {"issue": 7, "body": "Commento", "slot": "x"}, f"POST {REPO}/issues/7/comments")
        comments = self.read()["open_issues"][0]["comments"]
        self.assertEqual(len(comments), 1)
        self.assertEqual(made["id"], comments[0]["id"])


class CheckFirstTest(GhOpsCase):
    def test_project_title_match_is_exact(self):
        # S5: la ricerca di GitHub è parziale e senza maiuscole; il confronto esatto resta nel client
        for title in ("Bacheca vecchia", "bacheca", "BACHECA"):
            self.run_op("project", {"title": title})
        self.clear_log()
        made = self.run_op("project", {"title": BOARD})
        self.assertEqual(self.names(), ["FindProject", "Viewer", "CreateProject"])
        self.assertEqual(made["id"], self.project()["id"])
        self.assertEqual(self.run_op("project", {"title": "bacheca"})["id"],
                         next(p["id"] for p in self.read()["projects"] if p["title"] == "bacheca"))

    def test_item_creates_missing_project(self):
        made = self.run_op("item", {"project": BOARD, "issue": 7})
        again = self.run_op("item", {"project": BOARD, "issue": 7})
        self.assertEqual([p["title"] for p in self.read()["projects"]], [BOARD])
        self.assertEqual(self.names().count("CreateProject"), 1)
        self.assertEqual(made, again)

    def test_item_repeat_safe(self):
        first = self.run_op("item", {"project": BOARD, "issue": 7})
        second = self.run_op("item", {"project": BOARD, "issue": 7})
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(self.names().count("AddItem"), 2)                      # nessun controllo prima
        self.assertEqual(len(self.project()["items"]), 1)

    def test_field_value_missing_field_is_transient(self):
        self.run_op("project", {"title": BOARD})
        failed = self.failed("field_value", {"project": BOARD, "target": "issue", "issue": 7, "field": "Fetta",
                                             "value": {"text": "x"}})
        self.assertEqual((failed.error_class, failed.client), ("transient", "board"))
        self.assertNotIn("CreateField", self.names())
        self.assertNotIn("SetField", self.names())

    def test_field_value_sets_each_kind(self):
        cl = self.clients()
        self.run_op("field", {"project": BOARD, "name": "Fetta", "data_type": "SINGLE_SELECT",
                              "options": ["uno", "due"]}, cl)
        self.run_op("field", {"project": BOARD, "name": "Nota", "data_type": "TEXT"}, cl)
        self.run_op("field", {"project": BOARD, "name": "Peso", "data_type": "NUMBER"}, cl)
        self.run_op("field", {"project": BOARD, "name": "Giorno", "data_type": "DATE"}, cl)
        for field, value in (("Fetta", {"option": "due"}), ("Nota", {"text": "t"}), ("Peso", {"number": 3}),
                             ("Giorno", {"date": "2026-11-28"})):
            self.run_op("field_value", {"project": BOARD, "target": "issue", "issue": 7, "field": field,
                                        "value": value}, cl)
        fields = {f["name"]: f for f in self.project()["fields"]}
        values = self.project()["items"][0]["values"]
        due = next(o["id"] for o in fields["Fetta"]["options"] if o["name"] == "due")
        self.assertEqual(values[fields["Fetta"]["id"]], {"singleSelectOptionId": due})
        self.assertEqual(values[fields["Nota"]["id"]], {"text": "t"})
        self.assertEqual(values[fields["Peso"]["id"]], {"number": 3})
        self.assertEqual(values[fields["Giorno"]["id"]], {"date": "2026-11-28"})
        failed = self.failed("field_value", {"project": BOARD, "target": "issue", "issue": 7, "field": "Fetta",
                                             "value": {"option": "tre"}}, cl)
        self.assertEqual(failed.error_class, "transient")           # l'opzione che manca: dipendenza (decisione 13)

    def test_field_value_on_draft_finds_card(self):
        self.update(board_viewer=BOARD_VIEWER)
        self.run_op("project", {"title": BOARD})
        ref_key = f"draft|{REPO_KEY}|7|{BOARD}"
        mark = ghops.marker("draft", ref_key)
        self.add_draft_item("altro\n\n" + mark, "prova")                  # stesso marcatore, altro autore
        card = self.add_draft_item("corpo\n\n" + mark, "bacheca")
        payload = {"project": BOARD, "target": "draft", "field": "Status", "value": {"option": "Done"}}
        made = self.run_op("field_value", payload, ref_key=ref_key)
        self.assertEqual(made["id"], card["id"])
        status = next(f for f in self.project()["fields"] if f["name"] == "Status")
        done = next(o["id"] for o in status["options"] if o["name"] == "Done")
        items = {i["id"]: i for i in self.project()["items"]}
        self.assertEqual(items[card["id"]]["values"], {status["id"]: {"singleSelectOptionId": done}})
        self.assertEqual([i["values"] for i in items.values() if i["id"] != card["id"]], [{}])
        failed = self.failed("field_value", payload)                                     # senza `ref_key`
        self.assertEqual((failed.error_class, failed.client), ("rejected", "board"))
        failed = self.failed("field_value", payload, ref_key=f"draft|{REPO_KEY}|7|altra")   # bozza non ancora creata
        self.assertEqual(failed.error_class, "transient")

    def test_draft_updates_title_and_body_with_draft_id(self):
        cl = self.clients()
        made = self.run_op("draft", {"project": BOARD, "title": "Bozza", "body": "corpo"}, cl)
        self.clear_log()
        same = self.run_op("draft", {"project": BOARD, "title": "Bozza", "body": "corpo"}, cl)
        self.assertEqual(same, made)
        self.assertNotIn("UpdateDraft", self.names())                     # uguale: nessuna scrittura
        changed = self.run_op("draft", {"project": BOARD, "title": "Nuovo", "body": "altro"}, cl)
        self.assertEqual(changed, made)
        update = [e for e in self.calls() if self.name(e) == "UpdateDraft"]
        self.assertEqual(len(update), 1)
        self.assertEqual(json.loads(update[0]["inputs"][0])["variables"]["draftIssueId"], made["draft_id"])  # S9
        draft = self.project()["items"][0]["draft"]
        mark = ghops.marker("draft", self.target("draft").key)
        self.assertEqual((draft["title"], draft["body"]), ("Nuovo", "altro\n\n" + mark))
        self.assertEqual(len(self.project()["items"]), 1)

    def test_draft_check_reads_all_pages(self):
        self.run_op("project", {"title": BOARD})
        for n in range(100):
            self.add_draft_item(f"bozza {n}", "prova", title=f"b{n}", n=n)
        mark = ghops.marker("draft", self.target("draft").key)
        card = self.add_draft_item("corpo\n\n" + mark, "prova", n=100)
        self.clear_log()
        made = self.run_op("draft", {"project": BOARD, "title": "Bozza", "body": "corpo"})
        self.assertEqual(made["id"], card["id"])
        self.assertEqual(self.names().count("ProjectItems"), 2)
        self.assertNotIn("AddDraft", self.names())
        self.assertNotIn("UpdateDraft", self.names())
        self.assertEqual(len(self.project()["items"]), 101)

    def test_comment_check_reads_all_pages(self):
        mark = ghops.marker("comment", self.target("comment").key)
        data = self.read()
        data["open_issues"][0]["comments"] = [
            {"id": 100 + n, "node_id": f"IC_{100 + n}", "author": {"login": "prova"},
             "body": "c" if n < 100 else "c\n\n" + mark} for n in range(101)]
        self.data.write_text(json.dumps(data))
        made = self.run_op("comment", {"issue": 7, "body": "c", "slot": "x"})
        self.assertEqual(made["id"], 200)
        self.assertEqual(self.names(), ["Viewer", "comments_list", "comments_list"])
        self.assertTrue(self.calls()[-1]["argv"][-1].endswith("page=2"))

    def test_issue_check_skips_pull_requests(self):
        mark = ghops.marker("issue", self.target("issue").key)
        self.update(open_issues=[_row(7), _row(60, body="x\n\n" + mark, pull_request={"url": "u"})])
        made = self.run_op("issue", {"title": "t", "body": "b", "slot": "x"})
        self.assertNotEqual(made["number"], 60)
        data = self.read()
        data["open_issues"][-1]["state"] = "closed"
        self.data.write_text(json.dumps(data))
        self.assertEqual(self.run_op("issue", {"title": "t", "body": "b", "slot": "x"})["number"],
                         made["number"])                                       # una chiusa si adotta


class ReadFirstTest(GhOpsCase):
    def test_sub_issue_read_first(self):
        self.update(open_issues=[_row(7, sub_issues=[9008]), _row(8, parent=7)])
        made = self.run_op("sub_issue", {"parent": 7, "child": 8})
        self.assertEqual(made, {"parent": 7, "child": 8, "id": 9008})
        self.assertNotIn("sub_issue_add", self.names())
        self.set()
        self.run_op("sub_issue", {"parent": 7, "child": 8})
        self.run_op("sub_issue", {"parent": 7, "child": 8})
        self.assertEqual(self.names().count("sub_issue_add"), 1)
        self.assertEqual(self.read()["open_issues"][0]["sub_issues"], [9008])

    def test_blocked_by_read_first(self):
        self.update(open_issues=[_row(7, blocked_by=[9008]), _row(8)])
        made = self.run_op("blocked_by", {"issue": 7, "blocking": 8})
        self.assertEqual(made, {"issue": 7, "blocking": 8, "id": 9008})
        self.assertNotIn("blocked_by_add", self.names())
        self.set()
        self.run_op("blocked_by", {"issue": 7, "blocking": 8})
        self.run_op("blocked_by", {"issue": 7, "blocking": 8})
        self.assertEqual(self.names().count("blocked_by_add"), 1)
        self.assertEqual(self.read()["open_issues"][0]["blocked_by"], [9008])

    def test_assign_ignored_is_rejected(self):
        self.update(assign_ignored=["prova"])
        failed = self.failed("assignee", {"issue": 7, "on": "yes"})
        self.assertEqual((failed.error_class, failed.client, failed.status), ("rejected", "agent", 201))

    def test_assignee_on_and_off(self):
        cl = self.clients()
        self.assertEqual(self.run_op("assignee", {"issue": 7, "on": "yes"}, cl), {"number": 7, "assigned": True})
        self.run_op("assignee", {"issue": 7, "on": "yes"}, cl)
        self.assertEqual(self.read()["open_issues"][0]["assignees"], ["prova"])
        self.assertEqual(self.run_op("assignee", {"issue": 7, "on": "no"}, cl), {"number": 7, "assigned": False})
        self.assertEqual(self.read()["open_issues"][0]["assignees"], [])

    def test_cache_avoids_second_lookup(self):
        self.run_op("field", {"project": BOARD, "name": "Nota", "data_type": "TEXT"})
        self.clear_log()
        cl = self.clients()
        for text in ("a", "b"):
            self.run_op("field_value", {"project": BOARD, "target": "issue", "issue": 7, "field": "Nota",
                                        "value": {"text": text}}, cl)
        names = self.names()
        self.assertEqual((names.count("FindProject"), names.count("FieldByName"), names.count("issue_get")),
                         (1, 1, 1))
        self.assertEqual(names.count("SetField"), 2)


class FieldAbsentTest(GhOpsCase):
    """S1: un campo che non c'è dà a HTTP 200 un errore col messaggio per quel nome; si riconosce prima del ramo
    generico degli errori, dal messaggio e dal campo nullo, mai dal `type` né dalla classe."""

    def reply(self, data, errors=(), error_class=None, status=200):
        body = {"data": data, **({"errors": list(errors)} if errors else {})}
        return ghcli.Reply(status, {}, body, list(errors), error_class, None)

    def test_field_absent_forms(self):
        typed = [{"type": "NOT_FOUND", "path": ["node", "field"], "message": S1_MESSAGE}]
        untyped = [{"message": S1_MESSAGE + "."}]
        self.assertTrue(ghops._field_absent(self.reply({"node": {"field": None}}, typed, "rejected"), "Fetta"))
        self.assertTrue(ghops._field_absent(self.reply({"node": {"field": None}}, untyped, "transient"), "Fetta"))
        self.assertTrue(ghops._field_absent(self.reply(None, untyped, "transient"), "Fetta"))  # `graphql_errors`
        self.assertTrue(ghops._field_absent(self.reply({"node": {"field": None}}), "Fetta"))
        field = {"id": "F", "name": "Fetta", "dataType": "TEXT"}
        self.assertFalse(ghops._field_absent(self.reply({"node": {"field": field}}), "Fetta"))
        node_missing = [{"type": "NOT_FOUND", "message": "Could not resolve to a node with the global id of 'x'"}]
        for reply in (self.reply({"node": None}, node_missing, "rejected"),
                      self.reply({"node": None}, untyped, "transient"),         # Project inesistente: errore
                      self.reply({"node": None}),
                      self.reply({"node": {"field": None}}, [{"message": S1_MESSAGE[:-5] + "Altro"}], "transient"),
                      self.reply({"node": {"field": None}}, untyped + [{"message": "x"}], "transient"),
                      self.reply(None, [], "transient", status=None),
                      self.reply({"node": {"field": None}}, untyped, "transient", status=None)):
            with self.subTest(errors=reply.errors, data=reply.data):
                with self.assertRaises(ghops.CallFailed) as caught:
                    ghops._field_absent(reply, "Fetta")
                self.assertEqual(caught.exception.client, "board")

    def test_field_absent_without_type_creates_field(self):
        self.run_op("project", {"title": BOARD})
        self.update(graphql_errors={"FieldByName": [{"message": S1_MESSAGE}]})      # senza `type`: `transient`
        made = self.run_op("field", {"project": BOARD, "name": "Fetta", "data_type": "TEXT"})
        fields = [f for f in self.project()["fields"] if f["name"] == "Fetta"]
        self.assertEqual([f["id"] for f in fields], [made["id"]])

    def test_field_on_missing_project_node_is_an_error(self):
        cl = self.clients()
        self.run_op("project", {"title": BOARD}, cl)
        data = self.read()
        data["projects"][0]["deleted"] = True           # cancellato dopo la lettura: `node` nullo, `NOT_FOUND`
        self.data.write_text(json.dumps(data))
        failed = self.failed("field", {"project": BOARD, "name": "Fetta", "data_type": "TEXT"}, cl)
        self.assertEqual((failed.error_class, failed.client), ("rejected", "board"))
        self.assertNotIn("CreateField", self.names())


class FixRound1Test(GhOpsCase):
    """Giro di correzione 1 della revisione del Task 6: lo stato HTTP nei fallimenti decisi dopo una risposta di
    GitHub (I-1) e i minori M-1..M-7."""

    def text_field(self, name="Nota", data_type="TEXT", options=None):
        payload = {"project": BOARD, "name": name, "data_type": data_type}
        if options is not None:
            payload["options"] = options
        return self.run_op("field", payload)

    # I-1
    def test_missing_dependencies_carry_the_read_status(self):
        self.run_op("project", {"title": BOARD})
        failed = self.failed("field_value", {"project": BOARD, "target": "issue", "issue": 7, "field": "Fetta",
                                             "value": {"text": "x"}})
        self.assertEqual((failed.error_class, failed.status), ("transient", 200))          # campo assente
        self.text_field("Fetta", "SINGLE_SELECT", ["uno"])
        failed = self.failed("field_value", {"project": BOARD, "target": "issue", "issue": 7, "field": "Fetta",
                                             "value": {"option": "tre"}})
        self.assertEqual((failed.error_class, failed.status), ("transient", 200))          # opzione assente
        failed = self.failed("field_value", {"project": BOARD, "target": "draft", "field": "Fetta",
                                             "value": {"option": "uno"}}, ref_key=f"draft|{REPO_KEY}|7|altra")
        self.assertEqual((failed.error_class, failed.status), ("transient", 200))          # bozza assente

    def test_refusals_without_a_call_have_no_status(self):
        self.text_field()
        self.clear_log()
        for payload, target in (
                ({"project": BOARD, "target": "issue", "issue": 7, "field": "Nota", "value": {"a": 1, "b": 2}}, {}),
                ({"project": BOARD, "target": "issue", "issue": 7, "field": "Nota", "value": "x"}, {}),
                ({"project": BOARD, "target": "draft", "field": "Nota", "value": {"text": "x"}}, {})):
            with self.subTest(payload=payload):
                failed = self.failed("field_value", payload, **target)
                self.assertEqual((failed.error_class, failed.status, failed.client), ("rejected", None, "board"))
        self.assertEqual(self.calls(), [])

    # M-1
    def test_field_value_checks_before_add_item(self):
        self.run_op("project", {"title": BOARD})
        self.clear_log()
        self.failed("field_value", {"project": BOARD, "target": "issue", "issue": 7, "field": "Fetta",
                                    "value": {"text": "x"}})
        self.assertNotIn("AddItem", self.names())
        self.assertEqual(self.project()["items"], [])                  # l'issue non entra nella bacheca
        self.text_field("Fetta", "SINGLE_SELECT", ["uno"])
        self.clear_log()
        self.failed("field_value", {"project": BOARD, "target": "issue", "issue": 7, "field": "Fetta",
                                    "value": {"option": "tre"}})
        self.assertNotIn("AddItem", self.names())
        self.assertEqual(self.project()["items"], [])

    def test_field_value_adds_item_once_per_drain(self):
        self.text_field()
        self.clear_log()
        cl = self.clients()
        for text in ("a", "b"):
            self.run_op("field_value", {"project": BOARD, "target": "issue", "issue": 7, "field": "Nota",
                                        "value": {"text": text}}, cl)
        self.assertEqual(self.names().count("AddItem"), 1)
        self.assertEqual(self.names().count("SetField"), 2)

    # M-2
    def test_next_page_without_cursor_is_unexpected_shape(self):
        page = {"data": {"viewer": {"projectsV2": {"nodes": [], "pageInfo": {"hasNextPage": True,
                                                                             "endCursor": None}}}}}
        replies = []

        def fake(state, query, variables, **kw):
            replies.append(variables)
            return ghcli.Reply(200, {}, page, [], None, None)
        with mock.patch.object(ghcli, "graphql", fake):
            failed = self.failed("project", {"title": BOARD})
        self.assertEqual((failed.error_class, failed.status, failed.client), ("transient", 200, "board"))
        self.assertEqual(len(replies), 1)

    def test_too_many_pages_carries_status(self):
        data = self.read()
        data["open_issues"][0]["comments"] = [{"id": 100 + n, "node_id": f"IC_{100 + n}",
                                               "author": {"login": "prova"}, "body": "c"} for n in range(250)]
        self.data.write_text(json.dumps(data))
        with mock.patch.object(ghops, "MAX_PAGES", 2):
            failed = self.failed("comment", {"issue": 7, "body": "c", "slot": "x"})
            self.assertEqual((failed.error_class, failed.status, failed.client), ("transient", 200, "agent"))
            self.run_op("project", {"title": BOARD})
            for n in range(250):
                self.add_draft_item(f"b{n}", "prova", n=n)
            failed = self.failed("draft", {"project": BOARD, "title": "Bozza", "body": "corpo"})
            self.assertEqual((failed.error_class, failed.status, failed.client), ("transient", 200, "board"))
        self.assertNotIn("comment_create", self.names())
        self.assertNotIn("AddDraft", self.names())

    # M-3
    def test_field_name_ending_with_dot(self):
        typed = [{"type": "NOT_FOUND", "message": S1_MESSAGE + "."}]
        reply = ghcli.Reply(200, {}, {"data": {"node": {"field": None}}, "errors": typed}, typed, "rejected", None)
        self.assertTrue(ghops._field_absent(reply, "Fetta."))
        self.assertTrue(ghops._field_absent(reply, "Fetta"))
        made = self.text_field("Fetta.")
        self.assertEqual([f["id"] for f in self.project()["fields"] if f["name"] == "Fetta."], [made["id"]])

    # M-4
    def test_existing_field_of_another_type_is_rejected(self):
        self.text_field("Fetta", "TEXT")
        failed = self.failed("field", {"project": BOARD, "name": "Fetta", "data_type": "SINGLE_SELECT",
                                       "options": ["uno"]})
        self.assertEqual((failed.error_class, failed.status, failed.client), ("rejected", 200, "board"))
        self.text_field("Scelta", "SINGLE_SELECT", ["uno"])
        made = self.run_op("field", {"project": BOARD, "name": "Scelta", "data_type": "SINGLE_SELECT",
                                     "options": ["uno", "due"]})            # le opzioni sono di C4b
        self.assertEqual([f["id"] for f in self.project()["fields"] if f["name"] == "Scelta"], [made["id"]])

    # M-5
    def test_malformed_payloads_are_rejected(self):
        for kind, payload in (("assignee", {"issue": 7, "on": True}), ("assignee", {"issue": 7, "on": "forse"}),
                              ("field_value", {"project": BOARD, "target": "altro", "issue": 7, "field": "Nota",
                                               "value": {"text": "x"}}),
                              ("issue", {"title": "t", "slot": "s"}), ("project", {}),
                              ("field", {"project": BOARD, "name": "x"}), ("item", {"project": BOARD}),
                              ("draft", {"project": BOARD, "title": "t"}), ("sub_issue", {"parent": 7}),
                              ("blocked_by", {"blocking": 8}), ("comment", {"issue": 7, "slot": "c"}),
                              ("field_value", {"project": BOARD, "target": "issue", "field": "Nota",
                                               "value": {"text": "x"}})):
            with self.subTest(kind=kind, payload=payload):
                failed = self.failed(kind, payload)
                self.assertEqual((failed.error_class, failed.status, failed.client),
                                 ("rejected", None, ghops.OPS[kind].client))
        self.assertEqual(self.calls(), [])
        self.assertEqual(self.read()["open_issues"][0]["assignees"], [])

    # M-6
    def test_unexpected_ids_are_transient(self):
        options = {"options": ["uno", None, {"id": "O1", "name": "uno"}]}       # un'opzione che non è un dizionario
        self.assertEqual(ghops._field_value(options, "option", "uno", 200), {"singleSelectOptionId": "O1"})
        with self.assertRaises(ghops.CallFailed) as caught:
            ghops._field_value({"options": ["uno"]}, "option", "uno", 200)
        self.assertEqual((caught.exception.error_class, caught.exception.status), ("transient", 200))
        mark = ghops.marker("comment", self.target("comment").key)
        data = self.read()
        data["open_issues"][0]["comments"] = [{"id": "abc", "author": {"login": "prova"}, "body": "c\n\n" + mark}]
        self.data.write_text(json.dumps(data))
        failed = self.failed("comment", {"issue": 7, "body": "c", "slot": "x"})
        self.assertEqual((failed.error_class, failed.status), ("transient", 200))
        mark = ghops.marker("issue", self.target("issue").key)
        self.update(open_issues=[_row(7), _row(60, id="abc", body="x\n\n" + mark)])
        failed = self.failed("issue", {"title": "t", "body": "b", "slot": "x"})
        self.assertEqual((failed.error_class, failed.status), ("transient", 200))

    # M-7
    def test_write_gap_between_ops_and_after_failed_write(self):
        clock = [100.0]

        def sleep(seconds):
            self.sleeps.append(seconds)
            clock[0] += seconds
        cl = self.clients()
        with mock.patch.object(ghops, "_clock", lambda: clock[0]), mock.patch.object(ghops, "_sleep", sleep):
            self.run_op("project", {"title": BOARD}, cl)               # letture e una scrittura: nessuna attesa
            self.assertEqual(self.sleeps, [])
            self.run_op("comment", {"issue": 7, "body": "c", "slot": "x"}, cl)    # altra operazione, altro client
            self.assertEqual(self.sleeps, [ghops.WRITE_GAP_S])
            clock[0] += 0.4
            self.update(api_500_after={f"POST {REPO}/issues": 1})
            self.failed("issue", {"title": "t", "body": "b", "slot": "x"}, cl)
            self.assertEqual(len(self.sleeps), 2)
            self.assertAlmostEqual(self.sleeps[1], 0.6)
            self.run_op("assignee", {"issue": 7, "on": "yes"}, cl)       # dopo una scrittura fallita
            self.assertEqual(self.sleeps[2], ghops.WRITE_GAP_S)
            ghops.repo_counts(cl, OWNER, NAME)
            self.assertEqual(len(self.sleeps), 3)                        # nessuna attesa sulle letture

    def test_exactly_100_reads_second_page(self):
        data = self.read()
        data["open_issues"][0]["comments"] = [{"id": 100 + n, "node_id": f"IC_{100 + n}",
                                               "author": {"login": "prova"}, "body": "c"} for n in range(100)]
        self.data.write_text(json.dumps(data))
        self.run_op("comment", {"issue": 7, "body": "c", "slot": "x"})
        self.assertEqual(self.names(), ["Viewer", "comments_list", "comments_list", "comment_create"])
        self.run_op("project", {"title": BOARD})
        for n in range(100):
            self.add_draft_item(f"b{n}", "prova", n=n)
        self.clear_log()
        self.run_op("draft", {"project": BOARD, "title": "Bozza", "body": "corpo"})
        self.assertEqual(self.names(), ["FindProject", "Viewer", "ProjectItems", "AddDraft"])

    def test_graphql_error_branch_with_board(self):
        self.update(graphql_errors={"FindProject": [{"type": "NOT_FOUND", "message": "m"}]})
        failed = self.failed("project", {"title": BOARD})
        self.assertEqual((failed.error_class, failed.status, failed.client), ("rejected", 200, "board"))
        self.update(graphql_errors={"FindProject": [{"message": "m"}]})
        failed = self.failed("project", {"title": BOARD})
        self.assertEqual((failed.error_class, failed.status, failed.client), ("transient", 200, "board"))

    def test_agent_failing_inside_field_value(self):
        self.set(api_status={f"{REPO}/issues/7": {"status": 401, "message": "Bad credentials",
                                                  "body": {"message": "Bad credentials"}}})
        failed = self.failed("field_value", {"project": BOARD, "target": "issue", "issue": 7, "field": "Nota",
                                             "value": {"text": "x"}})
        self.assertEqual((failed.error_class, failed.client, failed.status), ("auth", "agent", 401))
        self.assertEqual(self.read()["projects"], [])

if __name__ == "__main__":
    unittest.main()
