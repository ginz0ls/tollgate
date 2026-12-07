"""La coda delle scritture verso GitHub (C4a, decisioni 11-14): la tabella `gh_queue` e il blocco in `meta`.

Una voce ha una chiave (`item_key`: una chiave = una cosa su GitHub) e resta nella tabella per sempre. Il tipo dice
come si comporta una seconda richiesta con la stessa chiave (`outbound.KINDS`, `upsert`): `keep` non fa niente,
`replace` sostituisce il payload e fa crescere `rev`, così `mark_done` con il `rev` letto prima della chiamata non
chiude una voce sostituita nel frattempo (la riga tiene il suo `id`). Le voci dello stesso lavoro (`repo_key`,
`issue`; `issue` nullo è il gruppo del repo) partono in ordine di `id`: la prima voce `pending` non scaduta ferma le
altre del suo gruppo, non gli altri gruppi (`due`). Una voce di un tipo che questa versione non conosce (fuori da
`outbound.KINDS`, scritta da una versione più nuova) si tiene: `due` non la dà e ferma il suo gruppo, senza
tentativi (decisione 11). Un fallimento conta un tentativo e fissa l'attesa (`RETRY_DELAYS_S`); all'ottavo, o al
terzo se l'ultimo è `rejected`, la voce è abbandonata. Dell'errore resta solo la classe, mai il testo. Chiusura,
fallimento e abbandono scrivono solo su una voce `pending`: una voce chiusa o abbandonata la riapre solo una
sostituzione con un payload diverso o `retry`. La chiave si calcola solo con `item_key`, mai a mano.

Il blocco (`rate_limit`, `auth`, `auth_agent`) sta in `meta` sotto `BLOCK_KEY`: lo leggono e lo scrivono solo
`block`, `set_block` e `clear_block`. `summary` e `result` fanno solo `SELECT` (le chiamano anche i controlli, con il
DB in sola lettura), come `peek`.

L'unico ingresso della coda è `submit`: spento (`off`, niente evento), remoto che non è di github.com (`skipped`,
niente evento), poi il filtro (`outbound.normalize` una volta, `outbound.check`, e un payload rifiutato registra un
`sync` `skipped`/`forbidden` con i soli campi e codici), poi `_enqueue`, che non filtra niente.

Un repo di un altro account (C4b, decisione 18) sta in `meta` sotto `FOREIGN_PREFIX` + `repo_key`: lo scrive
`set_foreign` (lo svuotatore, a un `ghops.ForeignRepo`), lo legge `foreign`, lo toglie `reopen_foreign` (il
comando `board retry`), che riapre anche le voci chiuse senza invio per quel motivo."""
from __future__ import annotations

import getpass
import json
import socket
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

from tollgate_analysis import outbound
from tollgate_analysis.outbound import KINDS

from . import boardtoken, clock
from .db import DbError, load_json, tx
from .events import record_event

RETRY_DELAYS_S = (60, 300, 1800, 7200, 21600, 86400)
MAX_ATTEMPTS = 8
MAX_REJECTED = 3
BLOCK_KEY = "gh_block"
BLOCK_REASONS = ("rate_limit", "auth", "auth_agent")
UPSERTS = ("keep", "replace")
FOREIGN_PREFIX = "board_foreign:"
# Il risultato di una voce chiusa senza invio perché il repo è di un altro account (decisione 18).
FOREIGN_RESULT = {"sent": False, "reason": "foreign"}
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


@dataclass(frozen=True)
class Peek:
    """Una voce letta per chiave, in qualunque stato: `payload` (nullo se illeggibile), `state`, `updated_at` (testo,
    come nel DB) e `result`, l'ultimo risultato di GitHub (resta anche dopo una sostituzione; nullo senza o
    illeggibile)."""
    payload: dict | None
    state: str
    updated_at: str
    result: dict | None


@dataclass(frozen=True)
class SubmitResult:
    """`queued`, `kept`, `replaced` (con la chiave), `off` o `skipped` (senza); `problems` (di `outbound.check`) solo
    per un `skipped` del filtro."""
    outcome: str
    key: str | None
    problems: tuple = ()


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
        # Lo stesso payload non cambia niente, in qualunque stato: un valore che GitHub rifiuta, ripetuto a ogni
        # hook, lascia la voce abbandonata.
        if upsert == "keep" or row["payload"] == data:
            return "kept"
        # Vale l'ultimo valore: tutti i suoi tentativi, e parte subito. Dopo un guasto passeggero la classe resta
        # (F4, decisione 10): GitHub può aver applicato la chiamata senza mostrarla, e la prima attesa di una
        # creazione (`ghdrain._held_by_first_wait`, da `updated_at`) riparte da questa sostituzione.
        conn.execute(
            "UPDATE gh_queue SET payload = ?, rev = rev + 1, work = ?, state = 'pending', attempts = 0, "
            "error_class = CASE WHEN error_class = 'transient' THEN error_class END, next_at = ?, updated_at = ? "
            "WHERE id = ?", (data, work, at, at, row["id"]))
        return "replaced"


