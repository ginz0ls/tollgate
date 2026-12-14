"""Il produttore delle fette (C5, decisioni 4-8, 14-16, 18, 19, 21): il piano a fette in `meta` e le sue voci in coda.

Il piano del lavoro madre sta in `meta` sotto `PLAN_PREFIX` + id del lavoro; un lavoro partito come fetta, o adottato
come fetta, sotto `OF_PREFIX` + id (decisione 4, senza migrazione). Li scrive solo questo modulo. Chi scrive
(`plan_slices`, `advance`, `pending_cards`, `mark_cards`, `record_slice_of`) dà un `db.DbError` con il nome della
chiave se il valore è illeggibile; chi legge soltanto (`pr_target`, `first_issue`, `slice_info`) non solleva mai per
un valore illeggibile, così `open-pr`, la fotografia e il giro delle schede non si rompono.

`plan_slices` mette in coda una sotto-issue per fetta (tipo `issue`, `slot` = `fetta <k>`) e scrive il piano in una
sola transazione (decisione 21); `advance` mette in coda, appena i numeri ci sono, i collegamenti (`sub_issue`) e le
dipendenze (`blocked_by`), dallo stato locale e senza rete (decisione 6), e dopo il merge di una fetta la chiusura
della madre (`parent_close`, decisione 8). Il titolo di una fetta è testo della spec, non fidato: va solo nel campo
`title` del payload, che passa dal filtro di `submit`; il corpo è testo fisso con soli numeri. Questo modulo non
importa `ghops`, `ghcli` né `boards` (è `boards` che chiama `slicing`)."""
from __future__ import annotations

import json
from dataclasses import dataclass

from tollgate_analysis import outbound
from tollgate_analysis.specdoc import MAX_SLICES, SliceEntry, slice_deps

from . import boardtoken, ghqueue
from .db import DbError, load_json, tx

PLAN_PREFIX = "slice_plan:"
OF_PREFIX = "slice_of:"
PLAN_VERSION = 1
# Le chiavi del piano (decisione 4): tutte obbligatorie, le scrive solo `_encode`.
_PLAN_KEYS = ("v", "repo_key", "mother", "spec", "n", "deps", "fallback", "issues", "failed", "linked", "blocked",
              "cards", "close_sent", "complete")
_OF_KEYS = ("v", "mother", "k", "n", "deps", "close_sent")
_INT_LISTS = ("fallback", "failed", "linked", "cards")


@dataclass(frozen=True)
class PlanResult:
    """`off`, `queued` o `not_mother` (decisione 16); `queued` le voci nuove in coda; `removed` le fette oltre il
    nuovo n, con la sotto-issue se nota (decisione 14); `fallback` le fette con il titolo di ripiego."""
    outcome: str
    queued: int
    removed: tuple[tuple[int, int | None], ...]
    fallback: tuple[int, ...]


@dataclass(frozen=True)
class SliceTarget:
    """Il bersaglio della PR (decisione 7). `issue` è l'issue della riga `Closes`: la sotto-issue S1 solo con la
    fetta 1 `ready`, l'issue del lavoro negli altri casi. `state` è `ready`, `pending` o `fallback`; i `None` solo per
    un piano illeggibile."""
    issue: int | None
    parent: int | None
    k: int | None
    n: int | None
    state: str


_OFF = PlanResult("off", 0, (), ())


class _Off(Exception):
    """La coda ha detto `off` (o `skipped` senza problemi) dentro la transazione: niente in coda, niente in `meta`."""


def _whole(value, low: int = 1) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= low


def queue_on(conn, state, cfg, repo_key: str) -> bool:
    """La coda accetta le fette di questo repo: token presente e `[board] enabled` (come `ghqueue.submit`), repo di
    github.com e non segnato come di un altro account (`ghqueue.foreign`, D15)."""
    return boardtoken.status(state)[0] == "present" and bool(cfg.get("board.enabled")) \
        and outbound.repo_slug(repo_key) is not None and repo_key not in ghqueue.foreign(conn)


# --- lettura e scrittura in `meta` -------------------------------------------------------------------------------

def _raw(conn, key: str) -> str | None:
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return None if row is None else row["value"]


