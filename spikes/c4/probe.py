#!/usr/bin/env python3
"""La sonda di C4a su GitHub vero (decisione 24): un passo per ogni fatto S1-S22 salvo S8 (`non provato in C4a`),
che chiama solo per nome i documenti e i percorsi del prodotto (`tollgate_core.ghqueries`) e della sola sonda
(`spikes/c4/queries.py`), ogni `gh` dalla guardia con il profilo `c4` (`spikes/gh-p4/ghwrap.py`).

  probe.py controlla [cartella]   prova a secco: `esegui`, `pulisci` e `rapporto` su tests/fakegh.py, con uno stato
                                  di test suo (sentinella, token PROVA-123 in TOLLGATE_BOARD_TOKEN_FILE); senza
                                  cartella ne usa una temporanea e la cancella alla fine
  probe.py esegui                 tutti i passi su GitHub vero, senza fermarsi, con gli esiti in esiti.json
  probe.py pulisci                cancella e chiude solo ciò che il file dei creati registra, poi rilegge
  probe.py rapporto               scrive rapporto-bozza.md dagli esiti, con i segnaposto al posto dei valori

`esegui`, `pulisci` e `rapporto` controllano, in quest'ordine, e si fermano con l'uscita 2: nessuna delle variabili
di `GH_ENV` impostata (si dice quale, mai il valore); `C4_PROBE_DIR`, un percorso assoluto fuori dalla cartella di
stato di tollgate e, se sta in un repo git, ignorato da git; `C4_PROBE_REAL=1`. Usano `paths.State(C4_PROBE_DIR,
False)`: il token vero delle bacheche, i file temporanei in `C4_PROBE_DIR/tmp`. In `C4_PROBE_DIR` la sonda scrive
`bin/gh` (0555: fissa P4_PROFILE=c4, P4_REAL_GH, P4_LOG, P4_TMP, C4_CREATED e lancia ghwrap.py), `creati.json`
(ciò che crea e gli id che legge dentro un oggetto registrato, subito, prima della chiamata dopo), `esiti.json`,
`comandi.log` (il registro della guardia) e `rapporto-bozza.md`. Nessun file contiene il token.

Uscite: 0 riuscita; 1 un passo non visto, una pulizia incompleta o un arresto di sicurezza (gh che non passa dalla
guardia, account diverso dal proprietario del repo di prova); 2 rifiuto prima di cominciare."""
import sys

sys.dont_write_bytecode = True      # importa moduli di bin/: niente __pycache__ (D4)

import base64  # noqa: E402
import contextlib  # noqa: E402
import datetime  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import shlex  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
from dataclasses import dataclass  # noqa: E402
from pathlib import Path  # noqa: E402
from typing import Callable  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(ROOT / "bin") not in sys.path:
    sys.path.insert(0, str(ROOT / "bin"))

from tollgate_core import boardtoken, ghcli, ghqueries, paths  # noqa: E402


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


queries = _load("c4_queries", HERE / "queries.py")
ghguard = _load("c4_ghguard", ROOT / "spikes" / "gh-p4" / "ghguard.py")

GH_ENV = ("GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN", "GH_DEBUG", "GH_HOST")
FAKEGH = ROOT / "tests" / "fakegh.py"
GHWRAP = ROOT / "spikes" / "gh-p4" / "ghwrap.py"
TEST_TOKEN = "PROVA-123"
REPO_NAME = ghguard.C4_REPO.split("/", 1)[1]
PROJECT_TITLE = f"{ghguard.C4_PROJECT_PREFIX} Prova"
S15_TITLE = f"{ghguard.C4_PROJECT_PREFIX}-s15"
BRANCH = ghguard.C4_FILE_BRANCH
ISSUE_TITLE = ghguard.C4_ISSUE_PREFIX
MARKER = "<!-- tollgate:sonda-c4 -->"
WAIT_S = 10            # su GitHub vero, attesa prima di rileggere dopo la chiusura di un'issue (S3)
TIMEOUT_S = ghcli.GH_TIMEOUT_S
MESSAGE_MAX = 300
NOT_PROBED = frozenset({"issue_get", "assignees_remove", "comments_list", "comment_create"})
OTHER = {"board": "agent", "agent": "board"}

# Fatto, atteso (con parole nostre, dalla tabella «La sonda su GitHub vero» del piano).
FACTS = {
    "S1": ("Project nuovo: visibilità; campo Status con opzioni, colori, descrizioni", "privato; Todo, In Progress, Done"),
    "S2": ("updateProjectV2Field su Status: con gli id delle opzioni i valori restano, senza si perdono", "sì; sì"),
    "S3": ("«chiusa → Done» dopo aver rinominato Done", "non detto"),
    "S4": ("il solo project basta ai Projects di un utente; l'errore senza project (gh dell'agente)",
           "basta; errore di scope"),
    "S5": ("projectsV2(query:): corrispondenza esatta o parziale, maiuscole; trovato subito", "parziale; sì"),
    "S6": ("addProjectV2ItemById con un'issue del repo privato, solo project; ripetuto dà lo stesso id",
           "funziona; stesso id"),
    "S7": ("più mutazioni con alias in un documento: ordine, esito parziale", "non detto"),
    "S8": ("PATCH REST di un elemento con più campi", "non provato in C4a: lo valuta il piano di C4b"),
    "S9": ("due bozze con lo stesso titolo; updateProjectV2DraftIssue vuole l'id della bozza; creator.login è il "
           "login del token", "due schede; sì; sì"),
    "S10": ("linkProjectV2ToRepository ripetuto", "non detto"),
    "S11": ("sotto-issue sull'account; POST ripetuto (codice e messaggio)", "disponibili; 422"),
    "S12": ("dipendenze sull'account; POST ripetuto", "disponibili; 422"),
    "S13": ("assegnarsi da soli: 201 con il login nella lista; notifica", "201; notifica non detta"),
    "S14": ("gh auth status mostra gli scope senza il token", "sì"),
    "S15": ("errori GraphQL a HTTP 200: uscita, JSON su stdout, intestazioni; type per un id inesistente e per un "
            "input non valido", "uscita 1, JSON su stdout, intestazioni; due type"),
    "S16": ("issues(states:) esclude le PR; costo di rateLimit { cost }", "sì; 1"),
    "S17": ("statusCheckRollup nullo senza CI; defaultBranchRef presente con il README", "sì; sì"),
    "S18": ("un 500 a corpo vuoto, se capita, e se la scrittura è stata applicata", "non provocabile"),
    "S19": ("proprietario e repo in minuscolo nei percorsi REST e in repository(owner:, name:)", "accettati"),
    "S20": ("gh api graphql --input con {query, variables}", "funziona"),
    "S21": ("X-OAuth-Scopes di rate_limit con il token delle bacheche e --hostname github.com", "project"),
    "S22": ("un'issue appena creata è subito tra le ultime 100, con il corpo e l'autore = Viewer dell'agente", "sì"),
}

SEEN = "visto"
FAILED = "errore"
SKIPPED = "non eseguito"
FIXED_S8 = "non provato in C4a"
AS_EXPECTED, DIFFERENT, NOT_OBSERVABLE, DATA = "come atteso", "diverso dall'atteso", "non osservabile", "dato"


class Refused(Exception):
    """Un rifiuto prima di cominciare (uscita 2)."""


class ProbeStop(Exception):
    """Un arresto di sicurezza: i passi che restano non si eseguono."""


class StepFailed(Exception):
    """Un passo che non ha potuto vedere il suo fatto (o a cui manca ciò che un passo prima doveva dare)."""


@dataclass(frozen=True)
class Step:
    fact: str
    client: str             # il client delle chiamate del passo (`board`, `agent`, `both`, `none`)
    run: Callable
    swap_client: bool = False


@dataclass
class Setup:
    probe_dir: Path
    state: paths.State
    wrapper: Path
    real_gh: Path
    wait_s: float


# ---------------------------------------------------------------- file della sonda