def forbidden_now() -> outbound.Forbidden:
    """Ciò che il filtro non lascia uscire, dalla macchina. Un valore che non si ricava (nome utente in un ambiente
    senza utente, D17; home senza `HOME` né utente) è vuoto, e la sua regola non scatta."""
    try:
        home = str(Path.home())
    except (RuntimeError, KeyError, OSError):
        home = ""
    try:
        user = getpass.getuser()
    except (KeyError, OSError):
        user = ""
    return outbound.Forbidden(home=home, host=socket.gethostname(), user=user)


def _whole(value, low: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= low


def submit(conn, state, cfg, kind: str, repo_key: str, issue: int | None, payload: dict, *, work: int | None,
           now, session: str | None = None) -> SubmitResult:
    """L'unico ingresso della coda. `issue` è il lavoro (gruppo, ordine, chiave), i numeri del payload sono i
    bersagli su GitHub. Un tipo sconosciuto, un `issue` che non è `None` o un intero ≥ 0, un `work` che non è `None` o
    un intero > 0 danno `ValueError`, anche da spento. Senza token presente o con `[board] enabled = false` dà `off`;
    un `repo_key` che non è di github.com dà `skipped`; nei due casi niente riga e niente evento (D23). Un payload che
    il filtro rifiuta dà `skipped` con i problemi e un evento `sync` `skipped`/`forbidden` a ogni chiamata, mai il
    valore; senza lavoro se `work` non c'è più (F6, decisione 10)."""
    spec = KINDS.get(kind)
    if spec is None:
        raise ValueError(f"tipo di voce sconosciuto: {kind}")
    # Errori del produttore, non esiti: subito, anche da spento.
    if issue is not None and not _whole(issue, 0):
        raise ValueError("issue del lavoro non valida: serve None o un intero >= 0")
    if work is not None and not _whole(work, 1):
        raise ValueError("work non valido: serve None o un intero > 0")
    if boardtoken.status(state)[0] != "present" or not cfg.get("board.enabled"):
        return SubmitResult("off", None)
    if outbound.repo_slug(repo_key) is None:
        return SubmitResult("skipped", None)
    clean = outbound.normalize(kind, payload)
    problems = tuple(outbound.check(kind, clean, forbidden_now()))
    if problems:
        data = {"item": None, "kind": kind, "outcome": "skipped", "attempts": 0, "error_class": None,
                "reason": "forbidden", "problems": [{"field": p.field, "code": p.code} for p in problems]}
        try:
            record_event(conn, "sync", data, now=now, session=session, work=work)
        except ValueError:              # il lavoro non c'è più: l'evento resta, senza lavoro
            record_event(conn, "sync", data, now=now, session=session)
        return SubmitResult("skipped", None, problems)
    key = item_key(kind, repo_key, issue, clean)
    outcome = _enqueue(conn, kind, repo_key, issue, clean, work=work, upsert=spec.upsert, key=key, now=now)
    return SubmitResult(outcome, key)


def broken(conn) -> list[tuple[int, int]]:
    """`(id, rev)` delle voci `pending` di un tipo conosciuto il cui payload non si legge come oggetto JSON (anche
    vuoto): `due` non le dà mai e fermano il loro gruppo, lo svuotatore le abbandona. Una voce di un tipo sconosciuto
    resta com'è, anche illeggibile (decisione 11). Solo `SELECT`."""
    out = []
    for row in conn.execute("SELECT id, kind, rev, payload FROM gh_queue WHERE state = 'pending' "
                            "ORDER BY id").fetchall():
        if row["kind"] not in KINDS:
            continue
        try:
            if not row["payload"]:
                raise DbError("payload vuoto")
            load_json(row["payload"], "gh_queue.payload", dict)
        except DbError:
            out.append((row["id"], row["rev"]))
    return out


def _due_rows(conn, now, force: bool) -> list[tuple]:
    """(riga, payload) delle voci da mandare adesso. Una voce con il payload illeggibile o di un tipo sconosciuto
    (decisione 11, anche sotto `force`) resta la testa ferma del suo gruppo, come una non scaduta: non ferma gli altri
    gruppi e non fa sollevare chi conta. `due`, `summary` e quindi `kick` dicono lo stesso."""
    at = clock.fmt(now)
    stopped: set[tuple] = set()
    out = []
    for row in conn.execute(f"SELECT {_COLUMNS} FROM gh_queue WHERE state = 'pending' ORDER BY id").fetchall():
        group = (row["repo_key"], row["issue"])
        if group in stopped:
            continue
        if row["kind"] not in KINDS or (not force and row["next_at"] > at):
            stopped.add(group)
            continue
        try:
            payload = load_json(row["payload"], "gh_queue.payload", dict)
        except DbError:
            stopped.add(group)
            continue
        out.append((row, payload))
    return out


def due(conn, *, now, force: bool = False) -> list[QueueItem]:
    """Le voci da mandare adesso, in ordine di `id`. In ogni gruppo partono le voci `pending` fino alla prima non
    scaduta (`force` ignora le attese), illeggibile o di un tipo sconosciuto: quella ferma le altre del suo gruppo."""
    return [QueueItem(row["id"], row["kind"], row["key"], row["repo_key"], row["issue"], row["work"], payload,
                      row["rev"], row["state"], row["attempts"], row["next_at"], row["error_class"])
            for row, payload in _due_rows(conn, now, force)]


def _row(conn, ident: int):
    row = conn.execute("SELECT id, attempts, state FROM gh_queue WHERE id = ?", (ident,)).fetchone()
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
    """`retry`, `abandoned`, o `ignored` su una voce non `pending` (nessuna scrittura). Con `count` falso (limite di
    frequenza, accesso negato, rete assente sotto `force`) scrive solo la classe: niente tentativo, niente attesa,
    mai un abbandono. Una classe fuori elenco la rifiuta il `CHECK` della tabella (`IntegrityError`)."""
    at = clock.fmt(now)
    with tx(conn):
        row = _row(conn, ident)
        if row["state"] != "pending":
            return "ignored"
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


def abandon(conn, ident: int, *, now, rev: int | None = None) -> bool:
    """Abbandona subito la voce (una voce che non passa più il filtro, Task 9), senza classe d'errore: solo se è
    `pending` e, con `rev`, solo quel `rev` (una sostituzione arrivata dopo la lettura non si butta). Dice se l'ha
    fatto."""
    with tx(conn):
        _row(conn, ident)
        cur = conn.execute(
            "UPDATE gh_queue SET state = 'abandoned', error_class = NULL, updated_at = ? "
            "WHERE id = ? AND state = 'pending' AND (? IS NULL OR rev = ?)", (clock.fmt(now), ident, rev, rev))
        return cur.rowcount == 1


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


def set_foreign(conn, repo_key: str, *, now) -> None:
    """Segna il repo come di un altro account: `boards.refresh` non lavora più su di lui finché `board retry` non lo
    toglie (`reopen_foreign`)."""
    with tx(conn):
        conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
                     (FOREIGN_PREFIX + repo_key, _dump({"at": clock.fmt(now)})))


