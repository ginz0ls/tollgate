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
from dataclasses import replace
from pathlib import Path
from unittest import mock

from tests.helpers import ROOT, TempState
from tollgate_analysis import boardview
from tollgate_core import ghcli, ghops, ghqueries

FAKEGH = ROOT / "tests" / "fakegh.py"
TOKEN = "PROVA-123"
OWNER, NAME = "prova", "flow"
REPO_KEY = f"github.com/{OWNER}/{NAME}"
REPO = f"repos/{OWNER}/{NAME}"
BOARD = "Bacheca"
BOARD_VIEWER = {"id": "U_bacheca", "login": "bacheca"}
WORK_BOARD = boardview.project_title(NAME)          # la bacheca di progetto del repo dei test
MAIN = boardview.MAIN_TITLE
_GQL_NAME = re.compile(r"\s*(?:query|mutation)\s+([A-Za-z0-9_]+)")
# S1: il messaggio visto per un campo che non c'è, copiato dal rapporto della sonda
S1_MESSAGE = "Could not resolve to a Unions::ProjectV2FieldConfiguration with the name Fetta"
TABLE = {"project": ("board", "check_first"), "field": ("board", "check_first"), "item": ("board", "safe"),
         "draft": ("board", "check_first"), "field_value": ("board", "safe"), "assignee": ("agent", "safe"),
         "issue": ("agent", "check_first"), "sub_issue": ("agent", "read_first"),
         "blocked_by": ("agent", "read_first"), "comment": ("agent", "check_first"),
         "repo_card": ("board", "check_first"), "align": ("board", "safe"),
         "parent_close": ("agent", "read_first")}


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

    def target(self, kind, *, issue=7, ref_key=None, slot="x", last_error=None, owner=OWNER):
        key = f"github.com/{owner}/{NAME}"
        return ghops.Target(owner, NAME, key, issue, f"{kind}|{key}|{issue}|{slot}", ref_key, last_error)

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
            ("comment", {"issue": 7, "body": "Commento", "slot": "c1"}, {}),
            ("repo_card", {"main": boardview.MAIN_TITLE, "repo": NAME, "phase": "esecuzione",
                           "last": "2026-11-30 14:00", "tick": 5}, {"issue": None}),
            ("align", {"project": BOARD, "issue": 7, "status": "In corso", "machine": "0a1b2c3d", "tick": 3}, {}),
            # dopo `sub_issue` (8 sotto 7) e per ultima: chiude la madre 7 (`run_all` scrive 8 chiusa, di tollgate)
            ("parent_close", {"issue": 7, "child": 8, "n": 1}, {})]


class TableTest(GhOpsCase):
    def run_all(self):
        # la 8 chiusa e di tollgate: `parent_close` arriva fino al `PATCH` della madre (`issue_close`)
        self.update(open_issues=[_row(7), _row(8, state="closed", body=ghops.marker("issue", "fetta 1"))])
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
        # C4b: la scheda del repo (il titolo della bozza) e un campo creato dalla riparazione da sé
        texts["card"] = "REPO-UNICO-11"
        texts["heal"] = "VALORE-RIPARATO-12"
        self.run_op("repo_card", {"main": boardview.MAIN_TITLE, "repo": texts["card"], "phase": "esecuzione",
                                  "last": "2026-11-30 14:00", "tick": 5}, cl, issue=None)
        self.run_op("field_value", {"project": WORK_BOARD, "target": "issue", "issue": 7, "field": "Fase",
                                    "value": {"text": texts["heal"]}}, cl, last_error="transient")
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
        # Il login è quello del `Viewer` dell'agente, non del client delle bacheche (un altro account qui).
        self.update(board_viewer=BOARD_VIEWER, assignable=["prova", "bacheca"])
        cl = self.clients()
        self.assertEqual(self.run_op("assignee", {"issue": 7, "on": "yes"}, cl), {"number": 7, "assigned": True})
        self.run_op("assignee", {"issue": 7, "on": "yes"}, cl)             # c'è già: nessun `POST` in più
        self.assertEqual(self.read()["open_issues"][0]["assignees"], ["prova"])
        self.assertEqual(self.names().count("assignees_add"), 1)
        self.assertEqual([json.loads(e["inputs"][0]) for e in self.calls() if self.name(e) == "assignees_add"],
                         [{"assignees": ["prova"]}])
        # Decisione 21: il `no` toglie solo un'assegnazione di tollgate, quindi riceve il «prima» salvato.
        off = ghops.OPS["assignee"].run(cl, replace(self.target("assignee"), prepared={"was_present": False}),
                                        {"issue": 7, "on": "no"})
        self.assertEqual(off, {"number": 7, "assigned": False})
        self.assertEqual(self.read()["open_issues"][0]["assignees"], [])
        self.assertTrue(all(e["auth"] == "agent" for e in self.calls()))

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
                                               "value": {"text": "x"}}),
                              # minore 12 della revisione finale: anche il tipo di C5, senza n o senza la madre
                              ("parent_close", {"issue": 7, "child": 8}), ("parent_close", {"child": 8, "n": 2})):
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


# --- C4b: le bacheche (Task 5) --------------------------------------------------------------------------------------

# Le opzioni di `Status` di un Project nuovo, come le crea GitHub (C4b S1, le stesse di `fakegh`).
GITHUB_STATUS = (("Todo", "GREEN", "This item hasn't been started"),
                 ("In Progress", "YELLOW", "This is actively being worked on"),
                 ("Done", "PURPLE", "This has been completed"))