def _bad(key: str, why: str) -> DbError:
    return DbError(f"il campo meta.{key} del DB {why}")


def _ints(value, key: str, what: str, low: int = 1) -> list[int]:
    if not isinstance(value, list) or not all(_whole(v, low) for v in value):
        raise _bad(key, f"ha {what} che non è un elenco di numeri")
    return value


def _slice_number(text) -> int | None:
    """Un numero di fetta scritto come testo: cifre ASCII, al più tre (le fette sono al più `MAX_SLICES`), ≥ 1. Una
    forma più larga (`²`, migliaia di cifre) farebbe sollevare `int()` con un `ValueError`."""
    if not (isinstance(text, str) and text.isascii() and text.isdecimal() and len(text) <= 3):
        return None
    number = int(text)
    return number if number >= 1 else None


def _int_map(value, key: str, what: str) -> dict[int, object]:
    """Un oggetto con numeri di fetta per chiavi, con le chiavi intere."""
    if not isinstance(value, dict):
        raise _bad(key, f"ha {what} che non è un oggetto")
    out = {}
    for text, inner in value.items():
        number = _slice_number(text)
        if number is None:
            raise _bad(key, f"ha {what} senza numeri di fetta per chiavi")
        out[number] = inner
    return out


def _decode_plan(raw: str, key: str) -> dict:
    """Il piano letto da `meta`, con le chiavi intere: `deps` {k: tuple}, `issues` {k: S}, gli elenchi come
    insiemi, `blocked` come coppie (k, j). Una forma diversa dalla decisione 4 è un `DbError` con il nome della
    chiave."""
    value = load_json(raw, f"meta.{key}", dict)
    missing = [name for name in _PLAN_KEYS if name not in value]
    if missing:
        raise _bad(key, f"non ha i campi {', '.join(missing)}")
    if value["v"] != PLAN_VERSION:
        raise _bad(key, "ha una versione sconosciuta")
    if not _whole(value["n"]) or not _whole(value["mother"]) or not isinstance(value["repo_key"], str):
        raise _bad(key, "ha n, madre o repo non validi")
    if value["spec"] is not None and not isinstance(value["spec"], str):
        raise _bad(key, "ha un percorso della spec che non è testo")
    if not isinstance(value["close_sent"], bool) or not isinstance(value["complete"], bool):
        raise _bad(key, "ha close_sent o complete non booleani")
    deps = {k: tuple(_ints(v, key, "una dipendenza")) for k, v in _int_map(value["deps"], key, "deps").items()}
    issues = _int_map(value["issues"], key, "issues")
    if not all(_whole(v) for v in issues.values()):
        raise _bad(key, "ha una sotto-issue che non è un numero")
    if not isinstance(value["blocked"], list) or not all(isinstance(p, str) for p in value["blocked"]):
        raise _bad(key, "ha blocked che non è un elenco di coppie")
    blocked = set()
    for pair in value["blocked"]:
        k, sep, j = pair.partition(":")
        k, j = _slice_number(k), _slice_number(j)
        if not sep or k is None or j is None:
            raise _bad(key, "ha una coppia di blocked che non è «k:j»")
        blocked.add((k, j))
    out = {"v": PLAN_VERSION, "repo_key": value["repo_key"], "mother": value["mother"], "spec": value["spec"],
           "n": value["n"], "deps": deps, "issues": issues, "blocked": blocked, "close_sent": value["close_sent"],
           "complete": value["complete"]}
    for name in _INT_LISTS:
        out[name] = set(_ints(value[name], key, name))
    return out


def _encode_plan(plan: dict) -> dict:
    """La forma della decisione 4: chiavi di `deps` e `issues` come testo, elenchi ordinati."""
    out = {"v": PLAN_VERSION, "repo_key": plan["repo_key"], "mother": plan["mother"], "spec": plan["spec"],
           "n": plan["n"], "deps": {str(k): sorted(plan["deps"][k]) for k in sorted(plan["deps"])},
           "issues": {str(k): plan["issues"][k] for k in sorted(plan["issues"])},
           "blocked": [f"{k}:{j}" for k, j in sorted(plan["blocked"])], "close_sent": plan["close_sent"],
           "complete": plan["complete"]}
    for name in _INT_LISTS:
        out[name] = sorted(plan[name])
    return {name: out[name] for name in _PLAN_KEYS}


