"""La coda delle scritture verso GitHub (C4a, decisioni 11-14): la tabella `gh_queue` e il blocco in `meta`.

Una voce ha una chiave (`item_key`: una chiave = una cosa su GitHub) e resta nella tabella per sempre. Il tipo dice
come si comporta una seconda richiesta con la stessa chiave (`outbound.KINDS`, `upsert`): `keep` non fa niente,
`replace` sostituisce il payload e fa crescere `rev`, così `mark_done` con il `rev` letto prima della chiamata non
chiude una voce sostituita nel frattempo (la riga tiene il suo `id`). Le voci dello stesso gruppo (`group_of`: il
lavoro, `repo_key` e `issue`, con `issue` nullo per il gruppo del repo, e il canale) partono in ordine di `id`: la
prima voce `pending` non scaduta ferma le altre del suo gruppo, non gli altri gruppi (`due`). Il canale (C4b,
decisione 24) è quello del tipo (`outbound.Kind.channel`): `due` dà solo le voci `github` (lo svuotatore), quelle
`telegram` le sceglie il notificatore. Una voce di un tipo che questa versione non conosce (fuori da
`outbound.KINDS`, scritta da una versione più nuova) conta come `github` e si tiene: `due` non la dà e ferma il suo
gruppo, senza tentativi (decisione 11). Un tipo di `HOLD_WHILE_PENDING` aspetta, senza fermare il suo gruppo e senza
tentativi, finché nel gruppo c'è una voce `pending` dei tipi elencati (O2, decisione 22). Un fallimento conta un
tentativo e fissa l'attesa (`RETRY_DELAYS_S`); all'ottavo, o al terzo se l'ultimo è `rejected`, la voce è
abbandonata. Dell'errore resta solo la classe, mai il testo. Chiusura,
fallimento e abbandono scrivono solo su una voce `pending`: una voce chiusa o abbandonata la riapre solo una
sostituzione con un payload diverso, `retry` o `reopen` (O1: lo svuotatore riapre una voce chiusa dopo il successo
di un'altra, decisione 22). La chiave si calcola solo con `item_key`, mai a mano.

Il «prima» di una voce (C4b, decisione 21: com'era su GitHub prima di scrivere) sta in `meta` sotto `PREP_PREFIX` +
chiave: lo scrive `set_prep` (lo svuotatore, prima della scrittura), lo legge `prep`, lo toglie `clear_prep`.

Il blocco (`rate_limit`, `auth`, `auth_agent`) sta in `meta` sotto `BLOCK_KEY`: lo leggono e lo scrivono solo
`block`, `set_block` e `clear_block`. `summary`, `prep` e `result` fanno solo `SELECT` (le chiamano anche i
controlli, con il DB in sola lettura), come `peek`.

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
from collections import Counter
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
PREP_PREFIX = "gh_prep:"
# O2 (decisione 22): tipo -> tipi che, `pending` nel suo gruppo, lo trattengono. `align` aspetta le scritture della
# scheda del lavoro (decisione 26: legge la scheda dopo averla scritta, nello stesso svuotamento). C5 non aggiunge
# voci (decisione 9 del piano di C5): le sue scritture che dipendono da un numero partono solo quando il numero c'è.
# Un tipo non si elenca da sé: due voci simili nel gruppo si aspetterebbero per sempre (test di guardia).
HOLD_WHILE_PENDING: dict[str, tuple[str, ...]] = {"align": ("field_value",)}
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


def channel_of(kind: str) -> str:
    """Il canale del tipo; un tipo sconosciuto conta come `github` (decisione 24)."""
    spec = KINDS.get(kind)
    return spec.channel if spec is not None else "github"


def group_of(kind: str, repo_key: str, issue: int | None) -> tuple:
    """Il gruppo di una voce: (`repo_key`, `issue`, canale). L'ordine per `id` vale solo dentro un gruppo."""
    return (repo_key, issue, channel_of(kind))


def _in_channel(channel: str) -> tuple[str, tuple]:
    """La condizione SQL (con i parametri) sulle voci del canale: i tipi sconosciuti stanno con `github`."""
    if channel not in outbound.CHANNELS:
        raise ValueError(f"canale sconosciuto: {channel}")
    if channel == "github":
        others = tuple(name for name, spec in KINDS.items() if spec.channel != "github")
        return f"kind NOT IN ({', '.join('?' * len(others))})", others
    mine = tuple(name for name, spec in KINDS.items() if spec.channel == channel)
    return f"kind IN ({', '.join('?' * len(mine))})", mine


