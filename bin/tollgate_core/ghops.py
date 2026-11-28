"""Le operazioni verso GitHub (C4a, decisione 15, tabella «Le scritture verso GitHub»): le chiama solo `ghdrain`.

Ogni chiamata fa una sola prova (`ghcli.graphql` o `ghcli.rest`), con un documento o un percorso preso per nome da
`ghqueries` e il client di `ghqueries.CLIENT`: `board` (il token delle bacheche, `Clients.board`) o `agent` (il `gh`
già autenticato dell'agente). Un errore diventa `CallFailed`, con la classe di `ghcli.classify`, lo stato HTTP (nullo
senza) e il client della chiamata fallita, da cui `ghdrain` decide il blocco (decisione 14). Titoli e corpi stanno solo
nel file `--input`.

Si ripetono senza controllo solo le scritture che GitHub rende idempotenti o che impostano uno stato (`safe`); le
creazioni si ricontrollano prima (`check_first`), cercando il marcatore della voce (`marker`) e adottando ciò che lo
porta solo se l'autore è il login del client che scrive (`viewer`): in un repo pubblico chiunque può scrivere un
marcatore prevedibile. Sotto-issue e dipendenze si leggono prima (`read_first`). Ogni operazione comincia dal
controllo, quindi dopo un 500 a corpo vuoto il tentativo successivo riparte da lì. Le liste lette prima di una
creazione si leggono per intero (REST con `page` fino a una pagina corta, GraphQL con `$after` fino a `hasNextPage`
falso), salvo `issues_recent`, una pagina delle ultime 100 (S22).

`Clients.cache` tiene per uno svuotamento i `Viewer`, i Project per titolo, i campi per nome, gli id delle issue e
l'ora dell'ultima scrittura: tra due scritture, anche della stessa operazione, passano almeno `WRITE_GAP_S` secondi
(decisione 17). `ghops` non calcola chiavi: riceve `Target.key` e, per un valore su una bozza, `Target.ref_key`."""
from __future__ import annotations

import hashlib
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from . import ghcli, ghqueries

WRITE_GAP_S = 1.0
# REST: 100 elementi per pagina (`per_page=100` dei modelli di `ghqueries.REST`); una pagina più corta è l'ultima.
REST_PAGE = 100
# Pagine al più per una lista: oltre, la risposta è una forma che non si conosce (`transient`).
MAX_PAGES = 100
# S1: un campo che non c'è, chiesto con `field(name:)`, dà a HTTP 200 un errore con questo messaggio.
_FIELD_ABSENT = re.compile(r"Could not resolve to an? \S+ with the name (?P<name>.+?)\.?")
# Il valore di un campo (`outbound`, tipo `value`) e la sua chiave in `ProjectV2FieldValue`.
_VALUE_KEYS = {"text": "text", "number": "number", "date": "date"}

_sleep = time.sleep          # sostituiti nei test, che così non dormono
_clock = time.monotonic


@dataclass
class Clients:
    """I due `gh` di uno svuotamento: `board` è il token delle bacheche (nullo se manca), l'agente non ha token.
    `cache` vale per la durata di uno svuotamento."""
    state: object
    board: ghcli.Secret | None
    tmpdir: Path
    timeout: float
    cache: dict = field(default_factory=dict)


class CallFailed(Exception):
    """Una chiamata non riuscita: `error_class` di `classify`, `status` HTTP (nullo senza, decisione 12),
    `retry_after_s` per `rate_limit`, `client` della chiamata fallita (non dell'`Op`, decisione 14). Il messaggio
    nomina solo il documento o il percorso, mai un testo di GitHub."""

    def __init__(self, error_class: str, client: str, *, status: int | None = None,
                 retry_after_s: int | None = None, what: str = ""):
        super().__init__(f"{what}: {error_class}" + (f" (HTTP {status})" if status is not None else ""))
        self.error_class, self.client = error_class, client
        self.status, self.retry_after_s = status, retry_after_s


@dataclass(frozen=True)
class Target:
    """Dove va una voce: il repo, il lavoro (`issue`), la chiave della voce e, per `field_value` su una bozza, la
    chiave della voce `draft` (`ref_key`). I numeri da colpire su GitHub stanno nel payload."""
    owner: str
    name: str
    repo_key: str
    issue: int | None
    key: str
    ref_key: str | None = None


