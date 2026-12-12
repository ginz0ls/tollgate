"""Le operazioni verso GitHub (C4a, decisione 15, tabella «Le scritture verso GitHub»): le chiama solo `ghdrain`.

Ogni chiamata fa una sola prova (`ghcli.graphql` o `ghcli.rest`), con un documento o un percorso preso per nome da
`ghqueries` e il client di `ghqueries.CLIENT`: `board` (il token delle bacheche, `Clients.board`) o `agent` (il `gh`
già autenticato dell'agente). Un errore diventa `CallFailed`, con la classe di `ghcli.classify`, lo stato HTTP (nullo
senza) e il client della chiamata fallita, da cui `ghdrain` decide il blocco (decisione 14). Titoli e corpi stanno solo
nel file `--input`. Ogni chiamata, di tutti e due i client, fissa `--hostname github.com` (`pin_host`): con
`GH_HOST` nell'ambiente quella dell'agente andrebbe a un altro host.

Si ripetono senza controllo solo le scritture che GitHub rende idempotenti o che impostano uno stato (`safe`); le
creazioni si ricontrollano prima (`check_first`), cercando il marcatore della voce (`marker`) e adottando ciò che lo
porta solo se l'autore è il login del client che scrive (`viewer`): in un repo pubblico chiunque può scrivere un
marcatore prevedibile. Sotto-issue e dipendenze si leggono prima (`read_first`), come la madre e le sue fette prima
di chiuderla (C5). Ogni operazione comincia dal
controllo, quindi dopo un 500 a corpo vuoto il tentativo successivo riparte da lì. Le liste lette prima di una
creazione si leggono per intero (REST con `page` fino a una pagina corta, GraphQL con `$after` fino a `hasNextPage`
falso), salvo `issues_recent`, una pagina delle ultime 100 (S22).

`Clients.cache` tiene per uno svuotamento i `Viewer`, i Project per titolo (con il segno «creato ora»), i campi per
nome, gli id delle issue, la lettura `RepoCard`, le bacheche già riparate e l'ora dell'ultima scrittura: tra due
scritture, anche della stessa operazione, passano almeno `WRITE_GAP_S` secondi (decisione 17). `ghops` non calcola
chiavi: riceve `Target.key` e, per un valore su una bozza, `Target.ref_key`.

Le bacheche di C4b (decisioni 5-9 e 18 del piano di C4b) si riconoscono dal titolo (`boardview.project_title(repo)`
e `boardview.MAIN_TITLE`): con più Project dal titolo esatto vale quello col `number` più basso. Su una bacheca di
progetto `set_field` si ripara da sé (collegamento al repo, colonne di `Status`, campi di `WORK_FIELDS`); prima di
scrivere su una bacheca di tollgate, o su un'issue del repo (C5), il proprietario del repo deve essere il login
dell'agente (`ForeignRepo`)."""
from __future__ import annotations

import hashlib
import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable

from tollgate_analysis import boardview

from . import ghcli, ghqueries

WRITE_GAP_S = 1.0
# REST: 100 elementi per pagina (`per_page=100` dei modelli di `ghqueries.REST`); una pagina più corta è l'ultima.
REST_PAGE = 100
# Pagine al più per una lista: oltre, la risposta è una forma che non si conosce (`transient`).
MAX_PAGES = 100
# S1: un campo che non c'è, chiesto con `field(name:)`, dà a HTTP 200 un errore con questo messaggio.
_FIELD_ABSENT = re.compile(r"Could not resolve to an? \S+ with the name (?P<name>.+)")
# Il valore di un campo (`outbound`, tipo `value`) e la sua chiave in `ProjectV2FieldValue`.
_VALUE_KEYS = {"text": "text", "number": "number", "date": "date"}
# Un minuto in ora UTC, la forma del tipo `stamp` di `outbound` e di `boardview.minute` (decisione 6).
_STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}")

_sleep = time.sleep          # sostituiti nei test, che così non dormono
_clock = time.monotonic


@dataclass
class Clients:
    """I due `gh` di uno svuotamento: `board` è il token delle bacheche (nullo se manca), l'agente non ha token.
    `cache` vale per la durata di uno svuotamento. Per il canale `telegram` (C4b, decisione 23) il notificatore passa
    per nome `telegram` (`telegram.Bot`: chiave, chat e `opener`) e `forbidden` (`outbound.Forbidden` della
    macchina, per `outbound.check_text` del testo prima dell'invio); lo svuotatore li lascia nulli."""
    state: object
    board: ghcli.Secret | None
    tmpdir: Path
    timeout: float
    cache: dict = field(default_factory=dict)
    telegram: object | None = None
    forbidden: object | None = None


class CallFailed(Exception):
    """Una chiamata non riuscita: `error_class` di `classify`, `status` HTTP (nullo senza, decisione 12),
    `retry_after_s` per `rate_limit`, `client` della chiamata fallita (non dell'`Op`, decisione 14). Il messaggio
    nomina solo il documento o il percorso, mai un testo di GitHub."""

    def __init__(self, error_class: str, client: str, *, status: int | None = None,
                 retry_after_s: int | None = None, what: str = ""):
        super().__init__(f"{what}: {error_class}" + (f" (HTTP {status})" if status is not None else ""))
        self.error_class, self.client = error_class, client
        self.status, self.retry_after_s = status, retry_after_s


class ForeignRepo(CallFailed):
    """Il repo non è dell'account dell'agente (decisione 18): `rejected`, prima di ogni scrittura, senza stato."""

    def __init__(self, what: str):
        super().__init__("rejected", "agent", what=what)


@dataclass(frozen=True)
class Target:
    """Dove va una voce: il repo, il lavoro (`issue`), la chiave della voce e, per `field_value` su una bozza, la
    chiave della voce `draft` (`ref_key`). I numeri da colpire su GitHub stanno nel payload. `last_error` è la classe
    del fallimento prima di questo tentativo (`QueueItem.error_class`, decisione 10), nulla per una voce nuova.
    `prepared` è il «prima» della voce (`Op.prepare`, C4b decisione 21), nullo senza; si passa per nome."""
    owner: str
    name: str
    repo_key: str
    issue: int | None
    key: str
    ref_key: str | None = None
    last_error: str | None = None
    prepared: dict | None = None


@dataclass(frozen=True)
class Op:
    """`run(cl, target, payload) -> result`; `client` è quello della scrittura; `repeat` dice come si ripete; `uses`
    i client che l'operazione chiama (nullo: solo `client`), da cui `ghdrain` decide quale blocco toglie un successo
    (F5, decisione 10). `prepare(cl, target, payload)` legge com'era prima di scrivere (C4b, decisione 21): lo
    svuotatore lo chiama solo se la chiave non ha già un «prima» salvato, salva un risultato non nullo prima di `run`
    e lo passa in `Target.prepared`."""
    run: Callable[[Clients, Target, dict], dict]
    client: str
    repeat: str
    uses: tuple[str, ...] | None = None
    prepare: Callable[[Clients, Target, dict], dict | None] | None = None

    @property
    def clients(self) -> tuple[str, ...]:
        return self.uses if self.uses is not None else (self.client,)


@dataclass(frozen=True)
class Viewer:
    id: str
    login: str


