"""La coda delle scritture verso GitHub (C4a, decisioni 11-14): la tabella `gh_queue` e il blocco in `meta`.

Una voce ha una chiave (`item_key`: una chiave = una cosa su GitHub) e resta nella tabella per sempre. Il tipo dice
come si comporta una seconda richiesta con la stessa chiave (`outbound.KINDS`, `upsert`): `keep` non fa niente,
`replace` sostituisce il payload e fa crescere `rev`, così `mark_done` con il `rev` letto prima della chiamata non
chiude una voce sostituita nel frattempo. Le voci dello stesso lavoro (`repo_key`, `issue`; `issue` nullo è il
gruppo del repo) partono in ordine di `id`: la prima voce `pending` non scaduta ferma le altre del suo gruppo, non
gli altri gruppi (`due`). Un fallimento conta un tentativo e fissa l'attesa (`RETRY_DELAYS_S`); all'ottavo, o al
terzo se l'ultimo è `rejected`, la voce è abbandonata. Dell'errore resta solo la classe, mai il testo.

Il blocco (`rate_limit`, `auth`, `auth_agent`) sta in `meta` sotto `BLOCK_KEY`: lo leggono e lo scrivono solo
`block`, `set_block` e `clear_block`. `summary` e `result` fanno solo `SELECT` (le chiamano anche i controlli, con il
DB in sola lettura). L'unico ingresso della coda è `submit` (Task 8): `_enqueue` non filtra niente."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import timedelta

from tollgate_analysis.outbound import KINDS

from . import clock
from .db import load_json, tx

RETRY_DELAYS_S = (60, 300, 1800, 7200, 21600, 86400)
MAX_ATTEMPTS = 8
MAX_REJECTED = 3
BLOCK_KEY = "gh_block"
BLOCK_REASONS = ("rate_limit", "auth", "auth_agent")
UPSERTS = ("keep", "replace")
_OFF_REASONS = {"absent": "no_token", "unsafe": "unsafe_token"}
_COLUMNS = "id, kind, key, repo_key, issue, work, payload, rev, state, attempts, next_at, error_class"


@dataclass(frozen=True)
class QueueItem:
    id: int
    kind: str
    key: str
    repo_key: str
    issue: int | None
    work: int | None
    payload: dict
    rev: int
    state: str
    attempts: int
    next_at: str
    error_class: str | None


def _key_part(value) -> str:
    # `|` separa le parti della chiave: dentro un valore si scrive `%7C` (e `%` come `%25`), così due titoli
    # diversi non danno la stessa chiave.
    text = "" if value is None else str(value)
    return text.replace("%", "%25").replace("|", "%7C")


def item_key(kind: str, repo_key: str, issue: int | None, payload: dict) -> str:
    """`kind|repo_key|issue o 0|` seguito dai valori dei `key_fields` del tipo; un campo assente vale `""`."""
    if kind not in KINDS:
        raise ValueError(f"tipo di voce sconosciuto: {kind}")
    parts = [kind, repo_key, str(issue if issue is not None else 0)]
    parts += [_key_part(payload.get(name)) for name in KINDS[kind].key_fields]
    return "|".join(parts)


def _dump(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True)


def _enqueue(conn, kind: str, repo_key: str, issue: int | None, payload: dict, *, work: int | None,
             upsert: str, key: str, now) -> str:
    """`queued` (voce nuova), `kept` (niente da fare) o `replaced`. La chiama solo `submit`, dopo il filtro."""
    if upsert not in UPSERTS:
        raise ValueError(f"upsert sconosciuto: {upsert}")
    data, at = _dump(payload), clock.fmt(now)
    with tx(conn):
        row = conn.execute("SELECT id, payload, state FROM gh_queue WHERE key = ?", (key,)).fetchone()
        if row is None:
            conn.execute(
                "INSERT INTO gh_queue (kind, key, repo_key, issue, work, payload, state, next_at, created_at, "
                "updated_at) VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?)",
                (kind, key, repo_key, issue, work, data, at, at, at))
            return "queued"
        if upsert == "keep" or (row["payload"] == data and row["state"] in ("pending", "done")):
            return "kept"
        # Il payload nuovo ha tutti i suoi tentativi; una voce in attesa tiene la sua attesa, una voce chiusa o
        # abbandonata riparte subito.
        conn.execute(
            "UPDATE gh_queue SET payload = ?, rev = rev + 1, attempts = 0, error_class = NULL, updated_at = ?, "
            "next_at = CASE WHEN state = 'pending' THEN next_at ELSE ? END, state = 'pending' WHERE id = ?",
            (data, at, at, row["id"]))
        return "replaced"


def _item(row) -> QueueItem:
    return QueueItem(row["id"], row["kind"], row["key"], row["repo_key"], row["issue"], row["work"],
                     load_json(row["payload"], "gh_queue.payload", dict), row["rev"], row["state"],
                     row["attempts"], row["next_at"], row["error_class"])


def due(conn, *, now, force: bool = False) -> list[QueueItem]:
    """Le voci da mandare adesso, in ordine di `id`. In ogni gruppo partono le voci `pending` fino alla prima non
    scaduta (`force` ignora le attese): quella ferma le altre del suo gruppo."""
    at = clock.fmt(now)
    stopped: set[tuple] = set()
    items = []
    for row in conn.execute(f"SELECT {_COLUMNS} FROM gh_queue WHERE state = 'pending' ORDER BY id").fetchall():
        group = (row["repo_key"], row["issue"])
        if group in stopped:
            continue
        if not force and row["next_at"] > at:
            stopped.add(group)
            continue
        items.append(_item(row))
    return items


def _row(conn, ident: int):
    row = conn.execute("SELECT id, attempts FROM gh_queue WHERE id = ?", (ident,)).fetchone()
    if row is None:
        raise ValueError(f"voce {ident} inesistente nella coda")
    return row


def mark_done(conn, ident: int, rev: int, result: dict, *, now) -> bool:
    """Chiude la voce solo se `rev` è quello letto prima della chiamata: altrimenti resta `pending`, con il
    payload nuovo. `result` sono i numeri e gli id restituiti da GitHub, mai testo."""
    with tx(conn):
        cur = conn.execute(
            "UPDATE gh_queue SET state = 'done', error_class = NULL, result = ?, updated_at = ? "
            "WHERE id = ? AND rev = ? AND state = 'pending'", (_dump(result), clock.fmt(now), ident, rev))
        return cur.rowcount == 1


def mark_failed(conn, ident: int, error_class: str, *, now, count: bool = True) -> str:
    """`retry` o `abandoned`. Con `count` falso (limite di frequenza, accesso negato, rete assente sotto `force`)
    scrive solo la classe: niente tentativo, niente attesa, mai un abbandono. Una classe fuori elenco la rifiuta
    il `CHECK` della tabella (`IntegrityError`)."""
    at = clock.fmt(now)
    with tx(conn):
        row = _row(conn, ident)
        if not count:
            conn.execute("UPDATE gh_queue SET error_class = ?, updated_at = ? WHERE id = ?",
                         (error_class, at, ident))
            return "retry"
        attempts = row["attempts"] + 1
        if attempts >= MAX_ATTEMPTS or (error_class == "rejected" and attempts >= MAX_REJECTED):
            conn.execute("UPDATE gh_queue SET state = 'abandoned', attempts = ?, error_class = ?, updated_at = ? "
                         "WHERE id = ?", (attempts, error_class, at, ident))
            return "abandoned"
        delay = RETRY_DELAYS_S[min(attempts, len(RETRY_DELAYS_S)) - 1]
        conn.execute("UPDATE gh_queue SET attempts = ?, error_class = ?, next_at = ?, updated_at = ? WHERE id = ?",
                     (attempts, error_class, clock.fmt(now + timedelta(seconds=delay)), at, ident))
        return "retry"


def abandon(conn, ident: int, *, now) -> None:
    """Abbandona subito la voce (una voce che non passa più il filtro, Task 9), senza classe d'errore."""
    with tx(conn):
        _row(conn, ident)
        conn.execute("UPDATE gh_queue SET state = 'abandoned', error_class = NULL, updated_at = ? WHERE id = ?",
                     (clock.fmt(now), ident))