class BoardsCase(GhOpsCase):
    """Le bacheche di tollgate: la bacheca di progetto `<repo> · tollgate` e la principale «tollgate»."""

    def add_project(self, title, number, *, status=GITHUB_STATUS, fields=()):
        """Un Project scritto nei dati, con lo `Status` dato (nome, colore, descrizione) e altri campi."""
        data = self.read()
        n = len(data["projects"]) + 1
        options = [{"id": f"OPT_{number}_{i}", "name": name, "color": color, "description": desc}
                   for i, (name, color, desc) in enumerate(status)]
        project = {"id": f"PVT_{number}", "number": number, "title": title, "public": False, "deleted": False,
                   "fields": [{"id": f"PVTSSF_{number}", "name": "Status", "dataType": "SINGLE_SELECT",
                               "options": options}, *fields], "items": [], "links": [], "n": n}
        data["projects"].append(project)
        self.data.write_text(json.dumps(data))
        return project

    def board(self, title, number=None):
        return next(p for p in self.read()["projects"] if p["title"] == title and not p.get("deleted")
                    and (number is None or p["number"] == number))

    def field_of(self, project, name):
        return next(f for f in project["fields"] if f["name"] == name)

    def options(self, title=WORK_BOARD):
        return self.field_of(self.board(title), "Status")["options"]

    def set_value(self, title, item_id, field, value):
        """Il valore di un campo di un elemento, scritto nei dati (come l'avrebbe messo l'utente o tollgate)."""
        data = self.read()
        project = next(p for p in data["projects"] if p["title"] == title and not p.get("deleted"))
        field_id = next(f["id"] for f in project["fields"] if f["name"] == field)
        next(i for i in project["items"] if i["id"] == item_id).setdefault("values", {})[field_id] = value
        self.data.write_text(json.dumps(data))

    def add_issue_item(self, title, number, values=None):
        """L'issue `number` come elemento del Project, con i valori per nome di campo (testo, numero o opzione)."""
        data = self.read()
        project = next(p for p in data["projects"] if p["title"] == title and not p.get("deleted"))
        row = next(r for r in data["open_issues"] if r["number"] == number)
        item = {"id": f"PVTI_{project['number']}_{number}", "type": "ISSUE", "content": row["node_id"], "values": {}}
        for name, value in (values or {}).items():
            field = next(f for f in project["fields"] if f["name"] == name)
            if isinstance(value, str) and field["dataType"] == "SINGLE_SELECT":
                value = {"singleSelectOptionId": next(o["id"] for o in field["options"] if o["name"] == value)}
            elif isinstance(value, str):
                value = {"text": value}
            else:
                value = {"number": value}
            item["values"][field["id"]] = value
        project["items"].append(item)
        self.data.write_text(json.dumps(data))
        return item

    def value(self, title, item_id, field, number=None):
        project = self.board(title, number)
        f = self.field_of(project, field)
        raw = next(i for i in project["items"] if i["id"] == item_id)["values"].get(f["id"])
        if raw and "singleSelectOptionId" in raw:
            return next(o["name"] for o in f["options"] if o["id"] == raw["singleSelectOptionId"])
        return next(iter(raw.values())) if raw else None

    def fv(self, field, value, *, issue=7, project=WORK_BOARD):
        return {"project": project, "target": "issue", "issue": issue, "field": field, "value": value}

    def card(self, **extra):
        return {"main": MAIN, "repo": NAME, "phase": "esecuzione", "last": "2026-11-30 14:00", "tick": 5, **extra}

    def run_card(self, cl=None, **extra):
        return self.run_op("repo_card", self.card(**extra), cl, issue=None)

    def inputs(self, name):
        return [json.loads(e["inputs"][0])["variables"] for e in self.calls() if self.name(e) == name]

    def writes(self):
        """I nomi delle chiamate che scrivono (mutazioni e REST che non sono `GET`)."""
        out = []
        for e in self.calls():
            argv = e["argv"]
            if argv[-1] == "graphql":
                if json.loads(e["inputs"][0])["query"].lstrip().startswith("mutation"):
                    out.append(self.name(e))
            elif "--method" in argv and argv[argv.index("--method") + 1] != "GET":
                out.append(self.name(e))
        return out


class ProjectChoiceTest(BoardsCase):
    def test_duplicate_boards_pick_lowest(self):
        # 100 Project che il filtro parziale di GitHub dà per primi (S5), poi tre col titolo esatto: la scelta legge
        # tutte le pagine e prende il `number` più basso (decisione 7)
        for n in range(100):
            self.add_project(f"{WORK_BOARD} vecchia {n}", 200 + n)
        self.add_project(WORK_BOARD, 45)
        self.add_project(WORK_BOARD, 42)
        self.add_project(WORK_BOARD, 47)
        cl = self.clients()
        found = ghops.find_project(cl, WORK_BOARD)
        self.assertEqual(found, {"id": "PVT_42", "number": 42, "duplicates": 2})
        self.assertEqual(self.names().count("FindProject"), 2)
        self.assertEqual(ghops.find_or_create_project(self.clients(), WORK_BOARD)["id"], "PVT_42")
        self.assertNotIn("CreateProject", self.names())
        self.assertIsNone(ghops.find_project(self.clients(), "nessuna · tollgate"))
        self.assertNotIn("CreateProject", self.names())             # `find_project` non crea mai