def _dump(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True)


def _enqueue(conn, kind: str, repo_key: str, issue: int | None, payload: dict, *, work: int | None,
             upsert: str, key: str, now, not_before=None) -> str:
    """`queued` (voce nuova), `kept` (niente da fare) o `replaced`. La chiama solo `submit`, dopo il filtro. Una voce
    nuova o sostituita parte da `not_before`, se c'è, altrimenti subito."""
    if upsert not in UPSERTS:
        raise ValueError(f"upsert sconosciuto: {upsert}")
    data, at = _dump(payload), clock.fmt(now)
    start = at if not_before is None else clock.fmt(not_before)
    with tx(conn):
        row = conn.execute("SELECT id, payload, state FROM gh_queue WHERE key = ?", (key,)).fetchone()
        if row is None:
            conn.execute(
                "INSERT INTO gh_queue (kind, key, repo_key, issue, work, payload, state, next_at, created_at, "
                "updated_at) VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?)",
                (kind, key, repo_key, issue, work, data, start, at, at))
            return "queued"
        # Lo stesso payload non cambia niente, in qualunque stato: un valore che GitHub rifiuta, ripetuto a ogni
        # hook, lascia la voce abbandonata.
        if upsert == "keep" or row["payload"] == data:
            return "kept"
        # Vale l'ultimo valore: tutti i suoi tentativi, e parte subito (o da `not_before`). Dopo un guasto passeggero
        # la classe resta (F4, decisione 10): GitHub può aver applicato la chiamata senza mostrarla, e la prima attesa
        # di una creazione (`ghdrain._held_by_first_wait`, da `updated_at`) riparte da questa sostituzione.
        conn.execute(
            "UPDATE gh_queue SET payload = ?, rev = rev + 1, work = ?, state = 'pending', attempts = 0, "
            "error_class = CASE WHEN error_class = 'transient' THEN error_class END, next_at = ?, updated_at = ? "
            "WHERE id = ?", (data, work, start, at, row["id"]))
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
           now, session: str | None = None, not_before=None) -> SubmitResult:
    """L'unico ingresso della coda. `issue` è il lavoro (gruppo, ordine, chiave), i numeri del payload sono i
    bersagli su GitHub. Un tipo sconosciuto, un `issue` che non è `None` o un intero ≥ 0, un `work` che non è `None` o
    un intero > 0 danno `ValueError`, anche da spento. Senza token presente o con `[board] enabled = false` dà `off`;
    un `repo_key` che non è di github.com dà `skipped`; nei due casi niente riga e niente evento (D23). Un payload che
    il filtro rifiuta dà `skipped` con i problemi e un evento `sync` `skipped`/`forbidden` a ogni chiamata, mai il
    valore; senza lavoro se `work` non c'è più (F6, decisione 10). Con `not_before` (un `datetime`) una voce nuova o
    sostituita parte non prima di allora (C4b, decisione 23); una `kept` non cambia."""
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
    outcome = _enqueue(conn, kind, repo_key, issue, clean, work=work, upsert=spec.upsert, key=key, now=now,
                       not_before=not_before)
    return SubmitResult(outcome, key)


def broken(conn, channel: str = "github") -> list[tuple[int, int]]:
    """`(id, rev)` delle voci `pending` del canale, di un tipo conosciuto, il cui payload non si legge come oggetto
    JSON (anche vuoto): `due` non le dà mai e fermano il loro gruppo, chi manda quel canale le abbandona. Una voce di
    un tipo sconosciuto resta com'è, anche illeggibile (decisione 11). Solo `SELECT`."""
    if channel not in outbound.CHANNELS:
        raise ValueError(f"canale sconosciuto: {channel}")
    out = []
    for row in conn.execute("SELECT id, kind, rev, payload FROM gh_queue WHERE state = 'pending' "
                            "ORDER BY id").fetchall():
        if row["kind"] not in KINDS or KINDS[row["kind"]].channel != channel:
            continue
        try:
            if not row["payload"]:
                raise DbError("payload vuoto")
            load_json(row["payload"], "gh_queue.payload", dict)
        except DbError:
            out.append((row["id"], row["rev"]))
    return out


