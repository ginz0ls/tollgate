#!/usr/bin/env python3
"""Finto `gh` per i test (spec 3.1): risponde dai dati in $TOLLGATE_FAKEGH_DATA.

Dati (JSON):
  {"auth": true,
   "issues": {"7": {"number": 7, "title": "...", "body": "...", "state": "OPEN",
                    "labels": [{"name": "security"}], "author_association": "OWNER"}},
   "issue_list": [{...}],
   "prs": [{"number": 3, "headRefName": "tg/7-x", "state": "OPEN", "url": "...",
            "headRefOid": "<sha>", "mergedAt": null, "body": "", "comments": []}],
   "fail": ["pr create"],
   "statuses": {"<sha>": {"statuses": [{"context": "tollgate/guard", "state": "success"}]}},
   "api_status": {"repos/o/r/branches/main/protection": {"status": 403, "message": "...",
                                                          "body": {"message": "..."}}}}

`api_status` risponde a `gh api --include <percorso>` come `gh` vero (V2): su stdout la riga di
stato `HTTP/2.0 403 Forbidden` terminata da `\n`, le intestazioni terminate da `\r\n`, una riga
vuota `\r\n`, il corpo JSON senza a capo finale; con codice >= 400 esce con 1 e su stderr
`gh: <message> (HTTP <codice>)`. Senza `--include` il corpo è il solo stdout.
Scritture (REST, `--method POST|PATCH`): `repos/o/r/statuses/<sha>` (corpo da `--input`) si
accoda in testa a `commit_statuses[<sha>]` con `creator.login = "github-actions[bot]"`; i
commenti (`-F body=@<file>`) si accodano a `comments` della PR o dell'issue, anche di
`open_issues` (`POST issues/<n>/comments`), o si riscrivono (`PATCH issues/comments/<id>`);
`POST repos/o/r/issues` accoda a `open_issues` (con `body`).
`PUT repos/o/r/branches/<ramo>/protection` (corpo da `--input`) si accoda a `protection_puts` e
risponde 200. La GET della protezione si dà con `api_status` (il percorso è quello letterale con
`{owner}/{repo}`, come lo passa il codice) e `actions/permissions` lo stesso.
Letture: `commits/<sha>/check-runs` (da `check_runs[<sha>]`, righe `{name, status, conclusion,
app: {id, slug}}`): senza `--jq` il corpo REST `{"check_runs": [...]}`; con `--jq` il finto
valuta **solo** il filtro di `protect.sh` (`.name == "<job>"`, e `.app.slug == "..."` se c'è) e
stampa per riga `status<TAB>conclusion<TAB>app.id`. Poi `commits/<sha>/statuses` (da
`commit_statuses`, vuoto se manca), `commits/<sha>/pulls` (da `commit_pulls`, vuoto se manca),
`pulls/<n>` (da `pulls[<n>]`, come la REST: `body`, `head.sha|ref|repo.full_name`, `base.ref`,
`state`; 404 se manca) e `issues?state=open` (da `open_issues`, senza le righe con
`pull_request`, che il filtro scarta), un valore per riga; il `--jq` non si valuta: i dati hanno
già la forma che il filtro produce. Le liste paginano come GitHub: senza `--paginate` il finto
dà solo la prima pagina (`per_page` della query, 30 se manca), con `--paginate` tutte.
`rate_limit` risponde con l'intestazione `X-OAuth-Scopes` dal dato `scopes` (`board token check`).
`api_flaky` simula i 5xx transitori di GitHub (prova P4): `{"<percorso senza ?query>": ["<stderr>",
...]}`; ogni `gh api` su quel percorso consuma il primo messaggio (riscrive il file dei dati), lo
scrive su stderr ed esce con 1 senza stdout; finita la lista risponde normalmente. La chiave
`"<METODO> <percorso>"` (es. `"POST repos/o/r/statuses/<sha>"`) vale solo per quel metodo.
`prs[].comments` si leggono con `pr view --json comments` come li dà GraphQL
(`author.login = "github-actions"`) e con `api repos/o/r/issues/<n>/comments` come li dà REST
(`user.login = "github-actions[bot]"`, `user.type = "Bot"`); il `--jq` non si valuta.

Le PR stanno in `prs`: `pr create` ne aggiunge una (numero successivo al più alto, stato OPEN) e
`api --method PATCH repos/o/r/pulls/<n> -F body=@<file>` riscrive `body` (come `pr edit`, che con
gh 2.46 non funziona; `fail` lo chiama "pr edit"); entrambi riscrivono il file dei dati. `fail`
elenca i comandi (le prime due parole, "pr create") che escono con 1 senza fare nulla, per
simulare i guasti. Un campo di `--json` che `gh` non ha per le PR esce con 1: un nome sbagliato
nel codice fa fallire i test.

GraphQL e REST di C4a (`tollgate_core.ghqueries`, decisione 9). `api [--hostname h] --method POST
--include --input <file> graphql` riconosce il documento dal nome dell'operazione: deve essere
identico a uno di `ghqueries.GRAPHQL` o, se `spikes/c4/queries.py` c'è (non nella copia degli
eval, che non ha `spikes/`), di `PROBE_GRAPHQL`; un documento sconosciuto esce con 1. Risponde con
HTTP 200 e, per un errore GraphQL, `errors` nel corpo, il primo messaggio su stderr e uscita 1. Dati:
`viewer` (`{id, login}`), `projects` (Project con `fields`, `items`, `deleted`: dopo
`C4DeleteProject` un documento con il suo id dà `NOT_FOUND`), `repository` (`{id, default_branch,
oid, private, owner, default_branch_rollup}`: `owner`, se c'è, è il solo proprietario che `repository(owner:)`
risolve, senza maiuscole; `default_branch_rollup` lo `state` di `statusCheckRollup`, nullo se manca),
`issue_base` e `project_base` (i numeri dopo cui partono issue e Project: 100 e 40 se mancano),
`board_token` (il valore che `GH_TOKEN` ha per il client `board`), `board_scopes` e
`agent_scopes` (come `X-OAuth-Scopes`; senza `project` un documento dei Projects dà
`INSUFFICIENT_SCOPES`, senza `repo` il repo privato non si risolve). Le chiamate REST nella forma di
`ghcli` (`--include`, corpo solo in `--input`) sui modelli di `ghqueries.REST` e sulle forme di
`PROBE_REST` della sonda (chiusura di issue e PR, sotto-issue e dipendenze da togliere, ramo, file,
PR) lavorano su `open_issues` (con `id`, `node_id`, `state`, `user`, `assignees`, `sub_issues`,
`blocked_by`), sui commenti e su `refs`. Le liste REST paginano come GitHub (`per_page`, 30 se manca e
al più 100; `page`, 1 se manca); `FindProject`, `ProjectItems` e `BoardItems` danno 100 nodi per volta con `after` e
`pageInfo`. `-X` vale come `--method`.

Le forme allineate alla sonda di C4a (`docs/verifiche/2026-11-25-c4-sonda.md`; il numero del fatto è
accanto, in un commento, a ogni valore copiato dal rapporto; una forma non vista lo dice): un campo che
non esiste chiesto con `field(name:)` dà un errore a HTTP 200 (S1); un id inesistente o del tipo
sbagliato dà `NOT_FOUND` (S7, S9); i `POST` ripetuti di sotto-issue e dipendenze danno 422 con i
messaggi visti (S11, S12); `issues_recent` dà le issue (e le PR) per creazione decrescente, e con il
dato `list_lag` (vero, o il numero di letture) un'issue appena creata non compare nelle prime letture
(S22). Più severo di prima (revisione del Task 3): una REST su `repos/…` con un client senza `repo`
negli scope (il token delle bacheche) risponde 404 in un repo privato (`repository.private`, vero se
manca) e, in uno pubblico, legge ma non scrive. `repository.private` ha due letture (decisione D2 di C4b):
per le REST manca = vero; per GraphQL la regola di C4b S6 e S10 (`AddItem` e `LinkRepo` con il solo
`project` danno `NOT_FOUND`) scatta solo con `private` scritto vero nei dati, e manca = i test di C4a, che
con il solo `project` aggiungono e collegano; una variabile GraphQL obbligatoria mancante, o una
`String`/`ID` che non è un testo, dà `errors` senza `data`; `issue_create` senza titolo dà 422.

Le forme della sonda di C4b (`docs/verifiche/2026-11-30-c4b-sonda.md`, «C4b S<n>» accanto): `Status` di un
Project nuovo con le opzioni, i colori e le descrizioni visti (S1); `SetOptions` (e `C4UpdateStatus`) con gli
`id` delle opzioni tiene i valori delle schede, senza li perde, senza errori (S2); `LinkRepo` (e `C4Link`)
ripetuto riesce (S10); un input non valido dà `VALIDATION` (S15). I documenti nuovi di C4b (`FieldOptions`,
`SetOptions`, `LinkRepo`, `RepoCard`, `BoardItems`) non li ha mai visti GitHub vero: `RepoCard` conta le issue
aperte con il login tra gli `assignees` di `open_issues`; `BoardItems` dà `subIssuesSummary` dalle
`sub_issues` di `open_issues` e, in `fieldValues`, prima il campo incorporato `Title` (supposto), poi i valori.

I guasti, per ogni `gh api` salvo la forma del gate `api --paginate … pulls`, che risponde prima (la
chiave `"<METODO> <percorso senza ?query>"`; per GraphQL `"POST graphql <Operazione>"`, guardata per
prima, o `"POST graphql"` per ogni documento), in quest'ordine: `sleep_s` (dorme quei secondi, poi
risponde), `network_down` (esce 1 senza stdout, con lo stderr di una connessione fallita), `api_flaky`
(sopra: prima della scrittura, si consuma un messaggio per volta), `api_rate_limit` (`{chiave:
{"status": 403|429|200, "retry_after": s, "remaining": "0", "reset": t, "message": m}}`: la risposta
del limite, niente scritto; 200 è la forma GraphQL; non si consuma, vale finché sta nei dati; senza
`retry_after`, senza `remaining: "0"` e senza un `message` che nomini il limite secondario
`ghcli.classify` la chiama `transient`, non `rate_limit`), `api_500_after` (`{chiave: n}`, un
contatore: le prossime n chiamate riuscite si applicano, poi `gh` esce 1 senza stdout con
`unexpected end of JSON input`; una risposta d'errore resta quella e non consuma il guasto).
`board_viewer` (`{id, login}`, facoltativo) è il `Viewer` del client `board` quando è diverso da
quello dell'agente (`viewer`): senza, i due client sono lo stesso account.
`graphql_errors` (`{operazione: [errori]}`) risponde a quel documento con HTTP 200 e quegli errori,
senza eseguirlo; `assign_ignored` (`[login]`) fa ignorare in silenzio quei login a `POST assignees`.

Le forme delle fette di C5 (mai viste da una sonda: dalle pagine ufficiali, il resto supposto). La madre di
un'issue è il dato `parent` (il numero), scritto dal `POST` della sotto-issue in `open_issues` o messo dal test
anche su un'issue di `issues`. Un numero sta in un solo deposito (in tutti e due le letture prendono `issues` e le
`PATCH` cambiano `open_issues`); la madre di un test delle fette, con le sue sotto-issue, sta in `open_issues`.
`GET …/issues/<n>` dà `parent_issue_url` (l'URL API della madre o `null`) e, per le righe di `open_issues`,
`author_association` (`OWNER` se l'autore è `repository.owner`, o il `viewer` se manca, senza maiuscole; `NONE`
altrimenti; le issue di `issues` lo dichiarano nei dati) e `state_reason`. `GET …/issues/<n>/parent` (forma
`--include`, Task 9) dà 200 con l'issue madre, da `issues` o da `open_issues`, e 404 senza madre (supposto). La
lettura del flusso `api repos/{owner}/{repo}/issues/<n>` legge `issues` e poi `open_issues`. `PATCH
…/issues/<n>` conserva `state_reason` (uno sconosciuto dà 422). La lista del flusso `api --paginate
repos/{owner}/{repo}/issues/<n>/sub_issues?per_page=100 --jq SUB_ISSUES_JQ` (Task 10) dà una riga JSON per
sotto-issue di `open_issues`; i suoi guasti sono `api_status` e `network_down`. Il merge di una PR con la chiusura
dell'issue di «Closes» è `tests.helpers.merge_pr_closing`, che riscrive il file dei dati.

Ogni chiamata si registra in $TOLLGATE_FAKEGH_LOG (una riga JSON con `argv`, `cwd`, `auth`:
`board` se `GH_TOKEN` è il dato `board_token`, `agent` altrimenti, mai il valore; e `inputs`, il
contenuto dei file `--input`). Una risposta che manca dai dati esce con 1: un test che chiede
qualcosa di non previsto fallisce, non passa in silenzio."""
import sys

