"""La sonda di C4a (`spikes/c4/probe.py`, decisione 24) a secco: il modo `controlla` su `tests/fakegh.py`, con uno
stato di test suo e il token `PROVA-123`, e i rifiuti di `esegui`, sempre **senza** `C4_PROBE_REAL=1`. Nessuna rete,
nessun `gh` vero: il `gh` «vero» dietro la guardia è il finto."""
import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import ROOT
from tollgate_core import ghqueries

PROBE = ROOT / "spikes" / "c4" / "probe.py"
FAKEGH = ROOT / "tests" / "fakegh.py"
GH_VARS = ("GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN", "GH_DEBUG", "GH_HOST")
TOKEN = "PROVA-123"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


probe = load("c4_probe", PROBE)
queries = probe.queries
ghguard = probe.ghguard
FACTS = {f"S{i}" for i in range(1, 23)}
# I documenti delle bacheche di C4b: mai visti da GitHub vero, la prima prova è di C6 (decisione 16 del piano di C4b).
# Ognuno copia un documento della sonda già visto; `spikes/c4/probe.py` non cambia e non li chiama.
UNPROBED_C4B = frozenset({"FieldOptions", "SetOptions", "LinkRepo", "RepoCard", "BoardItems"})


def clean_env(**extra):
    """L'ambiente del test senza le variabili di gh, di tollgate e della sonda (mai stampato)."""
    env = {k: v for k, v in os.environ.items()
           if k not in GH_VARS and not k.startswith(("TOLLGATE_", "C4_PROBE", "P4_", "C4_CREATED"))}
    env.update(extra)
    return env


@contextlib.contextmanager
def clean_process_env():
    """Come `clean_env`, ma per le chiamate nello stesso processo (ripristinato all'uscita)."""
    with mock.patch.dict(os.environ):
        for name in list(os.environ):
            if name in GH_VARS or name.startswith(("TOLLGATE_", "C4_PROBE", "P4_", "C4_CREATED")):
                del os.environ[name]
        yield


def read_jsonl(path):
    return [json.loads(x) for x in Path(path).read_text().splitlines()] if Path(path).exists() else []


def registered(created):
    """Id, numeri e login che il file dei creati registra (la stessa lettura della guardia)."""
    ids = set(created.get("ids") or [])
    if created.get("viewer"):
        ids.add(created["viewer"]["id"])
    if created.get("repo"):
        ids.add(created["repo"])
    ids |= {p["id"] for p in created.get("projects") or []}
    numbers = set()
    for row in (created.get("issues") or []) + (created.get("pulls") or []):
        ids |= {row["node_id"], str(row["id"])}
        numbers.add(row["number"])
    numbers |= {p["number"] for p in created.get("projects") or []}
    return ids, numbers


def call_name(entry):
    """Il nome di `C4_DOCUMENTS` o `C4_REST` di una riga del registro di `fakegh`."""
    argv = entry["argv"]
    if argv[:2] == ["auth", "status"]:
        return "auth_status"
    if argv[-1] == "graphql":
        query = json.loads(entry["inputs"][0])["query"]
        return next(n for n, d in queries.C4_DOCUMENTS.items() if d == query)
    method = argv[argv.index("--method") + 1] if "--method" in argv else "GET"
    for name, (m, template) in queries.C4_REST.items():
        pattern = re.escape(template)
        for key in ("owner", "name", "number", "page", "id", "branch"):
            pattern = pattern.replace(re.escape("{%s}" % key), r"[^/?]+")
        if m == method and re.fullmatch(pattern, argv[-1]):
            return name
    raise AssertionError(f"chiamata non riconosciuta: {argv[-1]}")