def _due_rows(conn, now, force: bool) -> list[tuple]:
    """(riga, payload) delle voci `github` da mandare adesso. Una voce con il payload illeggibile o di un tipo
    sconosciuto (decisione 11, anche sotto `force`) resta la testa ferma del suo gruppo, come una non scaduta: non
    ferma gli altri gruppi e non fa sollevare chi conta. Una voce trattenuta da O2 (`HOLD_WHILE_PENDING`) non c'è e
    non ferma niente, scaduta o no. `due`, `summary` e quindi `kick` dicono lo stesso."""
    at = clock.fmt(now)
    rows = [row for row in conn.execute(f"SELECT {_COLUMNS} FROM gh_queue WHERE state = 'pending' "
                                        "ORDER BY id").fetchall()
            if channel_of(row["kind"]) == "github"]
    # O2: quante voci `pending` di ogni tipo ha ogni gruppo; una voce non trattiene sé stessa.
    waiting: dict[tuple, Counter] = {}
    for row in rows:
        waiting.setdefault(group_of(row["kind"], row["repo_key"], row["issue"]), Counter())[row["kind"]] += 1
    stopped: set[tuple] = set()
    out = []
    for row in rows:
        group = group_of(row["kind"], row["repo_key"], row["issue"])
        if group in stopped:
            continue
        if any(waiting[group][k] > (k == row["kind"]) for k in HOLD_WHILE_PENDING.get(row["kind"], ())):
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
    """Le voci del canale `github` da mandare adesso, in ordine di `id`. In ogni gruppo partono le voci `pending` fino
    alla prima non scaduta (`force` ignora le attese), illeggibile o di un tipo sconosciuto: quella ferma le altre del
    suo gruppo. Una voce trattenuta da O2 aspetta senza fermarle."""
    return [QueueItem(row["id"], row["kind"], row["key"], row["repo_key"], row["issue"], row["work"], payload,
                      row["rev"], row["state"], row["attempts"], row["next_at"], row["error_class"])
            for row, payload in _due_rows(conn, now, force)]


def next_notify(conn) -> QueueItem | None:
    """La voce del canale `telegram` `pending` con il `next_at` più vicino, di un tipo conosciuto e con il payload
    leggibile (decisione 23, N3): nessun ordine per gruppo, e una voce `github` ferma non la trattiene. Le illeggibili
    le dà `broken(conn, "telegram")`. Solo `SELECT`."""
    where, params = _in_channel("telegram")
    for row in conn.execute(f"SELECT {_COLUMNS} FROM gh_queue WHERE state = 'pending' AND {where} "
                            "ORDER BY next_at, id", params).fetchall():
        try:
            payload = load_json(row["payload"], "gh_queue.payload", dict)
        except DbError:
            continue
        return QueueItem(row["id"], row["kind"], row["key"], row["repo_key"], row["issue"], row["work"], payload,
                         row["rev"], row["state"], row["attempts"], row["next_at"], row["error_class"])
    return None


def _row(conn, ident: int):
    row = conn.execute("SELECT id, attempts, state, rev FROM gh_queue WHERE id = ?", (ident,)).fetchone()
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


def mark_failed(conn, ident: int, error_class: str, *, now, count: bool = True, rev: int | None = None) -> str:
    """`retry`, `abandoned`, o `ignored` su una voce non `pending` o, con `rev` dato, sostituita dopo la lettura
    (decisione 23, N4 bis: un fallimento non sposta l'attesa di un valore nuovo), senza scrivere niente. Con `count`
    falso (limite di frequenza, accesso negato, rete assente sotto `force`) scrive solo la classe: niente tentativo,
    niente attesa, mai un abbandono. Una classe fuori elenco la rifiuta il `CHECK` della tabella (`IntegrityError`)."""
    at = clock.fmt(now)
    with tx(conn):
        row = _row(conn, ident)
        if row["state"] != "pending" or (rev is not None and row["rev"] != rev):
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
    """Rimette in attesa la voce abbandonata `ident`, di qualunque canale (o, con `None`, tutte quelle del canale
    `github`: decisione 24), da subito e con zero tentativi. Dà quante voci ha rimesso in attesa."""
    at = clock.fmt(now)
    sql = ("UPDATE gh_queue SET state = 'pending', attempts = 0, error_class = NULL, next_at = ?, updated_at = ? "
           "WHERE state = 'abandoned'")
    with tx(conn):
        if ident is None:
            where, params = _in_channel("github")
            return conn.execute(f"{sql} AND {where}", (at, at, *params)).rowcount
        return conn.execute(sql + " AND id = ?", (at, at, ident)).rowcount