@dataclass(frozen=True)
class Counts:
    open: int
    closed: int


def marker(kind: str, key: str) -> str:
    """Il marcatore stabile di una voce, in fondo al corpo: niente nomi, solo il tipo e l'impronta della chiave."""
    return "<!-- tollgate:" + kind + ":" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:16] + " -->"


# Il principio del marcatore di un'issue di tollgate (`marker("issue", …)`): riconosce le fette (C5, decisione 8).
_ISSUE_MARK = "<!-- tollgate:issue:"


def _with_marker(body: str, mark: str) -> str:
    return f"{body}\n\n{mark}" if body else mark


def _same_body(found, wanted: str) -> bool:
    """Il corpo di una bozza confrontato dopo `\r\n` → `\n` e `strip()`: GitHub può dare gli a capo di Windows."""
    def norm(text: str) -> str:
        return text.replace("\r\n", "\n").strip()
    return isinstance(found, str) and norm(found) == norm(wanted)


def _own_draft_node(node: dict, mark: str, login: str) -> bool:
    """Un elemento è la bozza della voce: porta il marcatore nel corpo, l'autore è `login` (il token delle bacheche:
    in un repo pubblico chiunque può scrivere un marcatore) e ha gli `id` dell'elemento e della bozza."""
    content = node.get("content")
    return (isinstance(content, dict) and _has_marker(content.get("body"), mark)
            and _login(content, "creator") == login and isinstance(node.get("id"), str)
            and isinstance(content.get("id"), str))


# --- le chiamate -------------------------------------------------------------------------------------------------

class _Answer:
    """Il corpo di una risposta riuscita; `get` scende per chiavi e indici, e una forma inattesa è `transient`."""

    def __init__(self, data, what: str, client: str, status: int | None):
        self.data, self.what, self.client, self.status = data, what, client, status

    def get(self, *path):
        value = self.data
        for step in path:
            if isinstance(step, str) and isinstance(value, dict) and step in value:
                value = value[step]
            else:
                raise self.shape()
        return value

    def shape(self) -> CallFailed:
        return CallFailed("transient", self.client, status=self.status, what=f"{self.what}: forma inattesa")


def _who(name: str, client: str | None) -> str:
    declared = ghqueries.CLIENT[name]
    if declared == "any":
        if client not in ("board", "agent"):
            raise ValueError(f"{name}: serve il client")
        return client
    return declared


def _token(cl: Clients, who: str, what: str) -> ghcli.Secret | None:
    if who != "board":
        return None
    if cl.board is None:
        raise CallFailed("auth", "board", what=f"{what}: token delle bacheche assente")
    return cl.board


def _send(cl: Clients, write: bool, call: Callable[[], ghcli.Reply]) -> ghcli.Reply:
    """Una chiamata; prima di una scrittura l'attesa che serve a tenere `WRITE_GAP_S` dalla precedente."""
    if not write:
        return call()
    last = cl.cache.get("last_write")
    if last is not None:
        wait = WRITE_GAP_S - (_clock() - last)
        if wait > 0:
            _sleep(wait)
    try:
        return call()
    finally:
        cl.cache["last_write"] = _clock()


def _failed(reply: ghcli.Reply, what: str, who: str) -> CallFailed:
    return CallFailed(reply.error_class, who, status=reply.status, retry_after_s=reply.retry_after_s, what=what)


def _gql_reply(cl: Clients, name: str, variables: dict, client: str | None = None) -> tuple[ghcli.Reply, str]:
    who = _who(name, client)
    query = ghqueries.GRAPHQL[name]
    token = _token(cl, who, name)
    reply = _send(cl, query.lstrip().startswith("mutation"),
                  lambda: ghcli.graphql(cl.state, query, variables, token=token, pin_host=True,
                                        tmpdir=cl.tmpdir, timeout=cl.timeout))
    return reply, who


def _gql(cl: Clients, name: str, variables: dict, client: str | None = None) -> _Answer:
    reply, who = _gql_reply(cl, name, variables, client)
    if reply.error_class is not None:
        raise _failed(reply, name, who)
    return _Answer(_Answer(reply.data, name, who, reply.status).get("data"), name, who, reply.status)


def _rest(cl: Clients, op: str, *, body: dict | None = None, **values) -> _Answer:
    method, template = ghqueries.REST[op]
    who = _who(op, None)
    path = template.format(**values)
    token = _token(cl, who, op)
    reply = _send(cl, method != "GET",
                  lambda: ghcli.rest(cl.state, method, path, body=body, token=token, pin_host=True,
                                     tmpdir=cl.tmpdir, timeout=cl.timeout))
    if reply.error_class is not None:
        raise _failed(reply, op, who)
    return _Answer(reply.data, op, who, reply.status)


def _gql_pages(cl: Clients, name: str, variables: dict, *path):
    """Le pagine di una lista GraphQL (`first: 100`, `$after` fino a `hasNextPage` falso), come `(nodi, risposta)`.
    `hasNextPage` vero senza cursore, o più di `MAX_PAGES` pagine: forma inattesa, con lo stato dell'ultima
    risposta."""
    after = None
    for _ in range(MAX_PAGES):
        answer = _gql(cl, name, {**variables, "after": after})
        nodes, info = answer.get(*path, "nodes"), answer.get(*path, "pageInfo")
        if not isinstance(nodes, list) or not isinstance(info, dict):
            raise answer.shape()
        yield [n for n in nodes if isinstance(n, dict)], answer
        if not info.get("hasNextPage"):
            return
        after = info.get("endCursor")
        if not isinstance(after, str) or not after:
            raise answer.shape()
    raise CallFailed("transient", answer.client, status=answer.status, what=f"{name}: troppe pagine")


def _rest_pages(cl: Clients, op: str, **values):
    """Le pagine di una lista REST (`page` da 1 fino a una pagina con meno di `REST_PAGE` elementi), come
    `(righe, risposta)`; oltre `MAX_PAGES` forma inattesa con lo stato dell'ultima risposta."""
    for page in range(1, MAX_PAGES + 1):
        answer = _rest(cl, op, page=page, **values)
        if not isinstance(answer.data, list):
            raise answer.shape()
        yield [r for r in answer.data if isinstance(r, dict)], answer
        if len(answer.data) < REST_PAGE:
            return
    raise CallFailed("transient", answer.client, status=answer.status, what=f"{op}: troppe pagine")


def _rest_has(cl: Clients, op: str, wanted, **values) -> bool:
    """Vero se una riga della lista (tutte le pagine) ha `id` uguale a `wanted`."""
    return any(r.get("id") == wanted for rows, _ in _rest_pages(cl, op, **values) for r in rows)


def _login(row: dict, key: str) -> str | None:
    author = row.get(key)
    return author.get("login") if isinstance(author, dict) else None


def _has_marker(text, mark: str) -> bool:
    return isinstance(text, str) and mark in text


# --- le letture --------------------------------------------------------------------------------------------------

def viewer(cl: Clients, client: str) -> Viewer:
    """Il `Viewer` del client (`board` o `agent`), una volta per svuotamento."""
    key = ("viewer", client)
    if key not in cl.cache:
        answer = _gql(cl, "Viewer", {}, client)
        found = Viewer(answer.get("viewer", "id"), answer.get("viewer", "login"))
        if not isinstance(found.id, str) or not isinstance(found.login, str) or not found.login:
            raise answer.shape()
        cl.cache[key] = found
    return cl.cache[key]