def _write_private(path: Path, text: str) -> None:
    """Scrive `text` in `path` (0600) passando da un temporaneo nella stessa cartella."""
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


class Created:
    """Il file dei creati (`creati.json`): si riscrive per intero a ogni aggiunta, prima della chiamata dopo."""

    def __init__(self, path: Path):
        self.path = path
        self.data = {"viewer": None, "logins": [], "repo": None, "projects": [], "ids": [], "issues": [],
                     "pulls": [], "branches": [], "links": []}
        if path.exists():
            self.data.update(json.loads(path.read_text(encoding="utf-8")))

    def save(self):
        _write_private(self.path, json.dumps(self.data, indent=1, ensure_ascii=False) + "\n")

    def set_viewer(self, node_id, login):
        self.data["viewer"] = {"id": node_id, "login": login}
        self.save()

    def add_login(self, login):
        if login not in self.data["logins"]:
            self.data["logins"].append(login)
            self.save()

    def set_repo(self, node_id):
        self.data["repo"] = node_id
        self.save()

    def add_project(self, node_id, number, title):
        self.data["projects"].append({"id": node_id, "number": number, "title": title, "deleted": False})
        self.save()

    def mark_deleted(self, node_id):
        for p in self.data["projects"]:
            if p["id"] == node_id:
                p["deleted"] = True
        self.save()

    def add_ids(self, *ids):
        new = [i for i in ids if isinstance(i, str) and i not in self.data["ids"]]
        if new:
            self.data["ids"].extend(new)
            self.save()

    def add_issue(self, row, kind="issues"):
        self.data[kind].append({"number": row["number"], "id": row["id"], "node_id": row["node_id"]})
        self.save()

    def add_branch(self, name):
        self.data["branches"].append(name)
        self.save()

    def add_link(self, kind, number, rid):
        self.data["links"].append({"kind": kind, "number": number, "id": rid})
        self.save()


# ---------------------------------------------------------------- contesto delle chiamate

def _clean(value, secrets):
    """Gli esiti senza il token: ogni stringa passa da `ghcli.redact` (il taglio dei messaggi lunghi è della bozza,
    dopo i segnaposto)."""
    if isinstance(value, str):
        return ghcli.redact(value, secrets)
    if isinstance(value, dict):
        return {k: _clean(v, secrets) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(v, secrets) for v in value]
    return value


def _errors(reply):
    """`type` e messaggi degli errori GraphQL, o il messaggio REST, di una risposta."""
    types = [e.get("type") for e in reply.errors if isinstance(e, dict)]
    messages = [str(e.get("message", "")) for e in reply.errors if isinstance(e, dict)]
    if not messages and isinstance(reply.data, dict) and reply.data.get("message"):
        messages = [str(reply.data["message"])]
    return {"status": reply.status, "class": reply.error_class, "types": types, "messages": messages}


def _gql_data(reply):
    return reply.data.get("data") if isinstance(reply.data, dict) and isinstance(reply.data.get("data"), dict) else {}


class Ctx:
    def __init__(self, setup: Setup, secret, created: Created):
        self.setup, self.secret, self.created = setup, secret, created
        self.step: Step | None = None
        self.phase = ""
        self.calls: list[dict] = []
        self.data: dict = {}
        self.flags: dict = {}
        self.transient: list[str] = []
        self.verified = False          # i login dell'agente e del token verificati (`_verify_accounts`)
        self.retry_after_s = None

    def _client(self, name, client):
        declared = queries.C4_CLIENT[name]
        if declared == "any":
            if client not in ("board", "agent"):
                raise ValueError(f"{name}: serve il client (board o agent)")
            chosen = client
        else:
            if client is not None and client != declared:
                raise ValueError(f"{name}: il client è {declared}")
            chosen = declared
        if self.step is not None and self.step.swap_client:
            chosen = OTHER[chosen]
        return chosen

    def _route(self):
        """Ogni chiamata passa dal `gh` della sonda (la guardia): altrimenti la sonda si ferma."""
        cmd = ghcli.gh_cmd(self.setup.state)[0]
        found = cmd if os.path.isabs(cmd) else shutil.which(cmd)
        if found is None or Path(found).resolve() != self.setup.wrapper.resolve():
            raise ProbeStop("il gh della chiamata non è quello della guardia: sonda fermata")

    def _record(self, name, client):
        self._route()
        self.calls.append({"fact": self.phase, "name": name, "client": client})

    def _token(self, client):
        if client != "board":
            return None
        if self.secret is None:
            raise StepFailed("token delle bacheche assente o non leggibile")
        return self.secret

    def _note(self, name, reply):
        if reply.error_class == "transient" and (reply.status is None or reply.status >= 500):
            self.transient.append(name)
        if reply.error_class == "rate_limit":
            self.retry_after_s = reply.retry_after_s
            raise ProbeStop(f"limite di frequenza su {name} (retry-after {reply.retry_after_s} s): la sonda non "
                            "insiste")

    def _writes_allowed(self, name):
        if not self.verified:
            raise ProbeStop(f"{name}: una scrittura prima che gli account siano verificati: sonda fermata")

    def gql(self, name, variables, client=None):
        if queries.C4_DOCUMENTS[name].lstrip().startswith("mutation"):
            self._writes_allowed(name)
        chosen = self._client(name, client)
        token = self._token(chosen)
        self._record(name, chosen)
        reply = ghcli.graphql(self.setup.state, queries.C4_DOCUMENTS[name], variables, token=token,
                              tmpdir=self.setup.state.root / "tmp", timeout=TIMEOUT_S)
        self._note(name, reply)
        return reply

    def gql_raw(self, name, variables, client=None):
        """Come `gql` ma con l'uscita di gh (S15): l'`argv` che `ghcli.graphql` costruisce, con `ghcli.run`."""
        if queries.C4_DOCUMENTS[name].lstrip().startswith("mutation"):
            self._writes_allowed(name)
        chosen = self._client(name, client)
        token = self._token(chosen)
        self._record(name, chosen)
        tmp = self.setup.state.root / "tmp"
        tmp.mkdir(mode=0o700, parents=True, exist_ok=True)
        fd, infile = tempfile.mkstemp(prefix="gh-input-", suffix=".json", dir=tmp)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump({"query": queries.C4_DOCUMENTS[name], "variables": variables}, f)
            argv = ["api", *(["--hostname", ghcli.TOKEN_HOST] if token is not None else []), "--method", "POST",
                    "--include", "--input", infile, "graphql"]
            r = ghcli.run(self.setup.state, self.setup.state.root, argv, token=token, timeout=TIMEOUT_S)
        finally:
            Path(infile).unlink(missing_ok=True)
        split = ghcli._split_response(r.stdout)
        body = None
        if split is not None:
            try:
                body = json.loads(split[2]) if split[2].strip() else None
            except ValueError:
                body = None
        errors = body.get("errors") if isinstance(body, dict) and isinstance(body.get("errors"), list) else []
        return {"exit": r.returncode, "status": split[0] if split else None, "headers": bool(split and split[1]),
                "json_on_stdout": body is not None, "types": [e.get("type") for e in errors if isinstance(e, dict)],
                "messages": [str(e.get("message", "")) for e in errors if isinstance(e, dict)]}

    def rest(self, name, body=None, *, client=None, owner=None, repo=None, **values):
        chosen = self._client(name, client)
        token = self._token(chosen)
        method, template = queries.C4_REST[name]
        if method != "GET":
            self._writes_allowed(name)
        owner = owner or self.data.get("owner")
        if "{owner}" in template and not owner:
            raise StepFailed(f"{name}: manca il proprietario (gli account non sono verificati)")
        path = template.format(owner=owner, name=repo or REPO_NAME, **values)
        self._record(name, chosen)
        reply = ghcli.rest(self.setup.state, method, path, body=body, token=token,
                           tmpdir=self.setup.state.root / "tmp", timeout=TIMEOUT_S)
        self._note(name, reply)
        return reply

    def auth_status(self):
        self._record("auth_status", "agent")
        return ghcli.run(self.setup.state, self.setup.state.root, ["auth", "status"], timeout=TIMEOUT_S)

    def need(self, key):
        if key not in self.data:
            raise StepFailed(f"manca {key}: un passo prima non l'ha dato")
        return self.data[key]