sys.dont_write_bytecode = True      # importa moduli di bin/: niente __pycache__ (D4)

import io  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402

_COMMITS_STATUS = re.compile(r"^repos/[^/]+/[^/]+/commits/([^/]+)/status$")
_ISSUE_REST = re.compile(r"^repos/[^/]+/[^/]+/issues/(\d+)$")
_SUB_ISSUES_FLOW = re.compile(r"^repos/[^/]+/[^/]+/issues/(\d+)/sub_issues\?per_page=100$")
_PR_COMMENTS = re.compile(r"^repos/[^/]+/[^/]+/issues/(\d+)/comments(\?.*)?$")
_STATUS_POST = re.compile(r"^repos/[^/]+/[^/]+/statuses/([0-9a-f]{40})$")
_STATUS_LIST = re.compile(r"^repos/[^/]+/[^/]+/commits/([0-9a-f]{40})/statuses(\?.*)?$")
_CHECK_RUNS = re.compile(r"^repos/[^/]+/[^/]+/commits/([0-9a-f]{40})/check-runs(\?.*)?$")
_PULL_PATCH = re.compile(r"^repos/[^/]+/[^/]+/pulls/(\d+)$")
_PROTECTION_PUT = re.compile(r"^repos/[^/]+/[^/]+/branches/[^?]+/protection$")
_JQ_NAME = re.compile(r'\.name == "([^"]+)"')
_JQ_SLUG = re.compile(r'\.app\.slug == "([^"]+)"')
_COMMIT_PULLS = re.compile(r"^repos/[^/]+/[^/]+/commits/([0-9a-f]{40})/pulls(\?.*)?$")
_ISSUES_OPEN = re.compile(r"^repos/[^/]+/[^/]+/issues\?.*state=open")
_ISSUES_NEW = re.compile(r"^repos/[^/]+/[^/]+/issues$")
_COMMENT_EDIT = re.compile(r"^repos/[^/]+/[^/]+/issues/comments/(\d+)$")
_PULLS = re.compile(r"^repos/[^/]+/[^/]+/pulls(\?.*)?$")
_PULL_ONE = re.compile(r"^repos/[^/]+/[^/]+/pulls/(\d+)$")
PR_FIELDS = frozenset({"number", "state", "url", "headRefName", "headRefOid", "mergedAt",
                       "title", "body", "comments", "isCrossRepository"})
PULLS_FIELDS = ("number", "headRefName", "state", "url")
DEFAULT_LIMIT = 30
DEFAULT_PER_PAGE = 30


def _flag(args, name):
    for i, a in enumerate(args):
        if a == name and i + 1 < len(args):
            return args[i + 1]
        if a.startswith(name + "="):
            return a.split("=", 1)[1]
    return None


def _method(args):
    """Il metodo di `gh api`: `--method`, `-X` o `-XPOST` attaccato; `None` se non c'è."""
    found = _flag(args, "--method") or _flag(args, "-X")
    return found or next((a[2:] for a in args if a.startswith("-X") and len(a) > 2 and a[2] != "="), None)


def _fault_keys(argv):
    """Le chiavi dei guasti di una chiamata, dalla più specifica: `"POST graphql <Operazione>"` (il nome dal file
    `--input`), poi `"<METODO> <percorso senza ?query>"`."""
    path = argv[-1].split("?", 1)[0]
    method = _method(argv) or ("POST" if path == "graphql" else "GET")
    keys = [f"{method} {path}"]
    if path == "graphql" and _flag(argv, "--input"):
        try:
            with open(_flag(argv, "--input"), encoding="utf-8") as f:
                m = _GQL_NAME.match(json.load(f).get("query") or "")
        except (OSError, ValueError, AttributeError):
            m = None
        if m:
            keys.insert(0, f"{method} graphql {m.group(1)}")
    return keys


def _fault(data, name, keys):
    """La chiave e il valore del guasto `name` per la chiamata, o `(None, None)`."""
    table = data.get(name) or {}
    return next(((k, table[k]) for k in keys if k in table), (None, None))


def _fields(obj, args):
    wanted = _flag(args, "--json")
    if not wanted:
        return obj
    return {k: obj[k] for k in wanted.split(",") if k in obj}


# Campi che una PR dei dati ottiene da sola se non li dichiara: `isCrossRepository` è falso (PR
# dal repo stesso), `headRefOid` è la punta attuale del ramo su origin (come per GitHub: segue i
# push). Una PR da fork o con un SHA fisso li dichiara nei dati.
_PR_DEFAULTS = {"isCrossRepository": lambda obj: False,
                "headRefOid": lambda obj: _remote_oid(obj["headRefName"]) if obj.get("headRefName")
                else None}


def _pr_fields(obj, args):
    wanted = _flag(args, "--json")
    if not wanted:
        _fail("serve --json")
    names = wanted.split(",")
    unknown = [n for n in names if n not in PR_FIELDS]
    if unknown:
        _fail(f"Unknown JSON field: {', '.join(unknown)}")
    return {k: _pr_value(obj, k) for k in names if k in obj or k in _PR_DEFAULTS}


def _pr_value(obj, key):
    if key in obj:
        return obj[key]
    return _PR_DEFAULTS[key](obj)


def _save(path, data):
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f)
    os.replace(tmp, path)


def _remote_oid(branch):
    """Lo SHA del ramo su origin (il finto repo nudo del banco), se si legge."""
    r = subprocess.run(["git", "ls-remote", "--heads", "origin", f"refs/heads/{branch}"],
                       capture_output=True, text=True)
    return r.stdout.split()[0] if r.returncode == 0 and r.stdout.split() else None


_REASONS = {200: "OK", 201: "Created", 204: "No Content", 403: "Forbidden", 404: "Not Found",
            422: "Unprocessable Entity", 429: "Too Many Requests"}


def _api_status(entry, include):
    """Risposta di `gh api` per un percorso di `api_status`, nella forma osservata in V2."""
    status = int(entry["status"])
    body = json.dumps(entry.get("body")) if "body" in entry else ""
    if include:
        sys.stdout.write(f"HTTP/2.0 {status} {_REASONS.get(status, '')}\n"
                         "Content-Type: application/json; charset=utf-8\r\n"
                         "X-Github-Request-Id: ABCD:1234\r\n\r\n" + body)
    else:
        sys.stdout.write(body)
    if status >= 400:
        sys.stderr.write(f"gh: {entry.get('message', '')} (HTTP {status})\n")
        return 1
    return 0


def _rate_limit(data, argv):
    """`gh api [--hostname h] --include rate_limit` (C4a, `board token check`): 200 con
    l'intestazione `X-OAuth-Scopes` dal dato `scopes` (una stringa come la scrive GitHub,
    `"project, repo"`); senza il dato l'intestazione manca, come per un token a grana fine."""
    body = json.dumps({"resources": {}, "rate": {"limit": 5000, "remaining": 4999}},
                      separators=(",", ":"))
    if "--include" in argv:
        scopes = f"X-Oauth-Scopes: {data['scopes']}\r\n" if "scopes" in data else ""
        sys.stdout.write("HTTP/2.0 200 OK\nContent-Type: application/json; charset=utf-8\r\n"
                         + scopes + "\r\n" + body)
    else:
        print(body)
    return 0


def _rest_comment(comment):
    """Un commento di `pr view` (GraphQL) come lo darebbe l'API REST."""
    login = (comment.get("author") or {}).get("login", "")
    bot = login == "github-actions"
    return {"id": comment.get("id"), "body": comment.get("body", ""),
            "user": {"login": "github-actions[bot]" if bot else login,
                     "type": "Bot" if bot else "User"}}


def _ok(argv, obj):
    """`obj` come lo stampa `gh api`: con `--include` preceduto da riga di stato e intestazioni."""
    text = json.dumps(obj, separators=(",", ":"))
    if "--include" in argv:
        sys.stdout.write("HTTP/2.0 200 OK\nContent-Type: application/json; charset=utf-8\r\n\r\n"
                         + text)
    else:
        print(text)
    return 0


def _file_field(argv, name):
    """Il contenuto del file di `-F <name>=@<file>`."""
    for i, a in enumerate(argv[:-1]):
        if a == "-F" and argv[i + 1].startswith(f"{name}=@"):
            with open(argv[i + 1].split("@", 1)[1], encoding="utf-8") as f:
                return f.read()
    _fail(f"manca -F {name}=@<file>")


def _commented(data, number):
    """La PR o l'issue `number` dei dati, con la lista dei commenti."""
    for group in _groups(data):
        for item in group:
            if str(item.get("number")) == str(number):
                item.setdefault("comments", [])
                return item
    _fail(f"PR o issue {number} assente dai dati")


def _groups(data):
    """PR, issue e issue aperte dei dati: dove stanno i commenti."""
    return (data.get("prs") or [], list((data.get("issues") or {}).values()),
            data.get("open_issues") or [])


def _all_comments(data):
    for group in _groups(data):
        for item in group:
            yield from item.get("comments") or []