class ColumnsTest(BoardsCase):
    def test_columns_keep_ids(self):
        project = self.add_project(WORK_BOARD, 41)
        old = {o["name"]: o for o in project["fields"][0]["options"]}
        self.add_issue_item(WORK_BOARD, 7, {"Status": "Todo"})
        self.add_issue_item(WORK_BOARD, 8, {"Status": "Done"})
        self.assertTrue(ghops.ensure_columns(self.clients(), {"id": "PVT_41"}))
        options = self.options()
        self.assertEqual([o["name"] for o in options], list(boardview.COLUMNS))
        by_name = {o["name"]: o for o in options}
        for ours, github in (("Da fare", "Todo"), ("In corso", "In Progress"), ("Fatto", "Done")):
            with self.subTest(column=ours):
                self.assertEqual((by_name[ours]["id"], by_name[ours]["color"]),
                                 (old[github]["id"], old[github]["color"]))
        self.assertEqual((by_name["In revisione"]["color"], by_name["Aspetta te"]["color"]), ("BLUE", "RED"))
        described = {c.name: c.description for c in boardview.COLUMN_OPTIONS}
        self.assertEqual({o["name"]: o["description"] for o in options}, described)
        # S2: con gli `id` i valori delle schede restano
        self.assertEqual(self.value(WORK_BOARD, "PVTI_41_7", "Status"), "Da fare")
        self.assertEqual(self.value(WORK_BOARD, "PVTI_41_8", "Status"), "Fatto")
        sent = self.inputs("SetOptions")[0]["options"]
        self.assertEqual([o.get("id") for o in sent], [old["Todo"]["id"], old["In Progress"]["id"], None, None,
                                                       old["Done"]["id"]])

    def test_columns_keep_user_options(self):
        self.add_project(WORK_BOARD, 41, status=(("Todo", "GREEN", "x"), ("Bloccato", "ORANGE", "mia colonna"),
                                                 ("In corso", "PINK", "già nostra"), ("Done", "PURPLE", "y")))
        self.add_issue_item(WORK_BOARD, 7, {"Status": "Bloccato"})
        self.assertTrue(ghops.ensure_columns(self.clients(), {"id": "PVT_41"}))
        options = self.options()
        self.assertEqual([o["name"] for o in options], [*boardview.COLUMNS, "Bloccato"])
        self.assertEqual(options[-1], {"id": "OPT_41_1", "name": "Bloccato", "color": "ORANGE",
                                       "description": "mia colonna"})
        self.assertEqual((options[1]["id"], options[1]["color"]), ("OPT_41_2", "PINK"))   # il colore dell'utente
        self.assertEqual(self.value(WORK_BOARD, "PVTI_41_7", "Status"), "Bloccato")

    def test_columns_idempotent(self):
        self.add_project(WORK_BOARD, 41)
        self.assertTrue(ghops.ensure_columns(self.clients(), {"id": "PVT_41"}))
        before = self.options()
        self.assertFalse(ghops.ensure_columns(self.clients(), {"id": "PVT_41"}))
        self.assertEqual(self.options(), before)
        self.assertEqual((self.names().count("FieldOptions"), self.names().count("SetOptions")), (2, 1))