def _ok(reply, what):
    if reply.error_class is not None:
        err = _errors(reply)
        raise StepFailed(f"{what}: {err['class']} (HTTP {err['status']}) {'; '.join(err['messages'])}")
    return reply


# S1: un campo che non esiste, chiesto con `field(name:)`, dà a HTTP 200 un errore con questo messaggio (il `type` non
# è stato registrato), non un campo nullo e basta.
_FIELD_ABSENT = re.compile(r"Could not resolve to an? \S+ with the name (?P<name>.+?)\.?")


def _field_absent(reply, name):
    """Vero se la lettura dice che il campo `name` non c'è: il campo nullo senza errori, o l'errore visto in S1 (HTTP
    200, ogni errore col messaggio per quel nome). Falso se c'è; ogni altro errore ferma il passo (`StepFailed`)."""
    messages = _errors(reply)["messages"]
    seen = reply.status == 200 and bool(messages) and all(
        (m := _FIELD_ABSENT.fullmatch(text)) is not None and m.group("name") == name for text in messages)
    if reply.error_class is not None and not seen:
        _ok(reply, "FieldByName")           # un altro errore: `StepFailed`
    return seen or ((_gql_data(reply).get("node") or {}).get("field")) is None


def _repo_checks(ctx):
    """`C4RepoChecks` con il `gh` dell'agente: ramo predefinito, controlli, PR aperte."""
    return _gql_data(ctx.gql("C4RepoChecks", {"owner": ctx.need("owner"), "name": REPO_NAME}))


def _project_checks(ctx):
    """`C4ProjectChecks` con il token delle bacheche: visibilità, opzioni di Status, valori delle schede."""
    return _gql_data(ctx.gql("C4ProjectChecks", {"projectId": ctx.need("project"), "field": "Status"}))


def _status_field(ctx):
    """Il campo Status con colori e descrizioni da `C4ProjectChecks`; se quella lettura non lo dà, il ripiego sul
    campo letto con `FieldByName` in S1 (colore GRAY e descrizione vuota supposti, e lo si dice)."""
    node = _project_checks(ctx).get("node") or {}
    field = node.get("field")
    if field:
        ctx.created.add_ids(field["id"], *[o["id"] for o in field["options"]])
        return node, field, "C4ProjectChecks"
    basic = ctx.need("status_basic")
    options = [{"id": o["id"], "name": o["name"], "color": "GRAY", "description": ""} for o in basic["options"]]
    return node, {"id": basic["id"], "options": options}, "FieldByName"


def _value(node, item_id):
    item = next((i for i in (node.get("items") or {}).get("nodes") or [] if i.get("id") == item_id), None)
    value = (item or {}).get("fieldValueByName")
    return value.get("name") if value else None


def _option(field, name):
    found = next((o for o in field["options"] if o["name"] == name), None)
    if found is None:
        raise StepFailed(f"l'opzione {name} di Status non c'è")
    return found


# ---------------------------------------------------------------- i passi

def s21(ctx):
    reply = _ok(ctx.rest("rate_limit"), "rate_limit")
    scopes = [s.strip() for s in reply.headers.get("x-oauth-scopes", "").split(",") if s.strip()]
    return {"status": reply.status, "scopes": scopes}, AS_EXPECTED if scopes == ["project"] else DIFFERENT


def s14(ctx):
    r = ctx.auth_status()
    text = r.stdout + r.stderr
    found = re.search(r"Token scopes:\s*(.*)", text)
    scopes = re.findall(r"'([^']+)'", found.group(1)) if found else []
    shape = ghcli.redact(text) != text
    seen = {"exit": r.returncode, "scopes_shown": bool(found), "scopes": scopes, "token_shape_in_output": shape}
    return seen, AS_EXPECTED if found and not shape else DIFFERENT


def _viewer_of(ctx, client):
    """La `Viewer` di un client, o `ProbeStop` se la chiamata non riesce o non ha la forma attesa."""
    try:
        reply = ctx.gql("Viewer", {}, client=client)
    except StepFailed as e:
        raise ProbeStop(f"Viewer ({client}): {e}: sonda fermata")
    viewer = _gql_data(reply).get("viewer") if reply.error_class is None else None
    if not (isinstance(viewer, dict) and isinstance(viewer.get("id"), str) and isinstance(viewer.get("login"), str)):
        err = _errors(reply)
        raise ProbeStop(f"Viewer ({client}) non riuscita ({err['class']}, HTTP {err['status']}): sonda fermata")
    return viewer


def _verify_accounts(ctx):
    """Prima di ogni scrittura: il `gh` dell'agente per primo e da solo (deve essere il proprietario del repo di prova),
    poi il token delle bacheche (stesso account). Solo dopo si registrano i login e si permettono le scritture."""
    agent = _viewer_of(ctx, "agent")
    if agent["login"].lower() != ghguard.OWNER.lower():
        raise ProbeStop("il gh dell'agente non è autenticato come il proprietario del repo di prova: sonda fermata")
    board = _viewer_of(ctx, "board")
    if board["login"].lower() != agent["login"].lower():
        raise ProbeStop("il token delle bacheche è di un account diverso da quello del gh dell'agente: sonda fermata")
    ctx.created.add_login(agent["login"])
    ctx.created.set_viewer(board["id"], board["login"])
    ctx.data.update(owner=agent["login"], viewer=board["id"], board_login=board["login"], agent_login=agent["login"])
    ctx.verified = True


def s20(ctx):
    _verify_accounts(ctx)
    return {"board_viewer": True, "agent_viewer": True, "same_account": True}, AS_EXPECTED


def s19(ctx):
    owner = ctx.need("owner")
    repo = _gql_data(_ok(ctx.gql("RepoCounts", {"owner": owner, "name": REPO_NAME}), "RepoCounts"))["repository"]
    if not repo:
        raise StepFailed("RepoCounts: il repo di prova non si risolve")
    ctx.created.set_repo(repo["id"])
    ctx.data["repo"] = repo["id"]
    low = ctx.gql("RepoCounts", {"owner": owner.lower(), "name": REPO_NAME.lower()})
    rest = ctx.rest("issues_recent", owner=owner.lower(), repo=REPO_NAME.lower())
    observable = owner != owner.lower() or REPO_NAME != REPO_NAME.lower()
    seen = {"graphql_lower": low.error_class is None and bool(_gql_data(low).get("repository")),
            "rest_lower": rest.status, "observable": observable}
    accepted = seen["graphql_lower"] and rest.error_class is None
    return seen, (NOT_OBSERVABLE if not observable else AS_EXPECTED) if accepted else DIFFERENT


def s1(ctx):
    created = _gql_data(_ok(ctx.gql("CreateProject", {"ownerId": ctx.need("viewer"), "title": PROJECT_TITLE}),
                            "CreateProject"))["createProjectV2"]["projectV2"]
    ctx.created.add_project(created["id"], created["number"], created["title"])
    ctx.data["project"] = created["id"]
    ctx.flags["create"] = True
    found = _gql_data(_ok(ctx.gql("FieldByName", {"projectId": created["id"], "name": "Status"}), "FieldByName"))
    status = (found.get("node") or {}).get("field")
    if status:
        ctx.created.add_ids(status["id"], *[o["id"] for o in status.get("options") or []])
        ctx.data["status_basic"] = status
    absent = _field_absent(ctx.gql("FieldByName", {"projectId": created["id"], "name": "Fetta"}), "Fetta")
    options = [{"name": n, "color": "GRAY", "description": ""} for n in ("uno", "due")]
    field = _gql_data(_ok(ctx.gql("CreateField", {"projectId": created["id"], "name": "Fetta",
                                                  "dataType": "SINGLE_SELECT", "options": options}),
                          "CreateField"))["createProjectV2Field"]["projectV2Field"]
    ctx.created.add_ids(field["id"], *[o["id"] for o in field.get("options") or []])
    ctx.flags["field"] = True
    node, status, source = _status_field(ctx)
    ctx.data["status"] = status
    seen = {"public": node.get("public"), "status_from": source,
            "status_options": [{k: o.get(k) for k in ("name", "color", "description")} for o in status["options"]],
            "custom_field_absent_before": absent,
            "custom_field_created": True}
    names = [o["name"] for o in status["options"]]
    return seen, AS_EXPECTED if node.get("public") is False and names == ["Todo", "In Progress", "Done"] else DIFFERENT