def _api_write(data, path_data, argv):
    """POST e PATCH di `gh api` che i test del gate usano; `None` se il percorso non è noto."""
    method, path = _method(argv), argv[-1]
    if method == "POST" and (m := _STATUS_POST.match(path)):
        with open(_flag(argv, "--input"), encoding="utf-8") as f:
            body = json.load(f)
        entry = {**body, "creator": {"login": "github-actions[bot]"}}
        data.setdefault("commit_statuses", {}).setdefault(m.group(1), []).insert(0, entry)
        _save(path_data, data)
        return _ok(argv, entry)
    if method == "POST" and (m := _PR_COMMENTS.match(path)):
        target = _commented(data, m.group(1))
        ids = [c.get("id") or 0 for c in _all_comments(data)]
        comment = {"id": max(ids, default=1000) + 1, "author": {"login": "github-actions"},
                   "body": _file_field(argv, "body")}
        target["comments"].append(comment)
        _save(path_data, data)
        return _ok(argv, _rest_comment(comment))
    if method == "PATCH" and (m := _COMMENT_EDIT.match(path)):
        comment = next((c for c in _all_comments(data) if str(c.get("id")) == m.group(1)), None)
        if comment is None:
            _fail(f"commento {m.group(1)} assente dai dati")
        comment["body"] = _file_field(argv, "body")
        _save(path_data, data)
        return _ok(argv, _rest_comment(comment))
    if method == "PATCH" and (
            m := next((x for a in argv[1:] if (x := _PULL_PATCH.match(a))), None)):
        # il corpo di una PR (sostituisce `pr edit`, rotto con gh 2.46): un solo campo,
        # `-F body=@<file>`
        if "pr edit" in (data.get("fail") or []):
            _fail("pulls PATCH: guasto simulato")
        pr = next((p for p in data.get("prs") or [] if str(p.get("number")) == m.group(1)), None)
        if pr is None:
            _fail(f"pull request {m.group(1)} assente dai dati (HTTP 404)")
        pr["body"] = _file_field(argv, "body")
        _save(path_data, data)
        return _ok(argv, {"number": pr["number"], "body": pr["body"]})
    if method == "PUT" and _PROTECTION_PUT.match(path):
        with open(_flag(argv, "--input"), encoding="utf-8") as f:
            data.setdefault("protection_puts", []).append(json.load(f))
        _save(path_data, data)
        return _ok(argv, {})
    if method == "POST" and _ISSUES_NEW.match(path):
        issues = data.setdefault("open_issues", [])
        number = max([i["number"] for i in issues] + [100]) + 1
        issues.append({"number": number, "title": _flag(argv, "-f").split("=", 1)[1],
                       "url": f"https://github.com/prova/flow/issues/{number}",
                       "body": _file_field(argv, "body")})
        _save(path_data, data)
        return _ok(argv, {"number": number, "html_url": issues[-1]["url"]})
    return None


def _check_runs(data, argv, sha):
    """`commits/<sha>/check-runs`: il corpo REST, o il filtro di `protect.sh` valutato a mano."""
    rows = (data.get("check_runs") or {}).get(sha) or []
    jq = _flag(argv, "--jq")
    if jq is None:
        return _ok(argv, {"total_count": len(rows), "check_runs": rows})
    name, slug = _JQ_NAME.search(jq), _JQ_SLUG.search(jq)
    for row in rows:
        app = row.get("app") or {}
        if (name and row.get("name") != name.group(1)) or (
                slug and app.get("slug") != slug.group(1)):
            continue
        print("\t".join([row.get("status") or "", row.get("conclusion") or "",
                         str(app.get("id"))]))
    return 0


def _api_list(data, argv):
    """Le letture a più valori del gate, un valore per riga; `None` se il percorso non è noto.
    Pagina come GitHub: senza `--paginate` solo la prima pagina (`per_page` della query, 30 se
    manca), con `--paginate` tutte."""
    path = argv[-1]
    if (m := _STATUS_LIST.match(path)):
        rows = (data.get("commit_statuses") or {}).get(m.group(1), [])
    elif (m := _COMMIT_PULLS.match(path)):
        rows = (data.get("commit_pulls") or {}).get(m.group(1), [])
    elif _ISSUES_OPEN.match(path):
        if "open_issues" not in data:
            _fail("open_issues assente dai dati")
        rows = [r for r in data["open_issues"] if r.get("pull_request") is None]  # come il jq
    else:
        return None
    if "--paginate" not in argv:
        per_page = re.search(r"[?&]per_page=(\d+)", path)
        rows = rows[:int(per_page.group(1)) if per_page else DEFAULT_PER_PAGE]
    for row in rows:
        print(json.dumps(row, separators=(",", ":")))
    return 0


# ---------------------------------------------------------------- C4a: GraphQL e REST di `ghqueries`

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_GQL_NAME = re.compile(r"\s*(?:query|mutation)\s+([A-Za-z0-9_]+)")
DEFAULT_VIEWER = {"id": "U_prova", "login": "prova"}
DEFAULT_REPOSITORY = {"id": "R_prova", "default_branch": "main", "oid": "c" * 40}
# C4b S1: le opzioni di `Status` di un Project nuovo, con i colori e le descrizioni visti dalla sonda di C4b
STATUS_OPTIONS = (("Todo", "GREEN", "This item hasn't been started"),
                  ("In Progress", "YELLOW", "This is actively being worked on"),
                  ("Done", "PURPLE", "This has been completed"))
FIELD_VALUE_KEYS = ("text", "number", "date", "singleSelectOptionId", "iterationId")
GRAPHQL_PAGE = 100          # `first: 100` nei documenti di `ghqueries` (decisione 15)
MAX_PER_PAGE = 100          # REST: `per_page` al più 100, come GitHub
# Lo stderr di gh quando la connessione non si apre: la forma del sorgente di gh, non vista dalla sonda; per
# `ghcli.classify` conta solo che non c'è una riga di stato (`transient`).
NETWORK_DOWN = "error connecting to api.github.com\ncheck your internet connection or https://githubstatus.com\n"
# Lo stderr di gh 2.46 per un 500 a corpo vuoto, visto nella prova P4 (`ghcli._TRANSIENT`); la sonda non ha
# visto un 500 (S18 non osservabile).
EMPTY_500 = "unexpected end of JSON input\n"
# S11, S12: i messaggi dei 422 dei `POST` ripetuti, copiati dal rapporto della sonda.
SUB_ISSUE_REPEATED = ("An error occurred while adding the sub-issue to the parent issue. Issue may not contain "
                      "duplicate sub-issues and Sub issue may only have one parent")
BLOCKED_BY_REPEATED = ("An error occurred while adding the blocking issue to the issue. Validation failed: Target "
                       "issue has already been taken")
# C5: il filtro della lista delle sotto-issue del flusso (Task 10, `gh.sub_issues`); un altro filtro esce con 1
SUB_ISSUES_JQ = ".[] | {number, state, body, author: .user.login}"
# `state_reason`: `completed` e `not_planned` dalla pagina ufficiale delle issue (fatti verificati), `duplicate` e
# `reopened` supposti; un altro valore dà 422 (forma supposta)
STATE_REASONS = ("completed", "not_planned", "duplicate", "reopened")


def _ghqueries():
    """`tollgate_core.ghqueries` dalla `bin/` accanto a `tests/` (c'è anche nella copia degli eval)."""
    bin_dir = os.path.join(_ROOT, "bin")
    if bin_dir not in sys.path:
        sys.path.insert(0, bin_dir)
    from tollgate_core import ghqueries
    return ghqueries


def _documents():
    """I documenti che il finto conosce: del prodotto e, se `spikes/c4/queries.py` c'è, della sola sonda."""
    docs = dict(_ghqueries().GRAPHQL)
    probe = os.path.join(_ROOT, "spikes", "c4", "queries.py")
    if os.path.isfile(probe):
        import importlib.util
        spec = importlib.util.spec_from_file_location("c4_queries", probe)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        docs.update(module.PROBE_GRAPHQL)
    return docs


def _auth(data):
    """`board` se `GH_TOKEN` è il dato `board_token` (solo il confronto, mai il valore), `agent` altrimenti."""
    token = data.get("board_token") if isinstance(data, dict) else None
    return "board" if token is not None and os.environ.get("GH_TOKEN") == token else "agent"


def _scopes(data, auth):
    """Gli scope del client, come `X-OAuth-Scopes`: `board_scopes` (`project` se manca) o `agent_scopes`."""
    raw = (data.get("board_scopes", "project") if auth == "board"
           else data.get("agent_scopes", "repo, read:org, gist"))
    return {s.strip() for s in raw.split(",") if s.strip()}


def _viewer(data, auth="agent"):
    """Il `Viewer` del client: `board_viewer` per `board` se c'è nei dati, altrimenti `viewer` (uno per i due)."""
    if auth == "board" and data.get("board_viewer"):
        return data["board_viewer"]
    return data.get("viewer") or DEFAULT_VIEWER


def _seq(data):
    data["seq"] = data.get("seq", 0) + 1
    return data["seq"]


class _GqlError(Exception):
    def __init__(self, message, kind=None):
        super().__init__(message)
        self.message, self.kind = message, kind

    def as_dict(self, path):
        out = {"message": self.message, "path": path, "locations": [{"line": 1, "column": 1}]}
        if self.kind:
            out["type"] = self.kind
        return out


def _not_found(node_id, kind=None):
    """`NOT_FOUND` a HTTP 200 (S7, S9). Con `kind` il messaggio visto dalla sonda per una bozza (S7, S9:
    «Could not resolve to DraftIssue node with the global id of '<ID>'.»); senza, quello di `node(id:)` visto dalla
    sonda di C4b (S15 per un id cancellato, S6 per un'issue che il token non vede): «Could not resolve to a node with
    the global id of '<ID>'.»."""
    if kind:
        return _GqlError(f"Could not resolve to {kind} node with the global id of '{node_id}'.", "NOT_FOUND")
    return _GqlError(f"Could not resolve to a node with the global id of '{node_id}'.", "NOT_FOUND")


def _field_missing(g, name):
    """S1: `ProjectV2.field(name:)` per un campo che non c'è dà a HTTP 200 un errore con il messaggio visto,
    non un campo nullo e basta. Il `type` `NOT_FOUND` è supposto (né la sonda di C4a né quella di C4b l'hanno
    registrato: il rapporto di C4b dice che non è nelle sue fonti), come il `path` e il campo nullo nei dati (le
    regole di GraphQL per un campo nullabile)."""
    g.errors.append(_GqlError(f"Could not resolve to a Unions::ProjectV2FieldConfiguration with the name {name}",
                              "NOT_FOUND").as_dict(["node", "field"]))
    return None


def _connection(nodes, after):
    """Una pagina di `GRAPHQL_PAGE` nodi dopo il cursore `after`. Il finto non ricorda i cursori dati: uno nella sua
    forma (`cursore-<n>`) vale per ogni lista, uno in un'altra forma esce con 1."""
    start = 0
    if after is not None:
        m = re.fullmatch(r"cursore-(\d+)", str(after))
        if m is None:
            _fail(f"cursore sconosciuto: {after}")
        start = int(m.group(1))
    page = nodes[start:start + GRAPHQL_PAGE]
    end = start + len(page)
    return {"nodes": page, "pageInfo": {"hasNextPage": end < len(nodes),
                                        "endCursor": f"cursore-{end}" if page else None}}