def repo_counts(cl: Clients, owner: str, name: str) -> Counts:
    """Le issue aperte e chiuse del repo (senza le PR, S16), con il `gh` dell'agente."""
    answer = _gql(cl, "RepoCounts", {"owner": owner, "name": name})
    counts = Counts(answer.get("repository", "open", "totalCount"),
                    answer.get("repository", "closed", "totalCount"))
    if not all(isinstance(n, int) for n in (counts.open, counts.closed)):
        raise answer.shape()
    return counts


def _own_repo(cl: Clients, target) -> None:
    """Il proprietario del repo (di un `Target` o di una coppia `(proprietario, repo)`) deve essere il login del `gh`
    dell'agente, senza maiuscole (decisione 18); altrimenti `ForeignRepo`. Una lettura del `Viewer`, già in cache."""
    owner = target.owner if isinstance(target, Target) else target[0]
    if not isinstance(owner, str) or owner.lower() != viewer(cl, "agent").login.lower():
        raise ForeignRepo("repo di un altro account")


def _repo_card(cl: Clients, repo: tuple[str, str]) -> dict:
    """`RepoCard` con il `gh` dell'agente, una volta per giro di cache del client (`Clients.cache`; `set_assignee` la
    toglie dopo una scrittura): l'`id` del repo, le issue chiuse, aperte e
    assegnate al login dell'agente (senza le PR) e lo stato dei controlli del ramo predefinito (nullo senza)."""
    key = ("repo_card", *repo)
    if key not in cl.cache:
        answer = _gql(cl, "RepoCard", {"owner": repo[0], "name": repo[1], "login": viewer(cl, "agent").login})
        found = {"id": answer.get("repository", "id"), "open": answer.get("repository", "open", "totalCount"),
                 "closed": answer.get("repository", "closed", "totalCount"),
                 "assigned": answer.get("repository", "assigned", "totalCount")}
        if not isinstance(found["id"], str) or not all(boardview.is_count(found[k])
                                                        for k in ("open", "closed", "assigned")):
            raise answer.shape()
        branch = answer.get("repository", "defaultBranchRef")       # nullo in un repo vuoto
        commit = branch.get("target") if isinstance(branch, dict) else None
        rollup = commit.get("statusCheckRollup") if isinstance(commit, dict) else None
        found["ci"] = rollup.get("state") if isinstance(rollup, dict) else None
        cl.cache[key] = found
    return cl.cache[key]


def _issue(cl: Clients, repo: tuple[str, str], number: int) -> dict:
    """`id` e `node_id` di un'issue, una volta per svuotamento."""
    key = ("issue", *repo, number)
    if key not in cl.cache:
        answer = _rest(cl, "issue_get", owner=repo[0], name=repo[1], number=number)
        found = {"id": answer.get("id"), "node_id": answer.get("node_id")}
        if not isinstance(found["id"], int) or not isinstance(found["node_id"], str):
            raise answer.shape()
        cl.cache[key] = found
    return cl.cache[key]


# --- le operazioni -----------------------------------------------------------------------------------------------

def find_project(cl: Clients, title: str) -> dict | None:
    """Il Project con quel titolo esatto, senza crearlo: letto su tutte le pagine (la ricerca di GitHub è parziale e
    senza maiuscole, S5, il confronto esatto si fa qui) e, con più Project dal titolo esatto, quello col `number` più
    basso (decisione 7: due macchine scelgono lo stesso). `duplicates` conta gli altri. `None` se non c'è."""
    key = ("project", title)
    if key in cl.cache:
        return cl.cache[key]
    matches = []
    for nodes, answer in _gql_pages(cl, "FindProject", {"query": title}, "viewer", "projectsV2"):
        for node in nodes:
            if node.get("title") != title:
                continue
            if not isinstance(node.get("id"), str) or not boardview.is_count(node.get("number")):
                raise answer.shape()
            matches.append(node)
    if not matches:
        return None
    best = min(matches, key=lambda n: n["number"])
    cl.cache[key] = {"id": best["id"], "number": best["number"], "duplicates": len(matches) - 1}
    return cl.cache[key]


def find_or_create_project(cl: Clients, title: str) -> dict:
    """Il Project di `find_project`, o uno nuovo; il segno «creato ora» resta in `cache` per lo svuotamento."""
    found = find_project(cl, title)
    if found is not None:
        return found
    answer = _gql(cl, "CreateProject", {"ownerId": viewer(cl, "board").id, "title": title})
    made = answer.get("createProjectV2", "projectV2")
    if not isinstance(made, dict) or not isinstance(made.get("id"), str):
        raise answer.shape()
    cl.cache[("project", title)] = {"id": made["id"], "number": made.get("number"), "duplicates": 0}
    cl.cache[("created", made["id"])] = True
    return cl.cache[("project", title)]


def _field_absent(reply: ghcli.Reply, name: str) -> bool:
    """Vero se `FieldByName` dice che il campo `name` non c'è: a HTTP 200, ogni errore col messaggio visto in S1 per
    quel nome (con o senza `type`, qualunque sia la classe; il punto finale del messaggio è facoltativo, anche
    dopo un nome che finisce con un punto), oppure nessun errore e il campo nullo. Un `node` nullo è
    un Project che non c'è: errore. Falso se il campo c'è; ogni altro errore è `CallFailed`."""
    data = reply.data.get("data") if isinstance(reply.data, dict) else None
    node = data.get("node") if isinstance(data, dict) else None
    node_missing = isinstance(data, dict) and node is None
    found = node.get("field") if isinstance(node, dict) else None
    messages = [e.get("message") if isinstance(e, dict) else None for e in reply.errors]
    seen = (reply.status == 200 and bool(messages) and not node_missing and found is None
            and all(isinstance(m, str) and (hit := _FIELD_ABSENT.fullmatch(m)) is not None
                    and hit.group("name") in (name, name + ".") for m in messages))
    if seen:
        return True
    if reply.error_class is not None:
        raise _failed(reply, "FieldByName", "board")
    if node_missing or not isinstance(node, dict):
        raise CallFailed("rejected" if node_missing else "transient", "board", status=reply.status,
                         what="FieldByName: Project assente" if node_missing else "FieldByName: forma inattesa")
    return found is None


def _field(cl: Clients, project: dict, name: str) -> tuple[dict | None, int | None]:
    """Il campo `name` del Project (con le opzioni), `None` se non c'è, con lo stato della risposta che lo ha
    stabilito; per svuotamento solo quando c'è."""
    key = ("field", project["id"], name)
    if key in cl.cache:
        return cl.cache[key]
    reply, _ = _gql_reply(cl, "FieldByName", {"projectId": project["id"], "name": name})
    if _field_absent(reply, name):
        return None, reply.status
    found = _Answer(reply.data, "FieldByName", "board", reply.status).get("data", "node", "field")
    if not isinstance(found, dict) or not isinstance(found.get("id"), str):
        raise CallFailed("transient", "board", status=reply.status, what="FieldByName: forma inattesa")
    cl.cache[key] = (found, reply.status)
    return cl.cache[key]