def _find(ctx, query):
    """`FindProject` per intero (pagine con `$after`): gli id trovati non si registrano mai."""
    nodes, after = [], None
    for _ in range(20):
        page = _gql_data(_ok(ctx.gql("FindProject", {"query": query, "after": after}), "FindProject"))
        conn = page["viewer"]["projectsV2"]
        nodes += conn["nodes"]
        if not conn["pageInfo"]["hasNextPage"]:
            break
        after = conn["pageInfo"]["endCursor"]
    return nodes


def s5(ctx):
    project = ctx.need("project")
    hit = lambda nodes: any(n["id"] == project for n in nodes)  # noqa: E731
    seen = {"found_at_once": hit(_find(ctx, PROJECT_TITLE)),
            "partial": hit(_find(ctx, PROJECT_TITLE.split()[-1].lower())),
            "case_insensitive": hit(_find(ctx, PROJECT_TITLE.upper()))}
    return seen, AS_EXPECTED if seen["found_at_once"] and seen["partial"] else DIFFERENT


def s22(ctx):
    body = f"Issue della sonda C4 di tollgate.\n\n{MARKER}"
    issue = _ok(ctx.rest("issue_create", {"title": ISSUE_TITLE, "body": body}), "issue_create").data
    ctx.created.add_issue(issue)
    ctx.data["issue"] = issue
    recent = _ok(ctx.rest("issues_recent"), "issues_recent").data
    row = next((r for r in recent if r.get("number") == issue["number"]), None)
    same = row is not None and (row.get("body") or "").replace("\r\n", "\n") == body
    seen = {"listed_at_once": row is not None, "body_same": same,
            "author_is_agent_viewer": row is not None and (row.get("user") or {}).get("login") == ctx.need("agent_login")}
    return seen, AS_EXPECTED if all(seen.values()) else DIFFERENT


def s6(ctx):
    variables = {"projectId": ctx.need("project"), "contentId": ctx.need("issue")["node_id"]}
    first = ctx.gql("AddItem", variables)
    if first.error_class is not None:
        ctx.flags["add"] = False
        return {"added": False, "error": _errors(first)}, DIFFERENT
    item = _gql_data(first)["addProjectV2ItemById"]["item"]["id"]
    ctx.created.add_ids(item)
    ctx.data["item"] = item
    ctx.flags["add"] = True
    again = _gql_data(_ok(ctx.gql("AddItem", variables), "AddItem ripetuto"))["addProjectV2ItemById"]["item"]["id"]
    ctx.created.add_ids(again)
    seen = {"added": True, "same_id_when_repeated": again == item}
    return seen, AS_EXPECTED if seen["same_id_when_repeated"] else DIFFERENT


def _update_status(ctx, options):
    """`C4UpdateStatus`: None se è andata bene (le opzioni nuove registrate), altrimenti l'errore, come dato."""
    reply = ctx.gql("C4UpdateStatus", {"fieldId": ctx.need("status")["id"], "options": options})
    if reply.error_class is not None:
        return _errors(reply)
    field = _gql_data(reply)["updateProjectV2Field"]["projectV2Field"]
    ctx.created.add_ids(*[o["id"] for o in field["options"]])
    ctx.data["status"] = dict(ctx.data["status"], options=field["options"])
    return None


def _set_status(ctx, option_name):
    status = ctx.need("status")
    option = _option(status, option_name)
    _ok(ctx.gql("SetField", {"projectId": ctx.need("project"), "itemId": ctx.need("item"), "fieldId": status["id"],
                             "value": {"singleSelectOptionId": option["id"]}}), "SetField")


def s2(ctx):
    _set_status(ctx, "Todo")
    item = ctx.need("item")
    before = _value(_project_checks(ctx).get("node") or {}, item)
    keys = ("name", "color", "description")
    with_ids = [{"id": o["id"], **{k: o[k] for k in keys}} for o in ctx.need("status")["options"]]
    error_with = _update_status(ctx, with_ids)
    kept = _value(_project_checks(ctx).get("node") or {}, item)
    error_without = _update_status(ctx, [{k: o[k] for k in keys} for o in ctx.need("status")["options"]])
    after = _value(_project_checks(ctx).get("node") or {}, item)
    seen = {"value_before": before, "kept_with_ids": kept == before, "lost_without_ids": after is None,
            "error_with_ids": error_with, "error_without_ids": error_without}
    return seen, DATA


def s9(ctx):
    project = ctx.need("project")
    made = []
    for _ in range(2):
        out = _gql_data(_ok(ctx.gql("AddDraft", {"projectId": project, "title": "prova C4 bozza",
                                                 "body": "bozza della sonda"}), "AddDraft"))
        item = out["addProjectV2DraftIssue"]["projectItem"]
        ctx.created.add_ids(item["id"], item["content"]["id"])
        made.append(item)
    wrong = ctx.gql("UpdateDraft", {"draftIssueId": made[0]["id"], "title": "prova C4 bozza 2", "body": None})
    right = ctx.gql("UpdateDraft", {"draftIssueId": made[0]["content"]["id"], "title": "prova C4 bozza 2",
                                    "body": "bozza della sonda, aggiornata"})
    nodes, after = [], None
    for _ in range(20):
        page = _gql_data(_ok(ctx.gql("ProjectItems", {"projectId": project, "after": after}), "ProjectItems"))
        conn = page["node"]["items"]
        nodes += conn["nodes"]
        if not conn["pageInfo"]["hasNextPage"]:
            break
        after = conn["pageInfo"]["endCursor"]
    drafts = [n for n in nodes if n["id"] in {m["id"] for m in made}]
    seen = {"two_cards": len({m["id"] for m in made}) == 2 and len(drafts) == 2,
            "item_id_refused": wrong.error_class is not None, "item_id_error": _errors(wrong),
            "draft_id_works": right.error_class is None,
            "creator_is_token_viewer": bool(drafts) and all(
                (d["content"].get("creator") or {}).get("login") == ctx.need("board_login") for d in drafts)}
    good = seen["two_cards"] and seen["item_id_refused"] and seen["draft_id_works"] and seen["creator_is_token_viewer"]
    return seen, AS_EXPECTED if good else DIFFERENT


def s7(ctx):
    reply = ctx.gql("C4Aliased", {"projectId": ctx.need("project"), "firstTitle": "prova C4 alias 1",
                                  "draftIssueId": ctx.need("project"), "secondTitle": "prova C4 alias 2"})
    data = _gql_data(reply)
    first = data.get("first")
    if first:
        item = first["projectItem"]
        ctx.created.add_ids(item["id"], (item.get("content") or {}).get("id"))
    seen = {"order": list(data), "first_applied": bool(first), "second_applied": bool(data.get("second")),
            "error_paths": [e.get("path") for e in reply.errors if isinstance(e, dict)], "error": _errors(reply)}
    return seen, DATA


def s10(ctx):
    variables = {"projectId": ctx.need("project"), "repositoryId": ctx.need("repo")}
    first, second = ctx.gql("C4Link", variables), ctx.gql("C4Link", variables)
    return {"first": _errors(first), "second": _errors(second)}, DATA


def _child(ctx, title):
    row = _ok(ctx.rest("issue_create", {"title": title, "body": f"Issue della sonda C4.\n\n{MARKER}"}),
              "issue_create").data
    ctx.created.add_issue(row)
    return row