@dataclass(frozen=True)
class Op:
    """`run(cl, target, payload) -> result`; `client` è quello della scrittura; `repeat` dice come si ripete."""
    run: Callable[[Clients, Target, dict], dict]
    client: str
    repeat: str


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


def _with_marker(body: str, mark: str) -> str:
    return f"{body}\n\n{mark}" if body else mark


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
                  lambda: ghcli.graphql(cl.state, query, variables, token=token, tmpdir=cl.tmpdir,
                                        timeout=cl.timeout))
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
                  lambda: ghcli.rest(cl.state, method, path, body=body, token=token, tmpdir=cl.tmpdir,
                                     timeout=cl.timeout))
    if reply.error_class is not None:
        raise _failed(reply, op, who)
    return _Answer(reply.data, op, who, reply.status)


def _gql_nodes(cl: Clients, name: str, variables: dict, *path):
    """Tutti i nodi di una lista GraphQL (`first: 100`, `$after` fino a `hasNextPage` falso)."""
    after = None
    for _ in range(MAX_PAGES):
        answer = _gql(cl, name, {**variables, "after": after})
        nodes, info = answer.get(*path, "nodes"), answer.get(*path, "pageInfo")
        if not isinstance(nodes, list) or not isinstance(info, dict):
            raise answer.shape()
        yield from (n for n in nodes if isinstance(n, dict))
        if not info.get("hasNextPage"):
            return
        after = info.get("endCursor")
    raise CallFailed("transient", _who(name, None), what=f"{name}: troppe pagine")


def _rest_rows(cl: Clients, op: str, **values):
    """Tutte le righe di una lista REST (`page` da 1 fino a una pagina con meno di `REST_PAGE` elementi)."""
    for page in range(1, MAX_PAGES + 1):
        answer = _rest(cl, op, page=page, **values)
        if not isinstance(answer.data, list):
            raise answer.shape()
        yield from (r for r in answer.data if isinstance(r, dict))
        if len(answer.data) < REST_PAGE:
            return
    raise CallFailed("transient", _who(op, None), what=f"{op}: troppe pagine")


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

def find_or_create_project(cl: Clients, title: str) -> dict:
    """Il Project con quel titolo esatto, o uno nuovo. La ricerca di GitHub è parziale e senza maiuscole (S5): il
    confronto esatto si fa qui."""
    key = ("project", title)
    if key in cl.cache:
        return cl.cache[key]
    found = next((n for n in _gql_nodes(cl, "FindProject", {"query": title}, "viewer", "projectsV2")
                  if n.get("title") == title), None)
    if found is None:
        answer = _gql(cl, "CreateProject", {"ownerId": viewer(cl, "board").id, "title": title})
        found = answer.get("createProjectV2", "projectV2")
        if not isinstance(found, dict):
            raise answer.shape()
    if not isinstance(found.get("id"), str):
        raise CallFailed("transient", "board", what="FindProject: forma inattesa")
    cl.cache[key] = {"id": found["id"], "number": found.get("number")}
    return cl.cache[key]


def _field_absent(reply: ghcli.Reply, name: str) -> bool:
    """Vero se `FieldByName` dice che il campo `name` non c'è: a HTTP 200, ogni errore col messaggio visto in S1 per
    quel nome (con o senza `type`, qualunque sia la classe), oppure nessun errore e il campo nullo. Un `node` nullo è
    un Project che non c'è: errore. Falso se il campo c'è; ogni altro errore è `CallFailed`."""
    data = reply.data.get("data") if isinstance(reply.data, dict) else None
    node = data.get("node") if isinstance(data, dict) else None
    node_missing = isinstance(data, dict) and node is None
    found = node.get("field") if isinstance(node, dict) else None
    messages = [e.get("message") if isinstance(e, dict) else None for e in reply.errors]
    seen = (reply.status == 200 and bool(messages) and not node_missing and found is None
            and all(isinstance(m, str) and (hit := _FIELD_ABSENT.fullmatch(m)) is not None
                    and hit.group("name") == name for m in messages))
    if seen:
        return True
    if reply.error_class is not None:
        raise _failed(reply, "FieldByName", "board")
    if node_missing or not isinstance(node, dict):
        raise CallFailed("rejected" if node_missing else "transient", "board", status=reply.status,
                         what="FieldByName: Project assente" if node_missing else "FieldByName: forma inattesa")
    return found is None