class _Gql:
    """Lo stato di una chiamata GraphQL: i dati, gli scope del client, gli errori per radice."""

    def __init__(self, data, auth):
        self.data, self.auth, self.errors, self.changed = data, auth, [], False
        self.scopes = _scopes(data, auth)

    def need_projects(self, write):
        if "project" not in self.scopes and (write or "read:project" not in self.scopes):
            # il `type` dalle pagine (decisione 8, provvisorio); S4 non era osservabile e il testo è supposto
            raise _GqlError("Your token has not been granted the required scopes: project", "INSUFFICIENT_SCOPES")

    def need_repo(self, owner, name):
        """`repository(owner:, name:)`: senza `repo` il repo non si risolve; con il dato `repository.owner` anche un
        proprietario diverso (senza maiuscole, C4a S19), con lo stesso errore (supposto)."""
        known = (self.data.get("repository") or {}).get("owner")
        if "repo" not in self.scopes or (known is not None and str(owner).lower() != str(known).lower()):
            raise _GqlError(f"Could not resolve to a Repository with the name '{owner}/{name}'.", "NOT_FOUND")

    def hides_private(self):
        """C4b S6, S10: con il solo `project` il token non vede i nodi di un repo privato. Scatta solo con
        `repository.private` scritto vero nei dati (decisione D2: per le REST `private` manca = vero, per GraphQL
        manca = la lettura dei test di C4a, che non nascondono niente)."""
        return (self.data.get("repository") or {}).get("private") is True and "repo" not in self.scopes

    def new_id(self, prefix):
        self.changed = True
        return f"{prefix}_{_seq(self.data)}"

    def projects(self):
        return [p for p in self.data.setdefault("projects", []) if not p.get("deleted")]

    def project(self, project_id):
        found = next((p for p in self.projects() if p["id"] == project_id), None)
        if found is None:
            raise _not_found(project_id)
        return found

    def field(self, project, field_id):
        found = next((f for f in project.get("fields") or [] if f["id"] == field_id), None)
        if found is None:
            raise _not_found(field_id)
        return found

    def item(self, project, item_id):
        found = next((i for i in project.get("items") or [] if i["id"] == item_id), None)
        if found is None:
            raise _not_found(item_id)
        return found

    def draft(self, draft_id):
        for project in self.projects():
            for item in project.get("items") or []:
                if (item.get("draft") or {}).get("id") == draft_id:
                    return item["draft"]
        raise _not_found(draft_id, "DraftIssue")       # S9: con l'id dell'elemento, NOT_FOUND

    def root(self, out, key, fn):
        """Una radice del documento: il suo valore, o `None` con l'errore nel suo percorso."""
        try:
            out[key] = fn()
        except _GqlError as e:
            out[key] = None
            self.errors.append(e.as_dict([key]))


def _field_out(field, colors=False):
    out = {"id": field["id"], "name": field["name"], "dataType": field["dataType"]}
    if field["dataType"] == "SINGLE_SELECT":
        keys = ("id", "name", "color", "description") if colors else ("id", "name")
        out["options"] = [{k: o.get(k) for k in keys} for o in field.get("options") or []]
    return out


def _new_options(g, options, keep=()):
    """Le opzioni di un campo a scelta singola: `color` e `description` obbligatori; un `id` in `keep` resta."""
    if not isinstance(options, list) or not options:
        raise _GqlError("Argument 'singleSelectOptions' requires at least one option")
    out = []
    for o in options:
        if not isinstance(o, dict) or not o.get("name") or o.get("color") is None or o.get("description") is None:
            raise _GqlError("Argument 'singleSelectOptions' has an invalid value: name, color and description "
                            "are required")
        if "id" in o and o["id"] not in keep:
            raise _GqlError(f"Option '{o['id']}' is not an option of this field")
        out.append({"id": o["id"] if "id" in o else g.new_id("OPT"), "name": o["name"], "color": o["color"],
                    "description": o["description"]})
    return out


def _row_by_node(data, node_id):
    return next((r for r in data.get("open_issues") or [] if r.get("node_id") == node_id), None)


def _repository(data):
    repo = dict(DEFAULT_REPOSITORY, **(data.get("repository") or {}))
    repo["oid"] = (data.get("refs") or {}).get(repo["default_branch"], repo["oid"])
    return repo


def _g_viewer(g, v):
    out = {}
    g.root(out, "viewer", lambda: {"id": _viewer(g.data, g.auth)["id"], "login": _viewer(g.data, g.auth)["login"]})
    return out


def _g_find_project(g, v):
    def run():
        g.need_projects(False)
        query = (v.get("query") or "").lower()
        # S5: per parte del titolo, senza distinguere le maiuscole, e un Project appena creato si trova subito
        nodes = [{"id": p["id"], "number": p["number"], "title": p["title"]} for p in g.projects()
                 if query in p["title"].lower()]
        return {"projectsV2": _connection(nodes, v.get("after"))}
    out = {}
    g.root(out, "viewer", run)
    return out


def _g_create_project(g, v):
    def run():
        g.need_projects(True)
        if v.get("ownerId") != _viewer(g.data, g.auth)["id"]:
            raise _not_found(v.get("ownerId"))
        numbers = [p.get("number", 0) for p in g.data.setdefault("projects", [])]
        status = {"id": g.new_id("PVTSSF"), "name": "Status", "dataType": "SINGLE_SELECT",
                  "options": [{"id": g.new_id("OPT"), "name": n, "color": c, "description": d}
                              for n, c, d in STATUS_OPTIONS]}
        project = {"id": g.new_id("PVT"), "number": max(numbers + [g.data.get("project_base", 40)]) + 1, "title": v.get("title"),
                   "public": False, "deleted": False, "fields": [status], "items": [], "links": []}
        g.data["projects"].append(project)
        return {"projectV2": {"id": project["id"], "number": project["number"], "title": project["title"]}}
    out = {}
    g.root(out, "createProjectV2", run)
    return out


def _g_field_by_name(g, v):
    def run():
        g.need_projects(False)
        project = g.project(v.get("projectId"))
        field = next((f for f in project.get("fields") or [] if f["name"] == v.get("name")), None)
        return {"field": _field_out(field) if field else _field_missing(g, v.get("name"))}
    out = {}
    g.root(out, "node", run)
    return out


def _g_create_field(g, v):
    def run():
        g.need_projects(True)
        project = g.project(v.get("projectId"))
        if any(f["name"] == v.get("name") for f in project.get("fields") or []):
            raise _GqlError("Name has already been taken")
        kind = v.get("dataType")
        field = {"id": g.new_id("PVTSSF" if kind == "SINGLE_SELECT" else "PVTF"), "name": v.get("name"),
                 "dataType": kind}
        if kind == "SINGLE_SELECT":
            field["options"] = _new_options(g, v.get("options"))
        project.setdefault("fields", []).append(field)
        return {"projectV2Field": _field_out(field)}
    out = {}
    g.root(out, "createProjectV2Field", run)
    return out


def _g_add_item(g, v):
    def run():
        g.need_projects(True)
        project = g.project(v.get("projectId"))
        row = _row_by_node(g.data, v.get("contentId"))
        if row is None or g.hides_private():       # C4b S6: con il solo `project` l'issue del repo privato non si vede
            raise _not_found(v.get("contentId"))
        item = next((i for i in project["items"] if i.get("content") == row["node_id"]), None)
        if item is None:        # S6: ripetuto dà lo stesso elemento
            item = {"id": g.new_id("PVTI"), "type": "PULL_REQUEST" if row.get("pull_request") else "ISSUE",
                    "content": row["node_id"], "values": {}}
            project["items"].append(item)
        return {"item": {"id": item["id"]}}
    out = {}
    g.root(out, "addProjectV2ItemById", run)
    return out


def _item_content(g, item):
    if item.get("draft"):
        d = item["draft"]
        return {"id": d["id"], "title": d["title"], "body": d["body"], "creator": {"login": d["creator"]}}
    row = _row_by_node(g.data, item.get("content"))
    return {"id": row["node_id"], "number": row["number"]} if row else None


def _g_project_items(g, v):
    def run():
        g.need_projects(False)
        project = g.project(v.get("projectId"))
        nodes = [{"id": i["id"], "type": i["type"], "content": _item_content(g, i)} for i in project["items"]]
        return {"items": _connection(nodes, v.get("after"))}
    out = {}
    g.root(out, "node", run)
    return out


def _add_draft(g, project_id, title, body):
    g.need_projects(True)
    project = g.project(project_id)
    # S9: due bozze con lo stesso titolo sono due schede; il creatore è il login del token
    draft = {"id": g.new_id("DI"), "title": title, "body": body or "", "creator": _viewer(g.data, g.auth)["login"]}
    item = {"id": g.new_id("PVTI"), "type": "DRAFT_ISSUE", "draft": draft, "values": {}}
    project["items"].append(item)
    return {"projectItem": {"id": item["id"], "content": {"id": draft["id"]}}}


def _update_draft(g, draft_id, title, body):
    g.need_projects(True)
    draft = g.draft(draft_id)
    if title is not None:
        draft["title"] = title
    if body is not None:
        draft["body"] = body
    g.changed = True
    return {"draftIssue": {"id": draft["id"], "title": draft["title"], "body": draft["body"]}}


def _g_add_draft(g, v):
    out = {}
    g.root(out, "addProjectV2DraftIssue", lambda: _add_draft(g, v.get("projectId"), v.get("title"), v.get("body")))
    return out


def _g_update_draft(g, v):
    out = {}
    g.root(out, "updateProjectV2DraftIssue",
           lambda: _update_draft(g, v.get("draftIssueId"), v.get("title"), v.get("body")))
    return out


def _g_set_field(g, v):
    def run():
        g.need_projects(True)
        project = g.project(v.get("projectId"))
        item, field = g.item(project, v.get("itemId")), g.field(project, v.get("fieldId"))
        value = v.get("value")
        if not isinstance(value, dict) or len(value) != 1 or next(iter(value)) not in FIELD_VALUE_KEYS:
            raise _GqlError("Argument 'value' must have exactly one of: " + ", ".join(FIELD_VALUE_KEYS))
        key, val = next(iter(value.items()))
        if field["dataType"] == "SINGLE_SELECT":
            if key != "singleSelectOptionId":       # C4b S15: messaggio e `type` visti dalla sonda
                raise _GqlError("Did not receive a single select option Id to update a field of type single_select",
                                "VALIDATION")
            if val not in [o["id"] for o in field["options"]]:
                raise _not_found(val)
        item.setdefault("values", {})[field["id"]] = {key: val}
        g.changed = True
        return {"projectV2Item": {"id": item["id"]}}
    out = {}
    g.root(out, "updateProjectV2ItemFieldValue", run)
    return out