class HealTest(BoardsCase):
    """La riparazione da sé di `set_field` (decisione 5, regole a, b, c), solo sui Project col titolo di tollgate."""

    def test_set_field_heals_deleted_board(self):
        cl = self.clients()
        self.run_op("field_value", self.fv("Fase", {"text": "piano"}), cl)
        data = self.read()
        data["projects"][0]["deleted"] = True                  # l'utente cancella la bacheca
        self.data.write_text(json.dumps(data))
        self.clear_log()
        cl = self.clients()                                     # lo svuotamento dopo
        self.run_op("field_value", self.fv("Status", {"option": "Aspetta te"}), cl)
        self.run_op("field_value", self.fv("Blocchi", {"number": 1}), cl)
        names = self.names()
        self.assertEqual([n for n in names if n in ("CreateProject", "LinkRepo", "SetOptions", "CreateField")],
                         ["CreateProject", "LinkRepo", "SetOptions", "CreateField"])     # una volta per bacheca
        project = self.board(WORK_BOARD)
        self.assertEqual(project["links"], ["R_prova"])
        self.assertEqual([o["name"] for o in self.options()], list(boardview.COLUMNS))
        self.assertEqual(self.field_of(project, "Blocchi")["dataType"], "NUMBER")
        item = project["items"][0]["id"]
        self.assertEqual((self.value(WORK_BOARD, item, "Status"), self.value(WORK_BOARD, item, "Blocchi")),
                         ("Aspetta te", 1))

    def test_link_retried_after_transient(self):
        self.add_project(WORK_BOARD, 41)
        cl = self.clients()
        self.run_op("field_value", self.fv("Fase", {"text": "piano"}), cl, last_error="transient")
        self.run_op("field_value", self.fv("Taglia", {"text": "medio"}), cl, last_error="transient")
        self.assertEqual((self.names().count("LinkRepo"), self.names().count("SetOptions")), (1, 1))
        self.assertEqual(self.board(WORK_BOARD)["links"], ["R_prova"])
        self.assertIn("RepoCounts", self.names())               # l'`id` del repo dal documento visto (S16)
        self.assertNotIn("RepoCard", self.names())
        self.clear_log()
        self.run_op("field_value", self.fv("Fase", {"text": "esecuzione"}))                 # senza `last_error`
        self.assertNotIn("LinkRepo", self.names())
        self.assertNotIn("FieldOptions", self.names())
        # ruling T5-M1: ogni fallimento prima (non solo `transient`) rifà il collegamento, una volta per svuotamento
        for error in ("rate_limit", "rejected", "auth"):
            with self.subTest(last_error=error):
                self.clear_log()
                cl = self.clients()
                self.run_op("field_value", self.fv("Fase", {"text": error}), cl, last_error=error)
                self.run_op("field_value", self.fv("Taglia", {"text": error}), cl, last_error=error)
                self.assertEqual(self.names().count("LinkRepo"), 1)
        self.assertEqual(ghops.OPS["field_value"].clients, ("board", "agent"))

    def test_set_field_heals_renamed_column(self):
        self.add_project(WORK_BOARD, 41)
        ghops.ensure_columns(self.clients(), {"id": "PVT_41"})
        data = self.read()
        status = data["projects"][0]["fields"][0]
        renamed = next(o for o in status["options"] if o["name"] == "Aspetta te")
        renamed["name"] = "Attesa"                              # l'utente rinomina la colonna
        self.data.write_text(json.dumps(data))
        self.clear_log()
        made = self.run_op("field_value", self.fv("Status", {"option": "Aspetta te"}))
        self.assertEqual(self.names().count("SetOptions"), 1)
        self.assertEqual(self.names().count("FieldByName"), 2)        # riletto una volta dopo le colonne
        self.assertEqual(self.value(WORK_BOARD, made["id"], "Status"), "Aspetta te")
        self.assertIn({"id": renamed["id"], "name": "Attesa", "color": renamed["color"],
                       "description": renamed["description"]}, self.options())
        # un'opzione che non è una colonna resta una dipendenza che manca, dopo un solo giro
        self.clear_log()
        failed = self.failed("field_value", self.fv("Status", {"option": "Boh"}))
        self.assertEqual(failed.error_class, "transient")
        self.assertEqual((self.names().count("FieldOptions"), self.names().count("SetOptions")), (1, 0))

    def test_set_field_heals_missing_field(self):
        self.add_project(WORK_BOARD, 41)
        cl = self.clients()
        for name, value in (("Blocchi", {"number": 2}), ("Fase", {"text": "piano"})):
            self.run_op("field_value", self.fv(name, value), cl)
        project = self.board(WORK_BOARD)
        self.assertEqual({n: self.field_of(project, n)["dataType"] for n in ("Blocchi", "Fase")},
                         {"Blocchi": "NUMBER", "Fase": "TEXT"})
        self.assertEqual(self.names().count("CreateField"), 2)
        self.assertNotIn("LinkRepo", self.names())                # Project già esistente, voce nuova
        failed = self.failed("field_value", self.fv("Altro", {"text": "x"}), cl)    # fuori da `WORK_FIELDS`
        self.assertEqual(failed.error_class, "transient")
        self.assertEqual(self.names().count("CreateField"), 2)

    def test_heal_only_by_title(self):
        other = boardview.project_title("altro")              # la bacheca di un altro repo
        for title in (BOARD, other):
            with self.subTest(title=title):
                self.set()
                self.add_project(title, 41)
                cl = self.clients()
                failed = self.failed("field_value", self.fv("Fase", {"text": "x"}, project=title), cl,
                                     last_error="transient")
                self.assertEqual(failed.error_class, "transient")
                failed = self.failed("field_value", self.fv("Status", {"option": "Aspetta te"}, project=title), cl,
                                     last_error="transient")
                self.assertEqual(failed.error_class, "transient")
                for name in ("CreateField", "LinkRepo", "FieldOptions", "SetOptions"):
                    self.assertNotIn(name, self.names())
                data = self.read()
                data["projects"][0]["deleted"] = True
                self.data.write_text(json.dumps(data))
                self.failed("field_value", self.fv("Fase", {"text": "x"}, project=title), self.clients(),
                            last_error="transient")
                self.assertIn("CreateProject", self.names())
                for name in ("CreateField", "LinkRepo", "FieldOptions", "SetOptions"):
                    self.assertNotIn(name, self.names())
                self.clear_log()

    def test_foreign_repo_rejected(self):
        self.add_project(WORK_BOARD, 41)
        for kind, payload in (("field_value", self.fv("Fase", {"text": "x"})),
                              ("field_value", self.fv("Status", {"option": "Aspetta te"})),
                              ("repo_card", self.card())):
            with self.subTest(kind=kind, field=payload.get("field")):
                with self.assertRaises(ghops.ForeignRepo) as caught:
                    self.run_op(kind, payload, issue=None if kind == "repo_card" else 7, owner="altro",
                                last_error="transient")
                self.assertIsInstance(caught.exception, ghops.CallFailed)
                self.assertEqual((caught.exception.error_class, caught.exception.status), ("rejected", None))
        self.assertEqual(self.writes(), [])
        self.assertEqual([n for n in self.names() if n != "Viewer"], [])          # nessuna chiamata dopo il Viewer
        # senza maiuscole: lo stesso account
        made = self.run_op("repo_card", self.card(), issue=None, owner="PROVA")
        self.assertEqual(made["written"], list(boardview.MAIN_FIELDS))
        # una bacheca che non è di tollgate non si controlla (decisione 18: solo le bacheche di tollgate)
        self.run_op("field", {"project": BOARD, "name": "Nota", "data_type": "TEXT"})
        self.run_op("field_value", self.fv("Nota", {"text": "x"}, project=BOARD), owner="altro")

    def test_new_ops_use_declared_clients(self):
        # `board_scopes` di base (`project`): ogni chiamata nuova col suo client (heal, colonne, scheda del repo)
        cl = self.clients()
        self.run_op("field_value", self.fv("Status", {"option": "In corso"}), cl, last_error="transient")
        self.run_card(cl)
        ghops.item_values(cl, ghops.find_project(cl, WORK_BOARD), self.board(WORK_BOARD)["items"][0]["id"])
        seen = set()
        for entry in self.calls():
            name = self.name(entry)
            seen.add(name)
            with self.subTest(name=name):
                self.assertIn(ghqueries.CLIENT[name], (entry["auth"], "any"))
        self.assertTrue({"FieldOptions", "SetOptions", "LinkRepo", "RepoCard", "BoardItems"} <= seen)
        self.assertEqual(ghops.OPS["repo_card"].clients, ("board", "agent"))


class HealSevereTest(HealTest):
    """I casi di `HealTest` con i dati severi del finto (M6): repo privato e il token della decisione 2 (`project` e
    `repo`), con cui `AddItem` e `LinkRepo` vedono il repo privato (C4b S6, S10)."""

    def set(self, **extra):
        repository = {"private": True, **(extra.pop("repository", None) or {})}
        super().set(**{"board_scopes": "project, repo", **extra, "repository": repository})

    def test_data_is_severe(self):
        self.assertEqual((self.read()["repository"]["private"], self.read()["board_scopes"]), (True, "project, repo"))