def _field(cl: Clients, project: dict, name: str) -> dict | None:
    """Il campo `name` del Project (con le opzioni), `None` se non c'è; per svuotamento solo quando c'è."""
    key = ("field", project["id"], name)
    if key in cl.cache:
        return cl.cache[key]
    reply, _ = _gql_reply(cl, "FieldByName", {"projectId": project["id"], "name": name})
    if _field_absent(reply, name):
        return None
    found = _Answer(reply.data, "FieldByName", "board", reply.status).get("data", "node", "field")
    if not isinstance(found, dict) or not isinstance(found.get("id"), str):
        raise CallFailed("transient", "board", status=reply.status, what="FieldByName: forma inattesa")
    cl.cache[key] = found
    return found


def find_or_create_field(cl: Clients, project: dict, name: str, data_type: str, options) -> dict:
    """Il campo `name`, o uno nuovo; le opzioni con `color: GRAY` e `description: ""` (obbligatori)."""
    found = _field(cl, project, name)
    if found is not None:
        return found
    choices = None
    if data_type == "SINGLE_SELECT":
        choices = [{"name": o, "color": "GRAY", "description": ""} for o in options or []]
    answer = _gql(cl, "CreateField", {"projectId": project["id"], "name": name, "dataType": data_type,
                                      "options": choices})
    made = answer.get("createProjectV2Field", "projectV2Field")
    if not isinstance(made, dict) or not isinstance(made.get("id"), str):
        raise answer.shape()
    cl.cache[("field", project["id"], name)] = made
    return made


def add_item(cl: Clients, project: dict, repo: tuple[str, str], issue: int) -> str:
    """L'elemento dell'issue nel Project: `node_id` dal `gh` dell'agente, poi `AddItem`, che ripetuto dà l'elemento
    che c'è già (S6)."""
    node_id = _issue(cl, repo, issue)["node_id"]
    answer = _gql(cl, "AddItem", {"projectId": project["id"], "contentId": node_id})
    item_id = answer.get("addProjectV2ItemById", "item", "id")
    if not isinstance(item_id, str):
        raise answer.shape()
    return item_id


def _own_draft(cl: Clients, project: dict, mark: str) -> dict | None:
    """L'elemento bozza del Project col marcatore e creato dal login del token delle bacheche (tutte le pagine)."""
    login = viewer(cl, "board").login
    for node in _gql_nodes(cl, "ProjectItems", {"projectId": project["id"]}, "node", "items"):
        content = node.get("content")
        if (node.get("type") == "DRAFT_ISSUE" and isinstance(content, dict)
                and _has_marker(content.get("body"), mark) and _login(content, "creator") == login
                and isinstance(node.get("id"), str) and isinstance(content.get("id"), str)):
            return node
    return None


def upsert_draft(cl: Clients, project: dict, key: str, title: str, body: str) -> dict:
    """La scheda bozza della voce: aggiornata (con l'id del `DraftIssue`, S9) se titolo o corpo sono cambiati, o
    nuova. `addProjectV2DraftIssue` ripetuto crea una seconda scheda (S9): prima si cerca."""
    full = _with_marker(body, marker("draft", key))
    found = _own_draft(cl, project, marker("draft", key))
    if found is not None:
        content = found["content"]
        if content.get("title") != title or content.get("body") != full:
            _gql(cl, "UpdateDraft", {"draftIssueId": content["id"], "title": title, "body": full})
        return {"id": found["id"], "draft_id": content["id"]}
    answer = _gql(cl, "AddDraft", {"projectId": project["id"], "title": title, "body": full})
    item_id, draft_id = (answer.get("addProjectV2DraftIssue", "projectItem", "id"),
                         answer.get("addProjectV2DraftIssue", "projectItem", "content", "id"))
    if not isinstance(item_id, str) or not isinstance(draft_id, str):
        raise answer.shape()
    return {"id": item_id, "draft_id": draft_id}