def _counts(data):
    rows = [r for r in data.get("open_issues") or [] if not r.get("pull_request")]
    state = lambda r: (r.get("state") or "open").lower()  # noqa: E731
    return (sum(1 for r in rows if state(r) == "open"), sum(1 for r in rows if state(r) == "closed"))


def _g_repo_counts(g, v):
    def run():
        g.need_repo(v.get("owner"), v.get("name"))
        opened, closed = _counts(g.data)        # S16: `issues(states:)` esclude le PR, costo 1
        return {"id": _repository(g.data)["id"], "open": {"totalCount": opened}, "closed": {"totalCount": closed}}
    out = {}
    g.root(out, "repository", run)
    out["rateLimit"] = {"cost": 1}
    return out


def _g_update_status(g, v):
    def run():
        g.need_projects(True)
        for project in g.projects():
            field = next((f for f in project.get("fields") or [] if f["id"] == v.get("fieldId")), None)
            if field is not None:
                break
        else:
            raise _not_found(v.get("fieldId"))
        if field["dataType"] != "SINGLE_SELECT":
            # un campo che non è a scelta singola: un errore GraphQL senza `type` (testo supposto, mai visto)
            raise _GqlError(f"Field '{field['name']}' is not a single select field")
        field["options"] = _new_options(g, v.get("options"), keep=[o["id"] for o in field["options"]])
        valid = {o["id"] for o in field["options"]}
        for item in project["items"]:
            value = (item.get("values") or {}).get(field["id"])
            if value and value.get("singleSelectOptionId") not in valid:
                del item["values"][field["id"]]
        g.changed = True
        return {"projectV2Field": {"id": field["id"], "options": [dict(o) for o in field["options"]]}}
    out = {}
    g.root(out, "updateProjectV2Field", run)
    return out


def _g_link(g, v):
    def run():
        g.need_projects(True)
        project = g.project(v.get("projectId"))
        repo = _repository(g.data)
        # C4b S10: con il solo `project` il repo privato non si vede (`NOT_FOUND`; il messaggio è quello di S6,
        # supposto); con `project` e `repo` riesce, e ripetuto riesce di nuovo
        if v.get("repositoryId") != repo["id"] or g.hides_private():
            raise _not_found(v.get("repositoryId"))
        if repo["id"] not in project.setdefault("links", []):
            project["links"].append(repo["id"])
            g.changed = True
        return {"repository": {"id": repo["id"]}}
    out = {}
    g.root(out, "linkProjectV2ToRepository", run)
    return out


def _g_aliased(g, v):
    out = {}
    g.root(out, "first", lambda: _add_draft(g, v.get("projectId"), v.get("firstTitle"), None))
    g.root(out, "second", lambda: {"draftIssue": {"id": _update_draft(g, v.get("draftIssueId"),
                                                                       v.get("secondTitle"), None)["draftIssue"]["id"]}})
    return out


def _g_checks(g, v):
    def repository():
        g.need_repo(v.get("owner"), v.get("name"))
        repo = _repository(g.data)
        prs = [r for r in g.data.get("open_issues") or [] if r.get("pull_request") and r.get("state") == "open"]
        # S17: nullo senza CI (visto); la forma non nulla `{state: …}` e i suoi valori sono supposti (dalla pagina)
        rollup = repo.get("default_branch_rollup")
        return {"defaultBranchRef": {"name": repo["default_branch"],
                                     "target": {"oid": repo["oid"],
                                                "statusCheckRollup": {"state": rollup} if rollup else None}},
                "pullRequests": {"totalCount": len(prs)}}

    def node():
        g.need_projects(False)
        project = g.project(v.get("projectId"))
        field = next((f for f in project.get("fields") or [] if f["name"] == v.get("field")), None)
        nodes = []
        for item in project["items"]:
            row = None if item.get("draft") else _row_by_node(g.data, item.get("content"))
            value = (item.get("values") or {}).get(field["id"]) if field else None
            option = next((o for o in field["options"] if value and o["id"] == value.get("singleSelectOptionId")),
                          None) if field and field["dataType"] == "SINGLE_SELECT" else None
            nodes.append({"id": item["id"],
                          "content": {"number": row["number"], "state": row.get("state", "open").upper()}
                          if row else {},
                          "fieldValueByName": {"name": option["name"], "optionId": option["id"]} if option else None})
        out_field = None if field else _field_missing(g, v.get("field"))      # lo stesso `field(name:)` di S1
        if field and field["dataType"] == "SINGLE_SELECT":
            out_field = {"id": field["id"], "options": [dict(o) for o in field["options"]]}
        return {"public": project.get("public", False), "field": out_field, "items": {"nodes": nodes}}
    return repository, node


def _g_repo_checks(g, v):
    out = {}
    g.root(out, "repository", _g_checks(g, v)[0])
    return out


def _g_project_checks(g, v):
    out = {}
    g.root(out, "node", _g_checks(g, v)[1])
    return out


def _g_delete_project(g, v):
    def run():
        g.need_projects(True)
        project = g.project(v.get("projectId"))
        project["deleted"] = True
        g.changed = True
        return {"projectV2": {"id": project["id"]}}
    out = {}
    g.root(out, "deleteProjectV2", run)
    return out


def _g_field_options(g, v):
    def run():
        g.need_projects(False)
        project = g.project(v.get("projectId"))
        field = next((f for f in project.get("fields") or [] if f["name"] == v.get("name")), None)
        if field is None:
            return {"field": _field_missing(g, v.get("name"))}          # S1, come `FieldByName`
        if field["dataType"] != "SINGLE_SELECT":
            return {"field": {}}            # il frammento non si applica: un oggetto vuoto (regole di GraphQL)
        return {"field": {"id": field["id"], "options": [dict(o) for o in field["options"]]}}
    out = {}
    g.root(out, "node", run)
    return out


def _g_repo_card(g, v):
    def run():
        checks = _g_checks(g, v)[0]()       # `need_repo`, poi `defaultBranchRef` e `pullRequests` di `C4RepoChecks`
        opened, closed = _counts(g.data)    # S16: `issues(states:)` esclude le PR
        login = str(v.get("login") or "").lower()
        # `filterBy: {assignee:}`: le issue aperte con `login` tra gli assegnatari (mai visto da GitHub vero); che il
        # confronto non distingua le maiuscole è supposto
        assigned = sum(1 for r in g.data.get("open_issues") or [] if not r.get("pull_request")
                       and (r.get("state") or "open").lower() == "open"
                       and login in [str(a).lower() for a in r.get("assignees") or []])
        return {"id": _repository(g.data)["id"], "open": {"totalCount": opened}, "closed": {"totalCount": closed},
                "assigned": {"totalCount": assigned}, **checks}
    out = {}
    g.root(out, "repository", run)
    out["rateLimit"] = {"cost": 1}          # S16
    return out


def _board_content(g, item):
    """Il contenuto di un elemento per `BoardItems`: la bozza, l'issue con `subIssuesSummary` (le sotto-issue dei dati e
    quante sono chiuse; mai visto da GitHub vero), `{}` per una PR (il frammento `Issue` non si applica)."""
    if item.get("draft"):
        return _item_content(g, item)
    row = _row_by_node(g.data, item.get("content"))
    if row is None:
        return None
    if row.get("pull_request"):
        return {}
    children = [c for c in (_row_by_id(g.data, i) for i in row.get("sub_issues") or []) if c]
    return {"id": row["node_id"], "number": row["number"], "state": (row.get("state") or "open").upper(),
            "subIssuesSummary": {"total": len(children),
                                 "completed": sum(1 for c in children if (c.get("state") or "open") == "closed")}}


def _field_values(g, project, item):
    """`fieldValues(first: 30)` di un elemento (mai visto da GitHub vero): prima il campo incorporato `Title` (testo,
    dalla pagina ufficiale, supposto), per un'issue o una PR un `{}` per il repository e uno per gli assegnatari, poi
    i valori nell'ordine dei campi del Project; un valore di un tipo che il documento non chiede (data, iterazione) è
    un oggetto vuoto, come per GraphQL."""
    draft = item.get("draft")
    row = None if draft else _row_by_node(g.data, item.get("content"))
    title = draft["title"] if draft else (row or {}).get("title", "")
    out = [{"text": title, "field": {"name": "Title"}}]
    if row is not None:
        # i campi incorporati di un'issue o di una PR che il documento non chiede arrivano come `{}`, senza `field`:
        # il repository sempre, gli assegnatari se ci sono (supposto dalla pagina ufficiale, mai visto da GitHub vero)
        out.append({})
        if row.get("assignees"):
            out.append({})
    values = item.get("values") or {}
    for field in project.get("fields") or []:
        value = values.get(field["id"])
        if not value:
            continue
        key, val = next(iter(value.items()))
        named = {"field": {"name": field["name"]}}
        if key == "text":
            out.append({"text": val, **named})
        elif key == "number":
            out.append({"number": float(val), **named})     # `Float` di GitHub (dalla pagina): `2.0`, non `2`
        elif key == "singleSelectOptionId":
            option = next((o for o in field.get("options") or [] if o["id"] == val), None)
            if option is not None:
                out.append({"name": option["name"], "optionId": val, **named})
        else:
            out.append({})
    return out[:30]


def _g_board_items(g, v):
    """`BoardItems`. Non applica `hides_private` (C4b S6): con `private` scritto vero e il solo `project` il finto
    mostra il contenuto delle issue, GitHub vero no; con il token scelto (`project`, `repo`) non capita, e nessun
    test ci deve contare."""
    def run():
        g.need_projects(False)
        project = g.project(v.get("projectId"))
        nodes = [{"id": i["id"], "content": _board_content(g, i),
                  "fieldValues": {"nodes": _field_values(g, project, i)}} for i in project["items"]]
        return {"items": _connection(nodes, v.get("after"))}
    out = {}
    g.root(out, "node", run)
    return out


_GQL_HANDLERS = {
    "Viewer": _g_viewer, "FindProject": _g_find_project, "CreateProject": _g_create_project,
    "FieldByName": _g_field_by_name, "CreateField": _g_create_field, "AddItem": _g_add_item,
    "ProjectItems": _g_project_items, "AddDraft": _g_add_draft, "UpdateDraft": _g_update_draft,
    "SetField": _g_set_field, "RepoCounts": _g_repo_counts, "C4UpdateStatus": _g_update_status,
    "C4Link": _g_link, "C4Aliased": _g_aliased, "C4RepoChecks": _g_repo_checks,
    "C4ProjectChecks": _g_project_checks, "C4DeleteProject": _g_delete_project,
    # C4b: `SetOptions` e `LinkRepo` sono `C4UpdateStatus` e `C4Link` salvo il nome, con gli stessi gestori
    "FieldOptions": _g_field_options, "SetOptions": _g_update_status, "LinkRepo": _g_link,
    "RepoCard": _g_repo_card, "BoardItems": _g_board_items,
}


_VAR_DEF = re.compile(r"\$(\w+)\s*:\s*([\w\[\]!]+)")
_TEXT_TYPES = ("String", "ID")