def _dump(value: dict) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _put(conn, key: str, value: dict) -> None:
    with tx(conn):
        conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (key, _dump(value)))


def _load_plan(conn, work: int) -> dict | None:
    """Il piano del lavoro per chi scrive: `None` senza, `DbError` se illeggibile."""
    key = f"{PLAN_PREFIX}{work}"
    raw = _raw(conn, key)
    return None if raw is None else _decode_plan(raw, key)


def _read_plan(conn, work: int) -> tuple[bool, dict | None]:
    """Per chi legge soltanto: (c'è la chiave, piano o `None` se illeggibile). Mai un errore."""
    key = f"{PLAN_PREFIX}{work}"
    raw = _raw(conn, key)
    if raw is None:
        return False, None
    try:
        return True, _decode_plan(raw, key)
    except (DbError, ValueError):     # per sicurezza: chi legge soltanto non solleva mai (decisione 4)
        return True, None


def _decode_of(raw: str, key: str) -> dict:
    value = load_json(raw, f"meta.{key}", dict)
    missing = [name for name in _OF_KEYS if name not in value]
    if missing:
        raise _bad(key, f"non ha i campi {', '.join(missing)}")
    if value["v"] != PLAN_VERSION:
        raise _bad(key, "ha una versione sconosciuta")
    try:
        _check_of(value["mother"], value["k"], value["n"])
    except ValueError:
        raise _bad(key, "ha madre, fetta o n non validi") from None
    _ints(value["deps"], key, "deps")
    if not isinstance(value["close_sent"], bool):
        raise _bad(key, "ha close_sent non booleano")
    return value


def _read_of(conn, work: int) -> tuple[bool, dict | None]:
    key = f"{OF_PREFIX}{work}"
    raw = _raw(conn, key)
    if raw is None:
        return False, None
    try:
        return True, _decode_of(raw, key)
    except (DbError, ValueError):
        return True, None


def _check_of(mother, k, n) -> None:
    """Madre e fetta tutte e due note o tutte e due nulle (decisione 11); con la madre nota anche `n` (la fetta si
    riconosce dalla riga `fetta k/n`); `n` nullo o un intero ≥ k."""
    if (mother is None) != (k is None):
        raise ValueError("madre e fetta vanno date insieme")
    if mother is not None and n is None:
        raise ValueError("con la madre nota serve anche n")
    if mother is not None and not (_whole(mother) and _whole(k)):
        raise ValueError("madre e fetta sono numeri interi positivi")
    if n is not None and not _whole(n):
        raise ValueError("n è nullo o un intero positivo")
    if k is not None and n is not None and k > n:
        raise ValueError("la fetta è oltre n")


# --- le voci -----------------------------------------------------------------------------------------------------

def _issue_key(repo_key: str, mother: int, k: int) -> str:
    return ghqueue.item_key("issue", repo_key, mother, outbound.normalize("issue", {"slot": f"fetta {k}"}))


def _number(result) -> int | None:
    number = result.get("number") if isinstance(result, dict) else None
    return number if _whole(number) else None


def _title(title: str, k: int, n: int) -> str:
    """`<titolo> (fetta k/n)`, al più `outbound.TITLE_MAX` caratteri: si accorcia il titolo della fetta."""
    suffix = f" (fetta {k}/{n})"
    return title[:outbound.TITLE_MAX - len(suffix)] + suffix


def _issue_payload(title: str, k: int, n: int, mother: int) -> dict:
    # Il corpo è testo fisso con soli numeri: il titolo della spec non ci entra mai (decisione 5). La riga
    # «tollgate: fetta k/n di #N» riconosce la fetta (decisione 11); il marcatore lo aggiunge `ghops.create_issue`.
    return {"title": title, "body": f"Fetta {k} di {n} del lavoro #{mother}.\n\ntollgate: fetta {k}/{n} di #{mother}",
            "slot": f"fetta {k}"}