def _field_value(field_info: dict, value) -> dict:
    """`ProjectV2FieldValue` dal `value` del payload (una sola chiave tra `text`, `number`, `date`, `option`).
    Un'opzione che il campo non ha ancora è una dipendenza che manca: `transient` (decisione 13)."""
    if not isinstance(value, dict) or len(value) != 1 or next(iter(value)) not in (*_VALUE_KEYS, "option"):
        raise CallFailed("rejected", "board", what="SetField: valore non valido")
    (kind, raw), = value.items()
    if kind == "option":
        option = next((o.get("id") for o in field_info.get("options") or [] if o.get("name") == raw), None)
        if not isinstance(option, str):
            raise CallFailed("transient", "board", what="SetField: opzione assente")
        return {"singleSelectOptionId": option}
    return {_VALUE_KEYS[kind]: raw}


def set_field(cl: Clients, project: dict, target: str, ref, field_name: str, value: dict, *,
              repo: tuple[str, str] | None = None) -> str:
    """Imposta il valore di un campo su un elemento: l'issue `ref` (aggiunta al Project se non c'è, `AddItem` è
    idempotente) o, con `target = "draft"`, la scheda col marcatore della voce `draft` (`ref` è `Target.ref_key`).
    `repo` serve solo per un'issue. Il campo che manca, o la bozza non ancora creata, sono una dipendenza:
    `transient` (decisione 13)."""
    if target == "draft":
        if not ref:
            raise CallFailed("rejected", "board", what="SetField: manca la chiave della bozza")
        found = _own_draft(cl, project, marker("draft", ref))
        if found is None:
            raise CallFailed("transient", "board", what="ProjectItems: bozza assente")
        item_id = found["id"]
    else:
        item_id = add_item(cl, project, repo, ref)
    field_info = _field(cl, project, field_name)
    if field_info is None:
        raise CallFailed("transient", "board", what="FieldByName: campo assente")
    answer = _gql(cl, "SetField", {"projectId": project["id"], "itemId": item_id, "fieldId": field_info["id"],
                                   "value": _field_value(field_info, value)})
    answer.get("updateProjectV2ItemFieldValue")
    return item_id


def set_assignee(cl: Clients, repo: tuple[str, str], issue: int, on: bool) -> dict:
    """Assegna o toglie il login dell'agente. `POST assignees` ignora in silenzio chi non si può assegnare (201
    senza il login): con `on` la lista della risposta deve contenerlo, altrimenti `rejected`."""
    login = viewer(cl, "agent").login
    op = "assignees_add" if on else "assignees_remove"
    answer = _rest(cl, op, body={"assignees": [login]}, owner=repo[0], name=repo[1], number=issue)
    if on:
        assigned = answer.get("assignees")
        if not isinstance(assigned, list) or login not in [a.get("login") for a in assigned if isinstance(a, dict)]:
            raise CallFailed("rejected", "agent", status=answer.status, what=f"{op}: assegnazione ignorata")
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
    made = _Answer(found, answer.what, "agent", answer.status)
    out = {"number": made.get("number"), "id": made.get("id"), "node_id": made.get("node_id")}
    if not isinstance(out["number"], int):
        raise made.shape()
    return out


def link_sub_issue(cl: Clients, repo: tuple[str, str], parent: int, child: int) -> dict:
    """La figlia sotto il padre: prima tutte le sotto-issue del padre, poi `POST` con l'`id` della figlia."""
    child_id = _issue(cl, repo, child)["id"]
    if not any(r.get("id") == child_id for r in _rest_rows(cl, "sub_issues_list", owner=repo[0], name=repo[1],
                                                           number=parent)):
        _rest(cl, "sub_issue_add", body={"sub_issue_id": child_id}, owner=repo[0], name=repo[1], number=parent)
    return {"parent": parent, "child": child, "id": child_id}