def s11(ctx):
    parent = ctx.need("issue")
    child = _child(ctx, f"{ISSUE_TITLE} figlia")
    first = ctx.rest("sub_issue_add", {"sub_issue_id": child["id"]}, number=parent["number"])
    if first.error_class is None:
        ctx.created.add_link("sub_issue", parent["number"], child["id"])
    again = ctx.rest("sub_issue_add", {"sub_issue_id": child["id"]}, number=parent["number"])
    listed = ctx.rest("sub_issues_list", number=parent["number"], page=1)
    rows = listed.data if isinstance(listed.data, list) else []
    seen = {"first": _errors(first), "repeated": _errors(again), "listed": any(r.get("id") == child["id"] for r in rows)}
    good = first.status in (200, 201) and again.status == 422 and seen["listed"]
    return seen, AS_EXPECTED if good else DIFFERENT


def s12(ctx):
    issue = ctx.need("issue")
    blocking = _child(ctx, f"{ISSUE_TITLE} bloccante")
    first = ctx.rest("blocked_by_add", {"issue_id": blocking["id"]}, number=issue["number"])
    if first.error_class is None:
        ctx.created.add_link("blocked_by", issue["number"], blocking["id"])
    again = ctx.rest("blocked_by_add", {"issue_id": blocking["id"]}, number=issue["number"])
    listed = ctx.rest("blocked_by_list", number=issue["number"], page=1)
    rows = listed.data if isinstance(listed.data, list) else []
    seen = {"first": _errors(first), "repeated": _errors(again),
            "listed": any(r.get("id") == blocking["id"] for r in rows)}
    good = first.status in (200, 201) and again.status == 422 and seen["listed"]
    return seen, AS_EXPECTED if good else DIFFERENT


def s13(ctx):
    login = ctx.need("agent_login")
    reply = ctx.rest("assignees_add", {"assignees": [login]}, number=ctx.need("issue")["number"])
    logins = [a.get("login") for a in (reply.data or {}).get("assignees") or []] if isinstance(reply.data, dict) else []
    seen = {"status": reply.status, "login_listed": login in logins,
            "notification": "da chiedere all'utente dopo pulisci (issue «prova C4»)"}
    return seen, AS_EXPECTED if reply.status == 201 and login in logins else DIFFERENT


def s17(ctx):
    repo = _repo_checks(ctx).get("repository")
    if not repo:
        raise StepFailed("C4RepoChecks: il repo di prova non si risolve per il gh dell'agente")
    ref = repo.get("defaultBranchRef")
    target = (ref or {}).get("target") or {}
    if ref:
        ctx.data.update(default_branch=ref["name"], main_sha=target.get("oid"))
    seen = {"default_branch_present": bool(ref), "status_check_rollup_null": bool(ref) and
            target.get("statusCheckRollup") is None}
    return seen, DATA


def s16(ctx):
    sha, base = ctx.need("main_sha"), ctx.need("default_branch")
    _ok(ctx.rest("ref_create", {"ref": f"refs/heads/{BRANCH}", "sha": sha}), "ref_create")
    ctx.created.add_branch(BRANCH)
    content = base64.b64encode(b"file della sonda C4 di tollgate\n").decode()
    _ok(ctx.rest("file_put", {"message": "sonda C4", "content": content, "branch": BRANCH}), "file_put")
    pull = _ok(ctx.rest("pull_create", {"title": f"{ISSUE_TITLE} PR", "head": BRANCH, "base": base,
                                        "body": f"PR della sonda C4.\n\n{MARKER}"}), "pull_create").data
    ctx.created.add_issue(pull, "pulls")
    counts = _gql_data(_ok(ctx.gql("RepoCounts", {"owner": ctx.need("owner"), "name": REPO_NAME}), "RepoCounts"))
    recent = _ok(ctx.rest("issues_recent"), "issues_recent").data
    open_issues = [r for r in recent if r.get("state") == "open" and not r.get("pull_request")]
    prs = _repo_checks(ctx).get("repository") or {}
    seen = {"open_count": counts["repository"]["open"]["totalCount"], "open_issues_rest": len(open_issues),
            "open_prs": (prs.get("pullRequests") or {}).get("totalCount"),
            "cost": (counts.get("rateLimit") or {}).get("cost")}
    seen["prs_excluded"] = seen["open_count"] == seen["open_issues_rest"]
    return seen, DATA


def s15(ctx):
    made = _gql_data(_ok(ctx.gql("CreateProject", {"ownerId": ctx.need("viewer"), "title": S15_TITLE}),
                         "CreateProject"))["createProjectV2"]["projectV2"]
    ctx.created.add_project(made["id"], made["number"], made["title"])
    _ok(ctx.gql("C4DeleteProject", {"projectId": made["id"]}), "C4DeleteProject")
    ctx.created.mark_deleted(made["id"])
    deleted = ctx.gql_raw("FieldByName", {"projectId": made["id"], "name": "Status"})
    status = ctx.need("status")
    invalid = ctx.gql_raw("SetField", {"projectId": ctx.need("project"), "itemId": ctx.need("item"),
                                       "fieldId": status["id"], "value": {"text": "prova"}})
    seen = {"deleted_id": deleted, "invalid_input": invalid}
    shape = all(x["exit"] == 1 and x["status"] == 200 and x["json_on_stdout"] and x["headers"] for x in seen.values())
    return seen, AS_EXPECTED if shape and deleted["types"] else DIFFERENT


def s4(ctx):
    reply = ctx.gql("FindProject", {"query": PROJECT_TITLE, "after": None})
    board_ok = all(ctx.flags.get(k) for k in ("create", "field", "add"))
    seen = {"project_scope_enough": board_ok, "agent_error": _errors(reply)}
    if not board_ok:
        return seen, DIFFERENT
    return seen, NOT_OBSERVABLE if reply.error_class is None else AS_EXPECTED


def s3(ctx):
    _set_status(ctx, "In Progress")
    keys = ("name", "color", "description")
    renamed = [{"id": o["id"], **{k: o[k] for k in keys}, **({"name": "Fatto"} if o["name"] == "Done" else {})}
               for o in ctx.need("status")["options"]]
    error = _update_status(ctx, renamed)
    _ok(ctx.rest("issue_close", {"state": "closed"}, number=ctx.need("issue")["number"]), "issue_close")
    time.sleep(ctx.setup.wait_s)
    value = _value(_project_checks(ctx).get("node") or {}, ctx.need("item"))
    return {"renamed_to": None if error else "Fatto", "rename_error": error, "value_after_close": value}, DATA


def s18(ctx):
    return {"transient_5xx": sorted(set(ctx.transient))}, NOT_OBSERVABLE if not ctx.transient else DATA


STEPS: tuple[Step, ...] = (
    Step("S21", "board", s21),
    Step("S14", "agent", s14),
    Step("S20", "both", s20),
    Step("S19", "agent", s19),
    Step("S1", "board", s1),
    Step("S5", "board", s5),
    Step("S22", "agent", s22),
    Step("S6", "board", s6),
    Step("S2", "board", s2),
    Step("S9", "board", s9),
    Step("S7", "board", s7),
    Step("S10", "board", s10),
    Step("S11", "agent", s11),
    Step("S12", "agent", s12),
    Step("S13", "agent", s13),
    Step("S17", "agent", s17),
    Step("S16", "agent", s16),
    Step("S15", "board", s15),
    Step("S4", "board", s4, swap_client=True),
    Step("S3", "both", s3),
    Step("S18", "none", s18),
)


# ---------------------------------------------------------------- esegui, pulisci, rapporto

def _esiti_path(setup):
    return setup.probe_dir / "esiti.json"


def _load_esiti(setup):
    path = _esiti_path(setup)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _save_esiti(setup, esiti, secret):
    _write_private(_esiti_path(setup), json.dumps(_clean(esiti, (secret,) if secret else ()), indent=1,
                                                 ensure_ascii=False) + "\n")