def _accepted(result) -> bool:
    return result.outcome in ("queued", "kept", "replaced")


def plan_slices(conn, state, cfg, work_row, *, spec_path: str, entries: list[SliceEntry], now,
                session=None) -> PlanResult:
    """Le sotto-issue delle fette del lavoro madre (decisioni 5, 14, 16, 21). In quest'ordine: `off` con la coda
    spenta (`queue_on`); `off` con meno di due voci e nessun piano; `not_mother` per un lavoro con `slice_of:`.
    Altrimenti, in una sola transazione, una voce `issue` per ogni fetta da 1 a n che non ha già la sua sotto-issue o
    la sua voce, e il piano in `meta`, unito con quello già scritto: le fette note tengono la loro sotto-issue, le
    dipendenze nuove si aggiungono, le fette oltre il nuovo n sono `removed`. Un titolo che il filtro rifiuta si
    rimanda subito con `Fetta k di n` (la fetta entra in `fallback`, e una nuova approvazione usa direttamente il
    ripiego). Una `submit` che dice `off`, o `skipped` senza problemi, annulla tutto: `off`. Un errore annulla tutto
    e sale. Il chiamante non deve avere una transazione aperta: `db.tx` vi si unirebbe senza un punto di ripristino e
    «o tutto o niente» non varrebbe più; con `conn.in_transaction` vero è un `ValueError`."""
    if conn.in_transaction:
        raise ValueError("plan_slices va chiamata fuori da una transazione aperta")
    work, mother, repo_key = work_row["id"], work_row["issue"], work_row["repo_key"]
    if not queue_on(conn, state, cfg, repo_key):
        return _OFF
    old = _load_plan(conn, work)
    if len(entries) < 2 and old is None:
        return _OFF
    if _raw(conn, f"{OF_PREFIX}{work}") is not None:
        return PlanResult("not_mother", 0, (), ())
    n = max(1, len(entries))
    titles = {e.k: e.title for e in entries}
    new_deps = slice_deps(entries) if entries else {1: ()}
    plan = old or {"v": PLAN_VERSION, "repo_key": repo_key, "mother": mother, "spec": spec_path, "n": n,
                   "deps": {}, "issues": {}, "blocked": set(), "close_sent": False, "complete": False,
                   **{name: set() for name in _INT_LISTS}}
    old_n = plan["n"]
    removed = []
    for k in range(n + 1, old_n + 1):
        number = plan["issues"].get(k)
        if number is None:
            number = _number(ghqueue.result(conn, _issue_key(repo_key, mother, k)))
        removed.append((k, number))
    plan.update(repo_key=repo_key, mother=mother, spec=spec_path, n=n, complete=False)
    plan["deps"] = {k: tuple(sorted(set(plan["deps"].get(k, ())) | set(new_deps.get(k, ())))) for k in range(1, n + 1)}
    plan["failed"] = {k for k in plan["failed"] if k <= n}
    queued = 0
    try:
        with tx(conn):
            for k in range(1, n + 1):
                key = _issue_key(repo_key, mother, k)
                if k in plan["issues"] or ghqueue.peek(conn, key) is not None:
                    continue
                fallback = f"Fetta {k} di {n}"
                own = titles.get(k)
                use_fallback = own is None or k in plan["fallback"]
                title = fallback if use_fallback else _title(own, k, n)
                result = ghqueue.submit(conn, state, cfg, "issue", repo_key, mother,
                                        _issue_payload(title, k, n, mother), work=work, now=now, session=session)
                if result.outcome == "skipped" and result.problems and not use_fallback:
                    plan["fallback"].add(k)
                    result = ghqueue.submit(conn, state, cfg, "issue", repo_key, mother,
                                            _issue_payload(fallback, k, n, mother), work=work, now=now,
                                            session=session)
                if result.outcome == "off" or (result.outcome == "skipped" and not result.problems):
                    raise _Off()
                if result.outcome == "skipped":
                    plan["failed"].add(k)       # anche il ripiego rifiutato: nessuna voce, la fetta resta da fare
                    continue
                plan["failed"].discard(k)
                queued += result.outcome == "queued"
            _put(conn, f"{PLAN_PREFIX}{work}", _encode_plan(plan))
    except _Off:
        return _OFF
    # Le fette senza voce (anche il ripiego rifiutato) non hanno un titolo di ripiego da dire: stanno in `failed`.
    shown = sorted(k for k in plan["fallback"] if k <= n and k not in plan["failed"])
    return PlanResult("queued", queued, tuple(removed), tuple(shown))