def _variable_errors(query, variables):
    """Le variabili del documento che GitHub rifiuterebbe prima di eseguirlo: una obbligatoria (`!`) mancante o
    nulla, una `String`/`ID` che non è un testo. Per le regole di GraphQL la risposta ha `errors` e niente `data`;
    il testo del messaggio è supposto (non visto dalla sonda) e non ha `type`, quindi per `classify` è `transient`."""
    errors = []
    for name, kind in _VAR_DEF.findall(query.split("{", 1)[0]):
        value = variables.get(name)
        missing = kind.endswith("!") and value is None
        wrong = kind.rstrip("!") in _TEXT_TYPES and value is not None and not isinstance(value, str)
        if missing or wrong:
            errors.append({"message": f"Variable ${name} of type {kind} was provided invalid value",
                           "locations": [{"line": 1, "column": 1}]})
    return errors


def _gql_reply(argv, response):
    """La risposta GraphQL come la stampa gh: HTTP 200, il corpo; con `errors` il primo messaggio su stderr e
    uscita 1 (C4b S15: gh 2.46 esce con 1, il JSON su stdout, le intestazioni con `--include`; il testo di stderr
    non è stato registrato ed è supposto)."""
    text = json.dumps(response, separators=(",", ":"))
    if "--include" in argv:
        sys.stdout.write("HTTP/2.0 200 OK\nContent-Type: application/json; charset=utf-8\r\n\r\n" + text)
    else:
        print(text)
    if response.get("errors"):
        sys.stderr.write(f"gh: {response['errors'][0].get('message', '')}\n")
        return 1
    return 0


def _graphql(data, path_data, argv):
    """`gh api ... --input <file> graphql`: il documento dal nome dell'operazione, identico a uno noto (S20: il
    corpo `{query, variables}` in `--input` funziona con gh 2.46)."""
    infile = _flag(argv, "--input")
    if not infile:
        _fail("graphql vuole --input")
    with open(infile, encoding="utf-8") as f:
        body = json.load(f)
    query, variables = body.get("query"), body.get("variables") or {}
    m = _GQL_NAME.match(query or "")
    name = m.group(1) if m else None
    docs = _documents()
    if name not in docs or docs[name] != query or name not in _GQL_HANDLERS:
        _fail(f"documento GraphQL sconosciuto: {name}")
    canned = (data.get("graphql_errors") or {}).get(name)
    if canned:
        return _gql_reply(argv, {"data": None, "errors": canned})
    invalid = _variable_errors(query, variables)
    if invalid:
        return _gql_reply(argv, {"errors": invalid})
    g = _Gql(data, _auth(data))
    out = _GQL_HANDLERS[name](g, variables)
    if g.changed:
        _save(path_data, data)
    return _gql_reply(argv, {"data": out, **({"errors": g.errors} if g.errors else {})})


def _reply(argv, status, obj=None):
    """Una risposta REST riuscita con il suo codice (201, 204...), come `_ok`."""
    text = "" if obj is None else json.dumps(obj, separators=(",", ":"))
    if "--include" in argv:
        sys.stdout.write(f"HTTP/2.0 {status} {_REASONS.get(status, '')}\n"
                         "Content-Type: application/json; charset=utf-8\r\n\r\n" + text)
    elif text:
        print(text)
    return 0


def _rest_error(argv, status, message, errors=None):
    body = {"message": message, **({"errors": errors} if errors else {}), "status": str(status)}
    return _api_status({"status": status, "message": message, "body": body}, "--include" in argv)


def _rows(data):
    return data.setdefault("open_issues", [])


def _row(data, number):
    return next((r for r in _rows(data) if str(r.get("number")) == str(number)), None)


def _row_by_id(data, rid):
    return next((r for r in _rows(data) if r.get("id") == rid and rid is not None), None)


def _owner(data):
    """Il proprietario del repo: `repository.owner` se c'è, altrimenti il `viewer` dell'agente."""
    return (data.get("repository") or {}).get("owner") or _viewer(data)["login"]


def _issue_url(data, number):
    """L'URL API di un'issue, come `parent_issue_url` (il nome del repo è quello degli `url` dei dati, `flow`)."""
    return f"https://api.github.com/repos/{_owner(data)}/flow/issues/{number}"


def _rest_issue(data, r):
    """Una riga di `open_issues` come la REST: `parent_issue_url` dalla madre (il dato `parent`, scritto dal POST
    della sotto-issue) o `null`; `author_association` `OWNER` se l'autore è il proprietario del repo (i login senza
    maiuscole), `NONE` altrimenti (C5, decisione 11)."""
    login = (r.get("user") or {}).get("login", _viewer(data)["login"])
    out = {"id": r.get("id"), "node_id": r.get("node_id"), "number": r["number"], "title": r.get("title", ""),
           "body": r.get("body", ""), "state": (r.get("state") or "open").lower(),
           "state_reason": r.get("state_reason"), "user": {"login": login},
           "author_association": "OWNER" if login.lower() == str(_owner(data)).lower() else "NONE",
           "parent_issue_url": _issue_url(data, r["parent"]) if r.get("parent") else None,
           "assignees": [{"login": x} for x in r.get("assignees") or []]}
    if r.get("pull_request"):
        out["pull_request"] = r["pull_request"]
    return out


def _stores(data, number):
    """`(issue di issues, riga di open_issues)` del numero. Un numero dovrebbe stare in un solo deposito: in tutti e
    due le letture prendono `issues` e le `PATCH` cambiano `open_issues`, e le due divergono. Non si rifiuta perché
    test esistenti di `adopt` e `start` mettono la stessa issue nei due depositi."""
    return (data.get("issues") or {}).get(str(number)), _row(data, number)


def _raw_issue(data, number):
    """L'issue `number` dei dati: prima `issues` (le issue del gate e del flusso, come prima), poi `open_issues`
    (quelle create dalle operazioni). `None` se manca."""
    gate, row = _stores(data, number)
    return gate if gate is not None else row


def _issue_any(data, number):
    """L'issue `number` come la dà `GET …/issues/{n}`, prima da `issues`, poi da `open_issues`; `None` se manca.
    Un'issue di `issues` esce com'è nei dati (`author_association` lo dichiara lei), con `parent_issue_url` dal
    dato `parent`."""
    gate, row = _stores(data, number)
    if gate is None:
        return None if row is None else _rest_issue(data, row)
    out = {k: v for k, v in gate.items() if k != "parent"}
    out.setdefault("parent_issue_url", _issue_url(data, gate["parent"]) if gate.get("parent") else None)
    return out


def _new_row(data, **fields):
    number = max([r["number"] for r in _rows(data)] + [data.get("issue_base", 100)]) + 1
    seq = _seq(data)
    row = {"number": number, "id": 9000 + seq, "state": "open", "user": {"login": _viewer(data, _auth(data))["login"]},
           "assignees": [], **fields}
    _rows(data).append(row)
    return row


def _query_int(argv, name, default):
    m = re.search(rf"(?:^|&){name}=(\d+)", argv[-1].partition("?")[2])
    return int(m.group(1)) if m else default


def _page(values, argv):
    """La pagina `page` (1 se manca) di `per_page` elementi (30 se manca, al più 100), come GitHub."""
    size = min(_query_int(argv, "per_page", DEFAULT_PER_PAGE), MAX_PER_PAGE)
    number = max(_query_int(argv, "page", 1), 1)
    return values[(number - 1) * size:number * size]


def _r_issue_get(data, path, argv, v, body):
    issue = _issue_any(data, v["number"])         # le issue del gate prima, come prima
    if issue is None:
        _fail(f"issue {v['number']} assente dai dati")
    return _reply(argv, 200, issue)


def _r_parent(data, path, argv, v, body):
    """`GET …/issues/{n}/parent` (C5): 200 con l'issue madre, da `issues` o da `open_issues`; 404 se `n` non ha madre
    o non c'è (supposto: la pagina ufficiale dà solo un 404 generico)."""
    child = _raw_issue(data, v["number"])
    if child is None or not child.get("parent"):
        return _rest_error(argv, 404, "Not Found")
    mother = _issue_any(data, child["parent"])
    if mother is None:
        _fail(f"issue madre {child['parent']} assente dai dati")
    return _reply(argv, 200, mother)


def _r_issue_create(data, path, argv, v, body):
    if not body.get("title"):
        # il titolo è obbligatorio: 422 «Validation Failed», la forma degli errori di validazione REST, supposta
        # (non vista dalla sonda)
        return _rest_error(argv, 422, "Validation Failed",
                           [{"resource": "Issue", "code": "missing_field", "field": "title"}])
    row = _new_row(data, title=body["title"], body=body.get("body", ""), sub_issues=[], blocked_by=[])
    row["node_id"] = f"I_{row['id']}"
    row["url"] = f"https://github.com/prova/flow/issues/{row['number']}"
    if data.get("list_lag"):
        row["lag"] = int(data["list_lag"])      # S22: non compare subito in `issues_recent`
    _save(path, data)
    return _reply(argv, 201, _rest_issue(data, row))


def _r_issues_recent(data, path, argv, v, body):
    """`state=all&sort=created&direction=desc`: aperte e chiuse, PR comprese (come la REST), dalla più nuova (il
    numero cresce con la creazione). Una riga con `lag` non compare e il ritardo cala di una lettura (S22)."""
    shown, lagging = [], False
    for row in sorted(_rows(data), key=lambda r: r["number"], reverse=True):
        if row.get("lag"):
            row["lag"] -= 1
            lagging = True
            continue
        shown.append(row)
    if lagging:
        _save(path, data)
    return _reply(argv, 200, [_rest_issue(data, r) for r in _page(shown, argv)])


def _issue_or_404(data, argv, number):
    row = _row(data, number)
    if row is None:
        _rest_error(argv, 404, "Not Found")
    return row


def _r_sub_list(data, path, argv, v, body):
    row = _issue_or_404(data, argv, v["number"])
    if row is None:
        return 1
    children = [_rest_issue(data, c) for c in (_row_by_id(data, i) for i in row.get("sub_issues") or []) if c]
    return _reply(argv, 200, _page(children, argv))


def _r_sub_add(data, path, argv, v, body):
    row = _issue_or_404(data, argv, v["number"])
    if row is None:
        return 1
    child = _row_by_id(data, body.get("sub_issue_id"))
    if child is not None and child["id"] in (row.get("sub_issues") or []):
        return _rest_error(argv, 422, SUB_ISSUE_REPEATED)          # S11: il POST ripetuto
    if child is None or child is row or child.get("parent"):
        return _rest_error(argv, 422, "Validation Failed")         # non visto dalla sonda
    row.setdefault("sub_issues", []).append(child["id"])
    child["parent"] = row["number"]
    _save(path, data)
    return _reply(argv, 201, _rest_issue(data, row))