def foreign(conn) -> list[str]:
    """I `repo_key` segnati come di un altro account, in ordine. Solo `SELECT`."""
    rows = conn.execute("SELECT key FROM meta WHERE substr(key, 1, ?) = ? ORDER BY key",
                        (len(FOREIGN_PREFIX), FOREIGN_PREFIX)).fetchall()
    return [row["key"][len(FOREIGN_PREFIX):] for row in rows]


def reopen_foreign(conn, repo_key: str, *, now, ident: int | None = None) -> int:
    """Rimette in attesa, da subito e con zero tentativi, le voci `done` del repo chiuse senza invio perché il repo
    era di un altro account (`FOREIGN_RESULT`): altrimenti un payload uguale resterebbe `kept` e i campi che non
    cambiano non partirebbero più. Senza `ident` toglie anche il segno del repo (tutte le sue voci); con `ident`
    riapre solo quella voce e il segno resta. Dà quante voci ha riaperto."""
    at = clock.fmt(now)
    with tx(conn):
        rows = conn.execute("SELECT id, result FROM gh_queue WHERE repo_key = ? AND state = 'done' "
                            "AND (? IS NULL OR id = ?) ORDER BY id", (repo_key, ident, ident)).fetchall()
        reopened = 0
        for row in rows:
            if _json_or_none(row["result"], "gh_queue.result") != FOREIGN_RESULT:
                continue
            conn.execute("UPDATE gh_queue SET state = 'pending', attempts = 0, error_class = NULL, next_at = ?, "
                         "updated_at = ? WHERE id = ? AND state = 'done'", (at, at, row["id"]))
            reopened += 1
        if ident is None:
            conn.execute("DELETE FROM meta WHERE key = ?", (FOREIGN_PREFIX + repo_key,))
        return reopened


def _json_or_none(text, what: str) -> dict | None:
    try:
        return load_json(text, what, dict) if text else None
    except DbError:
        return None


def peek(conn, key: str) -> Peek | None:
    """La voce con la chiave `key`, in qualunque stato, o `None` se non c'è. Solo `SELECT`; un payload o un risultato
    illeggibile è nullo, mai un errore."""
    row = conn.execute("SELECT payload, state, updated_at, result FROM gh_queue WHERE key = ?", (key,)).fetchone()
    if row is None:
        return None
    return Peek(_json_or_none(row["payload"], "gh_queue.payload"), row["state"], row["updated_at"],
                _json_or_none(row["result"], "gh_queue.result"))