def retry(conn, ident: int | None, *, now) -> int:
    """Rimette in attesa la voce abbandonata `ident` (o, con `None`, tutte), da subito e con zero tentativi. Dà
    quante voci ha rimesso in attesa."""
    at = clock.fmt(now)
    sql = ("UPDATE gh_queue SET state = 'pending', attempts = 0, error_class = NULL, next_at = ?, updated_at = ? "
           "WHERE state = 'abandoned'")
    with tx(conn):
        if ident is None:
            return conn.execute(sql, (at, at)).rowcount
        return conn.execute(sql + " AND id = ?", (at, at, ident)).rowcount


def result(conn, key: str) -> dict | None:
    """Ciò che GitHub ha restituito per la voce (`{"number", "id", "node_id"}`), `None` finché non è `done`."""
    row = conn.execute("SELECT result FROM gh_queue WHERE key = ? AND state = 'done'", (key,)).fetchone()
    return None if row is None else load_json(row["result"], "gh_queue.result", dict)


def block(conn) -> dict | None:
    """`{"reason", "until", "strikes"}` o `None`."""
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (BLOCK_KEY,)).fetchone()
    return None if row is None else load_json(row["value"], f"meta.{BLOCK_KEY}", dict)


def set_block(conn, reason: str, *, until, strikes: int) -> None:
    """`until` è un `datetime` (per `rate_limit`) o `None` (per `auth` e `auth_agent`, senza scadenza)."""
    if reason not in BLOCK_REASONS:
        raise ValueError(f"motivo di blocco sconosciuto: {reason}")
    value = {"reason": reason, "until": None if until is None else clock.fmt(until), "strikes": strikes}
    with tx(conn):
        conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (BLOCK_KEY, _dump(value)))