class ItemValuesTest(BoardsCase):
    def test_item_values_by_field_name(self):
        self.add_project(WORK_BOARD, 41, fields=({"id": "F_fase", "name": "Fase", "dataType": "TEXT"},
                                                 {"id": "F_blocchi", "name": "Blocchi", "dataType": "NUMBER"},
                                                 {"id": "F_giorno", "name": "Giorno", "dataType": "DATE"}))
        data = self.read()
        data["open_issues"][0]["assignees"] = ["prova"]       # un `{}` in più tra i valori
        self.data.write_text(json.dumps(data))
        item = self.add_issue_item(WORK_BOARD, 7, {"Status": "Done", "Fase": "piano", "Blocchi": 2})
        self.set_value(WORK_BOARD, item["id"], "Giorno", {"date": "2026-11-30"})
        values = ghops.item_values(self.clients(), {"id": "PVT_41"}, item["id"])
        self.assertEqual(values, {"Title": "issue 7", "Status": "Done", "Fase": "piano", "Blocchi": 2})
        self.assertEqual(ghops.item_values(self.clients(), {"id": "PVT_41"}, "PVTI_altro"), {})


class RepoCardTest(BoardsCase):
    """La scheda del repo sulla bacheca principale (decisioni 6, 7, 18)."""

    def card_item(self, number=None):
        project = self.board(MAIN, number)
        mark = ghops.marker("repo_card", self.target("repo_card", issue=None).key)
        return next(i for i in project["items"] if mark in i["draft"]["body"])

    def card_values(self, number=None):
        item = self.card_item(number)
        return {name: self.value(MAIN, item["id"], name) for name in boardview.MAIN_FIELDS}

    def test_repo_card_first_time_creates_board(self):
        made = self.run_card()
        project = self.board(MAIN)
        self.assertEqual({f["name"]: f["dataType"] for f in project["fields"] if f["name"] != "Status"},
                         dict(boardview.MAIN_FIELDS))
        item = self.card_item()
        mark = ghops.marker("repo_card", self.target("repo_card", issue=None).key)
        self.assertEqual((item["draft"]["title"], item["draft"]["body"]),
                         (NAME, f"https://github.com/{OWNER}/{NAME}\n\n{mark}"))
        self.assertEqual(made, {"id": item["id"], "written": list(boardview.MAIN_FIELDS), "duplicates": 0,
                                "duplicate_cards": 0})
        self.assertEqual(self.names().count("CreateField"), 6)
        # un Project «tollgate» già esistente si adotta e riceve solo i campi che mancano
        self.set()
        self.clear_log()
        self.add_project(MAIN, 41, fields=({"id": "F_ci", "name": "CI", "dataType": "TEXT"},
                                           {"id": "F_fase", "name": "Fase", "dataType": "TEXT"}))
        self.run_card()
        self.assertNotIn("CreateProject", self.names())
        self.assertEqual([v["name"] for v in self.inputs("CreateField")],
                         [n for n in boardview.MAIN_FIELDS if n not in ("CI", "Fase")])
        self.assertEqual(self.card_values()["CI"], "nessuna")

    def test_repo_card_values(self):
        rows = [_row(n) for n in range(1, 13)] + [_row(n, state="closed") for n in range(13, 31)]
        rows[0]["assignees"] = ["prova"]
        rows[1]["assignees"] = ["Prova", "altro"]
        rows[2]["assignees"] = ["altro"]
        rows[13]["assignees"] = ["prova"]                       # chiusa: non conta
        rows[6]["sub_issues"] = [9013, 9014, 9001, 9002, 9003]  # #7: 2 chiuse di 5
        rows[4]["sub_issues"] = [9015]                          # #5: stessa attività di #7, numero più basso
        rows[7]["sub_issues"] = [9016, 9017]                    # #8: attività più vecchia
        rows[14]["sub_issues"] = [9018]                         # #15: chiusa, attività più recente
        rows[8]["sub_issues"] = [9019]                          # #9: media, attività più recente
        rows.append(_row(31, pull_request={"url": "u"}, assignees=["prova"]))      # una PR non conta
        self.set(open_issues=rows, repository={"default_branch_rollup": "SUCCESS"})
        self.add_project(WORK_BOARD, 41, fields=({"id": "F_taglia", "name": "Taglia", "dataType": "TEXT"},
                                                 {"id": "F_ultima", "name": "Ultima attività", "dataType": "TEXT"}))
        for number, size, last in ((7, "grande", "2026-11-30 10:00"), (5, "grande", "2026-11-30 10:00"),
                                   (8, "grande", "2026-11-29 23:00"), (15, "grande", "2026-11-30 12:00"),
                                   (9, "medio", "2026-11-30 12:00")):
            self.add_issue_item(WORK_BOARD, number, {"Taglia": size, "Ultima attività": last})
        self.run_card()
        self.assertEqual(self.card_values(), {"Issue chiuse": "18/30 (60%)", "Fette": "2/5 (40%)",
                                              "Fase": "esecuzione", "Aspettano te": 2,
                                              "Ultima attività": "2026-11-30 14:00", "CI": "verde"})
        self.assertEqual(self.inputs("RepoCard")[0], {"owner": OWNER, "name": NAME, "login": "prova"})
        self.assertEqual([v["title"] for v in self.inputs("CreateProject")], [MAIN])    # solo la principale

    def test_repo_card_writes_only_changes(self):
        self.run_card()
        self.clear_log()
        made = self.run_card()
        self.assertEqual(made["written"], [])
        self.assertEqual(self.writes(), [])
        self.update(repository={"default_branch_rollup": "FAILURE"})
        self.clear_log()
        made = self.run_card(last="2026-11-30 14:30")
        self.assertEqual(made["written"], ["Ultima attività", "CI"])
        self.assertEqual(self.writes(), ["SetField", "SetField"])
        self.assertEqual(self.card_values()["CI"], "rossa")
        # nessun lavoro aperto: `Fase` vuota diventa `—`
        made = self.run_card(phase="", last="2026-11-30 15:00")
        self.assertEqual(made["written"], ["Fase", "Ultima attività"])
        self.assertEqual(self.card_values()["Fase"], boardview.NONE_LABEL)

    def test_repo_card_older_activity_does_not_overwrite(self):
        self.run_card(last="2026-11-30 15:00", phase="esecuzione")
        made = self.run_card(last="2026-11-30 14:00", phase="revisione")
        self.assertEqual(made["written"], [])
        self.assertEqual((self.card_values()["Fase"], self.card_values()["Ultima attività"]),
                         ("esecuzione", "2026-11-30 15:00"))
        # ruling T5-I1: la stessa ora non è più vecchia; si scrive solo ciò che cambia
        made = self.run_card(last="2026-11-30 15:00", phase="esecuzione")
        self.assertEqual(made["written"], [])
        made = self.run_card(last="2026-11-30 15:00", phase="revisione")             # fase cambiata nello stesso minuto
        self.assertEqual(made["written"], ["Fase"])
        made = self.run_card(last="2026-11-30 14:59", phase="piano")                 # più vecchia: niente
        self.assertEqual(made["written"], [])
        made = self.run_card(last="2026-11-30 16:00", phase="revisione")
        self.assertEqual(made["written"], ["Ultima attività"])
        self.assertEqual((self.card_values()["Fase"], self.card_values()["Ultima attività"]),
                         ("revisione", "2026-11-30 16:00"))
        # un valore sulla scheda che non è un'ora (scritto a mano) non ferma la scrittura
        self.set_value(MAIN, self.card_item()["id"], "Ultima attività", {"text": "ieri"})
        made = self.run_card(last="2026-11-30 13:00", phase="piano")
        self.assertEqual(made["written"], ["Fase", "Ultima attività"])

    def test_repo_card_without_project_board(self):
        self.add_project(f"{WORK_BOARD} vecchia", 41)        # trovato dalla ricerca parziale, titolo diverso
        made = self.run_card()
        self.assertIn("Fette", made["written"])
        self.assertEqual(self.card_values()["Fette"], boardview.NONE_LABEL)
        self.assertEqual(sorted(p["title"] for p in self.read()["projects"]), sorted([f"{WORK_BOARD} vecchia", MAIN]))
        self.assertEqual([v["title"] for v in self.inputs("CreateProject")], [MAIN])

    def test_repo_card_reports_duplicates(self):
        self.update(board_viewer=BOARD_VIEWER)
        self.add_project(MAIN, 50)
        self.add_project(MAIN, 44)
        mark = ghops.marker("repo_card", self.target("repo_card", issue=None).key)
        data = self.read()
        project = next(p for p in data["projects"] if p["number"] == 44)
        for n, creator in ((1, "bacheca"), (2, "bacheca"), (3, "prova")):     # l'ultima è di un altro autore
            project["items"].append({"id": f"PVTI_d{n}", "type": "DRAFT_ISSUE", "values": {},
                                     "draft": {"id": f"DI_d{n}", "title": NAME, "creator": creator,
                                               "body": f"https://github.com/{OWNER}/{NAME}\n\n{mark}"}})
        self.data.write_text(json.dumps(data))
        made = self.run_card()
        self.assertEqual((made["id"], made["duplicates"], made["duplicate_cards"]), ("PVTI_d1", 1, 1))
        self.assertNotIn("AddDraft", self.names())
        self.assertEqual(self.board(MAIN, 50)["fields"][1:], [])              # l'altro Project non si tocca
        self.assertEqual(self.value(MAIN, "PVTI_d1", "Fase", 44), "esecuzione")