def _plans(conn, repo_key: str) -> list:
    """(lavoro, chiave, valore) dei piani dei lavori del repo, in ordine di lavoro. Solo `SELECT`."""
    return conn.execute("SELECT w.id AS work, m.key AS key, m.value AS value FROM work_items AS w "
                        "JOIN meta AS m ON m.key = ? || w.id WHERE w.repo_key = ? ORDER BY w.id",
                        (PLAN_PREFIX, repo_key)).fetchall()


def _pairs(plan: dict) -> set[tuple[int, int]]:
    """Le coppie (k, j) con la voce `blocked_by` da scrivere: la fetta 1 implicita no (decisione 6)."""
    return {(k, j) for k, deps in plan["deps"].items() if k <= plan["n"] for j in deps if j > 1}


def _complete(plan: dict) -> bool:
    every = set(range(1, plan["n"] + 1))
    return every <= set(plan["issues"]) and not plan["failed"] and every <= plan["linked"] \
        and _pairs(plan) <= plan["blocked"]


def advance(conn, state, cfg, repo_key: str, *, now, session=None) -> int:
    """Le voci messe in coda per i piani non `complete` del repo (decisione 6): i numeri delle sotto-issue create
    (`issues`), le fette la cui voce è finita senza numero (`failed`, rilette finché il piano non è completo), il
    collegamento `sub_issue` (N, Sk) appena Sk è noto (`linked`), la dipendenza `blocked_by` (Sk, Sj) appena Sk e Sj
    sono noti, con j > 1 (`blocked`). Poi, per ogni lavoro del repo chiuso con un merge, anche con il piano
    `complete`, la chiusura della madre (`parent_close`, decisione 8, `_close_parent`). Con la coda spenta esce con 0 e
    non segna niente (né `close_sent`). `meta` si scrive solo quando qualcosa cambia, e ogni piano si rilegge dentro
    la sua transazione: una riapprovazione arrivata dopo la prima lettura non si cancella (F1 della revisione
    finale). Un piano o una chiave di fetta illeggibile non ferma gli altri: alla fine è un `DbError` (il primo)."""
    if not queue_on(conn, state, cfg, repo_key):
        return 0
    queued, broken = 0, None
    for row in _plans(conn, repo_key):
        try:
            if not _decode_plan(row["value"], row["key"])["complete"]:
                queued += _advance_plan(conn, state, cfg, repo_key, row["work"], now=now, session=session)
        except DbError as e:            # gli altri piani vanno avanti; l'errore sale alla fine
            broken = broken or e
    for row in _closed_slices(conn, repo_key):
        try:
            queued += _close_parent(conn, state, cfg, repo_key, row, now=now, session=session)
        except DbError as e:
            broken = broken or e
    if broken is not None:
        raise broken
    return queued


def _advance_plan(conn, state, cfg, repo_key: str, work: int, *, now, session) -> int:
    """Il passo di `advance` per il piano del lavoro `work`, riletto dentro la transazione. Dà le voci nuove."""
    queued = 0
    with tx(conn):
        plan = _load_plan(conn, work)
        if plan is None or plan["complete"]:
            return 0
        before = _encode_plan(plan)
        mother, n = plan["mother"], plan["n"]

        def put(kind: str, payload: dict) -> bool:
            nonlocal queued
            result = ghqueue.submit(conn, state, cfg, kind, repo_key, mother, payload, work=work, now=now,
                                    session=session)
            queued += result.outcome == "queued"
            return _accepted(result)

        for k in range(1, n + 1):
            if k in plan["issues"]:
                continue
            item = ghqueue.peek(conn, _issue_key(repo_key, mother, k))
            number = _number(item.result) if item is not None and item.state == "done" else None
            if number is not None:
                plan["issues"][k] = number
                plan["failed"].discard(k)
            elif item is not None and item.state == "pending":
                plan["failed"].discard(k)
            else:                   # `done` senza numero (`FOREIGN_RESULT`), abbandonata, o nessuna voce
                plan["failed"].add(k)
        for k in range(1, n + 1):
            if k in plan["issues"] and k not in plan["linked"] \
                    and put("sub_issue", {"parent": mother, "child": plan["issues"][k]}):
                plan["linked"].add(k)
        for k, j in sorted(_pairs(plan) - plan["blocked"]):
            if k in plan["issues"] and j in plan["issues"] \
                    and put("blocked_by", {"issue": plan["issues"][k], "blocking": plan["issues"][j]}):
                plan["blocked"].add((k, j))
        plan["complete"] = _complete(plan)
        after = _encode_plan(plan)
        if after != before:
            _put(conn, f"{PLAN_PREFIX}{work}", after)
    return queued