def _fact_entry(fact, status, **extra):
    description, expected = FACTS[fact]
    return {"fact": description, "expected": expected, "status": status, **extra}


def esegui(setup, secret) -> int:
    created = Created(setup.probe_dir / "creati.json")
    ctx = Ctx(setup, secret, created)
    esiti = {"date": datetime.date.today().isoformat(), "facts": {}, "calls": ctx.calls}
    stopped = None
    for step in STEPS:
        ctx.step, ctx.phase = step, step.fact
        first_call = len(ctx.calls)
        entry = _fact_entry(step.fact, SKIPPED, client=step.client, swap_client=step.swap_client)
        if stopped is not None:
            entry["error"] = stopped
        else:
            try:
                seen, verdict = step.run(ctx)
                entry.update(status=SEEN, seen=seen, verdict=verdict)
            except StepFailed as e:
                entry.update(status=FAILED, error=str(e))
            except ProbeStop as e:
                entry.update(status=FAILED, error=str(e))
                stopped = f"sonda fermata al passo {step.fact}: {e}"
            except Exception as e:          # una risposta di forma inattesa, un gh lento: il passo e basta
                entry.update(status=FAILED, error=f"{type(e).__name__}: {e}")
        if ctx.retry_after_s is not None:
            esiti["rate_limit"] = {"retry_after_s": ctx.retry_after_s, "fact": step.fact}
        entry["calls"] = [c["name"] for c in ctx.calls[first_call:]]
        esiti["facts"][step.fact] = entry
        esiti["facts"]["S8"] = _fact_entry("S8", FIXED_S8, calls=[], verdict=FIXED_S8)
        _save_esiti(setup, esiti, secret)
        print(f"{step.fact}: {entry['status']}" + (f" ({entry.get('verdict')})" if entry.get("verdict") else "")
              + (f": {_clean(entry['error'], (secret,) if secret else ())}" if entry.get("error") else ""))
    print(f"S8: {FIXED_S8}")
    esiti["facts"] = {f"S{i}": esiti["facts"][f"S{i}"] for i in range(1, 23)}
    _save_esiti(setup, esiti, secret)
    if stopped:
        print(f"{stopped}. Lancia comunque pulisci.", file=sys.stderr)
    return 0 if all(e["status"] in (SEEN, FIXED_S8) for e in esiti["facts"].values()) else 1


def _gone(reply):
    """Una cancellazione riuscita o già fatta (404, 422): `pulisci` si può ripetere."""
    return reply is not None and (reply.error_class is None or reply.status in (404, 422))


def _clean_up(ctx, created, out):
    def attempt(what, fn):
        try:
            return fn()
        except ProbeStop:
            raise
        except StepFailed as e:
            out["errors"].append(f"{what}: {e}")
        except Exception as e:          # una forma inattesa: si annota e si va avanti
            out["errors"].append(f"{what}: {type(e).__name__}: {e}")
        return None

    for p in created.data["projects"]:
        if not p["deleted"]:
            reply = attempt("C4DeleteProject", lambda p=p: ctx.gql("C4DeleteProject", {"projectId": p["id"]}))
            if reply is not None and reply.error_class is None:
                created.mark_deleted(p["id"])
        check = attempt("FieldByName", lambda p=p: ctx.gql("FieldByName", {"projectId": p["id"], "name": "Status"}))
        gone = check is not None and _gql_data(check).get("node") is None and "NOT_FOUND" in _errors(check)["types"]
        if gone and not p["deleted"]:
            created.mark_deleted(p["id"])
        out["projects"][p["title"]] = "assente" if gone else "presente"
    for i, link in enumerate(created.data["links"], 1):
        if link["kind"] == "sub_issue":
            attempt("sub_issue_remove", lambda link=link: ctx.rest("sub_issue_remove", {"sub_issue_id": link["id"]},
                                                                   number=link["number"]))
            listed = attempt("sub_issues_list", lambda link=link: ctx.rest("sub_issues_list", number=link["number"],
                                                                           page=1))
        else:
            attempt("blocked_by_remove", lambda link=link: ctx.rest("blocked_by_remove", number=link["number"],
                                                                    id=link["id"]))
            listed = attempt("blocked_by_list", lambda link=link: ctx.rest("blocked_by_list", number=link["number"],
                                                                           page=1))
        rows = listed.data if listed is not None and listed.error_class is None and isinstance(listed.data, list) \
            else None
        still = rows is None or any(isinstance(r, dict) and r.get("id") == link["id"] for r in rows)
        out["links"][f"{link['kind']}-{i}"] = "rimasto" if still else "tolto"
    for kind, name in (("issues", "issue_close"), ("pulls", "pull_close")):
        for row in created.data[kind]:
            attempt(name, lambda row=row, name=name: _ok(ctx.rest(name, {"state": "closed"}, number=row["number"]),
                                                          name))
    for branch in created.data["branches"]:
        reply = attempt("ref_delete", lambda branch=branch: ctx.rest("ref_delete", branch=branch))
        out["branches"][branch] = "cancellato" if _gone(reply) else "rimasto"
    recent = attempt("issues_recent", lambda: _ok(ctx.rest("issues_recent"), "issues_recent").data) or []
    states = {r.get("number"): r.get("state") for r in recent if isinstance(r, dict)}
    for kind in ("issues", "pulls"):
        for i, row in enumerate(created.data[kind], 1):
            out[kind][f"{kind[:-1]}-{i}"] = "chiusa" if states.get(row["number"]) == "closed" else "aperta"
    registered = {p["id"] for p in created.data["projects"]}
    found = attempt("FindProject", lambda: _find(ctx, ghguard.C4_PROJECT_PREFIX))
    if found is not None:
        orphans = [n for n in found if n["title"].startswith(ghguard.C4_PROJECT_PREFIX) and n["id"] not in registered]
        out["unregistered_projects"] = len(orphans)
        out["unregistered_numbers"] = sorted(n["number"] for n in orphans)


def pulisci(setup, secret) -> int:
    """Cancella e chiude solo ciò che il file dei creati registra, poi rilegge; si può ripetere: ciò che è già tolto
    conta come tolto. Prima, come `esegui`, verifica gli account; a un arresto di sicurezza si ferma (incompleta)."""
    created = Created(setup.probe_dir / "creati.json")
    ctx = Ctx(setup, secret, created)
    ctx.phase = "pulisci"
    esiti = _load_esiti(setup)
    ctx.calls = esiti.setdefault("calls", [])
    out = {"projects": {}, "links": {}, "issues": {}, "pulls": {}, "branches": {}, "errors": [],
           "unregistered_projects": None, "unregistered_numbers": []}
    try:
        _verify_accounts(ctx)
        ctx.data["owner"] = ghguard.OWNER
        _clean_up(ctx, created, out)
    except ProbeStop as e:
        out["errors"].append(f"pulizia fermata: {e}")
        if ctx.retry_after_s is not None:
            out["retry_after_s"] = ctx.retry_after_s
    good = (not out["errors"] and out["unregistered_projects"] is not None
            and all(v == "assente" for v in out["projects"].values())
            and all(v == "tolto" for v in out["links"].values())
            and all(v == "chiusa" for k in ("issues", "pulls") for v in out[k].values())
            and all(v == "cancellato" for v in out["branches"].values()))
    out["status"] = "riuscita" if good else "incompleta"
    esiti["pulizia"] = out
    _save_esiti(setup, esiti, secret)
    orphans = out["unregistered_projects"]
    print(f"pulizia: {out['status']}; Project non registrati col prefisso: {'?' if orphans is None else orphans}"
          + (" (numeri in esiti.json: li cancella l'utente)" if orphans else "")
          + ("" if good else ". Rilancia pulisci finché dice riuscita (o chiudi a mano)"))
    for e in out["errors"]:
        print(f"pulizia: {_clean(e, (secret,) if secret else ())}", file=sys.stderr)
    return 0 if good else 1