MACHINE = "0a1b2c3d"


class AlignTest(BoardsCase):
    """L'allineamento di un lavoro (C4b, decisione 26): legge l'issue, la bacheca senza crearla e la scheda, e dà solo
    codici di `boardview.DIFFERENCE_CODES`."""

    def align(self, cl=None, **extra):
        payload = {"project": WORK_BOARD, "issue": 7, "status": "In corso", "machine": MACHINE, "tick": 3, **extra}
        return self.run_op("align", {k: v for k, v in payload.items() if v is not None}, cl)

    def work_board(self, number=41, card=True, **values):
        status = tuple((c.name, c.color, c.description) for c in boardview.COLUMN_OPTIONS)
        self.add_project(WORK_BOARD, number, status=status, fields=(
            {"id": f"F_macchina_{number}", "name": "Macchina", "dataType": "TEXT"},
            {"id": f"F_fase_{number}", "name": "Fase", "dataType": "TEXT"}))
        if card:
            return self.add_issue_item(WORK_BOARD, 7, {"Status": "In corso", "Macchina": MACHINE, **values})

    def test_align_codes(self):
        self.work_board()
        self.assertEqual(self.align(), {"differences": []})
        self.assertEqual(self.writes(), [])                     # l'allineamento non scrive mai
        cases = (
            # (dati, payload in più, codici)
            ({"move": "Aspetta te"}, {}, ["status_moved"]),
            ({"machine": "ffff0000"}, {}, ["other_machine"]),
            ({"machine": ""}, {}, []),                          # `Macchina` vuota non è una differenza
            # Un lavoro non rivendicato (D3) cede anche lui a una `Macchina` piena (rilievo I1 della revisione)...
            ({}, {"machine": None}, ["other_machine"]),
            ({"machine": ""}, {"machine": None}, []),           # ...ma non a una vuota
            ({}, {"status": None}, []),
            ({"closed": True}, {}, ["issue_closed"]),
            ({"no_card": True}, {}, ["card_missing"]),
            ({"no_board": True}, {}, ["board_missing"]),
            ({"duplicate": True}, {}, ["duplicate_board"]),
            ({"no_board": True, "closed": True}, {}, ["board_missing", "issue_closed"]),
            ({"move": "Fatto", "machine": "ffff0000"}, {}, ["status_moved", "other_machine"]),
        )
        for given, extra, codes in cases:
            with self.subTest(given=given, extra=extra):
                self.set()
                if given.get("closed"):
                    data = self.read()
                    data["open_issues"][0]["state"] = "closed"
                    self.data.write_text(json.dumps(data))
                if not given.get("no_board"):
                    # La bacheca 41, con la scheda salvo `no_card`; un doppione 42 dopo (vale il `number` più basso).
                    item = self.work_board(41, card=not given.get("no_card"), **(
                        {"Macchina": given["machine"]} if "machine" in given else {}))
                    if given.get("duplicate"):
                        self.work_board(42, card=False)
                    if item is not None and "move" in given:
                        self.set_value(WORK_BOARD, item["id"], "Status", {"singleSelectOptionId": next(
                            o["id"] for o in self.options() if o["name"] == given["move"])})
                self.clear_log()
                self.assertEqual(self.align(**extra), {"differences": codes})
                self.assertEqual(self.writes(), [])
                self.assertNotIn("CreateProject", self.names())
        # Senza bacheca nel payload (un lavoro senza scheda) si guarda solo l'issue.
        self.set()
        self.clear_log()
        self.assertEqual(self.run_op("align", {"issue": 7, "tick": 3}), {"differences": []})
        self.assertEqual(self.names(), ["Viewer", "issue_get"])
        # Controllo dell'account prima di ogni lettura (decisione 18).
        with self.assertRaises(ghops.ForeignRepo):
            self.run_op("align", {"issue": 7, "tick": 3}, owner="altro")

    def test_align_result_has_only_codes(self):
        """Il testo di GitHub (un valore di `Macchina`, il nome di una colonna dell'utente, il titolo dell'issue) non
        entra mai nel risultato: solo codici dell'elenco chiuso."""
        texts = ("TESTO-DI-GITHUB-1", "COLONNA-DI-GITHUB-2", "TITOLO-DI-GITHUB-3")
        status = (*((c.name, c.color, c.description) for c in boardview.COLUMN_OPTIONS),
                  (texts[1], "GRAY", ""))
        data = self.read()
        data["open_issues"][0]["title"] = texts[2]
        self.data.write_text(json.dumps(data))
        self.add_project(WORK_BOARD, 41, status=status, fields=(
            {"id": "F_macchina", "name": "Macchina", "dataType": "TEXT"},))
        self.add_issue_item(WORK_BOARD, 7, {"Status": texts[1], "Macchina": texts[0]})
        result = self.align()
        self.assertEqual(set(result), {"differences"})
        self.assertEqual(result["differences"], ["status_moved", "other_machine"])
        self.assertTrue(set(result["differences"]) <= set(boardview.DIFFERENCE_CODES))
        shown = json.dumps(result)
        self.assertEqual([t for t in texts if t in shown], [])