def find_or_create_field(cl: Clients, project: dict, name: str, data_type: str, options) -> dict:
    """Il campo `name`, o uno nuovo; le opzioni con `color: GRAY` e `description: ""` (obbligatori). Un campo che
    c'è già con un altro tipo è `rejected`; dello stesso tipo si adotta com'è (le sue opzioni sono di C4b)."""
    found, status = _field(cl, project, name)
    if found is not None:
        if found.get("dataType") != data_type:
            raise CallFailed("rejected", "board", status=status, what="FieldByName: campo di un altro tipo")
        return found
    return _create_field(cl, project, name, data_type, options)


def _create_field(cl: Clients, project: dict, name: str, data_type: str, options) -> dict:
    """`CreateField`, già stabilito che il campo non c'è (le opzioni con `color: GRAY` e `description: ""`)."""
    choices = None
    if data_type == "SINGLE_SELECT":
        choices = [{"name": o, "color": "GRAY", "description": ""} for o in options or []]
    answer = _gql(cl, "CreateField", {"projectId": project["id"], "name": name, "dataType": data_type,
                                      "options": choices})
    made = answer.get("createProjectV2Field", "projectV2Field")
    if not isinstance(made, dict) or not isinstance(made.get("id"), str):
        raise answer.shape()
    cl.cache[("field", project["id"], name)] = (made, answer.status)
    return made


def add_item(cl: Clients, project: dict, repo: tuple[str, str], issue: int) -> str:
    """L'elemento dell'issue nel Project: `node_id` dal `gh` dell'agente, poi `AddItem`, che ripetuto dà l'elemento
    che c'è già (S6); l'id resta in `cache` per lo svuotamento."""
    key = ("item", project["id"], *repo, issue)
    if key in cl.cache:
        return cl.cache[key]
    node_id = _issue(cl, repo, issue)["node_id"]
    answer = _gql(cl, "AddItem", {"projectId": project["id"], "contentId": node_id})
    item_id = answer.get("addProjectV2ItemById", "item", "id")
    if not isinstance(item_id, str):
        raise answer.shape()
    cl.cache[key] = item_id
    return item_id


def _own_draft(cl: Clients, project: dict, mark: str) -> tuple[dict | None, int | None]:
    """L'elemento bozza del Project col marcatore e creato dal login del token delle bacheche (tutte le pagine), con
    lo stato dell'ultima risposta letta."""
    login = viewer(cl, "board").login
    status = None
    for nodes, answer in _gql_pages(cl, "ProjectItems", {"projectId": project["id"]}, "node", "items"):
        status = answer.status
        for node in nodes:
            if node.get("type") == "DRAFT_ISSUE" and _own_draft_node(node, mark, login):
                return node, status
    return None, status


def upsert_draft(cl: Clients, project: dict, key: str, title: str, body: str) -> dict:
    """La scheda bozza della voce: aggiornata (con l'id del `DraftIssue`, S9) se titolo o corpo sono cambiati, o
    nuova. `addProjectV2DraftIssue` ripetuto crea una seconda scheda (S9): prima si cerca."""
    full = _with_marker(body, marker("draft", key))
    found, _ = _own_draft(cl, project, marker("draft", key))
    if found is not None:
        content = found["content"]
        if content.get("title") != title or not _same_body(content.get("body"), full):
            _gql(cl, "UpdateDraft", {"draftIssueId": content["id"], "title": title, "body": full})
        return {"id": found["id"], "draft_id": content["id"]}
    answer = _gql(cl, "AddDraft", {"projectId": project["id"], "title": title, "body": full})
    item_id, draft_id = (answer.get("addProjectV2DraftIssue", "projectItem", "id"),
                         answer.get("addProjectV2DraftIssue", "projectItem", "content", "id"))
    if not isinstance(item_id, str) or not isinstance(draft_id, str):
        raise answer.shape()
    return {"id": item_id, "draft_id": draft_id}


def _check_value(value) -> tuple[str, object]:
    """Il `value` del payload: una sola chiave tra `text`, `number`, `date`, `option`; altrimenti `rejected`, senza
    nessuna chiamata (stato nullo)."""
    if not isinstance(value, dict) or len(value) != 1 or next(iter(value)) not in (*_VALUE_KEYS, "option"):
        raise CallFailed("rejected", "board", what="SetField: valore non valido")
    return next(iter(value.items()))


def _has_option(field_info: dict, name) -> bool:
    return any(isinstance(o, dict) and o.get("name") == name for o in field_info.get("options") or [])


def _field_value(field_info: dict, kind: str, raw, status: int | None) -> dict:
    """`ProjectV2FieldValue` per il campo. Un'opzione che il campo non ha ancora è una dipendenza che manca:
    `transient` (decisione 13), con lo stato della lettura del campo."""
    if kind == "option":
        option = next((o.get("id") for o in field_info.get("options") or []
                       if isinstance(o, dict) and o.get("name") == raw), None)
        if not isinstance(option, str):
            raise CallFailed("transient", "board", status=status, what="SetField: opzione assente")
        return {"singleSelectOptionId": option}
    return {_VALUE_KEYS[kind]: raw}


def set_field(cl: Clients, project_title: str, target: str, ref, field_name: str, value: dict, *,
              repo: tuple[str, str] | None = None, last_error: str | None = None) -> str:
    """Imposta il valore di un campo su un elemento del Project `project_title`: l'issue `ref` di `repo` (aggiunta
    al Project se non c'è, `AddItem` è idempotente) o, con `target = "draft"`, la scheda col marcatore della voce
    `draft` (`ref` è `Target.ref_key`). Prima i controlli che non chiamano (`target`, `ref`, valore: `rejected`
    con stato nullo), poi il `node_id` dell'issue (prima di creare il Project), il campo e l'opzione, e solo dopo
    l'elemento e la scrittura. Il campo o l'opzione che mancano, o la bozza non ancora creata, sono una
    dipendenza: `transient` con lo stato della lettura (decisione 13).

    Sulla bacheca di progetto del repo (il titolo `boardview.project_title(repo)`, decisione 5: dal titolo, non da
    una prova che l'abbia creata tollgate), e sulla principale (`boardview.MAIN_TITLE`) con `target = "issue"` (C5,
    D4), prima di tutto il controllo dell'account (`ForeignRepo`, decisione 18). Sulla bacheca di progetto, poi,
    la riparazione da sé: (a) collegamento al repo e colonne se il Project è stato appena creato o se la voce
    arriva da un fallimento (`last_error` non nullo, la classe di `Target.last_error`), una volta per svuotamento
    e per bacheca; (b) un campo di `WORK_FIELDS` che manca si crea col suo tipo; (c) un'opzione di `Status` che manca
    fa rifare le colonne e rileggere il campo una volta."""
    if target not in ("issue", "draft"):
        raise CallFailed("rejected", "board", what="SetField: bersaglio sconosciuto")
    if not ref or (target == "issue" and repo is None):
        raise CallFailed("rejected", "board", what="SetField: manca la chiave della bozza o l'issue")
    kind, raw = _check_value(value)
    ours = repo is not None and project_title == boardview.project_title(repo[1])
    if ours or (repo is not None and target == "issue" and project_title == boardview.MAIN_TITLE):
        _own_repo(cl, repo)
    if target == "issue":
        _issue(cl, repo, ref)
    project = find_or_create_project(cl, project_title)
    if ours:
        _heal(cl, project, repo, last_error)
    field_info, status = _field(cl, project, field_name)
    if field_info is None and ours and field_name in boardview.WORK_FIELDS:
        _create_field(cl, project, field_name, boardview.WORK_FIELDS[field_name], None)
        field_info, status = _field(cl, project, field_name)
    if field_info is None:
        raise CallFailed("transient", "board", status=status, what="FieldByName: campo assente")
    if (ours and kind == "option" and field_name == boardview.STATUS_FIELD and not _has_option(field_info, raw)
            and ensure_columns(cl, project)):
        field_info, status = _field(cl, project, field_name)
        if field_info is None:
            raise CallFailed("transient", "board", status=status, what="FieldByName: campo assente")
    field_value = _field_value(field_info, kind, raw, status)
    if target == "draft":
        found, status = _own_draft(cl, project, marker("draft", ref))
        if found is None:
            raise CallFailed("transient", "board", status=status, what="ProjectItems: bozza assente")
        item_id = found["id"]
    else:
        item_id = add_item(cl, project, repo, ref)
    answer = _gql(cl, "SetField", {"projectId": project["id"], "itemId": item_id, "fieldId": field_info["id"],
                                   "value": field_value})
    answer.get("updateProjectV2ItemFieldValue")
    return item_id