def _closed_slices(conn, repo_key: str) -> list:
    """(lavoro, issue, chiave, valore) delle chiavi di fetta (`slice_plan:` e `slice_of:`) dei lavori chiusi del
    repo, in ordine di lavoro. Solo `SELECT`, senza `events`: il merge lo cerca `_close_parent` per i soli candidati
    (rilievo I1 del Task 7: a ogni hook, non gli eventi di tutti i lavori chiusi)."""
    return conn.execute("SELECT w.id AS work, w.issue AS issue, m.key AS key, m.value AS value "
                        "FROM work_items AS w JOIN meta AS m ON m.key IN (? || w.id, ? || w.id) "
                        "WHERE w.repo_key = ? AND w.phase = 'closed' ORDER BY w.id, m.key",
                        (PLAN_PREFIX, OF_PREFIX, repo_key)).fetchall()


def _merge_detected(conn, work: int) -> bool:
    return conn.execute("SELECT 1 FROM events WHERE work = ? AND type = 'merge_detected' LIMIT 1",
                        (work,)).fetchone() is not None


def _close_parent(conn, state, cfg, repo_key: str, row, *, now, session) -> int:
    """La chiusura della madre dopo il merge del lavoro chiuso `row` (decisione 8), un passo a parte per ogni lavoro:
    con `close_sent` falso, un evento `merge_detected` (cercato per ultimo, solo per i candidati), per il lavoro
    madre (`slice_plan:`) con S1 nota, per un lavoro fetta (`slice_of:`) con la madre nota, una voce
    `parent_close` (`issue` N, `child` la sotto-issue unita, `n`) con `issue` e `work` del lavoro unito, poi
    `close_sent` vero nella sua chiave. Anche con il piano `complete` o senza il piano della madre su questa macchina.
    Dà 1 se la voce è nuova in coda; una chiave illeggibile è un `DbError`."""
    mother_work = row["key"].startswith(PLAN_PREFIX)

    def decoded(raw: str) -> tuple[dict, int | None]:
        if mother_work:
            value = _decode_plan(raw, row["key"])
            return value, value["issues"].get(1)
        value = _decode_of(raw, row["key"])
        return value, (row["issue"] if value["mother"] is not None else None)

    value, child = decoded(row["value"])
    if value["close_sent"] or child is None or not _merge_detected(conn, row["work"]):
        return 0
    with tx(conn):                      # si rilegge sotto il lucchetto e si calcola su quella (F1)
        raw = _raw(conn, row["key"])
        if raw is None:
            return 0
        value, child = decoded(raw)
        if value["close_sent"] or child is None:
            return 0
        result = ghqueue.submit(conn, state, cfg, "parent_close", repo_key, row["issue"],
                                {"issue": value["mother"], "child": child, "n": value["n"]}, work=row["work"],
                                now=now, session=session)
        if not _accepted(result):
            return 0
        value["close_sent"] = True
        _put(conn, row["key"], _encode_plan(value) if mother_work else {name: value[name] for name in _OF_KEYS})
    return int(result.outcome == "queued")