def _r_sub_remove(data, path, argv, v, body):
    row = _issue_or_404(data, argv, v["number"])
    if row is None:
        return 1
    child = _row_by_id(data, body.get("sub_issue_id"))
    if child is None or child["id"] not in (row.get("sub_issues") or []):
        return _rest_error(argv, 404, "Not Found")
    row["sub_issues"].remove(child["id"])
    child.pop("parent", None)
    _save(path, data)
    return _reply(argv, 200, _rest_issue(data, row))


def _r_blocked_list(data, path, argv, v, body):
    row = _issue_or_404(data, argv, v["number"])
    if row is None:
        return 1
    blocking = [_rest_issue(data, b) for b in (_row_by_id(data, i) for i in row.get("blocked_by") or []) if b]
    return _reply(argv, 200, _page(blocking, argv))


def _r_blocked_add(data, path, argv, v, body):
    row = _issue_or_404(data, argv, v["number"])
    if row is None:
        return 1
    other = _row_by_id(data, body.get("issue_id"))
    if other is not None and other["id"] in (row.get("blocked_by") or []):
        return _rest_error(argv, 422, BLOCKED_BY_REPEATED)         # S12: il POST ripetuto
    if other is None or other is row:
        return _rest_error(argv, 422, "Validation Failed")         # non visto dalla sonda
    row.setdefault("blocked_by", []).append(other["id"])
    _save(path, data)
    return _reply(argv, 201, _rest_issue(data, row))


def _r_blocked_remove(data, path, argv, v, body):
    row = _issue_or_404(data, argv, v["number"])
    if row is None:
        return 1
    if int(v["id"]) not in (row.get("blocked_by") or []):
        return _rest_error(argv, 404, "Not Found")
    row["blocked_by"].remove(int(v["id"]))
    _save(path, data)
    return _reply(argv, 200, _rest_issue(data, row))


def _r_assignees(data, path, argv, v, body, add):
    row = _issue_or_404(data, argv, v["number"])
    if row is None:
        return 1
    assignable = data.get("assignable") or [_viewer(data, _auth(data))["login"]]
    ignored = data.get("assign_ignored") or []
    current = row.setdefault("assignees", [])
    for login in body.get("assignees") or []:
        if add and login in assignable and login not in ignored and login not in current:
            current.append(login)          # aggiunge senza sostituire; chi non si può assegnare si ignora
        elif not add and login in current:
            current.remove(login)
    _save(path, data)
    return _reply(argv, 201 if add else 200, _rest_issue(data, row))    # S13: 201 con il login nella lista


def _r_comments_list(data, path, argv, v, body):
    target = _commented(data, v["number"])
    rows = [{**_rest_comment(c), "node_id": c.get("node_id")} for c in target["comments"]]
    return _reply(argv, 200, _page(rows, argv))


def _r_comment_create(data, path, argv, v, body):
    target = _commented(data, v["number"])
    ids = [c.get("id") or 0 for c in _all_comments(data)]
    cid = max(ids, default=1000) + 1
    comment = {"id": cid, "node_id": f"IC_{cid}", "author": {"login": _viewer(data, _auth(data))["login"]},
               "body": body.get("body", "")}
    target["comments"].append(comment)
    _save(path, data)
    return _reply(argv, 201, {**_rest_comment(comment), "node_id": comment["node_id"]})


def _r_set_state(data, path, argv, v, body, pull):
    """`PATCH issues/<n>` e `PATCH pulls/<n>`: titolo, corpo e stato, quelli che il corpo dà; per un'issue anche
    `state_reason` (C5, `issue_close`), che si conserva; uno sconosciuto dà 422, niente scritto."""
    row = _row(data, v["number"])
    if row is None or bool(row.get("pull_request")) != pull:
        return _rest_error(argv, 404, "Not Found")
    if not pull and "state_reason" in body and body["state_reason"] not in (*STATE_REASONS, None):
        return _rest_error(argv, 422, "Validation Failed",
                           [{"resource": "Issue", "code": "invalid", "field": "state_reason"}])
    for key in ("title", "body", "state", *(() if pull else ("state_reason",))):
        if key in body:
            row[key] = body[key]
    _save(path, data)
    return _reply(argv, 200, _rest_issue(data, row))


def _r_ref_create(data, path, argv, v, body):
    refs = data.setdefault("refs", {})
    branch = (body.get("ref") or "").removeprefix("refs/heads/")
    if not branch or branch in refs:
        return _rest_error(argv, 422, "Reference already exists")
    refs[branch] = body.get("sha")
    _save(path, data)
    return _reply(argv, 201, {"ref": body.get("ref"), "object": {"sha": body.get("sha")}})


def _r_ref_delete(data, path, argv, v, body):
    refs = data.setdefault("refs", {})
    if v["branch"] not in refs:
        return _rest_error(argv, 422, "Reference does not exist")
    del refs[v["branch"]]
    _save(path, data)
    return _reply(argv, 204)


def _r_file_put(data, path, argv, v, body):
    refs = data.setdefault("refs", {})
    if body.get("branch") not in refs:
        return _rest_error(argv, 404, "Not Found")
    sha = f"{_seq(data):040x}"
    refs[body["branch"]] = sha
    _save(path, data)
    return _reply(argv, 201, {"content": {"path": v["path"], "sha": sha}, "commit": {"sha": sha}})


def _r_pull_create(data, path, argv, v, body):
    if body.get("head") not in (data.get("refs") or {}):
        return _rest_error(argv, 422, "Validation Failed")
    row = _new_row(data, title=body.get("title", ""), body=body.get("body", ""), head=body.get("head"),
                   base=body.get("base"))
    row["node_id"] = f"PR_{row['id']}"
    row["pull_request"] = {"url": f"https://github.com/prova/flow/pull/{row['number']}"}
    _save(path, data)
    return _reply(argv, 201, {"id": row["id"], "node_id": row["node_id"], "number": row["number"], "state": "open",
                              "title": row["title"], "head": {"ref": row["head"]}, "base": {"ref": row["base"]}})


_C4_REST_HANDLERS = {
    "issue_get": _r_issue_get, "issue_create": _r_issue_create, "issues_recent": _r_issues_recent,
    "sub_issues_list": _r_sub_list, "sub_issue_add": _r_sub_add, "blocked_by_list": _r_blocked_list,
    "blocked_by_add": _r_blocked_add,
    "assignees_add": lambda *a: _r_assignees(*a, add=True),
    "assignees_remove": lambda *a: _r_assignees(*a, add=False),
    "comments_list": _r_comments_list, "comment_create": _r_comment_create,
}
# le forme della sola sonda (`PROBE_REST` di spikes/c4/queries.py, che qui non si importa: gli eval non hanno spikes/)
_C4_PROBE_ROUTES = (
    ("PATCH", re.compile(r"issues/(?P<number>\d+)"), lambda *a: _r_set_state(*a, pull=False)),
    ("DELETE", re.compile(r"issues/(?P<number>\d+)/sub_issue"), _r_sub_remove),
    ("DELETE", re.compile(r"issues/(?P<number>\d+)/dependencies/blocked_by/(?P<id>\d+)"), _r_blocked_remove),
    ("POST", re.compile(r"git/refs"), _r_ref_create),
    ("DELETE", re.compile(r"git/refs/heads/(?P<branch>[^?]+)"), _r_ref_delete),
    ("PUT", re.compile(r"contents/(?P<path>[^?]+)"), _r_file_put),
    ("POST", re.compile(r"pulls"), _r_pull_create),
    ("PATCH", re.compile(r"pulls/(?P<number>\d+)"), lambda *a: _r_set_state(*a, pull=True)),
)
# le forme di C5 che `ghqueries.REST` non ha: la madre di una sotto-issue, letta dal gate (Task 9)
_C5_ROUTES = (
    ("GET", re.compile(r"issues/(?P<number>\d+)/parent"), _r_parent),
)


def _template_re(template):
    pattern = ""
    for literal, hole in re.findall(r"([^{]*)(?:\{(\w+)\})?", template):
        hole_re = r"\d+" if hole in ("number", "page", "id") else r"[^/?&]+"
        pattern += re.escape(literal) + (f"(?P<{hole}>{hole_re})" if hole else "")
    return re.compile(pattern)


def _c4_rest(data, path_data, argv):
    """Le chiamate REST nella forma di `ghcli` (`--include`, corpo solo in `--input`) sui modelli di
    `ghqueries.REST` e sulle forme della sonda; `None` per tutto il resto (le forme del gate restano com'erano)."""
    if "--include" not in argv or any(a in ("-f", "-F", "--jq", "-q", "--paginate") for a in argv):
        return None
    m = re.fullmatch(r"repos/[^/]+/[^/]+/(.+)", argv[-1])
    if m is None:
        return None
    method = _method(argv) or "GET"
    routes = [(meth, _template_re(t[len("repos/{owner}/{name}/"):]), _C4_REST_HANDLERS[name])
              for name, (meth, t) in _ghqueries().REST.items() if name in _C4_REST_HANDLERS]
    for meth, rx, handler in (*routes, *_C4_PROBE_ROUTES, *_C5_ROUTES):
        hit = rx.fullmatch(m.group(1))
        if meth == method and hit:
            private = (data.get("repository") or {}).get("private", True)
            if "repo" not in _scopes(data, _auth(data)) and (private or method != "GET"):
                # senza `repo` (il token delle bacheche) GitHub nasconde un repo privato con un 404 (decisione 8);
                # in uno pubblico la scrittura con un 404 è supposta (non vista); con `repo` riesce (S21: il token
                # della sonda)
                return _rest_error(argv, 404, "Not Found")
            body = {}
            if _flag(argv, "--input"):
                with open(_flag(argv, "--input"), encoding="utf-8") as f:
                    body = json.load(f)
            return handler(data, path_data, argv, hit.groupdict(), body)
    return None


def _flow_sub_issues(data, argv):
    """La lista delle sotto-issue del flusso (Task 10): `api --paginate repos/{owner}/{repo}/issues/<n>/sub_issues?
    per_page=100 --jq SUB_ISSUES_JQ`, una riga JSON per sotto-issue con la forma che il filtro produce (il filtro
    non si valuta, come per le PR); senza `--paginate` solo la prima pagina, come GitHub. Le madri e le figlie
    stanno in `open_issues`; una madre che non c'è dà 404. `None` per un'altra forma. I guasti per questa forma sono
    `api_status` (chiave: il percorso) e `network_down`: le chiavi di `api_flaky`, `api_rate_limit` e `api_500_after`
    si fanno con `argv[-1]`, che qui è il filtro, e con il percorso sono ignorate."""
    m = next((m for a in argv[1:] if (m := _SUB_ISSUES_FLOW.match(a))), None)     # il percorso sta prima di --jq
    if m is None:
        return None
    if _flag(argv, "--jq") != SUB_ISSUES_JQ:
        _fail(f"api --paginate sub_issues vuole --jq '{SUB_ISSUES_JQ}'")
    row = _row(data, m.group(1))
    if row is None:
        if m.group(1) in (data.get("issues") or {}):
            _fail(f"le sotto-issue di {m.group(1)} si leggono solo da open_issues")
        return _rest_error(argv, 404, "Not Found")
    children = [c for c in (_row_by_id(data, i) for i in row.get("sub_issues") or []) if c]
    for child in children if "--paginate" in argv else children[:MAX_PER_PAGE]:     # senza: la prima pagina
        issue = _rest_issue(data, child)
        print(json.dumps({"number": issue["number"], "state": issue["state"], "body": issue["body"],
                          "author": issue["user"]["login"]}, separators=(",", ":")))
    return 0