# --- le bacheche di C4b ----------------------------------------------------------------------------------------------

def _option(o: dict) -> dict:
    """Un'opzione di `Status` com'è letta, con `color` e `description` (obbligatori per `SetOptions`)."""
    return {"id": o["id"], "name": o["name"], "color": o["color"] if isinstance(o.get("color"), str) else "GRAY",
            "description": o["description"] if isinstance(o.get("description"), str) else ""}


def _wanted_columns(current: list[dict]) -> list[dict]:
    """Le opzioni volute (decisione 5, C4b S1-S3): le colonne di `boardview.COLUMN_OPTIONS` nel loro ordine, ognuna
    sull'opzione che ha già il suo nome o, altrimenti, uno dei nomi di GitHub (`aliases`), con il suo `id` e il suo
    colore (le nuove senza `id`, con il colore di tollgate); poi le opzioni dell'utente, invariate."""
    free = list(current)
    ours = []
    for column in boardview.COLUMN_OPTIONS:
        match = (next((o for o in free if o["name"] == column.name), None)
                 or next((o for o in free if o["name"] in column.aliases), None))
        if match is None:
            ours.append({"name": column.name, "color": column.color, "description": column.description})
            continue
        free.remove(match)
        ours.append({"id": match["id"], "name": column.name, "color": match["color"],
                     "description": column.description})
    return ours + free


def ensure_columns(cl: Clients, project: dict) -> bool:
    """Le colonne della bacheca (le opzioni di `Status`): lette con `FieldOptions` e, se non sono quelle volute,
    riscritte con `SetOptions` passando l'`id` di ogni opzione che resta (senza, i valori delle schede si perdono in
    silenzio: C4b S2). Vero se ha scritto. Uno `Status` che non è a scelta singola è `rejected`."""
    answer = _gql(cl, "FieldOptions", {"projectId": project["id"], "name": boardview.STATUS_FIELD})
    found = answer.get("node", "field")
    if found == {}:
        raise CallFailed("rejected", "board", status=answer.status, what="FieldOptions: Status non a scelta singola")
    options = found.get("options") if isinstance(found, dict) else None
    if (not isinstance(found, dict) or not isinstance(found.get("id"), str) or not isinstance(options, list)
            or not all(isinstance(o, dict) and isinstance(o.get("id"), str) and isinstance(o.get("name"), str)
                       for o in options)):
        raise answer.shape()
    current = [_option(o) for o in options]
    wanted = _wanted_columns(current)
    if wanted == current:
        return False
    _gql(cl, "SetOptions", {"fieldId": found["id"], "options": wanted}).get("updateProjectV2Field")
    cl.cache.pop(("field", project["id"], boardview.STATUS_FIELD), None)       # le opzioni lette prima sono vecchie
    return True


def _repo_id(cl: Clients, repo: tuple[str, str]) -> str:
    """L'`id` del repo da `RepoCounts` (documento visto da GitHub vero, S16; ruling T5-M4), con il `gh` dell'agente,
    una volta per svuotamento."""
    key = ("repo_id", *repo)
    if key not in cl.cache:
        answer = _gql(cl, "RepoCounts", {"owner": repo[0], "name": repo[1]})
        found = answer.get("repository", "id")
        if not isinstance(found, str):
            raise answer.shape()
        cl.cache[key] = found
    return cl.cache[key]


def link_repo(cl: Clients, project: dict, repo: tuple[str, str]) -> None:
    """Il Project collegato al repo (`LinkRepo`, ripetibile: C4b S10), con l'`id` del repo da `RepoCounts`."""
    answer = _gql(cl, "LinkRepo", {"projectId": project["id"], "repositoryId": _repo_id(cl, repo)})
    if not isinstance(answer.get("linkProjectV2ToRepository", "repository", "id"), str):
        raise answer.shape()


def _heal(cl: Clients, project: dict, repo: tuple[str, str], last_error: str | None) -> None:
    """Regola (a) della decisione 5: collegamento e colonne se il Project è stato creato in questo svuotamento o se
    la voce arriva da un fallimento qualunque (`last_error` non nullo, ruling T5-M1: anche un limite di frequenza
    tra `CreateProject` e `LinkRepo`); una volta per svuotamento e per bacheca (il segno in `cache`)."""
    done = ("healed", project["id"])
    if done in cl.cache or not (cl.cache.get(("created", project["id"])) or last_error is not None):
        return
    link_repo(cl, project, repo)
    ensure_columns(cl, project)
    cl.cache[done] = True


def _board_items(cl: Clients, project: dict):
    """Gli elementi del Project con contenuto e valori (`BoardItems`, tutte le pagine)."""
    for nodes, _ in _gql_pages(cl, "BoardItems", {"projectId": project["id"]}, "node", "items"):
        yield from nodes


def _values(node: dict) -> dict:
    """I valori di un elemento per nome di campo: testo, numero (anche `Float`, `2.0`) o nome dell'opzione. L'ordine
    dei nodi non conta; un nodo senza `field` (`{}`: i campi incorporati che il documento non chiede, o un tipo che
    non legge) si salta."""
    holder = node.get("fieldValues")
    nodes = holder.get("nodes") if isinstance(holder, dict) else None
    out = {}
    for value in nodes if isinstance(nodes, list) else []:
        named = value.get("field") if isinstance(value, dict) else None
        name = named.get("name") if isinstance(named, dict) else None
        if not isinstance(name, str):
            continue
        if isinstance(value.get("text"), str):
            out[name] = value["text"]
        elif isinstance(value.get("number"), (int, float)) and not isinstance(value.get("number"), bool):
            out[name] = value["number"]
        elif isinstance(value.get("name"), str):
            out[name] = value["name"]
    return out