class DraftBodyTest(BoardsCase):
    def test_draft_body_normalized_compare(self):
        self.run_op("project", {"title": BOARD})
        mark = ghops.marker("draft", self.target("draft").key)
        self.add_draft_item("corpo\r\n\r\n" + mark + "\r\n ", "prova", title="Bozza")
        self.clear_log()
        self.run_op("draft", {"project": BOARD, "title": "Bozza", "body": "corpo"})
        self.assertNotIn("UpdateDraft", self.names())
        self.run_op("draft", {"project": BOARD, "title": "Bozza", "body": "corpo nuovo"})
        self.assertEqual(self.names().count("UpdateDraft"), 1)
        # la scheda del repo: lo stesso confronto
        self.run_card()
        data = self.read()
        item = next(i for p in data["projects"] if p["title"] == MAIN for i in p["items"])
        item["draft"]["body"] = item["draft"]["body"].replace("\n", "\r\n") + "\n"
        self.data.write_text(json.dumps(data))
        self.clear_log()
        self.run_card()
        self.assertEqual(self.writes(), [])



class ParentCloseTest(BoardsCase):
    """C5, decisione 8 (Review Focus 1): la madre si chiude solo quando tutte le n fette di tollgate sono chiuse; una
    sotto-issue senza marcatore o di un altro autore non conta, e la fetta unita ancora aperta è un guasto da
    riprovare, non un «incompleto»."""

    def slices(self, states, *, mother="open", others=()):
        """La madre 7 con una sotto-issue di tollgate per ogni stato (le 21, 22, …: marcatore e autore dell'agente) e
        le righe `others` in più sotto di lei, tutte in `open_issues`."""
        children = [_row(20 + k, state=state, parent=7, body=f"Fetta {k}.\n\n" + ghops.marker("issue", f"fetta {k}"))
                    for k, state in enumerate(states, 1)]
        extra = [{**row, "parent": 7} for row in others]
        self.update(open_issues=[_row(7, state=mother, sub_issues=[r["id"] for r in (*children, *extra)]),
                     *children, *extra])

    def close(self, child, n, **target):
        return self.run_op("parent_close", {"issue": 7, "child": child, "n": n}, **target)

    def mother(self):
        return next(r for r in self.read()["open_issues"] if r["number"] == 7)

    def test_close_parent_waits_for_all_n(self):
        self.slices(["closed", "closed", "open"])
        self.assertEqual(self.close(22, 3), {"closed": False, "reason": "incomplete", "found": 3, "open": 1})
        self.slices(["closed", "closed", "closed"])
        self.assertEqual(self.close(23, 4), {"closed": False, "reason": "incomplete", "found": 3, "open": 0})
        self.assertEqual(self.writes(), [])
        self.assertEqual(self.mother()["state"], "open")

    def test_close_parent_closes_when_all_closed(self):
        self.slices(["closed", "closed", "closed"])
        self.assertEqual(self.close(23, 3), {"closed": True, "reason": "closed", "found": 3, "open": 0})
        self.assertEqual(self.writes(), ["issue_close"])
        patch = next(e for e in self.calls() if self.name(e) == "issue_close")
        self.assertEqual(json.loads(patch["inputs"][0]), {"state": "closed", "state_reason": "completed"})
        self.assertEqual(patch["argv"][-1], f"{REPO}/issues/7")
        self.assertEqual((self.mother()["state"], self.mother()["state_reason"]), ("closed", "completed"))
        # ripetuta (un'altra fetta, o la stessa dopo un 500 a corpo vuoto): la madre è già chiusa, un solo `PATCH`
        self.assertEqual(self.close(22, 3)["reason"], "already")
        self.assertEqual(self.writes(), ["issue_close"])
        self.assertTrue(all(e["auth"] == "agent" for e in self.calls()))

    def test_close_parent_child_still_open_is_transient(self):
        # GitHub chiude l'issue di «Closes» qualche istante dopo il merge: la voce riprova, con lo stato della lettura
        self.slices(["closed", "closed", "open"])
        failed = self.failed("parent_close", {"issue": 7, "child": 23, "n": 3})
        self.assertEqual((failed.error_class, failed.status, failed.client), ("transient", 200, "agent"))
        self.assertEqual(self.writes(), [])

    def test_close_parent_ignores_foreign_and_unmarked(self):
        unmarked = _row(30, state="closed", body="Fetta 3.")
        foreign = _row(31, state="closed", user={"login": "altro"}, body=ghops.marker("issue", "fetta 3"))
        self.slices(["closed", "closed"], others=[unmarked, foreign])
        self.assertEqual(self.close(22, 3), {"closed": False, "reason": "incomplete", "found": 2, "open": 0})
        self.assertEqual(self.writes(), [])
        # e aperte non trattengono la madre: contano solo le fette di tollgate
        self.slices(["closed", "closed"], others=[{**unmarked, "state": "open"}, {**foreign, "state": "open"}])
        self.assertEqual(self.close(22, 2), {"closed": True, "reason": "closed", "found": 2, "open": 0})

    def test_close_parent_zero_n_needs_one_slice(self):
        # Minore 11 della revisione finale: con n = 0 (una voce guasta) la madre non si chiude senza nessuna fetta di
        # tollgate, anche se la sotto-issue unita c'è ed è chiusa (`max(n, 1)`).
        self.slices([], others=[_row(30, state="closed", body="Fetta fatta a mano.")])
        self.assertEqual(self.close(30, 0), {"closed": False, "reason": "incomplete", "found": 0, "open": 0})
        self.assertEqual(self.writes(), [])
        self.assertEqual(self.mother()["state"], "open")

    def test_close_parent_already_closed_noop(self):
        self.slices(["closed", "open"], mother="closed")
        self.assertEqual(self.close(21, 2), {"closed": False, "reason": "already", "found": 0, "open": 0})
        self.assertEqual(self.writes(), [])
        self.assertEqual([n for n in self.names() if n != "Viewer"], ["issue_get"])

    def test_close_parent_child_not_listed(self):
        self.slices(["closed", "closed"])
        self.update(open_issues=[*self.read()["open_issues"], _row(40, state="closed")])
        self.assertEqual(self.close(40, 2), {"closed": False, "reason": "not_child", "found": 2, "open": 0})
        self.assertEqual(self.writes(), [])

    def test_close_parent_reads_the_mother_every_time(self):
        # la madre si legge senza `cache`: chiusa a mano dopo una prima lettura nello stesso svuotamento
        self.slices(["closed", "open"])
        cl = self.clients()
        self.assertEqual(self.close(21, 2, cl=cl)["reason"], "incomplete")
        data = self.read()
        next(r for r in data["open_issues"] if r["number"] == 7)["state"] = "closed"
        self.data.write_text(json.dumps(data))
        self.assertEqual(self.close(21, 2, cl=cl)["reason"], "already")
        self.assertEqual(self.names().count("issue_get"), 2)

    def test_close_parent_reads_all_pages(self):
        self.slices(["closed"] * 101)
        self.assertEqual(self.close(121, 101), {"closed": True, "reason": "closed", "found": 101, "open": 0})
        self.assertEqual(self.names().count("sub_issues_list"), 2)