class ControllaTest(unittest.TestCase):
    """Una corsa di `probe.py controlla` come processo, senza variabili di tollgate e senza un token da nessuna parte."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="tollgate-c4-probe-test-"))
        cls.addClassCleanup(shutil.rmtree, cls.tmp, ignore_errors=True)
        home = cls.tmp / "home"
        home.mkdir()
        cls.work = cls.tmp / "cartella con spazi" / "controlla"
        cls.work.mkdir(parents=True)
        cls.proc = subprocess.run([sys.executable, "-B", str(PROBE), "controlla", str(cls.work)], capture_output=True,
                                 text=True, env=clean_env(HOME=str(home)), cwd=cls.tmp, timeout=600)
        cls.dir = cls.work / "sonda"
        cls.esiti = json.loads((cls.dir / "esiti.json").read_text()) if (cls.dir / "esiti.json").exists() else {}
        cls.created = json.loads((cls.dir / "creati.json").read_text()) if (cls.dir / "creati.json").exists() else {}
        cls.log = read_jsonl(cls.work / "fakegh.log")
        cls.data = json.loads((cls.work / "fakegh-data.json").read_text())
        cls.bozza = (cls.dir / "rapporto-bozza.md").read_text() if (cls.dir / "rapporto-bozza.md").exists() else ""

    def test_controlla_passes_on_fakegh(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stdout[-3000:] + self.proc.stderr[-3000:])
        facts = self.esiti["facts"]
        self.assertEqual(set(facts), FACTS)
        self.assertEqual({s.fact for s in probe.STEPS}, FACTS - {"S8"})
        self.assertEqual(len(probe.STEPS), 21)
        for step in probe.STEPS:
            self.assertEqual(facts[step.fact]["status"], "visto", (step.fact, facts[step.fact]))
        self.assertEqual(facts["S8"]["status"], "non provato in C4a")
        self.assertEqual(facts["S8"]["calls"], [])
        for fact in FACTS:
            self.assertIn(fact, self.proc.stdout)
        # ogni gh è passato dalla guardia con il profilo c4: una riga del registro della guardia per ogni chiamata
        wrapper = (self.dir / "bin" / "gh").read_text()
        self.assertIn("P4_PROFILE=c4", wrapper)
        self.assertIn("ghwrap.py", wrapper)
        self.assertEqual(stat.S_IMODE((self.dir / "bin" / "gh").stat().st_mode), 0o555)
        guarded = (self.dir / "comandi.log").read_text().splitlines()
        self.assertEqual(len(guarded), len(self.log))
        self.assertTrue(guarded and all(" gh " in line and "RIFIUTATO" not in line for line in guarded))
        self.assertEqual(len(self.log), len(self.esiti["calls"]))
        self.assertEqual(self.esiti["pulizia"]["status"], "riuscita", self.esiti["pulizia"])
        for name in ("comandi.log", "creati.json", "esiti.json", "rapporto-bozza.md"):
            self.assertEqual(stat.S_IMODE((self.dir / name).stat().st_mode), 0o600, name)

    def test_s1_absent_field_is_the_seen_error(self):
        # `fakegh` risponde come GitHub in S1 (errore a HTTP 200, non un campo nullo) e il passo lo legge «assente»
        seen = self.esiti["facts"]["S1"]["seen"]
        self.assertTrue(seen["custom_field_absent_before"])
        self.assertTrue(seen["custom_field_created"])

    def test_s15_uses_deleted_registered_id(self):
        seen = self.esiti["facts"]["S15"]["seen"]
        self.assertEqual(seen["deleted_id"]["status"], 200)
        self.assertEqual(seen["deleted_id"]["exit"], 1)
        self.assertTrue(seen["deleted_id"]["json_on_stdout"])
        self.assertTrue(seen["deleted_id"]["headers"])
        self.assertIn("NOT_FOUND", seen["deleted_id"]["types"])
        deleted = [p["id"] for p in self.created["projects"] if p["deleted"] and p["title"].endswith("-s15")]
        self.assertEqual(len(deleted), 1)
        asked = [json.loads(e["inputs"][0])["variables"].get("projectId") for e in self.log
                 if e["argv"][-1] == "graphql" and call_name(e) == "FieldByName"]
        self.assertIn(deleted[0], asked)
        self.assertIn(deleted[0], [p["id"] for p in self.data["projects"] if p.get("deleted")])

    def test_probe_uses_product_documents(self):
        self.assertEqual(probe.NOT_PROBED, frozenset({"issue_get", "assignees_remove", "comments_list",
                                                      "comment_create"}))
        called = {c["name"] for c in self.esiti["calls"] if c["fact"] in FACTS}
        product = set(ghqueries.GRAPHQL) | set(ghqueries.REST)
        self.assertEqual(product - called, set(probe.NOT_PROBED) | UNPROBED_C4B)
        self.assertFalse(called & set(probe.NOT_PROBED))
        self.assertLessEqual(called - {"auth_status"}, set(queries.C4_DOCUMENTS) | set(queries.C4_REST))
        documents = set(queries.C4_DOCUMENTS.values())
        sent = [json.loads(e["inputs"][0])["query"] for e in self.log if e["argv"][-1] == "graphql"]
        self.assertTrue(sent)
        for query in sent:
            self.assertIn(query, documents)
        for entry, call in zip(self.log, self.esiti["calls"]):
            self.assertEqual(call_name(entry), call["name"])

    def test_rapporto_uses_placeholders(self):
        self.assertTrue(self.bozza)
        ids, numbers = registered(self.created)
        for value in ids:
            self.assertNotIn(value, self.bozza)
        for number in numbers:
            self.assertIsNone(re.search(rf"(?<![\w-]){number}(?![\w-])", self.bozza), "un numero dei creati")
        self.assertNotIn(ghguard.OWNER.lower(), self.bozza.lower())
        self.assertNotIn(ghguard.C4_REPO.split("/")[1], self.bozza.lower())
        self.assertIn("<repo di prova>", self.bozza)
        self.assertRegex(self.bozza, r"(?m)^Esito: (riuscita|riuscita con differenze)$")
        for fact in FACTS:
            self.assertRegex(self.bozza, rf"(?m)^\| {fact} \|")
        self.assertIn("non provato in C4a", self.bozza)

    def test_esiti_never_contain_token(self):
        for name in ("esiti.json", "creati.json", "rapporto-bozza.md", "comandi.log"):
            self.assertNotIn(TOKEN, (self.dir / name).read_text(), name)
        self.assertNotIn(TOKEN, self.proc.stdout + self.proc.stderr)

    def test_fakegh_logs_board_or_agent(self):
        swapped = {s.fact for s in probe.STEPS if s.swap_client}
        self.assertEqual(swapped, {"S4"})
        clients = queries.C4_CLIENT
        self.assertEqual(len(self.log), len(self.esiti["calls"]))
        seen_auth = set()
        for entry, call in zip(self.log, self.esiti["calls"]):
            self.assertIn(entry["auth"], ("board", "agent"))
            self.assertEqual(entry["auth"], call["client"], call)
            declared = clients.get(call["name"], "agent")
            if declared == "any":
                continue
            want = declared if call["fact"] not in swapped else {"board": "agent", "agent": "board"}[declared]
            self.assertEqual(entry["auth"], want, call)
            seen_auth.add(entry["auth"])
        self.assertEqual(seen_auth, {"board", "agent"})
        self.assertTrue(any(c["fact"] == "S4" and c["client"] == "agent" and c["name"] == "FindProject"
                            for c in self.esiti["calls"]))


class InProcessTest(unittest.TestCase):
    """`controlla` nello stesso processo: la `HOME` sostituita, `os.open` osservato, i dati di `fakegh` preparati."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="tollgate-c4-probe-inproc-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.work = self.tmp / "controlla"
        self.work.mkdir()

    def controlla(self, **kwargs):
        out, err = io.StringIO(), io.StringIO()
        home = self.tmp / "home"
        home.mkdir(exist_ok=True)
        with clean_process_env(), mock.patch.object(Path, "home", return_value=home), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = probe.run_controlla(self.work, **kwargs)
        return code, out.getvalue(), err.getvalue()

    def test_controlla_never_opens_real_path(self):
        home = self.tmp / "home"
        real = home / ".config" / "tollgate" / "board-token"
        real.parent.mkdir(parents=True, mode=0o700)
        real.write_text("ALTRO-456\n")
        real.chmod(0o600)
        opened, os_open = [], os.open

        def watched(path, *args, **kwargs):
            opened.append(os.path.abspath(os.fspath(path)))
            return os_open(path, *args, **kwargs)

        out, err = io.StringIO(), io.StringIO()
        with clean_process_env(), mock.patch.object(Path, "home", return_value=home), \
                mock.patch.object(os, "open", watched), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            code = probe.main(["controlla", str(self.work)])
        self.assertEqual(code, 0, out.getvalue()[-2000:] + err.getvalue()[-2000:])
        self.assertTrue(opened)
        self.assertNotIn(str(real), opened)
        self.assertFalse([p for p in opened if p.startswith(str(real.parent))])
        self.assertEqual(real.read_text(), "ALTRO-456\n")
        self.assertEqual(stat.S_IMODE(real.stat().st_mode), 0o600)
        esiti = json.loads((self.work / "sonda" / "esiti.json").read_text())
        log = read_jsonl(self.work / "fakegh.log")
        board = [entry for entry, call in zip(log, esiti["calls"]) if call["client"] == "board"]
        self.assertTrue(board)
        self.assertTrue(all(e["auth"] == "board" for e in board))
        self.assertNotIn(TOKEN, out.getvalue() + err.getvalue())

    def test_created_recorded_before_next_call(self):
        snap = self.tmp / "snap.jsonl"
        real_gh = self.tmp / "gh-snap"
        real_gh.write_text(
            "#!/usr/bin/env python3\n"
            "import json, os, subprocess, sys\n"
            "p = os.environ.get('C4_CREATED')\n"
            "created = json.load(open(p)) if p and os.path.exists(p) else {}\n"
            f"r = subprocess.run([sys.executable, '-B', {str(FAKEGH)!r}, *sys.argv[1:]], capture_output=True, text=True)\n"
            "sys.stdout.write(r.stdout)\n"
            "sys.stderr.write(r.stderr)\n"
            f"with open({str(snap)!r}, 'a') as f:\n"
            "    f.write(json.dumps({'argv': sys.argv[1:], 'created': created, 'out': r.stdout}) + '\\n')\n"
            "sys.exit(r.returncode)\n")
        real_gh.chmod(0o755)
        old = {"id": "PVT_vecchio", "number": 7, "title": f"{ghguard.C4_PROJECT_PREFIX} vecchio", "public": False,
               "deleted": False, "fields": [], "items": []}
        code, out, err = self.controlla(seed={"projects": [old]}, real_gh=real_gh)
        self.assertEqual(code, 0, out[-2000:] + err[-2000:])
        entries = read_jsonl(snap)
        esiti = json.loads((self.work / "sonda" / "esiti.json").read_text())
        self.assertEqual(len(entries), len(esiti["calls"]))
        creations = {"CreateProject", "CreateField", "AddItem", "AddDraft", "C4Aliased", "issue_create",
                     "pull_create"}
        checked = set()
        for i, (entry, call) in enumerate(zip(entries, esiti["calls"])):
            if call["name"] not in creations or i + 1 >= len(entries):
                continue
            body = re.split(r"\r?\n\r?\n", entry["out"], maxsplit=1)[-1]
            made = set()
            collect_ids(json.loads(body), made)
            ids, _ = registered(entries[i + 1]["created"])
            self.assertTrue(made, call)
            self.assertLessEqual(made, ids, call)
            checked.add(call["name"])
        self.assertEqual(checked, creations)
        final = json.loads((self.work / "sonda" / "creati.json").read_text())
        self.assertNotIn("PVT_vecchio", registered(final)[0])
        self.assertNotIn("PVT_vecchio", json.dumps(final))

    def test_pulisci_touches_only_recorded(self):
        prefix = ghguard.C4_PROJECT_PREFIX
        orphan = {"id": "PVT_orfano", "number": 8, "title": f"{prefix} orfano", "public": False, "deleted": False,
                  "fields": [], "items": []}
        mine = {"id": "PVT_utente", "number": 9, "title": "Bacheca vera dell'utente", "public": False,
                "deleted": False, "fields": [], "items": []}
        code, out, err = self.controlla(seed={"projects": [orphan, mine]})
        self.assertEqual(code, 0, out[-2000:] + err[-2000:])
        data = json.loads((self.work / "fakegh-data.json").read_text())
        created = json.loads((self.work / "sonda" / "creati.json").read_text())
        esiti = json.loads((self.work / "sonda" / "esiti.json").read_text())
        by_id = {p["id"]: p for p in data["projects"]}
        self.assertFalse(by_id["PVT_orfano"]["deleted"])
        self.assertFalse(by_id["PVT_utente"]["deleted"])
        recorded = {p["id"] for p in created["projects"]}
        self.assertTrue(recorded)
        for pid in recorded:
            self.assertTrue(by_id[pid]["deleted"], pid)
        deletes = [json.loads(e["inputs"][0])["variables"]["projectId"]
                   for e in read_jsonl(self.work / "fakegh.log")
                   if e["argv"][-1] == "graphql" and call_name(e) == "C4DeleteProject"]
        self.assertTrue(deletes)
        self.assertLessEqual(set(deletes), recorded)
        cleanup = esiti["pulizia"]
        self.assertEqual(cleanup["status"], "riuscita", cleanup)
        self.assertEqual(cleanup["unregistered_projects"], 1)
        self.assertTrue(all(v == "assente" for v in cleanup["projects"].values()))
        self.assertTrue(cleanup["issues"] and all(v == "chiusa" for v in cleanup["issues"].values()))
        self.assertTrue(cleanup["pulls"] and all(v == "chiusa" for v in cleanup["pulls"].values()))
        issues = {i["number"]: i for i in data["open_issues"]}
        for row in created["issues"] + created["pulls"]:
            self.assertEqual(issues[row["number"]]["state"], "closed")
        self.assertNotIn("c4-probe-1", data.get("refs", {}))
        bozza = (self.work / "sonda" / "rapporto-bozza.md").read_text()
        self.assertNotIn("PVT_orfano", bozza)