def _placeholders(created):
    """(valore, segnaposto) da togliere dalla bozza, i più lunghi prima."""
    pairs = []
    for p in created.get("projects") or []:
        pairs.append((p["id"], "<ID-PROGETTO>"))
    for node in created.get("ids") or []:
        pairs.append((node, "<ID>"))
    for row in (created.get("issues") or []) + (created.get("pulls") or []):
        pairs += [(row["node_id"], "<ID>"), (str(row["id"]), "<ID>")]
    if created.get("viewer"):
        pairs.append((created["viewer"]["id"], "<ID>"))
    if created.get("repo"):
        pairs.append((created["repo"], "<ID>"))
    return sorted(pairs, key=lambda x: len(x[0]), reverse=True)


def _numbers(created):
    rows = (created.get("issues") or []) + (created.get("pulls") or []) + (created.get("projects") or [])
    return {str(r["number"]) for r in rows if isinstance(r.get("number"), int)}


def _anonymize(text, created, logins, numbers=False):
    """Id, nome del repo e login sostituiti ovunque; i numeri registrati solo con `numbers` (i valori visti)."""
    for value, mark in _placeholders(created):
        if value:
            text = text.replace(value, mark)
    if numbers:
        for number in sorted(_numbers(created), key=len, reverse=True):
            text = re.sub(rf"(?<![\w<-]){re.escape(number)}(?![\w>-])", "<numero>", text)
    text = re.sub(re.escape(REPO_NAME), "<repo di prova>", text, flags=re.IGNORECASE)
    for login in sorted({x for x in logins if x}, key=len, reverse=True):
        text = re.sub(re.escape(login), "<proprietario>", text, flags=re.IGNORECASE)
    return text


# chiavi degli esiti con numeri che non identificano niente (codici, conteggi, costo): restano anche quando
# coincidono con il numero di un'issue registrata
SAFE_NUMBERS = ("status", "exit", "open_count", "open_issues_rest", "open_prs", "cost", "retry_after_s")


def _bozza_value(value, created, logins, key=None):
    """Un valore visto per la bozza: ogni stringa con i segnaposto (anche i numeri registrati) e solo dopo
    accorciata; un numero registrato fuori da `SAFE_NUMBERS` diventa `<numero>`."""
    if isinstance(value, dict):
        return {k: _bozza_value(v, created, logins, k) for k, v in value.items()}
    if isinstance(value, list):
        return [_bozza_value(v, created, logins, key) for v in value]
    if isinstance(value, str):
        text = _anonymize(value, created, logins, numbers=True)
        return text if len(text) <= MESSAGE_MAX else text[:MESSAGE_MAX] + "…"
    if isinstance(value, int) and not isinstance(value, bool) and key not in SAFE_NUMBERS \
            and str(value) in _numbers(created):
        return "<numero>"
    return value


def _show(value, created, logins):
    if value is None:
        return "—"
    shown = _bozza_value(value, created, logins)
    if isinstance(shown, (dict, list)):
        return json.dumps(shown, ensure_ascii=False, separators=(", ", ": "))
    return str(shown)


def rapporto(setup) -> int:
    esiti = _load_esiti(setup)
    if not esiti.get("facts"):
        print("rapporto: esiti.json assente o vuoto: lancia prima esegui", file=sys.stderr)
        return 1
    created_path = setup.probe_dir / "creati.json"
    created = json.loads(created_path.read_text(encoding="utf-8")) if created_path.exists() else {}
    logins = list(created.get("logins") or []) + [((created.get("viewer") or {}).get("login")), ghguard.OWNER]
    facts = esiti["facts"]
    verdicts = [f.get("verdict") if f["status"] == SEEN else f["status"] for f in facts.values()]
    good = all(v in (AS_EXPECTED, DATA, NOT_OBSERVABLE, FIXED_S8) for v in verdicts)
    lines = ["# Sonda C4a su GitHub vero: bozza dagli esiti", "",
             f"Data degli esiti: {esiti.get('date', '—')}", "",
             f"Esito: {'riuscita' if good else 'riuscita con differenze'}", "",
             "| | Fatto | Atteso | Visto | Esito |", "|---|---|---|---|---|"]
    for i in range(1, 23):
        fact = facts.get(f"S{i}") or _fact_entry(f"S{i}", SKIPPED)
        seen = _show(fact.get("seen"), created, logins) if fact["status"] == SEEN else \
            _show(fact.get("error") or fact["status"], created, logins)
        verdict = fact.get("verdict") if fact["status"] == SEEN else fact["status"]
        cells = [fact["fact"], fact["expected"], seen, verdict or "—"]
        lines.append(f"| S{i} | " + " | ".join(c.replace("|", "/").replace("\n", " ") for c in cells) + " |")
    cleanup = esiti.get("pulizia")
    lines += ["", "## Pulizia", ""]
    if cleanup:
        lines.append(f"- esito: {cleanup['status']}")
        for key in ("projects", "links", "issues", "pulls", "branches"):
            if cleanup.get(key):
                lines.append(f"- {key}: " + ", ".join(f"{k} {v}" for k, v in cleanup[key].items()))
        lines.append(f"- Project col prefisso non registrati (li cancella l'utente): {cleanup['unregistered_projects']}")
        lines += [f"- errore: {_show(e, created, logins)}" for e in cleanup.get("errors") or []]
    else:
        lines.append("- pulisci non è ancora stato lanciato")
    lines += ["", "## Limiti", "",
              f"- S8: {FIXED_S8}; il percorso `users/…/projectsV2/…` resta fuori dal profilo `c4`.",
              "- S13: la notifica la dice l'utente, dopo `esegui` e `pulisci`.",
              "- S18: un 500 a corpo vuoto non si provoca; se capita, lo dice la riga S18.",
              "- Una creazione andata in timeout può essere stata applicata senza essere registrata: per i Project la "
              "conta `pulisci` (col prefisso, non registrati), per issue e PR no: si guardano a mano.", ""]
    text = _anonymize("\n".join(lines), created, logins)
    _write_private(setup.probe_dir / "rapporto-bozza.md", text)
    print(f"rapporto: bozza scritta in {setup.probe_dir / 'rapporto-bozza.md'}")
    return 0


# ---------------------------------------------------------------- preparazione e controlli

def _write_wrapper(setup):
    """`<cartella>/bin/gh` (0555): fissa profilo, gh vero, registro, file temporanei e file dei creati."""
    setup.wrapper.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    env = {"P4_PROFILE": "c4", "P4_REAL_GH": str(setup.real_gh), "P4_LOG": str(setup.probe_dir / "comandi.log"),
           "P4_TMP": str(setup.state.root / "tmp"), "C4_CREATED": str(setup.probe_dir / "creati.json")}
    text = ("#!/usr/bin/env bash\n"
            "# gh con guardia della sonda di C4a (spikes/c4/probe.py): valori fissati alla generazione\n"
            "unset GH_DEBUG DEBUG GH_HOST GITHUB_TOKEN GH_ENTERPRISE_TOKEN GITHUB_ENTERPRISE_TOKEN\n"
            "export " + " ".join(f"{k}={shlex.quote(v)}" for k, v in env.items()) + "\n"
            f"exec python3 -B -I {shlex.quote(str(GHWRAP))} \"$@\"\n")
    if setup.wrapper.exists():
        setup.wrapper.chmod(0o700)
        setup.wrapper.unlink()
    setup.wrapper.write_text(text)
    setup.wrapper.chmod(0o555)
    (setup.state.root / "tmp").mkdir(mode=0o700, exist_ok=True)
    log = setup.probe_dir / "comandi.log"
    os.close(os.open(log, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600))     # il registro della guardia nasce 0600
    os.chmod(log, 0o600)


def _check_env():
    for name in GH_ENV:
        if name in os.environ:
            raise Refused(f"rifiuto: {name} è impostata: la sonda non parte con le variabili di gh che cambiano "
                          f"token, host o registro (mai il valore). Toglila e rilancia")