def item_values(cl: Clients, project: dict, item_id: str) -> dict:
    """I valori dell'elemento `item_id` del Project per nome di campo (`_values`); vuoto se l'elemento non c'è."""
    for node in _board_items(cl, project):
        if node.get("id") == item_id:
            return _values(node)
    return {}


def _stamp(value) -> datetime | None:
    if not isinstance(value, str) or not _STAMP.fullmatch(value):
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M")
    except ValueError:
        return None


def _slices(cl: Clients, repo: tuple[str, str]) -> str:
    """`Fette`: il `subIssuesSummary` dell'issue aperta di taglia `grande` con l'`Ultima attività` più alta sulla
    bacheca di progetto (a parità, il numero più alto), letta senza crearla; `—` senza bacheca o senza lavoro."""
    board = find_project(cl, boardview.project_title(repo[1]))
    best = None
    for node in _board_items(cl, board) if board is not None else ():
        content = node.get("content")
        if (not isinstance(content, dict) or content.get("state") != "OPEN"
                or not boardview.is_count(content.get("number"))):
            continue
        values = _values(node)
        if values.get("Taglia") != boardview.SIZE_LABELS["large"]:
            continue
        last = values.get("Ultima attività")
        rank = (last if _stamp(last) is not None else "", content["number"])
        if best is None or rank > best[0]:
            best = (rank, content)
    summary = best[1].get("subIssuesSummary") if best is not None else None
    if not isinstance(summary, dict):
        return boardview.NONE_LABEL
    return boardview.ratio(summary.get("completed"), summary.get("total"))


def update_repo_card(cl: Clients, target: Target, payload: dict) -> dict:
    """La scheda del repo sulla bacheca principale (decisioni 6 e 7): una bozza col marcatore della voce, titolo il
    nome del repo e corpo il link di github.com, sul Project `payload["main"]` (creato se manca, con i campi di
    `MAIN_FIELDS` che mancano). `Issue chiuse`, `Aspettano te` e `CI` da `RepoCard`, `Fette` dalla bacheca di
    progetto; `Fase` e `Ultima attività` dal payload solo se `last` è più recente di quella sulla scheda. Si scrive
    solo ciò che cambia. Prima di tutto il controllo dell'account (decisione 18). Il risultato dice l'elemento, i
    campi scritti e i doppioni: altri Project col titolo esatto (`duplicates`) e altre bozze col marcatore
    (`duplicate_cards`, S9)."""
    main, title, phase, last = payload.get("main"), payload.get("repo"), payload.get("phase"), payload.get("last")
    if (not isinstance(main, str) or not main or not isinstance(title, str) or not title
            or not isinstance(phase, str) or _stamp(last) is None):
        raise CallFailed("rejected", "board", what="repo_card: payload non valido")
    _own_repo(cl, target)
    repo = (target.owner, target.name)
    counts = _repo_card(cl, repo)
    wanted = {"Issue chiuse": boardview.ratio(counts["closed"], counts["open"] + counts["closed"]),
              "Fette": _slices(cl, repo), "Aspettano te": counts["assigned"], "CI": boardview.ci_label(counts["ci"])}
    project = find_or_create_project(cl, main)
    fields = {name: find_or_create_field(cl, project, name, data_type, None)
              for name, data_type in boardview.MAIN_FIELDS.items()}
    mark, login = marker("repo_card", target.key), viewer(cl, "board").login
    cards = [node for node in _board_items(cl, project) if _own_draft_node(node, mark, login)]
    body = _with_marker(f"https://github.com/{target.owner}/{target.name}", mark)
    if cards:
        item_id, content, current = cards[0]["id"], cards[0]["content"], _values(cards[0])
        if content.get("title") != title or not _same_body(content.get("body"), body):
            _gql(cl, "UpdateDraft", {"draftIssueId": content["id"], "title": title, "body": body})
    else:
        answer = _gql(cl, "AddDraft", {"projectId": project["id"], "title": title, "body": body})
        item_id, current = answer.get("addProjectV2DraftIssue", "projectItem", "id"), {}
        if not isinstance(item_id, str):
            raise answer.shape()
    seen = _stamp(current.get("Ultima attività"))
    # la stessa ora non è più vecchia (ruling T5-I1): un cambio di fase nello stesso minuto deve partire
    if seen is None or _stamp(last) >= seen:
        wanted.update({"Fase": phase or boardview.NONE_LABEL, "Ultima attività": last})
    written = []
    for name, data_type in boardview.MAIN_FIELDS.items():
        # un numero si confronta come numero: GitHub lo dà come `Float` (`2.0 == 2`)
        if name not in wanted or current.get(name) == wanted[name]:
            continue
        value = {"number": wanted[name]} if data_type == "NUMBER" else {"text": wanted[name]}
        _gql(cl, "SetField", {"projectId": project["id"], "itemId": item_id, "fieldId": fields[name]["id"],
                              "value": value}).get("updateProjectV2ItemFieldValue")
        written.append(name)
    return {"id": item_id, "written": written, "duplicates": project.get("duplicates", 0),
            "duplicate_cards": max(len(cards) - 1, 0)}


def align(cl: Clients, target: Target, payload: dict) -> dict:
    """L'allineamento di un lavoro (decisione 26 di C4b): legge l'issue, la bacheca del payload senza crearla
    (`find_project`) e la sua scheda (`BoardItems`), e dà solo codici di `boardview.DIFFERENCE_CODES`, nel loro
    ordine: mai un valore letto da GitHub. Senza `project` nel payload (un lavoro senza scheda) guarda solo l'issue;
    senza `status` non confronta la colonna; una `Macchina` piena e diversa da `machine` è `other_machine` (anche con
    `machine` assente, che `boards.request_align` non manda più: manda sempre l'id di questa macchina), una
    `Macchina` vuota (un lavoro che nessuna macchina ha rivendicato) non è una differenza. Non scrive mai. Prima di
    tutto il controllo dell'account (decisione 18).
    L'issue si legge ogni volta (non dalla `cache`): un'altra voce dello stesso svuotamento può averla letta prima
    che l'utente la chiudesse."""
    issue, = _args(payload, "align", "issue")
    _own_repo(cl, target)
    answer = _rest(cl, "issue_get", owner=target.owner, name=target.name, number=issue)
    state, node_id = answer.get("state"), answer.get("node_id")
    if not isinstance(state, str) or not isinstance(node_id, str):
        raise answer.shape()
    found = set()
    if state.lower() == "closed":
        found.add("issue_closed")
    title = payload.get("project")
    if title is not None:
        project = find_project(cl, title)
        if project is None:
            found.add("board_missing")
        else:
            if project.get("duplicates", 0):
                found.add("duplicate_board")
            card = next((node for node in _board_items(cl, project)
                         if isinstance(node.get("content"), dict) and node["content"].get("id") == node_id), None)
            if card is None:
                found.add("card_missing")
            else:
                values = _values(card)
                if "status" in payload and values.get(boardview.STATUS_FIELD) != payload["status"]:
                    found.add("status_moved")
                # Una `Macchina` piena e diversa da quella del payload è di un'altra macchina, anche per un lavoro
                # non rivendicato qui (il payload porta sempre l'id di questa macchina): quel lavoro cede (decisione
                # 25, rilievo I1). Una `Macchina` vuota è un lavoro non rivendicato da nessuno: nessuna differenza.
                other = values.get(boardview.MACHINE_FIELD)
                if isinstance(other, str) and other and other != payload.get("machine"):
                    found.add("other_machine")
    return {"differences": [code for code in boardview.DIFFERENCE_CODES if code in found]}