def collect_ids(value, out):
    """Gli `id`, i `node_id` e i `number` di una risposta (stringhe come le registra la sonda)."""
    if isinstance(value, dict):
        for key, inner in value.items():
            if key in ("id", "node_id") and isinstance(inner, (str, int)):
                out.add(str(inner))
            elif key != "number":
                collect_ids(inner, out)
    elif isinstance(value, list):
        for inner in value:
            collect_ids(inner, out)


class StopsAndRobustnessTest(unittest.TestCase):
    """Gli arresti di sicurezza, le risposte di forma sbagliata, la pulizia ripetibile e la bozza (giro 1)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="tollgate-c4-probe-stop-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.work = self.tmp / "con spazi" / "controlla"
        self.work.mkdir(parents=True)
        self.home = self.tmp / "home"
        self.home.mkdir()

    def controlla(self, **kwargs):
        out, err = io.StringIO(), io.StringIO()
        with clean_process_env(), mock.patch.object(Path, "home", return_value=self.home), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = probe.run_controlla(self.work, **kwargs)
        return code, out.getvalue(), err.getvalue()

    def data(self):
        return json.loads((self.work / "fakegh-data.json").read_text())

    def esiti(self):
        return json.loads((self.work / "sonda" / "esiti.json").read_text())

    def assert_nothing_created(self):
        data = self.data()
        self.assertEqual(data.get("open_issues"), [])
        self.assertEqual([p for p in data.get("projects") or [] if p["id"] != "PVT_utente"], [])
        self.assertFalse(data.get("refs"))
        writes = [e for e in read_jsonl(self.work / "fakegh.log")
                  if "--method" in e["argv"] and e["argv"][-1] != "graphql"]
        self.assertEqual(writes, [])
        for e in read_jsonl(self.work / "fakegh.log"):
            if e["argv"][-1] == "graphql":
                self.assertFalse(json.loads(e["inputs"][0])["query"].lstrip().startswith("mutation"))

    def assert_stopped_at(self, fact):
        facts = self.esiti()["facts"]
        self.assertEqual(set(facts), FACTS)
        order = [s.fact for s in probe.STEPS]
        self.assertEqual(facts[fact]["status"], "errore")
        for later in order[order.index(fact) + 1:]:
            self.assertEqual(facts[later]["status"], "non eseguito", later)

    def test_viewer_failure_stops_before_any_write(self):
        mine = {"id": "PVT_utente", "number": 9, "title": "Bacheca vera", "public": False, "deleted": False,
                "fields": [], "items": []}
        code, out, err = self.controlla(seed={"projects": [mine], "api_status": {"graphql": {
            "status": 401, "message": "Bad credentials", "body": {"message": "Bad credentials"}}}})
        self.assertEqual(code, 1)
        self.assert_stopped_at("S20")
        self.assert_nothing_created()
        self.assertIn("Lancia comunque pulisci", err)
        self.assertEqual(self.esiti()["pulizia"]["status"], "incompleta")

    def test_other_account_stops_before_any_write(self):
        code, out, err = self.controlla(seed={"viewer": {"id": "U_altro", "login": "account-diverso"}})
        self.assertEqual(code, 1)
        self.assert_stopped_at("S20")
        self.assertIn("proprietario", self.esiti()["facts"]["S20"]["error"])
        self.assert_nothing_created()
        created = json.loads((self.work / "sonda" / "creati.json").read_text()) \
            if (self.work / "sonda" / "creati.json").exists() else {}
        self.assertNotIn("account-diverso", json.dumps(created))

    def test_rate_limit_stops_the_probe(self):
        path = f"repos/{ghguard.OWNER}/{ghguard.C4_REPO.split('/')[1]}/issues"
        code, out, err = self.controlla(seed={"api_status": {path: {"status": 429, "message": "API rate limit exceeded",
                                                                     "body": {"message": "API rate limit exceeded"}}}})
        self.assertEqual(code, 1)
        self.assert_stopped_at("S22")
        self.assertIn("limite di frequenza", self.esiti()["facts"]["S22"]["error"])
        self.assertEqual(self.esiti()["rate_limit"]["retry_after_s"], 60)
        self.assertIn("Lancia comunque pulisci", err)
        self.assertEqual(self.esiti()["pulizia"]["status"], "riuscita")

    def test_unexpected_shape_keeps_going(self):
        real_gh = self.tmp / "gh-senza-number"
        real_gh.write_text(
            "#!/usr/bin/env python3\n"
            "import json, re, subprocess, sys\n"
            f"r = subprocess.run([sys.executable, '-B', {str(FAKEGH)!r}, *sys.argv[1:]], capture_output=True, text=True)\n"
            "out = r.stdout\n"
            "if sys.argv[-1].endswith('/issues') and '--method' in sys.argv:\n"
            "    head, body = re.split(r'\\r?\\n\\r?\\n', out, maxsplit=1)\n"
            "    obj = json.loads(body)\n"
            "    obj.pop('number', None)\n"
            "    out = head + '\\r\\n\\r\\n' + json.dumps(obj)\n"
            "sys.stdout.write(out)\n"
            "sys.stderr.write(r.stderr)\n"
            "sys.exit(r.returncode)\n")
        real_gh.chmod(0o755)
        code, out, err = self.controlla(real_gh=real_gh)
        self.assertEqual(code, 1, out + err)
        esiti = self.esiti()
        self.assertEqual(set(esiti["facts"]), FACTS)
        self.assertEqual(esiti["facts"]["S22"]["status"], "errore")
        self.assertIn("KeyError", esiti["facts"]["S22"]["error"])
        self.assertNotIn("Traceback", json.dumps(esiti))
        self.assertEqual(esiti["facts"]["S9"]["status"], "visto")       # i passi dopo vanno avanti
        self.assertEqual(esiti["pulizia"]["status"], "riuscita", esiti["pulizia"])

    def test_pulisci_is_repeatable(self):
        out, err = io.StringIO(), io.StringIO()
        with clean_process_env(), mock.patch.object(Path, "home", return_value=self.home), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
                probe._fake_environment(self.work, None, None) as setup:
            secret = probe.boardtoken.read(setup.state)
            self.assertEqual(probe.esegui(setup, secret), 0)
            self.assertEqual(probe.pulisci(setup, secret), 0)
            self.assertEqual(probe.pulisci(setup, secret), 0, err.getvalue())
        cleanup = self.esiti()["pulizia"]
        self.assertEqual(cleanup["status"], "riuscita", cleanup)
        self.assertTrue(cleanup["links"] and all(v == "tolto" for v in cleanup["links"].values()))
        self.assertTrue(all(v == "cancellato" for v in cleanup["branches"].values()))

    def test_esegui_refuses_after_incomplete_cleanup(self):
        d = self.tmp / "sonda-c4"
        d.mkdir()
        (d / "creati.json").write_text(json.dumps({"projects": []}))
        with self.assertRaises(probe.Refused) as cm:
            probe._check_previous(d)
        self.assertIn("pulisci", str(cm.exception))
        (d / "esiti.json").write_text(json.dumps({"facts": {}, "pulizia": {"status": "incompleta"}}))
        with self.assertRaises(probe.Refused) as cm:
            probe._check_previous(d)
        self.assertIn("rilancia pulisci", str(cm.exception))
        (d / "esiti.json").write_text(json.dumps({"facts": {}, "pulizia": {"status": "riuscita"}}))
        probe._check_previous(d)
        self.assertFalse((d / "creati.json").exists())
        self.assertTrue((d / "giro-1" / "creati.json").exists())

    def test_bozza_keeps_small_numbers_outside_seen(self):
        code, out, err = self.controlla(seed={"issue_base": 0, "project_base": 0})
        self.assertEqual(code, 0, out[-2000:] + err[-2000:])
        bozza = (self.work / "sonda" / "rapporto-bozza.md").read_text()
        created = json.loads((self.work / "sonda" / "creati.json").read_text())
        _, numbers = registered(created)
        self.assertIn(1, numbers)
        self.assertIn("uscita 1, JSON su stdout", bozza)
        self.assertIn("| sì; 1 |", bozza)
        for line in bozza.splitlines():
            if not re.match(r"\| S\d+ \|", line):
                continue
            seen = line.split(" | ")[3]
            seen = re.sub(r'"(status|exit|open_count|open_issues_rest|open_prs|cost)": \d+', "", seen)
            for number in numbers:
                self.assertIsNone(re.search(rf"(?<![\w<-]){number}(?![\w>-])", seen), (number, line[:80]))

    def test_placeholders_before_the_cut(self):
        created = {"ids": ["PVTI_" + "z" * 30], "projects": [], "issues": [], "pulls": []}
        message = "x" * 290 + " " + created["ids"][0] + " fine"
        shown = probe._bozza_value({"messages": [message]}, created, [ghguard.OWNER])
        text = json.dumps(shown)
        self.assertNotIn("PVTI_", text)
        self.assertIn("<ID>", text)


class FieldAbsentTest(unittest.TestCase):
    """`probe._field_absent`: un campo assente è l'errore visto in S1 (HTTP 200, «Could not resolve to a … with the
    name <nome>»), o un campo nullo senza errori; ogni altro errore ferma il passo."""

    def reply(self, data, errors=(), error_class=None, status=200):
        body = {"data": data, **({"errors": list(errors)} if errors else {})}
        return probe.ghcli.Reply(status, {}, body, list(errors), error_class, None)

    def test_seen_error_and_null_field_are_absent(self):
        seen = [{"type": "NOT_FOUND", "path": ["node", "field"],
                 "message": "Could not resolve to a Unions::ProjectV2FieldConfiguration with the name Fetta"}]
        self.assertTrue(probe._field_absent(self.reply({"node": {"field": None}}, seen, "rejected"), "Fetta"))
        untyped = [{"message": seen[0]["message"] + "."}]           # il `type` non registrato, il punto in fondo
        self.assertTrue(probe._field_absent(self.reply({"node": {"field": None}}, untyped, "transient"), "Fetta"))
        self.assertTrue(probe._field_absent(self.reply({"node": {"field": None}}), "Fetta"))
        field = {"id": "F", "name": "Fetta", "dataType": "TEXT"}
        self.assertFalse(probe._field_absent(self.reply({"node": {"field": field}}), "Fetta"))

    def test_other_errors_stop_the_step(self):
        node = [{"type": "NOT_FOUND", "message": "Could not resolve to a node with the global id of 'x'"}]
        other_name = [{"message": "Could not resolve to a Unions::ProjectV2FieldConfiguration with the name Altro"}]
        for reply in (self.reply({"node": None}, node, "rejected"),
                      self.reply({"node": {"field": None}}, other_name, "transient"),
                      self.reply(None, [], "transient", status=None),
                      self.reply({"node": {"field": None}}, other_name[:0] + [{"message": "x"}], "rate_limit")):
            with self.subTest(errors=reply.errors):
                with self.assertRaises(probe.StepFailed):
                    probe._field_absent(reply, "Fetta")


class C4bDocumentsTest(unittest.TestCase):
    """I cinque documenti delle bacheche (C4b, decisione 16): registrati, copiati da quelli visti dalla sonda, senza
    coprire un nome della sonda."""

    SIGNATURES = {
        "FieldOptions": ("query", "($projectId: ID!, $name: String!)"),
        "SetOptions": ("mutation", "($fieldId: ID!, $options: [ProjectV2SingleSelectFieldOptionInput!])"),
        "LinkRepo": ("mutation", "($projectId: ID!, $repositoryId: ID!)"),
        "RepoCard": ("query", "($owner: String!, $name: String!, $login: String!)"),
        "BoardItems": ("query", "($projectId: ID!, $after: String)"),
    }

    def test_new_documents_registered(self):
        self.assertLessEqual(UNPROBED_C4B, set(ghqueries.GRAPHQL))
        self.assertEqual(set(self.SIGNATURES), UNPROBED_C4B)
        for name, (kind, signature) in self.SIGNATURES.items():
            with self.subTest(name=name):
                self.assertTrue(ghqueries.GRAPHQL[name].startswith(f"{kind} {name}{signature} {{\n"))
                self.assertEqual(ghqueries.CLIENT[name], "agent" if name == "RepoCard" else "board")
        self.assertEqual(set(ghqueries.CLIENT), set(ghqueries.GRAPHQL) | set(ghqueries.REST))

    def test_new_documents_follow_probe(self):
        probe_docs, product = queries.PROBE_GRAPHQL, ghqueries.GRAPHQL
        # salvo il nome dell'operazione, lo stesso testo dei documenti visti (C4b S2, S3, S10)
        self.assertEqual(product["SetOptions"], probe_docs["C4UpdateStatus"].replace("C4UpdateStatus", "SetOptions"))
        self.assertEqual(product["LinkRepo"], probe_docs["C4Link"].replace("C4Link", "LinkRepo"))

        def lines(doc):
            return {line.strip() for line in doc.splitlines()}
        checks, counts = lines(probe_docs["C4ProjectChecks"]), lines(product["RepoCounts"])
        # `FieldOptions`: la parte `field` di `C4ProjectChecks` (S1), con `$name` al posto di `$field`
        self.assertIn("field(name: $name) {", lines(product["FieldOptions"]))
        self.assertIn("... on ProjectV2SingleSelectField { id options { id name color description } }", checks)
        self.assertLessEqual({"node(id: $projectId) {", "... on ProjectV2 {",
                              "... on ProjectV2SingleSelectField { id options { id name color description } }"},
                             lines(product["FieldOptions"]))
        # `RepoCard`: i campi di `C4RepoChecks` (S17) e di `RepoCounts` (S16)
        repo_checks = lines(probe_docs["C4RepoChecks"]) - {"query C4RepoChecks($owner: String!, $name: String!) {"}
        self.assertLessEqual(repo_checks, lines(product["RepoCard"]))
        self.assertLessEqual(counts - {"query RepoCounts($owner: String!, $name: String!) {"},
                             lines(product["RepoCard"]))
        # `BoardItems`: gli `items` di `C4ProjectChecks` con `after` e `pageInfo` come `ProjectItems`
        board = lines(product["BoardItems"])
        self.assertLessEqual({"node(id: $projectId) {", "... on ProjectV2 {", "items(first: 100, after: $after) {",
                              "pageInfo { hasNextPage endCursor }"}, board)
        self.assertLessEqual({"items(first: 100, after: $after) {", "pageInfo { hasNextPage endCursor }",
                              "... on DraftIssue { id title body creator { login } }"},
                             lines(product["ProjectItems"]))
        self.assertIn("... on DraftIssue { id title body creator { login } }", board)
        self.assertIn("... on Issue { id number state subIssuesSummary { total completed } }", board)
        self.assertIn("fieldValues(first: 30) {", board)

    def test_probe_queries_still_import(self):
        # un nome nuovo del prodotto che coprisse un nome della sonda farebbe sollevare `ImportError` al modulo
        for name in ("c4_queries_again", "c4_queries_clash"):
            self.addCleanup(sys.modules.pop, name, None)
        module = load("c4_queries_again", ROOT / "spikes" / "c4" / "queries.py")
        self.assertFalse(set(module.PROBE_GRAPHQL) & set(ghqueries.GRAPHQL))
        self.assertFalse(set(module.PROBE_REST) & set(ghqueries.REST))
        self.assertLessEqual(UNPROBED_C4B, set(module.C4_DOCUMENTS))
        self.assertEqual({module.C4_CLIENT[n] for n in UNPROBED_C4B - {"RepoCard"}}, {"board"})
        self.assertEqual(module.C4_CLIENT["RepoCard"], "agent")
        # la stessa guardia: un nome in comune solleva davvero
        with mock.patch.dict(ghqueries.GRAPHQL, {"C4Link": ghqueries.GRAPHQL["Viewer"]}):
            with self.assertRaises(ImportError):
                load("c4_queries_clash", ROOT / "spikes" / "c4" / "queries.py")


class FakeghCopyTest(unittest.TestCase):
    def test_fakegh_loads_without_spikes(self):
        tmp = Path(tempfile.mkdtemp(prefix="tollgate-c4-fakegh-copy-"))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        (tmp / "tests").mkdir()
        shutil.copy2(FAKEGH, tmp / "tests" / "fakegh.py")
        shutil.copytree(ROOT / "bin", tmp / "bin", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        self.assertFalse((tmp / "spikes").exists())
        data, log, body = tmp / "data.json", tmp / "log.jsonl", tmp / "input.json"
        data.write_text(json.dumps({"viewer": {"id": "U_prova", "login": "prova"}}))
        body.write_text(json.dumps({"query": ghqueries.GRAPHQL["Viewer"], "variables": {}}))
        env = {k: v for k, v in clean_env().items() if k != "PYTHONDONTWRITEBYTECODE"}
        env.update(TOLLGATE_FAKEGH_DATA=str(data), TOLLGATE_FAKEGH_LOG=str(log))
        r = subprocess.run([sys.executable, str(tmp / "tests" / "fakegh.py"), "api", "--method", "POST", "--include",
                            "--input", str(body), "graphql"], capture_output=True, text=True, env=env, cwd=tmp)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('"login":"prova"', r.stdout.replace(" ", ""))
        self.assertEqual(read_jsonl(log)[0]["auth"], "agent")
        self.assertEqual(json.loads(read_jsonl(log)[0]["inputs"][0])["query"], ghqueries.GRAPHQL["Viewer"])
        # un documento della sola sonda, senza spikes/, è sconosciuto: un errore, non una risposta
        body.write_text(json.dumps({"query": queries.PROBE_GRAPHQL["C4DeleteProject"],
                                    "variables": {"projectId": "x"}}))
        r = subprocess.run([sys.executable, str(tmp / "tests" / "fakegh.py"), "api", "--method", "POST", "--include",
                            "--input", str(body), "graphql"], capture_output=True, text=True, env=env, cwd=tmp)
        self.assertEqual(r.returncode, 1)
        self.assertIn("sconosciuto", r.stderr)
        self.assertEqual([str(p) for p in tmp.rglob("__pycache__")], [])
        self.assertEqual([str(p) for p in tmp.rglob("*.pyc")], [])


class RefusalTest(unittest.TestCase):
    """`esegui` lanciato sempre senza `C4_PROBE_REAL=1`: lo script controlla le variabili, la cartella, poi il flag."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="tollgate-c4-probe-refuse-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.good = self.tmp / "cartella con spazi" / "sonda-c4"

    def esegui(self, **extra):
        env = clean_env(HOME=str(self.tmp / "home"), **extra)
        env.pop("C4_PROBE_REAL", None)
        return subprocess.run([sys.executable, "-B", str(PROBE), "esegui"], capture_output=True, text=True, env=env,
                              cwd=self.tmp, timeout=120)

    def test_esegui_refuses_without_flag(self):
        r = self.esegui(C4_PROBE_DIR=str(self.good))
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("C4_PROBE_REAL=1", r.stderr)
        self.assertFalse(self.good.exists())
        for mode in ("pulisci", "rapporto"):
            env = clean_env(HOME=str(self.tmp / "home"), C4_PROBE_DIR=str(self.good))
            r = subprocess.run([sys.executable, "-B", str(PROBE), mode], capture_output=True, text=True, env=env,
                               cwd=self.tmp, timeout=120)
            self.assertEqual(r.returncode, 2, mode)
            self.assertIn("C4_PROBE_REAL=1", r.stderr)
        self.assertFalse(self.good.exists())

    def test_esegui_refuses_with_gh_env(self):
        for name, value in (("GH_TOKEN", TOKEN), ("GITHUB_TOKEN", TOKEN), ("GH_DEBUG", "valore-finto-1"),
                            ("GH_HOST", "valore-finto-2")):
            r = self.esegui(C4_PROBE_DIR=str(self.good), **{name: value})
            self.assertEqual(r.returncode, 2, name)
            self.assertIn(name, r.stderr)
            self.assertNotIn(value, r.stdout + r.stderr.replace(name, ""))
            self.assertNotIn("C4_PROBE_REAL", r.stderr)          # le variabili prima del flag
        self.assertFalse(self.good.exists())

    def test_dir_must_be_outside_git(self):
        inside = ROOT / "spikes" / "c4" / "stato-prova"
        for value in (str(inside), "relativa/sonda", ""):
            r = self.esegui(C4_PROBE_DIR=value)
            self.assertEqual(r.returncode, 2, value)
            self.assertIn("C4_PROBE_DIR", r.stderr)
            self.assertNotIn("C4_PROBE_REAL", r.stderr)          # la cartella prima del flag
        self.assertFalse(inside.exists())
        home = self.tmp / "home"
        state = home / ".local" / "state" / "tollgate"
        out, err = io.StringIO(), io.StringIO()
        for target in (state, state / "sonda"):
            with clean_process_env(), mock.patch.object(Path, "home", return_value=home), \
                    mock.patch.dict(os.environ, {"C4_PROBE_DIR": str(target)}), contextlib.redirect_stdout(out), \
                    contextlib.redirect_stderr(err):
                code = probe.main(["esegui"])
            self.assertEqual(code, 2, target)
        self.assertIn("C4_PROBE_DIR", err.getvalue())
        self.assertIn("stato di tollgate", err.getvalue())
        self.assertNotIn("C4_PROBE_REAL", err.getvalue())
        self.assertFalse(home.exists())

    def test_dir_must_be_outside_config_dirs(self):
        home = self.tmp / "home"
        for target in (home / ".config" / "tollgate" / "sonda", home / ".config" / "gh" / "sonda",
                       home / ".config" / "tollgate"):
            out, err = io.StringIO(), io.StringIO()
            with clean_process_env(), mock.patch.object(Path, "home", return_value=home), \
                    mock.patch.dict(os.environ, {"C4_PROBE_DIR": str(target)}), contextlib.redirect_stdout(out), \
                    contextlib.redirect_stderr(err):
                code = probe.main(["esegui"])
            self.assertEqual(code, 2, target)
            self.assertIn("configurazione", err.getvalue())
            self.assertNotIn("C4_PROBE_REAL", err.getvalue())
        self.assertFalse(home.exists())


if __name__ == "__main__":
    unittest.main()