def pr_target(conn, state, cfg, work_row) -> SliceTarget | None:
    """Il bersaglio della PR del lavoro (decisione 7), senza mai sollevare per `meta` illeggibile. Un lavoro fetta
    con la madre nota: sempre `ready`; con la madre nulla, o fuori dalle fette: `None`. Il lavoro madre: prima la
    coda spenta e il repo di un altro account (`fallback`), poi un piano illeggibile (`fallback` con i `None`), poi
    `pending` se la voce `issue` della fetta 1 o la `sub_issue` (N, S1) è ancora in coda, poi `ready` con S1 pronta
    (S1 nota e la `sub_issue` (N, S1) `done`, o il piano ricostruito da `adopt`: voce assente e 1 in `linked`);
    altrimenti `fallback`."""
    work, issue, repo_key = work_row["id"], work_row["issue"], work_row["repo_key"]
    has_of, of = _read_of(conn, work)
    if has_of:
        if of is None:
            return SliceTarget(None, None, None, None, "fallback")
        if of["mother"] is None:
            return None
        return SliceTarget(issue, of["mother"], of["k"], of["n"], "ready")
    has_plan, plan = _read_plan(conn, work)
    if not has_plan:
        return None
    if plan is None:
        return SliceTarget(None, None, None, None, "fallback")
    fallback = SliceTarget(issue, issue, 1, plan["n"], "fallback")
    if not queue_on(conn, state, cfg, repo_key):
        return fallback
    item = ghqueue.peek(conn, _issue_key(repo_key, issue, 1))
    if item is not None and item.state == "pending":
        return SliceTarget(issue, issue, 1, plan["n"], "pending")
    first = plan["issues"].get(1)
    if first is None and item is not None and item.state == "done":
        first = _number(item.result)
    if first is None:
        return fallback
    link = ghqueue.peek(conn, ghqueue.item_key("sub_issue", repo_key, issue, {"parent": issue, "child": first}))
    if link is not None and link.state == "pending":
        return SliceTarget(issue, issue, 1, plan["n"], "pending")
    if link is None:                    # il piano ricostruito da `adopt`: il collegamento l'ha visto GitHub
        linked = 1 in plan["linked"]
    else:                               # una voce chiusa senza invio (repo di un altro account) non collega
        linked = link.state == "done" and link.result != ghqueue.FOREIGN_RESULT
    return SliceTarget(first, issue, 1, plan["n"], "ready") if linked else fallback


def pending_cards(conn, repo_key: str) -> list[tuple[int, int, int, int]]:
    """(lavoro madre, N, k, Sk) per le fette k ≥ 2 collegate (`linked`) senza scheda (`cards`), da mettere sulla
    bacheca di progetto (decisione 19). Una Sk che ha già un lavoro locale nello stesso repo si salta e si segna in
    `cards`: la sua scheda la scrive quel lavoro (D11). Un piano illeggibile non ferma gli altri (le loro fette con
    un lavoro locale si segnano lo stesso), ma alla fine è un `DbError` (il primo) e le schede trovate non si danno:
    restano ferme finché il piano guasto resta."""
    out, broken = [], None
    for row in _plans(conn, repo_key):
        try:
            plan = _decode_plan(row["value"], row["key"])
        except DbError as e:
            broken = broken or e
            continue
        owned = []
        for k in sorted(plan["linked"] - plan["cards"]):
            number = plan["issues"].get(k)
            if k < 2 or k > plan["n"] or number is None:
                continue
            if conn.execute("SELECT 1 FROM work_items WHERE repo_key = ? AND issue = ?",
                            (repo_key, number)).fetchone() is not None:
                owned.append(k)
            else:
                out.append((row["work"], plan["mother"], k, number))
        if owned:                       # `mark_cards` rilegge il piano sotto il lucchetto (F1)
            try:
                mark_cards(conn, row["work"], owned)
            except DbError as e:
                broken = broken or e
    if broken is not None:
        raise broken
    return out


def mark_cards(conn, work_id: int, ks: list[int]) -> None:
    """Segna le fette `ks` del piano come con la scheda in coda (`cards`). Senza piano non fa niente."""
    with tx(conn):
        plan = _load_plan(conn, work_id)
        if plan is None or set(ks) <= plan["cards"]:
            return
        plan["cards"] |= set(ks)
        _put(conn, f"{PLAN_PREFIX}{work_id}", _encode_plan(plan))