def _assignees(cl: Clients, repo: tuple[str, str], issue: int) -> list[str]:
    """I login assegnati all'issue, letti ogni volta (`issue_get`): mai in `Clients.cache`, così un `no` nello stesso
    svuotamento di un `yes` li rilegge (decisione 21 di C4b)."""
    answer = _rest(cl, "issue_get", owner=repo[0], name=repo[1], number=issue)
    assigned = answer.get("assignees")
    if not isinstance(assigned, list):
        raise answer.shape()
    return [a.get("login") for a in assigned if isinstance(a, dict)]


def assignee_prepare(cl: Clients, target: Target, payload: dict) -> dict | None:
    """Il «prima» di una voce `assignee` (decisione 21 di C4b): con `on = yes` se il login dell'agente era già tra gli
    assegnati (`{"was_present"}`), letto prima di scrivere; con `on = no` niente. Prima di tutto il controllo
    dell'account (decisione 18)."""
    issue, on = _args(payload, "assignee", "issue", "on")
    _own_repo(cl, target)
    if on != "yes":
        return None
    return {"was_present": viewer(cl, "agent").login in _assignees(cl, _repo(target), issue)}


def set_assignee(cl: Clients, repo: tuple[str, str], issue: int, on: bool, *, prepared: dict | None = None) -> dict:
    """Assegna o toglie il login dell'agente, guardando prima gli assegnati (decisione 21 di C4b). Con `on` lo aggiunge
    solo se manca: `POST assignees` ignora in silenzio chi non si può assegnare (201 senza il login), quindi la lista
    della risposta deve contenerlo, altrimenti `rejected`. Senza `on` lo toglie solo se tollgate l'aveva messo (un
    «prima» con `was_present` falso) e c'è ancora: senza «prima», o con il login già assegnato prima dell'attesa,
    nessuna chiamata. Dopo una scrittura la lettura di `RepoCard` in cache è vecchia (conta gli assegnati): si toglie,
    così la scheda del repo riaperta nello stesso svuotamento (`ghdrain.AFTER_DONE`) rilegge."""
    login = viewer(cl, "agent").login
    if on:
        if login not in _assignees(cl, repo, issue):
            answer = _rest(cl, "assignees_add", body={"assignees": [login]}, owner=repo[0], name=repo[1],
                           number=issue)
            assigned = answer.get("assignees")
            if not isinstance(assigned, list) or login not in [a.get("login") for a in assigned
                                                               if isinstance(a, dict)]:
                raise CallFailed("rejected", "agent", status=answer.status,
                                 what="assignees_add: assegnazione ignorata")
            cl.cache.pop(("repo_card", *repo), None)
    elif isinstance(prepared, dict) and prepared.get("was_present") is False \
            and login in _assignees(cl, repo, issue):
        _rest(cl, "assignees_remove", body={"assignees": [login]}, owner=repo[0], name=repo[1], number=issue)
        cl.cache.pop(("repo_card", *repo), None)
    return {"number": issue, "assigned": on}


def create_issue(cl: Clients, repo: tuple[str, str], key: str, title: str, body: str) -> dict:
    """L'issue della voce: prima le ultime 100 per data di creazione col marcatore e l'autore dell'agente, poi crea.
    Limite dichiarato (S22, decisione 15): la lista può non mostrare subito un'issue appena creata, quindi subito
    dopo un 500 a corpo vuoto una seconda esecuzione creerebbe un doppione; in coda lo copre la prima attesa di 60 s
    prima del secondo tentativo (`ghqueue.RETRY_DELAYS_S`)."""
    mark = marker("issue", key)
    login = viewer(cl, "agent").login
    answer = _rest(cl, "issues_recent", owner=repo[0], name=repo[1])
    if not isinstance(answer.data, list):
        raise answer.shape()
    found = next((r for r in answer.data if isinstance(r, dict) and "pull_request" not in r
                  and _has_marker(r.get("body"), mark) and _login(r, "user") == login), None)
    if found is None:
        answer = _rest(cl, "issue_create", body={"title": title, "body": _with_marker(body, mark)},
                       owner=repo[0], name=repo[1])
        found = answer.data
    return _ids(_Answer(found, answer.what, "agent", answer.status), "number", "id", "node_id")


def _ids(made: _Answer, *keys) -> dict:
    """Numeri e id di una risposta: `number` e `id` interi, `node_id` testo; altrimenti forma inattesa."""
    out = {k: made.get(k) for k in keys}
    if not all(isinstance(out[k], str if k == "node_id" else int) and not isinstance(out[k], bool) for k in keys):
        raise made.shape()
    return out


def link_sub_issue(cl: Clients, repo: tuple[str, str], parent: int, child: int) -> dict:
    """La figlia sotto il padre: prima tutte le sotto-issue del padre, poi `POST` con l'`id` della figlia."""
    child_id = _issue(cl, repo, child)["id"]
    if not _rest_has(cl, "sub_issues_list", child_id, owner=repo[0], name=repo[1], number=parent):
        _rest(cl, "sub_issue_add", body={"sub_issue_id": child_id}, owner=repo[0], name=repo[1], number=parent)
    return {"parent": parent, "child": child, "id": child_id}


def add_blocked_by(cl: Clients, repo: tuple[str, str], issue: int, blocking: int) -> dict:
    """`issue` bloccata da `blocking`: prima tutte le dipendenze, poi `POST` con l'`id` della bloccante."""
    blocking_id = _issue(cl, repo, blocking)["id"]
    if not _rest_has(cl, "blocked_by_list", blocking_id, owner=repo[0], name=repo[1], number=issue):
        _rest(cl, "blocked_by_add", body={"issue_id": blocking_id}, owner=repo[0], name=repo[1], number=issue)
    return {"issue": issue, "blocking": blocking, "id": blocking_id}