def reopen(conn, key: str, *, now, include_abandoned: bool = False) -> bool:
    """Rimette in attesa la voce `key` chiusa (`done`; con `include_abandoned` anche abbandonata): `pending`, zero
    tentativi, nessuna classe, `rev` nuovo (per lo svuotatore è una voce non provata, O3) e da subito. Una voce
    `pending`, o che non c'è, resta com'è. Si unisce alla transazione aperta (O1, decisione 22). Dice se l'ha fatto."""
    at = clock.fmt(now)
    states = ("done", "abandoned") if include_abandoned else ("done",)
    with tx(conn):
        cur = conn.execute(
            "UPDATE gh_queue SET state = 'pending', attempts = 0, error_class = NULL, rev = rev + 1, next_at = ?, "
            f"updated_at = ? WHERE key = ? AND state IN ({', '.join('?' * len(states))})", (at, at, key, *states))
        return cur.rowcount == 1


def prep(conn, key: str) -> dict | None:
    """Il «prima» salvato per la voce `key` (decisione 21), o `None` senza; un valore illeggibile vale come assente
    (lo svuotatore lo rilegge). Solo `SELECT`."""
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (PREP_PREFIX + key,)).fetchone()
    return None if row is None else _json_or_none(row["value"], f"meta.{PREP_PREFIX}")


def set_prep(conn, key: str, value: dict) -> None:
    """Salva il «prima» della voce `key`, in una transazione sua (prima della scrittura su GitHub)."""
    if not isinstance(value, dict):
        raise ValueError("il «prima» di una voce è un oggetto")
    with tx(conn):
        conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (PREP_PREFIX + key, _dump(value)))


def clear_prep(conn, key: str) -> None:
    with tx(conn):
        conn.execute("DELETE FROM meta WHERE key = ?", (PREP_PREFIX + key,))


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
            "last_done_at": None, "notify": {"pending": 0, "abandoned": 0}}


def summary(conn, *, now, token: str) -> dict:
    """Lo stato della coda per la fotografia e i comandi (decisione 21 di C4a); `token` è lo stato di
    `boardtoken.status` (`present`, `absent`, `unsafe`). Senza token la coda è `off` e il blocco non interessa (D23).
    `pending`, `due`, `abandoned` e `last_done_at` sono del canale `github`; `notify` conta le voci `telegram`
    (C4b, decisione 24), e tra le abbandonate solo quelle di un lavoro ancora aperto: un avviso perso di un lavoro
    chiuso non serve più a nessuno, e senza questo la riga d'avvio non sparirebbe mai (minore 58). Solo `SELECT`."""
    state, reason = _token_state(token)
    until = None
    counts = {"github": {}, "telegram": {}}
    for row in conn.execute("SELECT kind, state, count(*) AS n FROM gh_queue WHERE state IN ('pending', 'abandoned') "
                            "GROUP BY kind, state").fetchall():
        mine = counts.setdefault(channel_of(row["kind"]), {})
        mine[row["state"]] = mine.get(row["state"], 0) + row["n"]
    # L'ultima scritta riuscita su GitHub: una voce chiusa senza invio (repo di un altro account) non conta.
    where, params = _in_channel("github")
    last_done = conn.execute(f"SELECT max(updated_at) FROM gh_queue WHERE state = 'done' AND result IS NOT ? "
                             f"AND {where}", (_dump(FOREIGN_RESULT), *params)).fetchone()[0]
    where, params = _in_channel("telegram")
    lost = conn.execute(f"SELECT count(*) FROM gh_queue AS q WHERE state = 'abandoned' AND {where} AND EXISTS "
                        f"(SELECT 1 FROM work_items AS w WHERE w.id = q.work AND w.phase <> 'closed')",
                        params).fetchone()[0]
    notify = {"pending": counts["telegram"].get("pending", 0), "abandoned": lost}
    if state == "on":
        active = active_block(conn, now=now)
        if active is not None:
            state, reason, until = "blocked", active.get("reason"), active.get("until")
    github = counts["github"]
    return {"state": state, "reason": reason, "until": until, "pending": github.get("pending", 0),
            "due": len(_due_rows(conn, now, False)), "abandoned": github.get("abandoned", 0),
            "last_done_at": last_done, "notify": notify}