def result(conn, key: str) -> dict | None:
    """Ciò che GitHub ha restituito per la voce (`{"number", "id", "node_id"}`), `None` finché non è `done`."""
    row = conn.execute("SELECT result FROM gh_queue WHERE key = ? AND state = 'done'", (key,)).fetchone()
    return None if row is None else load_json(row["result"], "gh_queue.result", dict)


def block(conn) -> dict | None:
    """`{"reason", "until", "strikes"}` o `None`. Un blocco illeggibile è un `DbError` con un messaggio."""
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (BLOCK_KEY,)).fetchone()
    if row is None:
        return None
    what = f"meta.{BLOCK_KEY}"
    value = load_json(row["value"], what, dict)
    reason, until, strikes = value.get("reason"), value.get("until"), value.get("strikes")
    if reason not in BLOCK_REASONS:
        raise DbError(f"il campo {what} del DB ha un motivo sconosciuto")
    if not isinstance(strikes, int) or isinstance(strikes, bool):
        raise DbError(f"il campo {what} del DB ha un contatore non numerico")
    if until is None:
        if reason == "rate_limit":
            raise DbError(f"il campo {what} del DB ha un limite di frequenza senza scadenza")
    else:
        try:
            clock.parse(until)
        except (TypeError, ValueError):
            raise DbError(f"il campo {what} del DB ha una scadenza che non è una data") from None
    return value


def set_block(conn, reason: str, *, until, strikes: int) -> None:
    """`until` è un `datetime` (per `rate_limit`) o `None` (per `auth` e `auth_agent`, senza scadenza)."""
    if reason not in BLOCK_REASONS:
        raise ValueError(f"motivo di blocco sconosciuto: {reason}")
    if reason == "rate_limit" and until is None:
        raise ValueError("un blocco rate_limit ha sempre una scadenza")
    value = {"reason": reason, "until": None if until is None else clock.fmt(until), "strikes": strikes}
    with tx(conn):
        conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (BLOCK_KEY, _dump(value)))


def clear_block(conn) -> None:
    with tx(conn):
        conn.execute("DELETE FROM meta WHERE key = ?", (BLOCK_KEY,))


def active_block(conn, *, now) -> dict | None:
    """Il blocco che ferma lo svuotamento adesso: `auth` e `auth_agent` sempre, `rate_limit` fino a `until`. Un
    `rate_limit` scaduto non blocca, ma resta in `meta` con i suoi `strikes` (li legge `block`)."""
    current = block(conn)
    if current is None:
        return None
    if current.get("reason") == "rate_limit":
        until = current.get("until")
        return current if clock.parse(until) > now else None
    return current


def _token_state(token: str) -> tuple[str, str | None]:
    """`("on", None)` con il token presente, `("off", <motivo>)` senza; `token` è lo stato di `boardtoken.status`."""
    if token not in ("present", *_OFF_REASONS):
        raise ValueError(f"stato del token sconosciuto: {token}")
    return ("off", _OFF_REASONS[token]) if token in _OFF_REASONS else ("on", None)


def summary_without_db(*, token: str) -> dict:
    """La forma di `summary` per una macchina senza DB (la fotografia senza DB, D10): niente da contare e nessun
    blocco, lo stato viene solo dal token. Non apre e non crea niente."""
    state, reason = _token_state(token)
    return {"state": state, "reason": reason, "until": None, "pending": 0, "due": 0, "abandoned": 0,
            "last_done_at": None}


def summary(conn, *, now, token: str) -> dict:
    """Lo stato della coda per la fotografia e i comandi (decisione 21); `token` è lo stato di `boardtoken.status`
    (`present`, `absent`, `unsafe`). Senza token la coda è `off` e il blocco non interessa (D23). Solo `SELECT`."""
    state, reason = _token_state(token)
    until = None
    counts = dict(conn.execute(
        "SELECT state, count(*) FROM gh_queue WHERE state IN ('pending', 'abandoned') GROUP BY state").fetchall())
    # L'ultima scritta riuscita: una voce chiusa senza invio (repo di un altro account) non conta.
    last_done = conn.execute("SELECT max(updated_at) FROM gh_queue WHERE state = 'done' AND result IS NOT ?",
                             (_dump(FOREIGN_RESULT),)).fetchone()[0]
    if state == "on":
        active = active_block(conn, now=now)
        if active is not None:
            state, reason, until = "blocked", active.get("reason"), active.get("until")
    return {"state": state, "reason": reason, "until": until, "pending": counts.get("pending", 0),
            "due": len(_due_rows(conn, now, False)), "abandoned": counts.get("abandoned", 0),
            "last_done_at": last_done}