def _git_ignored(target: Path) -> bool | None:
    """True se `target` sta in un repo git ed è ignorato, False se ci sta e non è ignorato, None fuori da git."""
    base = target
    while not base.exists():
        base = base.parent
    top = subprocess.run(["git", "-C", str(base), "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                         stdin=subprocess.DEVNULL)
    if top.returncode != 0:
        return None
    r = subprocess.run(["git", "-C", str(base), "check-ignore", "-q", str(target)], capture_output=True,
                       stdin=subprocess.DEVNULL)
    return r.returncode == 0


def _check_dir() -> Path:
    raw = os.environ.get("C4_PROBE_DIR", "")
    if not raw:
        raise Refused("rifiuto: C4_PROBE_DIR non impostata: serve la cartella della sonda (percorso assoluto)")
    if not os.path.isabs(raw):
        raise Refused("rifiuto: C4_PROBE_DIR deve essere un percorso assoluto")
    target = Path(os.path.abspath(raw))
    # la cartella di stato vera in forma lessicale e con la sola cartella personale risolta: mai `resolve()` su di lei
    home = Path(os.path.abspath(Path.home()))
    rel = paths.default_state_root().relative_to(Path.home())
    roots = {home / rel, home.resolve() / rel}
    for form in {target, target.resolve()}:
        if any(form == root or root in form.parents for root in roots):
            raise Refused("rifiuto: C4_PROBE_DIR sta dentro la cartella di stato di tollgate: usa W/sonda-c4")
    # la cartella del token delle bacheche e quella di gh (D15: si risolvono solo la cartella personale e ~/.config)
    config = Path(os.path.abspath(Path.home())) / ".config"
    private = set(boardtoken.token_dir_forms())
    private |= {config / "gh", config.parent.resolve() / ".config" / "gh", config.resolve() / "gh"}
    for form in {target, target.resolve()}:
        if any(form == root or root in form.parents for root in private):
            raise Refused("rifiuto: C4_PROBE_DIR sta sotto la cartella di configurazione del token delle bacheche o "
                          "di gh: usa W/sonda-c4")
    if _git_ignored(target) is False:
        raise Refused("rifiuto: C4_PROBE_DIR sta in un repo git e git non la ignora: il file dei creati finirebbe "
                      "nel repo")
    return target


def _check_flag():
    if os.environ.get("C4_PROBE_REAL") != "1":
        raise Refused("rifiuto: la sonda su GitHub vero vuole C4_PROBE_REAL=1 (la lancia solo il controller)")


def _real_setup() -> Setup:
    _check_env()
    target = _check_dir()
    _check_flag()
    target.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(target, 0o700)
    wrapper = target / "bin" / "gh"
    found = shutil.which("gh", path=os.pathsep.join(p for p in os.environ.get("PATH", "").split(os.pathsep)
                                                     if Path(p or ".").resolve() != wrapper.parent.resolve()))
    if found is None:
        raise Refused("rifiuto: gh non si trova nel PATH")
    setup = Setup(target, paths.State(target, False), wrapper, Path(found), WAIT_S)
    _write_wrapper(setup)
    os.environ["PATH"] = str(wrapper.parent) + os.pathsep + os.environ.get("PATH", "")
    return setup


def _fake_data(viewer_login, seed=None):
    data = {"viewer": {"id": "U_sonda", "login": viewer_login}, "board_token": TEST_TOKEN,
            "board_scopes": "project", "scopes": "project", "agent_scopes": "repo, read:org, gist",
            "open_issues": [], "projects": [],
            "repository": {"id": "R_sonda", "default_branch": "main", "oid": "e" * 40}}
    data.update(seed or {})
    return data


@contextlib.contextmanager
def _fake_environment(work: Path, real_gh: Path | None, seed: dict | None):
    """Lo stato di test della prova a secco (decisione 24): sentinella, token PROVA-123 nel file della variabile,
    `TOLLGATE_GH` = il gh della guardia con `fakegh` dietro. L'ambiente del processo torna com'era all'uscita."""
    probe_dir = work / "sonda"
    probe_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    (probe_dir / paths.SENTINEL).write_text("")
    token_dir = work / "token"
    token_dir.mkdir(mode=0o700, exist_ok=True)
    token_file = token_dir / boardtoken.TOKEN_NAME
    token_file.write_text(TEST_TOKEN + "\n")
    token_file.chmod(0o600)
    data, log = work / "fakegh-data.json", work / "fakegh.log"
    data.write_text(json.dumps(_fake_data(ghguard.OWNER, seed)))
    setup = Setup(probe_dir, paths.State(probe_dir, True), probe_dir / "bin" / "gh", real_gh or FAKEGH, 0)
    _write_wrapper(setup)
    values = {"TOLLGATE_GH": str(setup.wrapper), "TOLLGATE_BOARD_TOKEN_FILE": str(token_file),
              "TOLLGATE_FAKEGH_DATA": str(data), "TOLLGATE_FAKEGH_LOG": str(log)}
    saved = {k: os.environ.get(k) for k in values}
    os.environ.update(values)
    try:
        yield setup
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def run_controlla(work: Path, *, seed: dict | None = None, real_gh: Path | None = None) -> int:
    """La prova a secco in `work`: `esegui`, `pulisci` e `rapporto` su `fakegh` (o su `real_gh`, un finto)."""
    _check_env()
    with _fake_environment(Path(work), real_gh, seed) as setup:
        secret = boardtoken.read(setup.state)
        if secret is None:
            print("controlla: il token di prova non si legge", file=sys.stderr)
            return 1
        code = esegui(setup, secret)
        code = pulisci(setup, secret) or code
        code = rapporto(setup) or code
    print(f"controlla: {'riuscita' if code == 0 else 'non riuscita'}")
    return code


def main(argv) -> int:
    mode = argv[0] if argv else ""
    try:
        if mode == "controlla" and len(argv) <= 2:
            if len(argv) == 2:
                return run_controlla(Path(argv[1]))
            work = Path(tempfile.mkdtemp(prefix="tollgate-c4-probe-"))
            try:
                return run_controlla(work)
            finally:
                shutil.rmtree(work, ignore_errors=True)
        if mode in ("esegui", "pulisci", "rapporto") and len(argv) == 1:
            setup = _real_setup()
            if mode == "rapporto":
                return rapporto(setup)
            if mode == "esegui":
                _check_previous(setup.probe_dir)
            secret = boardtoken.read(setup.state)
            if secret is None:
                print("token delle bacheche assente o non leggibile: i passi con il client board falliscono",
                      file=sys.stderr)
            return esegui(setup, secret) if mode == "esegui" else pulisci(setup, secret)
    except Refused as e:
        print(str(e), file=sys.stderr)
        return 2
    print(__doc__, file=sys.stderr)
    return 2


def _check_previous(probe_dir: Path) -> None:
    """Prima di un nuovo `esegui`: un giro con il file dei creati va ripulito (`pulizia.status` = `riuscita`), poi
    i suoi file vanno in `giro-<n>/`; altrimenti `Refused`, e il file dei creati resta dov'è per `pulisci`."""
    if (probe_dir / "creati.json").exists():
        path = probe_dir / "esiti.json"
        esiti = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        status = (esiti.get("pulizia") or {}).get("status")
        if status is None:
            raise Refused("rifiuto: il giro precedente non è stato ripulito: lancia prima pulisci")
        if status != "riuscita":
            raise Refused(f"rifiuto: l'ultima pulizia è «{status}»: rilancia pulisci finché dice riuscita "
                          "(o chiudi a mano), poi esegui")
    _archive(probe_dir)


def _archive(probe_dir: Path) -> None:
    """Il giro precedente già ripulito va in `giro-<n>/`."""
    files = [probe_dir / n for n in ("creati.json", "esiti.json", "comandi.log", "rapporto-bozza.md")]
    if not any(f.exists() for f in files):
        return
    n = 1
    while (probe_dir / f"giro-{n}").exists():
        n += 1
    dest = probe_dir / f"giro-{n}"
    dest.mkdir(mode=0o700)
    for f in files:
        if f.exists():
            os.replace(f, dest / f.name)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