def _fail(msg):
    sys.stderr.write(f"fakegh: {msg}\n")
    sys.exit(1)


def _inputs(argv):
    """Il contenuto dei file `--input` della chiamata (per il registro)."""
    out = []
    for i, a in enumerate(argv[:-1]):
        if a == "--input":
            try:
                with open(argv[i + 1], encoding="utf-8") as f:
                    out.append(f.read())
            except OSError:
                pass
    return out


def _rate_limited(argv, entry):
    """`api_rate_limit`: la risposta di un limite, niente eseguito. Dalle pagine sui limiti (la sonda non ne ha
    visti): REST 403 o 429 con `retry-after` o `x-ratelimit-remaining: 0`, GraphQL HTTP 200 con un errore e
    `x-ratelimit-remaining: 0`; le intestazioni sono quelle date dal dato. Il messaggio è supposto, salvo `message`
    (per il limite secondario va dato: per `classify` conta che lo nomini)."""
    status = int(entry.get("status", 403))
    message = entry.get("message", "API rate limit exceeded")
    headers = "".join(f"{name}: {entry[key]}\r\n" for key, name in (
        ("retry_after", "Retry-After"), ("remaining", "X-Ratelimit-Remaining"), ("reset", "X-Ratelimit-Reset"))
        if key in entry)
    body = {"errors": [{"message": message}]} if status == 200 else {"message": message, "status": str(status)}
    text = json.dumps(body, separators=(",", ":"))
    if "--include" in argv:
        sys.stdout.write(f"HTTP/2.0 {status} {_REASONS.get(status, '')}\n"
                         "Content-Type: application/json; charset=utf-8\r\n" + headers + "\r\n" + text)
    else:
        sys.stdout.write(text)
    sys.stderr.write(f"gh: {message}\n" if status == 200 else f"gh: {message} (HTTP {status})\n")
    return 1


def _after_write_500(data, path, argv, key):
    """`api_500_after`: la chiamata si esegue (la scrittura è applicata e salvata), poi gh esce 1 senza stdout con lo
    stderr di un 500 a corpo vuoto (`EMPTY_500`). Una risposta d'errore della chiamata resta quella e non consuma il
    guasto: GitHub avrebbe rifiutato, non applicato."""
    real, sys.stdout = sys.stdout, io.StringIO()
    try:
        code = _answer(data, path, argv)
        out = sys.stdout.getvalue()
    finally:
        sys.stdout = real
    if code != 0:
        sys.stdout.write(out)
        return code
    data["api_500_after"][key] -= 1
    _save(path, data)
    sys.stderr.write(EMPTY_500)
    return 1


def _answer(data, path, argv):
    """La risposta di `gh api` dai dati (dopo i guasti)."""
    entry = next((e for a in argv[1:] if (e := (data.get("api_status") or {}).get(a))), None)
    if entry is not None:
        return _api_status(entry, "--include" in argv)
    if argv[-1] == "rate_limit":
        return _rate_limit(data, argv)
    if argv[-1] == "graphql":
        return _graphql(data, path, argv)
    done = _c4_rest(data, path, argv)
    if done is None:
        done = _flow_sub_issues(data, argv)
    if done is not None:
        return done
    if _method(argv) in ("POST", "PATCH", "PUT"):
        done = _api_write(data, path, argv)
        if done is not None:
            return done
    else:
        done = _api_list(data, argv)
        if done is not None:
            return done
    m = _CHECK_RUNS.match(argv[-1])
    if m:
        return _check_runs(data, argv, m.group(1))
    m = _PR_COMMENTS.match(argv[-1])
    if m:
        pr = next((p for p in data.get("prs") or [] if str(p.get("number")) == m.group(1)),
                  None)
        if pr is None:
            _fail(f"pull request {m.group(1)} assente dai dati")
        for c in pr.get("comments") or []:
            print(json.dumps(_rest_comment(c), separators=(",", ":")))
        return 0
    m = _COMMITS_STATUS.match(argv[1])
    if m:
        status = (data.get("statuses") or {}).get(m.group(1))
        if status is None:
            _fail(f"stati del commit {m.group(1)} assenti dai dati")
        print(json.dumps(status))
        return 0
    m = _PULL_ONE.match(argv[-1])
    if m:
        pull = (data.get("pulls") or {}).get(m.group(1))
        if pull is None:
            _fail(f"pulls/{m.group(1)} assente dai dati (HTTP 404)")
        return _ok(argv, pull)
    m = _ISSUE_REST.match(argv[-1])
    if m:
        issue = _issue_any(data, m.group(1))     # anche le issue create dalle operazioni (C5, Task 10)
        if issue is None:
            _fail(f"issue {m.group(1)} assente dai dati")
        return _ok(argv, issue)
    _fail(f"chiamata non prevista: {' '.join(argv)}")


def main(argv):
    path = os.environ.get("TOLLGATE_FAKEGH_DATA")
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, TypeError, ValueError):
        data = {}
    log = os.environ.get("TOLLGATE_FAKEGH_LOG")
    if log:
        entry = {"argv": argv, "cwd": os.getcwd(), "auth": _auth(data)}
        inputs = _inputs(argv)
        if inputs:
            entry["inputs"] = inputs
        with open(log, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    if argv[:2] == ["auth", "status"]:
        if data.get("auth", True):
            sys.stdout.write("Logged in to github.com\n")
            if "agent_scopes" in data:
                scopes = [s.strip() for s in data["agent_scopes"].split(",") if s.strip()]
                sys.stdout.write("  - Token scopes: " + ", ".join(f"'{s}'" for s in scopes) + "\n")
            return 0
        _fail("You are not logged into any GitHub hosts")
    if argv[:2] == ["issue", "view"] and len(argv) > 2:
        issue = (data.get("issues") or {}).get(argv[2].lstrip("#"))
        if issue is None:
            _fail(f"issue {argv[2]} assente dai dati")
        print(json.dumps(_fields(issue, argv[3:])))
        return 0
    if argv[:2] == ["issue", "list"]:
        if "issue_list" not in data:
            _fail("issue_list assente dai dati")
        print(json.dumps([_fields(i, argv[2:]) for i in data["issue_list"]]))
        return 0
    if argv[:2] in (["pr", "list"], ["pr", "create"], ["pr", "edit"], ["pr", "view"]) \
            and " ".join(argv[:2]) in (data.get("fail") or []):
        _fail(f"{' '.join(argv[:2])}: guasto simulato")
    if argv[:2] == ["pr", "list"]:
        if "prs" not in data:
            _fail("prs assente dai dati")
        head = _flag(argv[2:], "--head")
        _pr_fields({}, argv[2:])        # i nomi dei campi si controllano anche senza PR
        want = (_flag(argv[2:], "--state") or "open").upper()
        limit = int(_flag(argv[2:], "--limit") or DEFAULT_LIMIT)
        prs = [p for p in data["prs"] if (head is None or p.get("headRefName") == head)
               and want in ("ALL", p.get("state", "OPEN"))]
        print(json.dumps([_pr_fields(p, argv[2:]) for p in prs[:limit]]))
        return 0
    if argv[:2] == ["pr", "view"] and len(argv) > 2:
        _pr_fields({}, argv[3:])
        pr = next((p for p in data.get("prs") or [] if str(p.get("number")) == argv[2]), None)
        if pr is None:
            _fail(f"pull request {argv[2]} assente dai dati")
        print(json.dumps(_pr_fields(pr, argv[3:])))
        return 0
    if argv[:2] == ["pr", "create"]:
        head, base = _flag(argv[2:], "--head"), _flag(argv[2:], "--base")
        title, body_file = _flag(argv[2:], "--title"), _flag(argv[2:], "--body-file")
        if not (head and base and title and body_file):
            _fail("pr create vuole --head, --base, --title e --body-file")
        try:
            with open(body_file, encoding="utf-8") as f:
                body = f.read()
        except OSError as e:
            _fail(f"corpo non leggibile: {e}")
        prs = data.setdefault("prs", [])
        number = max((p.get("number", 0) for p in prs), default=0) + 1
        url = f"https://github.com/prova/flow/pull/{number}"
        prs.append({"number": number, "headRefName": head, "baseRefName": base, "title": title,
                    "state": "OPEN", "url": url, "mergedAt": None, "body": body, "comments": []})
        _save(path, data)
        print(url)
        return 0
    if argv[:2] == ["pr", "edit"] and len(argv) > 2:
        body_file = _flag(argv[3:], "--body-file")
        pr = next((p for p in data.get("prs") or [] if str(p.get("number")) == argv[2]), None)
        if pr is None or not body_file:
            _fail(f"pull request {argv[2]} assente dai dati o senza --body-file")
        try:
            with open(body_file, encoding="utf-8") as f:
                pr["body"] = f.read()
        except OSError as e:
            _fail(f"corpo non leggibile: {e}")
        _save(path, data)
        return 0
    if argv[:2] == ["api", "--paginate"] and len(argv) > 2 and _PULLS.match(argv[2]):
        if _flag(argv, "--jq") is None or "prs" not in data:
            _fail("api --paginate pulls vuole --jq e prs nei dati")
        for p in data["prs"]:
            out = {k: p.get(k) for k in PULLS_FIELDS}
            if p.get("mergedAt"):       # il jq normalizza: unita = MERGED, il resto maiuscolo
                out["state"] = "MERGED"
            out["state"] = (out["state"] or "").upper()
            print(json.dumps(out, separators=(",", ":")))
        return 0
    if argv[:1] == ["api"] and len(argv) > 1:
        if data.get("sleep_s"):
            time.sleep(float(data["sleep_s"]))      # i test lenti (Task 9): dorme, poi risponde
        if data.get("network_down"):
            sys.stderr.write(NETWORK_DOWN)
            return 1
        keys = _fault_keys(argv)
        flakes = data.get("api_flaky") or {}
        flaky = next((flakes[k] for k in (*keys, argv[-1].split("?", 1)[0]) if flakes.get(k)), None)
        if flaky:
            sys.stderr.write(flaky.pop(0) + "\n")
            _save(path, data)
            return 1
        # i guasti nuovi stanno dopo `api_flaky`, che resta «prima della scrittura»
        _, limit = _fault(data, "api_rate_limit", keys)
        if limit is not None:
            return _rate_limited(argv, limit)
        key, count = _fault(data, "api_500_after", keys)
        if count:
            return _after_write_500(data, path, argv, key)
        return _answer(data, path, argv)
    _fail(f"chiamata non prevista: {' '.join(argv)}")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