class SliceForeignRepoTest(BoardsCase):
    def test_slice_ops_refuse_foreign_repo(self):
        # C5, D4: le operazioni delle fette e i valori sulle bacheche di tollgate su un repo di un altro proprietario
        # si fermano prima di leggere l'issue, dopo il solo `Viewer` (decisione 18)
        self.add_project(WORK_BOARD, 41)
        self.add_project(MAIN, 42)
        for kind, payload in (("issue", {"title": "Fetta", "body": "Corpo", "slot": "fetta 1"}),
                              ("sub_issue", {"parent": 7, "child": 8}),
                              ("blocked_by", {"issue": 7, "blocking": 8}),
                              ("parent_close", {"issue": 7, "child": 8, "n": 2}),
                              ("field_value", self.fv("Status", {"option": "Da fare"})),
                              ("field_value", self.fv("Status", {"option": "Da fare"}, project=MAIN))):
            with self.subTest(kind=kind, project=payload.get("project")):
                self.clear_log()
                with self.assertRaises(ghops.ForeignRepo) as caught:
                    self.run_op(kind, payload, owner="altro")
                self.assertEqual((caught.exception.error_class, caught.exception.status), ("rejected", None))
                self.assertEqual(self.names(), ["Viewer"])
        # un Project qualunque non si controlla (decisione 18: solo le bacheche di tollgate)
        self.run_op("field", {"project": BOARD, "name": "Nota", "data_type": "TEXT"})
        self.run_op("field_value", self.fv("Nota", {"text": "x"}, project=BOARD), owner="altro")
        self.assertEqual(self.writes()[-1], "SetField")


if __name__ == "__main__":
    unittest.main()