def clear_block(conn) -> None:
    with tx(conn):
        conn.execute("DELETE FROM meta WHERE key = ?", (BLOCK_KEY,))


def _active_block(conn, now) -> dict | None:
    current = block(conn)
    if current is None:
        return None
    if current.get("reason") == "rate_limit":
        until = current.get("until")
        return current if until is not None and clock.parse(until) > now else None
    return current


def summary(conn, *, now, token: str) -> dict:
    """Lo stato della coda per la fotografia e i comandi (decisione 21); `token` è lo stato di `boardtoken.status`
    (`present`, `absent`, `unsafe`). Senza token la coda è `off` e il blocco non interessa (D23). Solo `SELECT`."""
    if token not in ("present", *_OFF_REASONS):
        raise ValueError(f"stato del token sconosciuto: {token}")
    counts = dict(conn.execute(
        "SELECT state, count(*) FROM gh_queue WHERE state IN ('pending', 'abandoned') GROUP BY state").fetchall())
    last_done = conn.execute("SELECT max(updated_at) FROM gh_queue WHERE state = 'done'").fetchone()[0]
    state, reason, until = "on", None, None
    if token in _OFF_REASONS:
        state, reason = "off", _OFF_REASONS[token]
    else:
        active = _active_block(conn, now)
        if active is not None:
            state, reason, until = "blocked", active.get("reason"), active.get("until")
    return {"state": state, "reason": reason, "until": until, "pending": counts.get("pending", 0),
            "due": len(due(conn, now=now)), "abandoned": counts.get("abandoned", 0), "last_done_at": last_done}