def record_slice_of(conn, work_id: int, *, mother: int | None, k: int | None, n: int | None,
                    deps: tuple[int, ...]) -> None:
    """Il lavoro è una fetta (decisioni 4 e 11): la madre e il numero della fetta, nulli se GitHub non l'ha
    riconosciuta. Un valore già scritto tiene il suo `close_sent`; illeggibile è un `DbError`."""
    _check_of(mother, k, n)
    if not all(_whole(j) for j in deps):
        raise ValueError("le dipendenze sono numeri di fetta")
    key = f"{OF_PREFIX}{work_id}"
    with tx(conn):
        raw = _raw(conn, key)
        close_sent = False if raw is None else _decode_of(raw, key)["close_sent"]
        _put(conn, key, {"v": PLAN_VERSION, "mother": mother, "k": k, "n": n, "deps": sorted(set(deps)),
                         "close_sent": close_sent})


def record_plan_from_github(conn, work_row, *, n: int, issues: dict[int, int],
                            deps: dict[int, tuple[int, ...]] | None, spec: str | None) -> None:
    """Il piano ricostruito da GitHub per il lavoro madre adottato (decisione 18): `n` è il massimo delle righe
    `tollgate: fetta k/n di #N`, `issues` le fette riconosciute, collegate e con la scheda; le altre da 1 a n in
    `failed`; `deps` dalla spec, se c'è, con tutte le coppie in `blocked` (non si riscrivono); `complete` vero. Un
    piano locale già scritto non si sovrascrive (perderebbe `fallback`, `cards` e `close_sent`): `ValueError`, come
    per n oltre `MAX_SLICES` (le chiavi di fetta oltre tre cifre la lettura le rifiuta: il piano resterebbe guasto)."""
    if not _whole(n) or n > MAX_SLICES:
        raise ValueError(f"n è un intero da 1 a {MAX_SLICES}")
    if not all(_whole(k) and k <= n and _whole(s) for k, s in issues.items()):
        raise ValueError("le fette riconosciute vanno da 1 a n, con il numero della sotto-issue")
    deps = {k: tuple(v) for k, v in (deps or {}).items() if k <= n}
    plan = {"v": PLAN_VERSION, "repo_key": work_row["repo_key"], "mother": work_row["issue"], "spec": spec, "n": n,
            "deps": deps, "fallback": set(), "issues": dict(issues),
            "failed": set(range(1, n + 1)) - set(issues), "linked": set(issues),
            "blocked": {(k, j) for k, v in deps.items() for j in v}, "cards": set(issues), "close_sent": False,
            "complete": True}
    key = f"{PLAN_PREFIX}{work_row['id']}"
    with tx(conn):
        if _raw(conn, key) is not None:
            raise ValueError("il lavoro ha già un piano a fette locale: non si ricostruisce da GitHub")
        _put(conn, key, _encode_plan(plan))


def first_issue(conn, work_row) -> int | None:
    """S1 del piano del lavoro madre, se nota; `None` altrimenti e con `meta` illeggibile (decisione 19)."""
    _, plan = _read_plan(conn, work_row["id"])
    return None if plan is None else plan["issues"].get(1)


def slice_info(conn, work_row) -> dict | None:
    """I campi della fotografia (decisione 15): `slice_of` e `depends_on`. Il lavoro madre ha il piano con le
    dipendenze di tutte le fette e nessuna dipendenza sua; un lavoro fetta la madre, k e n (nulli se non
    riconosciuta) e le sue dipendenze. `None` fuori dalle fette e con `meta` illeggibile."""
    has_of, of = _read_of(conn, work_row["id"])
    if has_of:
        if of is None:
            return None
        return {"slice_of": {"mother": of["mother"], "k": of["k"], "n": of["n"]}, "depends_on": sorted(of["deps"])}
    _, plan = _read_plan(conn, work_row["id"])
    if plan is None:
        return None
    return {"slice_of": {"mother": plan["mother"], "k": 1, "n": plan["n"], "plan": _encode_plan(plan)["deps"]},
            "depends_on": []}