def add_blocked_by(cl: Clients, repo: tuple[str, str], issue: int, blocking: int) -> dict:
    """`issue` bloccata da `blocking`: prima tutte le dipendenze, poi `POST` con l'`id` della bloccante."""
    blocking_id = _issue(cl, repo, blocking)["id"]
    if not any(r.get("id") == blocking_id for r in _rest_rows(cl, "blocked_by_list", owner=repo[0], name=repo[1],
                                                              number=issue)):
        _rest(cl, "blocked_by_add", body={"issue_id": blocking_id}, owner=repo[0], name=repo[1], number=issue)
    return {"issue": issue, "blocking": blocking, "id": blocking_id}


def comment(cl: Clients, repo: tuple[str, str], issue: int, key: str, body: str) -> dict:
    """Il commento della voce: prima tutti i commenti col marcatore e l'autore dell'agente, poi crea."""
    mark = marker("comment", key)
    login = viewer(cl, "agent").login
    found = next((r for r in _rest_rows(cl, "comments_list", owner=repo[0], name=repo[1], number=issue)
                  if _has_marker(r.get("body"), mark) and _login(r, "user") == login), None)
    status = None
    if found is None:
        answer = _rest(cl, "comment_create", body={"body": _with_marker(body, mark)}, owner=repo[0],
                       name=repo[1], number=issue)
        found, status = answer.data, answer.status
    made = _Answer(found, "comment_create", "agent", status)
    return {"id": made.get("id"), "node_id": made.get("node_id")}


# --- le voci della coda ------------------------------------------------------------------------------------------

def _repo(t: Target) -> tuple[str, str]:
    return (t.owner, t.name)


def _run_project(cl, t, p):
    return dict(find_or_create_project(cl, p["title"]))


def _run_field(cl, t, p):
    made = find_or_create_field(cl, find_or_create_project(cl, p["project"]), p["name"], p["data_type"],
                                p.get("options"))
    return {"id": made["id"]}


def _run_item(cl, t, p):
    _issue(cl, _repo(t), p["issue"])          # il `node_id` prima di creare il Project
    return {"id": add_item(cl, find_or_create_project(cl, p["project"]), _repo(t), p["issue"])}


def _run_draft(cl, t, p):
    return upsert_draft(cl, find_or_create_project(cl, p["project"]), t.key, p["title"], p["body"])


def _run_field_value(cl, t, p):
    if p["target"] == "draft":
        ref = t.ref_key
        if not ref:
            raise CallFailed("rejected", "board", what="SetField: manca la chiave della bozza")
    else:
        ref = p.get("issue")
        _issue(cl, _repo(t), ref)             # il `node_id` prima di creare il Project
    item_id = set_field(cl, find_or_create_project(cl, p["project"]), p["target"], ref, p["field"], p["value"],
                        repo=_repo(t))
    return {"id": item_id}


def _run_assignee(cl, t, p):
    return set_assignee(cl, _repo(t), p["issue"], p["on"] == "yes")


def _run_issue(cl, t, p):
    return create_issue(cl, _repo(t), t.key, p["title"], p["body"])


def _run_sub_issue(cl, t, p):
    return link_sub_issue(cl, _repo(t), p["parent"], p["child"])


def _run_blocked_by(cl, t, p):
    return add_blocked_by(cl, _repo(t), p["issue"], p["blocking"])


def _run_comment(cl, t, p):
    return comment(cl, _repo(t), p["issue"], t.key, p["body"])


# `client` è quello della scrittura, `repeat` come si ripete (D11); il blocco si decide da `CallFailed.client`.
OPS: dict[str, Op] = {
    "project": Op(_run_project, "board", "check_first"),
    "field": Op(_run_field, "board", "check_first"),
    "item": Op(_run_item, "board", "safe"),
    "draft": Op(_run_draft, "board", "check_first"),
    "field_value": Op(_run_field_value, "board", "safe"),
    "assignee": Op(_run_assignee, "agent", "safe"),
    "issue": Op(_run_issue, "agent", "check_first"),
    "sub_issue": Op(_run_sub_issue, "agent", "read_first"),
    "blocked_by": Op(_run_blocked_by, "agent", "read_first"),
    "comment": Op(_run_comment, "agent", "check_first"),
}