def close_parent(cl: Clients, repo: tuple[str, str], parent: int, child: int, n: int) -> dict:
    """La madre `parent` chiusa dopo il merge della fetta `child` (C5, decisione 8), solo quando le sue `n` fette sono
    tutte chiuse. Legge la madre ogni volta (`issue_get`, mai dalla `cache`: l'utente può averla chiusa a mano), poi
    tutte le pagine delle sue sotto-issue. In quest'ordine: madre già chiusa, `already` (niente altro letto, conteggi
    a zero); `child` non fra le sotto-issue, `not_child`; `child` ancora aperta, `transient` con lo stato della
    lettura (GitHub chiude l'issue di «Closes» qualche istante dopo il merge: la coda riprova); poi il conteggio. Una
    fetta di tollgate porta il marcatore `tollgate:issue` (`create_issue`) e ha per autore il login dell'agente: le
    altre sotto-issue non contano (in un repo pubblico chiunque scrive un marcatore). Con almeno `n` fette (e almeno
    una) tutte chiuse, `PATCH` con `state` `closed` e `state_reason` `completed` (`closed`), altrimenti `incomplete`.
    Il risultato dice solo l'esito e i conteggi: `found` le fette di tollgate, `open` quelle aperte."""
    answer = _rest(cl, "issue_get", owner=repo[0], name=repo[1], number=parent)
    state = answer.get("state")
    if not isinstance(state, str):
        raise answer.shape()
    if state.lower() == "closed":
        return {"closed": False, "reason": "already", "found": 0, "open": 0}
    login = viewer(cl, "agent").login
    listed, found, still_open, child_open, status = False, 0, 0, False, None
    for rows, answer in _rest_pages(cl, "sub_issues_list", owner=repo[0], name=repo[1], number=parent):
        for row in rows:
            closed = str(row.get("state")).lower() == "closed"
            if row.get("number") == child:
                listed, child_open, status = True, not closed, answer.status
            if _has_marker(row.get("body"), _ISSUE_MARK) and _login(row, "user") == login:
                found += 1
                still_open += 0 if closed else 1
    if not listed:
        return {"closed": False, "reason": "not_child", "found": found, "open": still_open}
    if child_open:
        raise CallFailed("transient", "agent", status=status, what="sub_issues_list: fetta unita ancora aperta")
    if found < max(n, 1) or still_open:
        return {"closed": False, "reason": "incomplete", "found": found, "open": still_open}
    _rest(cl, "issue_close", body={"state": "closed", "state_reason": "completed"}, owner=repo[0], name=repo[1],
          number=parent)
    return {"closed": True, "reason": "closed", "found": found, "open": 0}


def comment(cl: Clients, repo: tuple[str, str], issue: int, key: str, body: str) -> dict:
    """Il commento della voce: prima tutti i commenti col marcatore e l'autore dell'agente, poi crea."""
    mark = marker("comment", key)
    login = viewer(cl, "agent").login
    found = answer = None
    for rows, answer in _rest_pages(cl, "comments_list", owner=repo[0], name=repo[1], number=issue):
        found = next((r for r in rows if _has_marker(r.get("body"), mark) and _login(r, "user") == login), None)
        if found is not None:
            break
    if found is None:
        answer = _rest(cl, "comment_create", body={"body": _with_marker(body, mark)}, owner=repo[0],
                       name=repo[1], number=issue)
        found = answer.data
    return _ids(_Answer(found, answer.what, "agent", answer.status), "id", "node_id")


# --- le voci della coda ------------------------------------------------------------------------------------------

def _repo(t: Target) -> tuple[str, str]:
    return (t.owner, t.name)


def _args(p, kind: str, *keys) -> list:
    """I campi richiesti del payload; uno che manca (o un payload che non è un dizionario) è `rejected`, senza
    nessuna chiamata (stato nullo), col client della scrittura dell'operazione."""
    if not isinstance(p, dict) or any(k not in p for k in keys):
        raise CallFailed("rejected", OPS[kind].client, what=f"{kind}: payload senza un campo richiesto")
    return [p[k] for k in keys]


def _run_project(cl, t, p):
    title, = _args(p, "project", "title")
    return dict(find_or_create_project(cl, title))


def _run_field(cl, t, p):
    project, name, data_type = _args(p, "field", "project", "name", "data_type")
    made = find_or_create_field(cl, find_or_create_project(cl, project), name, data_type, p.get("options"))
    return {"id": made["id"]}


def _run_item(cl, t, p):
    project, issue = _args(p, "item", "project", "issue")
    _issue(cl, _repo(t), issue)               # il `node_id` prima di creare il Project
    return {"id": add_item(cl, find_or_create_project(cl, project), _repo(t), issue)}


def _run_draft(cl, t, p):
    project, title, body = _args(p, "draft", "project", "title", "body")
    return upsert_draft(cl, find_or_create_project(cl, project), t.key, title, body)


def _run_field_value(cl, t, p):
    project, target, field_name, value = _args(p, "field_value", "project", "target", "field", "value")
    ref = t.ref_key if target == "draft" else p.get("issue")
    return {"id": set_field(cl, project, target, ref, field_name, value, repo=_repo(t), last_error=t.last_error)}


def _run_assignee(cl, t, p):
    issue, on = _args(p, "assignee", "issue", "on")
    if on not in ("yes", "no"):
        raise CallFailed("rejected", "agent", what="assignee: `on` non è yes né no")
    _own_repo(cl, t)                # decisione 18: prima di ogni lettura e scrittura dell'issue
    return set_assignee(cl, _repo(t), issue, on == "yes", prepared=t.prepared)


def _run_issue(cl, t, p):
    title, body = _args(p, "issue", "title", "body")
    _own_repo(cl, t)                # decisione 18: prima di ogni lettura e scrittura dell'issue (C5, D4)
    return create_issue(cl, _repo(t), t.key, title, body)


def _run_sub_issue(cl, t, p):
    parent, child = _args(p, "sub_issue", "parent", "child")
    _own_repo(cl, t)
    return link_sub_issue(cl, _repo(t), parent, child)


def _run_blocked_by(cl, t, p):
    issue, blocking = _args(p, "blocked_by", "issue", "blocking")
    _own_repo(cl, t)
    return add_blocked_by(cl, _repo(t), issue, blocking)


def _run_parent_close(cl, t, p):
    issue, child, n = _args(p, "parent_close", "issue", "child", "n")
    _own_repo(cl, t)
    return close_parent(cl, _repo(t), issue, child, n)


def _run_comment(cl, t, p):
    issue, body = _args(p, "comment", "issue", "body")
    return comment(cl, _repo(t), issue, t.key, body)


def _run_repo_card(cl, t, p):
    _args(p, "repo_card", "main", "repo", "phase", "last", "tick")
    return update_repo_card(cl, t, p)


def _run_align(cl, t, p):
    _args(p, "align", "issue", "tick")
    return align(cl, t, p)


# `client` è quello della scrittura, `repeat` come si ripete (D11); il blocco si decide da `CallFailed.client`.
# `item` e `field_value` leggono l'issue con il `gh` dell'agente (`_issue`), `repo_card` il repo (`RepoCard`) e il
# `Viewer` dell'agente (decisione 18), `align` l'issue e il `Viewer` dell'agente e la bacheca con il token: usano
# tutti e due i client (F5, decisione 10). `align` non scrive: `board` è il client delle sue letture della bacheca.
OPS: dict[str, Op] = {
    "project": Op(_run_project, "board", "check_first"),
    "field": Op(_run_field, "board", "check_first"),
    "item": Op(_run_item, "board", "safe", ("board", "agent")),
    "draft": Op(_run_draft, "board", "check_first"),
    "field_value": Op(_run_field_value, "board", "safe", ("board", "agent")),
    "assignee": Op(_run_assignee, "agent", "safe", prepare=assignee_prepare),
    "issue": Op(_run_issue, "agent", "check_first"),
    "sub_issue": Op(_run_sub_issue, "agent", "read_first"),
    "blocked_by": Op(_run_blocked_by, "agent", "read_first"),
    "comment": Op(_run_comment, "agent", "check_first"),
    "repo_card": Op(_run_repo_card, "board", "check_first", ("board", "agent")),
    "align": Op(_run_align, "board", "safe", ("board", "agent")),
    "parent_close": Op(_run_parent_close, "agent", "read_first"),
}
