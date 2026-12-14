"""Il produttore delle schede (C4b, decisioni 4, 6, 9, 12, 13 e 18): dallo stato locale ai valori delle bacheche,
messi in coda con `ghqueue.submit`. L'unico produttore di C4b (`COVERED_PRODUCERS` dei canarini).

`refresh` gira alla fine degli hook (`run_hook`, dopo `render`). Esce subito senza token, con `[board] enabled`
falso, con un remoto che non è di github.com, con un repo di un altro account (`ghqueue.foreign`) o, dopo il passo
delle fette (C5, decisioni 6 e 19: `slicing.advance` e le schede delle fette), se l'ultimo
evento che non è `sync` di tutto il DB (`last_event_seq`) è quello dell'ultimo giro riuscito (`board_seen:`), salvo
un'attesa per un effetto aperta (decisione 4: la sua fine può venire da un hook senza eventi). Nessuna scelta si fa
con un'ora: il `seq` letto all'inizio del giro si scrive alla fine, quindi un evento nato durante il giro lo vede il
giro dopo, e un giro interrotto si rifà. Guarda i lavori del repo non chiusi e quelli chiusi dopo l'ultimo giro (un
`phase_change` verso `closed` con `seq` più alto), prima i chiusi. La scheda del lavoro (bacheca di progetto,
`[board] project_board`) la ricevono i lavori `medium` e `large` e quelli che ne hanno già una; la scheda del repo
(bacheca principale) parte al più ogni `REPO_CARD_MIN_S` se cambiano solo `last` e `tick`, subito per un cambio di
`phase` o una chiusura. Per ogni lavoro guardato, anche senza scheda, il segnale d'attesa (`wait_signals`, decisioni
20 e 21): l'issue assegnata al login dell'agente finché il turno mostrato aspetta l'utente e, con Telegram attivo,
l'avviso (`notify`, decisioni 23 e 29) che il notificatore manda dopo `delay` se l'attesa dura ancora (`notify_skip`).

Nei campi solo valori da elenchi chiusi (`boardview`), numeri, ore `AAAA-MM-GG HH:MM` e `#<n>`: mai titoli di task,
rilievi, ruling, note, veti, motivi dei blocchi, percorsi. Un payload rifiutato dal filtro si ricorda per chiave
(`board_refused:`, decisione 13) e non si ripropone finché non cambia. `refresh` non nomina mai lo svuotatore: il
via lo dà `run_hook` con `RefreshProgress.signals`.

La macchina che possiede un lavoro (decisione 25): un id opaco (`machine_id`, mai il nome dell'host) che `claim`
(da `start` e `adopt`) scrive nel campo `Macchina` della scheda. L'allineamento (decisione 26): `request_align` mette
in coda il controllo di un lavoro, `apply_align` ne registra il risultato (solo codici) quando lo svuotatore lo
chiude; un lavoro di cui la scheda porta un'altra macchina è **ceduto** e `refresh` non mette in coda niente per
lui finché `claim` non lo riprende."""
from __future__ import annotations

import hashlib
import json
import math
import re
import secrets
from dataclasses import dataclass
from datetime import timedelta

from tollgate_analysis import boardview, outbound
from tollgate_analysis.boardview import WaitItem

from . import boardtoken, clock, ghqueue, paths, slicing, snapshot
from .db import DbError, load_json, tx

REPO_CARD_MIN_S = 600
SOFT_MIN_S = 600
SEEN_PREFIX = "board_seen:"
REFUSED_PREFIX = "board_refused:"
FOREIGN_PREFIX = ghqueue.FOREIGN_PREFIX
CARD_AT_PREFIX = "board_card_at:"
# D1 (F1 della parte 1, scelta dell'utente del 07/12/2026): l'ora dell'ultimo hook del coordinatore della sessione.
LEAD_SEEN_PREFIX = "board_lead_seen:"
# Decisione 25: le differenze da segnalare per lavoro (`{"<id del lavoro>": [codici]}`); `other_machine` = ceduto.
REPORTED_KEY = "board_reported"
# Decisione 25: l'id opaco di questa macchina (otto cifre esadecimali) e i lavori che ha rivendicato (`claim`: solo
# loro ricevono `Macchina`, D3), `{"<id del lavoro>": true}`.
MACHINE_KEY = "board_machine"
CLAIMED_KEY = "board_claimed"
_MACHINE_ID = re.compile(r"[0-9a-f]{8}")
# D1: i tipi di evento del lavoro che superano un veto degli effetti, quelli che un subagente non può produrre:
# l'atto dell'utente, l'avvio di una sessione, i cambi di fase e gli eventi dei soli comandi del coordinatore
# (`sync` e `finish`, `cli_calls._COORDINATOR_ONLY`). Gli eventi nati dagli hook (`commit`, `receipt`, `cost`,
# `subagent_stop`…) non lo superano: un subagente li produce con lo stesso `session_id` del coordinatore.
LEAD_EVENTS = ("act", "session_start", "phase_change", "base_realigned", "finish_check")
# Le taglie che hanno la scheda sulla bacheca di progetto (decisione 9); un lavoro sceso più giù la tiene.
CARD_SIZES = ("medium", "large")
_ACCEPTED = ("queued", "kept", "replaced")
_SENT = ("queued", "replaced")
_CARD_FIELDS = (boardview.STATUS_FIELD, *boardview.WORK_FIELDS)
# Decisione 23: un avviso non parte più dopo tanti secondi dalla sua prima scadenza (l'ora dell'evento dell'episodio
# più `delay`); i ritentativi non la spostano.
NOTIFY_STALE_S = 1800
NOTIFY_TIMES_ENV = "TOLLGATE_NOTIFY_TIMES"


@dataclass(frozen=True)
class NotifyTimes:
    """I tempi degli avvisi su Telegram (decisione 23), in secondi: `delay` dall'inizio dell'attesa all'avviso,
    `poll` il sonno più lungo del notificatore, `horizon` quanto lontano guarda, `life` la sua vita."""
    delay: float
    poll: float
    horizon: float
    life: float


NOTIFY_TIMES = NotifyTimes(120, 5, 600, 3600)


@dataclass(frozen=True)
class RefreshResult:
    """`works` i lavori guardati, `submitted` le voci messe in coda (`queued` o `replaced`), `off` vero se il giro
    non è partito perché le bacheche sono spente per quel repo, `signals` le voci che chiedono il via subito."""
    works: int
    submitted: int
    off: bool
    signals: int


@dataclass
class RefreshProgress:
    """Il conto dei segnali (voci di `Status`, `repo_card` con `phase` cambiata e `assignee`, messe in coda come
    `queued` o `replaced`): lo tiene chi chiama, che lo legge anche se `refresh` finisce con un'eccezione (K2)."""
    signals: int = 0


# --- meta ------------------------------------------------------------------------------------------------------------

def _meta(conn, key: str):
    """Il valore JSON di `meta` sotto `key`, o `None` se manca o non si legge (un giro lo riscrive)."""
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    if row is None:
        return None
    try:
        return load_json(row["value"], f"meta.{key}")
    except DbError:
        return None


def _set_meta(conn, key: str, value) -> None:
    with tx(conn):
        conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
                     (key, json.dumps(value, ensure_ascii=False, sort_keys=True)))


def _prefixed(conn, prefix: str) -> dict[str, object]:
    rows = conn.execute("SELECT key, value FROM meta WHERE substr(key, 1, ?) = ? ORDER BY key",
                        (len(prefix), prefix)).fetchall()
    out = {}
    for row in rows:
        try:
            out[row["key"][len(prefix):]] = load_json(row["value"], f"meta.{row['key']}")
        except DbError:
            continue
    return out


def refused(conn) -> dict[str, dict]:
    """Per repo, le chiavi rifiutate dal filtro: `{repo_key: {chiave: {"fp", "fields", "codes"}}}`. Solo `SELECT`."""
    return {repo: value for repo, value in _prefixed(conn, REFUSED_PREFIX).items() if isinstance(value, dict)}


def foreign(conn) -> list[str]:
    """I repo di un altro account (decisione 18), come li segna lo svuotatore."""
    return ghqueue.foreign(conn)


def duplicates(conn) -> dict[str, tuple[int, int]]:
    """Per repo, i doppioni visti dall'ultima scheda del repo mandata (decisione 7): altri Project «tollgate» e altre
    schede del repo. Solo i repo con almeno un doppione. Solo `SELECT`."""
    out = {}
    for row in conn.execute("SELECT repo_key, result FROM gh_queue WHERE kind = 'repo_card' AND result IS NOT NULL "
                            "ORDER BY repo_key").fetchall():
        try:
            result = load_json(row["result"], "gh_queue.result", dict)
        except DbError:
            continue
        found = tuple(n if boardview.is_count(n) else 0
                      for n in (result.get("duplicates"), result.get("duplicate_cards")))
        if any(found):
            out[row["repo_key"]] = found
    return out


def _fingerprint(payload: dict, fields: list[str], machine: tuple) -> str:
    """L'impronta dei soli campi che il filtro ha rifiutato (un nome non dichiarato, `?` o `payload`, vale come
    assente) e di ciò che la macchina non lascia uscire (`ghqueue.forbidden_now`): la chiave si riprova quando
    cambia uno di quei campi o la macchina (un altro nome utente), non quando cambia solo un altro campo."""
    text = json.dumps({"fields": {name: payload.get(name) for name in fields}, "machine": list(machine)},
                      ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


class _Refused:
    """Le chiavi rifiutate di un repo per un giro: si leggono una volta e le modifiche si applicano alla fine, sul
    valore riletto in una transazione (due produttori insieme non si cancellano a vicenda le chiavi)."""

    def __init__(self, conn, repo_key: str):
        self.conn, self.meta_key = conn, REFUSED_PREFIX + repo_key
        current = _meta(conn, self.meta_key)
        self.current = current if isinstance(current, dict) else {}
        self.add: dict[str, dict] = {}
        self.drop: set[str] = set()
        forbidden = ghqueue.forbidden_now()
        self.machine = (forbidden.home, forbidden.host, forbidden.user)

    def remembered(self, key: str, payload: dict) -> bool:
        """Vero se la chiave è stata rifiutata e i campi rifiutati hanno ancora gli stessi valori: un rifiuto dovuto
        al titolo del Project non si ripropone perché cambia `Ultima attività`."""
        entry = self.add.get(key, self.current.get(key))
        if not isinstance(entry, dict) or key in self.drop:
            return False
        fields = entry.get("fields")
        if not isinstance(fields, list):
            return False
        return entry.get("fp") == _fingerprint(payload, fields, self.machine)

    def note(self, key: str, payload: dict, result) -> None:
        if result.outcome == "skipped" and result.problems:
            fields = sorted({p.field for p in result.problems})
            self.add[key] = {"fp": _fingerprint(payload, fields, self.machine), "fields": fields,
                             "codes": sorted({p.code for p in result.problems})}
            self.drop.discard(key)
        elif result.outcome in _ACCEPTED:
            self.forget(key)

    def forget(self, key: str) -> None:
        self.add.pop(key, None)
        self.drop.add(key)

    def flush(self) -> None:
        if not self.add and not self.drop & set(self.current):
            return
        with tx(self.conn):
            row = self.conn.execute("SELECT value FROM meta WHERE key = ?", (self.meta_key,)).fetchone()
            try:
                value = load_json(row["value"], f"meta.{self.meta_key}", dict) if row is not None else {}
            except DbError:
                value = {}
            for key in self.drop:
                value.pop(key, None)
            value.update(self.add)
            if value:
                self.conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
                                  (self.meta_key, json.dumps(value, ensure_ascii=False, sort_keys=True)))
            else:
                self.conn.execute("DELETE FROM meta WHERE key = ?", (self.meta_key,))


def _submit(conn, state, cfg, kind: str, repo_key: str, issue, payload: dict, memory: _Refused, *, work, now,
            session, not_before=None):
    """`submit` con la memoria dei rifiuti: la chiave si calcola con `item_key` sul payload che si passa (i suoi
    campi sono titoli e numeri che `normalize` non cambia). `None` se la chiave è già stata rifiutata con gli stessi
    valori nei campi rifiutati."""
    key = ghqueue.item_key(kind, repo_key, issue, payload)
    if memory.remembered(key, payload):
        return None
    result = ghqueue.submit(conn, state, cfg, kind, repo_key, issue, payload, work=work, now=now, session=session,
                            not_before=not_before)
    memory.note(key, payload, result)
    return result


# --- valori ----------------------------------------------------------------------------------------------------------

def last_event_seq(conn) -> int:
    """Il `seq` dell'ultimo evento che non è `sync` di tutto il DB (0 senza eventi)."""
    row = conn.execute("SELECT seq FROM events WHERE type <> 'sync' ORDER BY seq DESC LIMIT 1").fetchone()
    return row["seq"] if row is not None else 0


def _opened_seq(conn, work: int, type_: str, field: str, ident) -> int:
    """Il `seq` dell'evento `type_` del lavoro con `data[field] == ident` (il più recente), 0 se archiviato."""
    for row in conn.execute("SELECT seq, data FROM events WHERE work = ? AND type = ? ORDER BY seq DESC",
                            (work, type_)).fetchall():
        try:
            data = load_json(row["data"], "events.data", dict)
        except DbError:
            continue
        if data.get(field) == ident:
            return row["seq"]
    return 0


def lead_seen(conn, session: str, *, now) -> None:
    """L'ora di un hook del coordinatore della sessione (D1): la chiama `run_hook` accanto a `sessions.touch`, solo
    per un hook senza `agent_id` che non è `SubagentStop`, e solo con il token delle bacheche presente."""
    _set_meta(conn, LEAD_SEEN_PREFIX + session, {"at": clock.fmt(now)})


def _effect_veto(conn, work: int) -> WaitItem | None:
    """L'ultimo veto degli effetti del lavoro (`veto` con `rule` `effects`, anche nato da un controllo che non si
    carica o va in errore), superato (D1) da un evento del lavoro dopo di lui di un tipo di `LEAD_EVENTS` o da un hook
    del coordinatore della stessa sessione dopo la sua ora (`board_lead_seen:`). Un hook di un subagente, o un
    evento che nasce da lui, non lo supera."""
    for row in conn.execute("SELECT seq, at, session, data FROM events WHERE work = ? AND type = 'veto' "
                            "ORDER BY seq DESC", (work,)).fetchall():
        try:
            data = load_json(row["data"], "events.data", dict)
        except DbError:
            continue
        if data.get("rule") != "effects":
            continue
        later = conn.execute(f"SELECT 1 FROM events WHERE work = ? AND seq > ? AND type IN "
                             f"({', '.join('?' * len(LEAD_EVENTS))}) LIMIT 1",
                             (work, row["seq"], *LEAD_EVENTS)).fetchone()
        seen = _meta(conn, LEAD_SEEN_PREFIX + row["session"]) if row["session"] else None
        seen_at = seen.get("at") if isinstance(seen, dict) else None
        superseded = later is not None or (isinstance(seen_at, str) and seen_at > row["at"])
        return WaitItem("effect_veto", str(row["seq"]), row["seq"], superseded)
    return None


def wait_items(conn, work_row, answered: set | None = None) -> list[WaitItem]:
    """Le cose che tengono il lavoro in attesa (decisione 4): i blocchi e le domande di `snapshot.waiting_items`, con
    il `seq` dell'evento che le ha aperte, più l'ultimo veto degli effetti (gli effetti `requested` non contano)."""
    work = work_row["id"]
    items = []
    for item in snapshot.waiting_items(conn, work, answered):
        if item["kind"] == "block":
            items.append(WaitItem("block", str(item["id"]), _opened_seq(conn, work, "block_opened", "id", item["id"]),
                                  False))
        elif item["kind"] == "question":
            items.append(WaitItem("question", str(item["id"]),
                                  _opened_seq(conn, work, "stop_asked", "tool_use_id", item["id"]), False))
    veto = _effect_veto(conn, work)
    if veto is not None:
        items.append(veto)
    return items


def _minute_or_none(at) -> str:
    try:
        return boardview.minute(at)
    except (TypeError, ValueError):
        return boardview.NONE_LABEL


def _values(conn, work_row, items: list[WaitItem], answered: set | None = None) -> dict[str, dict]:
    work, phase = work_row["id"], work_row["phase"]
    summary = snapshot.work_summary(conn, work_row, answered)
    turn = boardview.shown_turn(phase, items)
    tasks = dict(conn.execute("SELECT state, count(*) FROM tasks WHERE work = ? AND kind = 'plan' GROUP BY state",
                              (work,)).fetchall())
    total = sum(tasks.values())
    review = conn.execute("SELECT outcome, findings_confirmed FROM review_cycles WHERE work = ? "
                          "AND outcome IS NOT NULL AND outcome <> 'superseded' ORDER BY number DESC LIMIT 1",
                          (work,)).fetchone()
    blocks = conn.execute("SELECT count(*) FROM blocks WHERE work = ? AND closed IS NULL", (work,)).fetchone()[0]
    last = conn.execute("SELECT at FROM events WHERE work = ? AND type <> 'sync' ORDER BY seq DESC LIMIT 1",
                        (work,)).fetchone()
    tokens = summary["cost"]["tokens"]
    return {
        boardview.STATUS_FIELD: {"option": boardview.column(phase, turn)},
        "Fase": {"text": boardview.PHASE_LABELS.get(phase, boardview.NONE_LABEL)},
        "A chi tocca": {"text": boardview.TURN_LABELS.get(turn, boardview.NONE_LABEL)},
        "Livello": {"text": boardview.LEVEL_LABELS.get(summary["level"], boardview.NONE_LABEL)},
        "Taglia": {"text": boardview.SIZE_LABELS.get(summary["size"], boardview.NONE_LABEL)},
        # `<fatti>/<totali>` senza percentuale (decisione 9): non `boardview.ratio`
        "Task": {"text": f"{tasks.get('done', 0)}/{total}" if total else boardview.NONE_LABEL},
        "Revisione": {"text": boardview.review_label(tuple(review) if review is not None else None)},
        "Blocchi": {"number": blocks},
        "Token (migliaia)": {"number": tokens // 1000 if boardview.is_count(tokens) else 0},
        "PR": {"text": boardview.pr_label(summary["pr_number"], phase, work_row["closed_reason"])},
        "Ultima attività": {"text": _minute_or_none(last["at"]) if last is not None else boardview.NONE_LABEL},
        # D3: `Macchina` solo per un lavoro rivendicato da questa macchina; per gli altri il campo non si manda.
        **({boardview.MACHINE_FIELD: {"text": machine_id(conn)}} if _claimed(conn, work) else {}),
    }


def card_values(conn, work_row, *, now) -> dict[str, dict]:
    """I valori della scheda del lavoro, campo per campo, nella forma di `field_value.value` (`option`, `text`,
    `number`): `Status` e `A chi tocca` dal turno mostrato (`boardview.shown_turn`), `Task` sui task del piano,
    `Revisione` dall'ultimo ciclo con un esito (non `superseded`), `Ultima attività` dall'ultimo evento del lavoro
    che non è `sync`. `now` è l'ora del giro; i valori vengono tutti dallo stato."""
    return _values(conn, work_row, wait_items(conn, work_row))


# --- schede ----------------------------------------------------------------------------------------------------------

def _card_payload(title: str, target_issue: int, name: str, value: dict) -> dict:
    return {"project": title, "target": "issue", "issue": target_issue, "field": name, "value": value}


def _project_title(repo_key: str) -> str | None:
    """Il titolo della bacheca di progetto dal nome dello slug, minuscolo come il `repo_key` (come lo confronta
    `ghops.set_field`: con le maiuscole riparazione e controllo dell'account non scatterebbero)."""
    slug = outbound.repo_slug(repo_key)
    return boardview.project_title(slug[1]) if slug is not None else None


def _old(peek, now) -> bool:
    """La soglia dei campi morbidi si conta da `updated_at` della voce, che anche `mark_done` e `mark_failed`
    spostano: con tentativi falliti ripetuti il campo può restare indietro più di `SOFT_MIN_S` (costo piccolo)."""
    try:
        return (now - clock.parse(peek.updated_at)).total_seconds() >= SOFT_MIN_S
    except (TypeError, ValueError):
        return True


def _card(conn, state, cfg, repo_key: str, work_issue: int, target_issue: int, values: dict[str, dict],
          memory: _Refused, *, work, now, progress, session) -> list:
    title = _project_title(repo_key)
    if title is None:
        return []
    payloads = {name: _card_payload(title, target_issue, name, value) for name, value in values.items()}
    current = {name: ghqueue.peek(conn, ghqueue.item_key("field_value", repo_key, work_issue, payload))
               for name, payload in payloads.items()}

    def changed(name) -> bool:
        peek = current[name]
        return peek is None or peek.payload is None or peek.payload.get("value") != values[name]
    # I campi morbidi aspettano `SOFT_MIN_S` dall'ultima scrittura della loro voce, salvo un altro campo cambiato.
    hard = any(changed(name) for name in values if name not in boardview.SOFT_FIELDS)
    results = []
    for name, payload in payloads.items():
        if name in boardview.SOFT_FIELDS and not hard and changed(name) and current[name] is not None \
                and not _old(current[name], now):
            continue
        result = _submit(conn, state, cfg, "field_value", repo_key, work_issue, payload, memory, work=work,
                         now=now, session=session)
        if result is None:
            continue
        results.append(result)
        if name == boardview.STATUS_FIELD and result.outcome in _SENT and progress is not None:
            progress.signals += 1
    return results


def _work_card(conn, state, cfg, repo_key: str, work_row, values: dict[str, dict], memory: _Refused, *, now, progress,
               session) -> list:
    """La scheda del lavoro e, per il lavoro madre di un piano a fette con S1 nota, lo stesso `Status` sulla scheda
    di S1 (decisione 19: la fetta 1 non diventa mai un lavoro a sé, la sua scheda segue la madre, `Fatto` compreso)."""
    issue = work_row["issue"]
    results = _card(conn, state, cfg, repo_key, issue, issue, values, memory, work=work_row["id"], now=now,
                    progress=progress, session=session)
    first = slicing.first_issue(conn, work_row) if boardview.STATUS_FIELD in values else None
    if first is not None:
        results += _card(conn, state, cfg, repo_key, issue, first,
                         {boardview.STATUS_FIELD: values[boardview.STATUS_FIELD]}, memory, work=work_row["id"],
                         now=now, progress=progress, session=session)
    return results


def submit_work_card(conn, state, cfg, repo_key: str, work_row, values: dict[str, dict], *, now, progress=None,
                     session: str | None = None) -> list:
    """`submit_card` della scheda del lavoro, con la scheda di S1 che segue lo `Status` della madre (`board align`;
    il giro di `refresh` fa lo stesso con `_work_card`)."""
    memory = _Refused(conn, repo_key)
    try:
        return _work_card(conn, state, cfg, repo_key, work_row, values, memory, now=now, progress=progress,
                          session=session)
    finally:
        memory.flush()


def submit_card(conn, state, cfg, repo_key: str, work_issue: int, target_issue: int, values: dict[str, dict], *,
                work: int | None, now, progress=None, session: str | None = None) -> list:
    """Mette in coda i valori di una scheda della bacheca di progetto del repo, una voce `field_value` per campo, nel
    gruppo `work_issue` e sull'issue `target_issue`. Salta i payload già rifiutati dal filtro (stessa impronta) e i
    campi morbidi che cambiano da soli prima di `SOFT_MIN_S`. Dà i risultati di `submit`; `progress` conta le voci
    di `Status` messe in coda."""
    memory = _Refused(conn, repo_key)
    try:
        return _card(conn, state, cfg, repo_key, work_issue, target_issue, values, memory, work=work, now=now,
                     progress=progress, session=session)
    finally:
        memory.flush()


def ceded(conn, work: int) -> bool:
    """Un lavoro ceduto a un'altra macchina (decisione 25): `other_machine` tra le sue differenze in
    `board_reported`."""
    reported = _meta(conn, REPORTED_KEY)
    codes = reported.get(str(work)) if isinstance(reported, dict) else None
    return isinstance(codes, list) and "other_machine" in codes



# --- la macchina e l'allineamento (decisioni 25 e 26) ----------------------------------------------------------------

def machine_id(conn) -> str:
    """L'id di questa macchina: otto cifre esadecimali da `secrets`, scelte la prima volta e tenute in `meta`
    (`board_machine`). Mai dal nome dell'host o dell'utente: è l'unico segno della macchina che esce su GitHub."""
    current = _meta(conn, MACHINE_KEY)
    if isinstance(current, str) and _MACHINE_ID.fullmatch(current):
        return current
    with tx(conn):
        # Rilettura nella transazione: due processi insieme scelgono lo stesso id.
        row = conn.execute("SELECT value FROM meta WHERE key = ?", (MACHINE_KEY,)).fetchone()
        try:
            current = load_json(row["value"], f"meta.{MACHINE_KEY}") if row is not None else None
        except DbError:
            current = None
        if isinstance(current, str) and _MACHINE_ID.fullmatch(current):
            return current
        made = secrets.token_hex(4)
        conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (MACHINE_KEY, json.dumps(made)))
    return made


def _claimed(conn, work: int) -> bool:
    claimed = _meta(conn, CLAIMED_KEY)
    return isinstance(claimed, dict) and claimed.get(str(work)) is True


def _edit_meta(conn, key: str, change) -> None:
    """Riscrive il dizionario di `meta` sotto `key` con `change(valore)`, riletto in una transazione (due processi
    insieme non si cancellano le voci); un dizionario vuoto toglie la chiave."""
    with tx(conn):
        row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        try:
            value = load_json(row["value"], f"meta.{key}", dict) if row is not None else {}
        except DbError:
            value = {}
        change(value)
        if value:
            conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
                         (key, json.dumps(value, ensure_ascii=False, sort_keys=True)))
        else:
            conn.execute("DELETE FROM meta WHERE key = ?", (key,))


def _set_reported(conn, work: int, codes: list[str]) -> None:
    def change(value):
        if codes:
            value[str(work)] = list(codes)
        else:
            value.pop(str(work), None)
    _edit_meta(conn, REPORTED_KEY, change)


def _forget_work(conn, work: int) -> None:
    """Un lavoro chiuso: via le sue differenze da segnalare e il segno della rivendicazione, ma non la cessione
    (`other_machine`, rilievo I2): un giro che riguarda il lavoro chiuso (rifatto, insieme a un altro hook, dopo
    un'interruzione) non deve mandargli la scheda finale. La toglie solo `claim`; `reported()` guarda solo i lavori
    aperti. Scrive solo se c'è qualcosa da togliere."""
    work_key = str(work)
    reported = _meta(conn, REPORTED_KEY)
    codes = reported.get(work_key) if isinstance(reported, dict) else None
    if codes is not None and codes != ["other_machine"]:
        def keep_ceded(value):
            kept = value.get(work_key)
            if isinstance(kept, list) and "other_machine" in kept:
                value[work_key] = ["other_machine"]
            else:
                value.pop(work_key, None)
        _edit_meta(conn, REPORTED_KEY, keep_ceded)
    if _claimed(conn, work):
        _edit_meta(conn, CLAIMED_KEY, lambda value: value.pop(work_key, None))


def reported(conn) -> dict[int, list[str]]:
    """Le differenze da segnalare dei lavori aperti, per id del lavoro, solo codici di `boardview.DIFFERENCE_CODES`.
    Solo `SELECT`."""
    value = _meta(conn, REPORTED_KEY)
    if not isinstance(value, dict):
        return {}
    open_works = {row[0] for row in conn.execute("SELECT id FROM work_items WHERE phase <> 'closed'")}
    out = {}
    for work, codes in value.items():
        if not work.isdigit() or int(work) not in open_works or not isinstance(codes, list):
            continue
        known = [code for code in boardview.DIFFERENCE_CODES if code in codes]
        if known:
            out[int(work)] = known
    return dict(sorted(out.items()))


def board_on(conn, state, cfg, repo_key: str) -> bool:
    """Le bacheche lavorano su questo repo: token presente, `[board] enabled`, repo di github.com e dell'account. La
    condizione è una sola, quella della coda delle fette (`slicing.queue_on`)."""
    return slicing.queue_on(conn, state, cfg, repo_key)


def _work_tick(conn, work: int) -> int:
    """Il `seq` dell'ultimo evento del lavoro che non è `sync` (0 senza)."""
    row = conn.execute("SELECT seq FROM events WHERE work = ? AND type <> 'sync' ORDER BY seq DESC LIMIT 1",
                       (work,)).fetchone()
    return row["seq"] if row is not None else 0


def request_align(conn, state, cfg, work_row, *, now, session: str | None = None):
    """Mette in coda l'allineamento del lavoro (decisione 26): `issue` e `tick`; con la scheda (`[board]
    project_board` e `has_card`) la bacheca e la colonna che la scheda deve avere; sempre l'id di questa macchina,
    solo per il confronto con `Macchina` in `ghops.align` (minore 60: un lavoro non rivendicato cede solo a un id
    diverso dal proprio; la rivendicazione resta quella di `claim`). «Rifallo anche se è uguale»: se `submit` dà `kept` (nessun evento del lavoro dall'ultimo
    allineamento: è cambiato GitHub) la voce chiusa si riapre, anche abbandonata. Dà il risultato di `submit`, o
    `None` se le bacheche sono spente per il repo o il payload è già stato rifiutato dal filtro."""
    repo_key, work, issue = work_row["repo_key"], work_row["id"], work_row["issue"]
    if not board_on(conn, state, cfg, repo_key):
        return None
    payload = {"issue": issue, "tick": _work_tick(conn, work)}
    if cfg.get("board.project_board") and has_card(conn, repo_key, work_row):
        phase = work_row["phase"]
        payload["project"] = _project_title(repo_key)
        payload["status"] = boardview.column(phase, boardview.shown_turn(phase, wait_items(conn, work_row)))
    payload["machine"] = machine_id(conn)
    memory = _Refused(conn, repo_key)
    try:
        result = _submit(conn, state, cfg, "align", repo_key, issue, payload, memory, work=work, now=now,
                         session=session)
    finally:
        memory.flush()
    if result is not None and result.outcome == "kept":
        ghqueue.reopen(conn, result.key, now=now, include_abandoned=True)
    return result


def claim(conn, state, cfg, work_row, *, now, session: str | None = None):
    """Questa macchina prende il lavoro (decisione 25; la chiamano `start` e `adopt`): lo toglie dai ceduti, lo segna
    come rivendicato (`Macchina` sulla scheda), mette in coda la scheda intera riaprendo le voci già chiuse (anche
    abbandonate: lo chiede l'utente) e poi l'allineamento, che per O2 e O3 parte nello stesso svuotamento dopo le
    scritture della scheda. Niente rete. Dà il risultato di `request_align` (`None` con le bacheche spente)."""
    repo_key, work, issue = work_row["repo_key"], work_row["id"], work_row["issue"]
    if not board_on(conn, state, cfg, repo_key):
        return None
    machine_id(conn)

    def take(value):
        codes = value.get(str(work))
        if isinstance(codes, list):
            left = [c for c in codes if c != "other_machine"]
            if left:
                value[str(work)] = left
            else:
                value.pop(str(work), None)
    _edit_meta(conn, REPORTED_KEY, take)
    _edit_meta(conn, CLAIMED_KEY, lambda value: value.__setitem__(str(work), True))
    if cfg.get("board.project_board") and has_card(conn, repo_key, work_row):
        for result in submit_card(conn, state, cfg, repo_key, issue, issue, card_values(conn, work_row, now=now),
                                  work=work, now=now, session=session):
            if result.outcome == "kept":
                ghqueue.reopen(conn, result.key, now=now, include_abandoned=True)
    return request_align(conn, state, cfg, work_row, now=now, session=session)


def _column_changed(conn, item) -> bool:
    """Vero se la colonna del lavoro calcolata adesso è diversa da quella del payload dell'allineamento (o il lavoro
    non c'è più)."""
    wanted = item.payload.get("status") if isinstance(item.payload, dict) else None
    row = conn.execute("SELECT * FROM work_items WHERE id = ?", (item.work,)).fetchone() \
        if item.work is not None else None
    if row is None or wanted is None:
        return row is None
    phase = row["phase"]
    return boardview.column(phase, boardview.shown_turn(phase, wait_items(conn, row))) != wanted


def apply_align(conn, item, result, *, now) -> list[dict]:
    """Il risultato di un allineamento chiuso dallo svuotatore (decisione 26), nella sua transazione: `card_missing`,
    `status_moved` e `board_missing` si sistemano riaprendo (anche abbandonate) tutte le voci della scheda del
    lavoro, che ripartono nello stesso svuotamento; `issue_closed`, `other_machine` e `duplicate_board` si segnalano
    in `board_reported` e non si toccano; con `other_machine` (il lavoro è ceduto) non si sistema niente. Un lavoro
    senza differenze esce da `board_reported`. Dà le differenze per l'evento `sync`: `[{"code", "action"}]`, con
    `action` `fixed` o `reported`. Un risultato storto o un codice sconosciuto non entrano."""
    found = result.get("differences") if isinstance(result, dict) else None
    if not isinstance(found, list):
        return []
    codes = [code for code in boardview.DIFFERENCE_CODES if code in found]
    if "status_moved" in codes and _column_changed(conn, item):
        # Rilievo I3: la colonna è cambiata qui dopo la richiesta; la scheda nuova è già partita (O2) e la differenza
        # è con la colonna vecchia del payload, non con l'utente. Il prossimo allineamento la riguarda.
        codes.remove("status_moved")
    fixed = [] if "other_machine" in codes else [c for c in codes if c in boardview.FIXED_DIFFERENCES]
    if fixed and _project_title(item.repo_key) is not None:
        for key in _card_keys(item.repo_key, item.issue):
            ghqueue.reopen(conn, key, now=now, include_abandoned=True)
    if item.work is not None:
        _set_reported(conn, item.work, [c for c in codes if c not in fixed])
    return [{"code": c, "action": "fixed" if c in fixed else "reported"} for c in codes]


def wait_signals(conn, state, cfg, repo_key: str, work_row, *, now, progress=None, session: str | None = None,
                 answered: set | None = None, memory: _Refused | None = None) -> list:
    """Il segnale d'attesa del lavoro (decisioni 20 e 21): l'issue assegnata al login dell'agente mentre il turno
    mostrato (`boardview.shown_turn`) aspetta l'utente. La memoria è la voce `assignee` del lavoro (`ghqueue.peek`):
    con un'attesa e un episodio (`boardview.wait_episode`) maggiore di quello della voce, o senza voce, o con la voce
    a `no`, comincia un'attesa nuova (`yes` con l'episodio, anche se il turno non è mai tornato all'agente); con un
    episodio uguale o minore (la cosa più nuova si è chiusa e ne resta una già segnalata) niente; con il turno
    dell'agente (anche un lavoro chiuso) e la voce a `yes`, `no` con l'episodio della voce. Niente per un lavoro ceduto.
    `answered` e `memory` sono quelli del giro di `refresh`, se c'è; `progress` conta le voci messe in coda. Dà i
    risultati di `submit`."""
    if ceded(conn, work_row["id"]):
        return []
    work, phase, issue = work_row["id"], work_row["phase"], work_row["issue"]
    items = wait_items(conn, work_row, answered)
    key = ghqueue.item_key("assignee", repo_key, issue, {"issue": issue})
    peek = ghqueue.peek(conn, key)
    current = peek.payload if peek is not None and isinstance(peek.payload, dict) else {}
    episode = current.get("episode") if boardview.is_count(current.get("episode")) else None
    waiting = boardview.wait_episode(phase, items, _opened_seq(conn, work, "phase_change", "to", phase))
    if waiting is not None:
        if current.get("on") == "yes" and episode is not None and waiting <= episode:
            return []
        payload = {"issue": issue, "on": "yes", "episode": waiting}
    elif current.get("on") == "yes":
        payload = {"issue": issue, "on": "no", **({"episode": episode} if episode is not None else {})}
    else:
        return []
    own = memory is None
    memory = memory if memory is not None else _Refused(conn, repo_key)
    results = []
    try:
        # Decisione 20: con un'attesa nuova e Telegram attivo, prima la `notify` (N1: parte fra `delay`), poi
        # `assignee`. Se il giro si interrompe tra le due, l'episodio della voce `assignee` resta quello vecchio e il
        # giro dopo le rifà tutte e due (la `notify` uguale resta `kept`, con la sua scadenza).
        if waiting is not None and _telegram_on(state):
            reason = boardview.shown_turn(phase, items)
            notify = _submit(conn, state, cfg, "notify", repo_key, issue,
                             {"issue": issue, "reason": reason, "episode": waiting}, memory, work=work, now=now,
                             session=session, not_before=now + timedelta(seconds=_producer_delay(state)))
            if notify is not None:
                results.append(notify)
        result = _submit(conn, state, cfg, "assignee", repo_key, issue, payload, memory, work=work, now=now,
                         session=session)
    finally:
        if own:
            memory.flush()
    if result is None:
        return results
    if result.outcome in _SENT and progress is not None:
        progress.signals += 1
    return [*results, result]


# --- avvisi (decisione 23) -------------------------------------------------------------------------------------------

def notify_times(state) -> NotifyTimes | None:
    """I tempi degli avvisi: `NOTIFY_TIMES`, o in modo di test quelli di `TOLLGATE_NOTIFY_TIMES`
    (`"<delay>,<poll>,<horizon>,<life>"`, quattro numeri finiti e positivi); `None` in modo di test con la variabile
    assente o malformata (vale solo per `ghdrain.kick_notifier`, che allora non avvia niente)."""
    if not state.test_mode:
        return NOTIFY_TIMES
    raw = paths.test_env(state, NOTIFY_TIMES_ENV)
    if raw is None:
        return None
    try:
        values = [float(part) for part in raw.split(",")]
    except ValueError:
        return None
    if len(values) != 4 or not all(math.isfinite(v) and v > 0 for v in values):
        return None
    return NotifyTimes(*values)


def _producer_delay(state) -> float:
    """N1: il ritardo della `notify`, 120 s salvo in modo di test con una `TOLLGATE_NOTIFY_TIMES` valida."""
    return (notify_times(state) or NOTIFY_TIMES).delay


def _telegram_on(state) -> bool:
    """Gli avvisi su Telegram sono attivi: la chiave del bot e la chat presenti (solo `lstat`)."""
    return all(boardtoken.status(state, spec)[0] == "present" for spec in (boardtoken.TG_BOT, boardtoken.TG_CHAT))


def notify_skip(conn, item, *, now, delay: float = NOTIFY_TIMES.delay) -> str | None:
    """Perché la `notify` scaduta `item` non parte (decisione 23, N4), o `None`: `ended` se il lavoro non c'è più o è
    chiuso, se è ceduto a un'altra macchina (decisione 25, F2 della revisione finale), se il suo repo è di un altro
    account (`ghqueue.foreign`, decisione 18, F3), se il turno mostrato non aspetta più l'utente, o se l'episodio di adesso è minore di quello della voce (la
    cosa più nuova si è chiusa); `stale` se l'evento dell'episodio manca (archiviato) o se `now` è oltre la sua ora
    più `delay` più `NOTIFY_STALE_S`. La chiave e la chat (`no_telegram`) le guarda il notificatore. Solo `SELECT`."""
    row = conn.execute("SELECT * FROM work_items WHERE id = ?", (item.work,)).fetchone() \
        if item.work is not None else None
    if row is None or row["phase"] == "closed" or ceded(conn, row["id"]) \
            or item.repo_key in ghqueue.foreign(conn):
        return "ended"
    items = wait_items(conn, row)
    if boardview.shown_turn(row["phase"], items) not in ("user", "decision"):
        return "ended"
    current = boardview.wait_episode(row["phase"], items, _opened_seq(conn, row["id"], "phase_change", "to",
                                                                      row["phase"]))
    episode = item.payload.get("episode")
    if current is None or (boardview.is_count(episode) and current < episode):
        return "ended"
    event = conn.execute("SELECT at FROM events WHERE seq = ?", (episode,)).fetchone() \
        if boardview.is_count(episode) else None
    if event is None:
        return "stale"
    try:
        first_due = clock.parse(event["at"]) + timedelta(seconds=delay)
    except ValueError:
        return "stale"
    if now > first_due + timedelta(seconds=NOTIFY_STALE_S):
        return "stale"
    return None


def _card_keys(repo_key: str, issue: int) -> list[str]:
    title = _project_title(repo_key)
    return [ghqueue.item_key("field_value", repo_key, issue, _card_payload(title, issue, name, {}))
            for name in _CARD_FIELDS]


def has_card(conn, repo_key: str, row) -> bool:
    """La scheda del lavoro: taglia media o grande, o una voce `Status` già in coda (un lavoro sceso a piccolo la
    tiene fino a `Fatto`)."""
    if row["size"] in CARD_SIZES:
        return True
    title = _project_title(repo_key)
    status = _card_payload(title, row["issue"], boardview.STATUS_FIELD, {})
    return ghqueue.peek(conn, ghqueue.item_key("field_value", repo_key, row["issue"], status)) is not None


def _closed_since(conn, repo_key: str, after: int) -> list:
    """I lavori del repo chiusi con un `phase_change` verso `closed` di `seq` maggiore di `after`."""
    works = set()
    for row in conn.execute("SELECT e.work, e.data FROM events e JOIN work_items w ON w.id = e.work "
                            "WHERE e.type = 'phase_change' AND e.seq > ? AND w.repo_key = ? AND w.phase = 'closed'",
                            (after, repo_key)).fetchall():
        try:
            if load_json(row["data"], "events.data", dict).get("to") == "closed":
                works.add(row["work"])
        except DbError:
            continue
    return [conn.execute("SELECT * FROM work_items WHERE id = ?", (w,)).fetchone() for w in sorted(works)]


def _repo_card(conn, state, cfg, repo_key: str, open_rows: list, closing: bool, memory: _Refused, *, now,
               progress, session) -> int:
    """La scheda del repo sulla bacheca principale (decisione 6). Dà le voci messe in coda (0 o 1)."""
    slug = outbound.repo_slug(repo_key)
    phase = boardview.PHASE_LABELS.get(open_rows[0]["phase"], "") if open_rows else ""
    last = conn.execute("SELECT seq, at FROM events WHERE work IN (SELECT id FROM work_items WHERE repo_key = ?) "
                        "AND type <> 'sync' ORDER BY seq DESC LIMIT 1", (repo_key,)).fetchone()
    stamp = _minute_or_none(last["at"]) if last is not None else boardview.NONE_LABEL
    if stamp == boardview.NONE_LABEL:
        stamp = boardview.minute(clock.fmt(now))    # nessun lavoro: l'attività è l'hook di adesso, nel repo
    payload = {"main": boardview.MAIN_TITLE, "repo": slug[1], "phase": phase, "last": stamp,
               "tick": last["seq"] if last is not None else 0}
    # L'ultimo invio deciso dal produttore (`board_card_at:`, anche se il filtro l'ha rifiutato): la sua ora per la
    # soglia, la sua `phase` per dire se è cambiata. Le riaperture dello svuotatore non lo spostano.
    last_sent = _meta(conn, CARD_AT_PREFIX + repo_key)
    last_sent = last_sent if isinstance(last_sent, dict) else {}
    new_phase = "phase" not in last_sent or last_sent["phase"] != phase
    try:
        recent = (now - clock.parse(last_sent["at"])).total_seconds() < REPO_CARD_MIN_S
    except (TypeError, KeyError, ValueError):
        recent = False
    if not new_phase and not closing and recent:
        return 0
    result = _submit(conn, state, cfg, "repo_card", repo_key, None, payload, memory, work=None, now=now,
                     session=session)
    if result is None:
        return 0
    if result.outcome in _SENT or result.problems:
        _set_meta(conn, CARD_AT_PREFIX + repo_key, {"at": clock.fmt(now), "phase": phase})
    if result.outcome not in _SENT:
        return 0
    if new_phase and progress is not None:
        progress.signals += 1
    return 1


def _round(conn, state, cfg, repo_key: str, seen: dict | None, *, now, session, progress) -> tuple[int, int, bool]:
    """Un giro sui lavori guardati: `(lavori, voci messe in coda, attesa per un effetto aperta)`."""
    # Senza un giro prima (prima volta, bacheche appena accese) i chiusi non si guardano: sono del recupero (C6).
    closed = _closed_since(conn, repo_key, seen["seq"]) if seen is not None else []
    open_rows = conn.execute("SELECT * FROM work_items WHERE repo_key = ? AND phase <> 'closed' ORDER BY issue, id",
                             (repo_key,)).fetchall()
    open_issues = {row["issue"] for row in open_rows}
    project_board = cfg.get("board.project_board")
    # Le domande già risposte di tutto il DB: una scansione per giro, non due per lavoro.
    answered = snapshot.answered_ids(conn)
    memory = _Refused(conn, repo_key)
    submitted, effect_wait = 0, False
    try:
        # Prima i chiusi, poi gli aperti: un lavoro nuovo sulla stessa issue di uno appena chiuso vince.
        for row, is_open in [(r, False) for r in closed] + [(r, True) for r in open_rows]:
            # Decisione 25: per un lavoro ceduto a un'altra macchina niente, né scheda né segnali, nemmeno alla fine.
            if not ceded(conn, row["id"]):
                items = wait_items(conn, row, answered)
                if is_open:
                    # Anche per un lavoro senza scheda: il segnale d'attesa (`assignee`) vale per tutti (F4).
                    effect_wait = effect_wait or any(i.kind == "effect_veto" and not i.superseded for i in items)
                if project_board and has_card(conn, repo_key, row):
                    values = _values(conn, row, items, answered)
                    results = _work_card(conn, state, cfg, repo_key, row, values, memory, now=now,
                                         progress=progress, session=session)
                    submitted += sum(1 for r in results if r.outcome in _SENT)
                signals = wait_signals(conn, state, cfg, repo_key, row, now=now, progress=progress,
                                       session=session, answered=answered, memory=memory)
                submitted += sum(1 for r in signals if r.outcome in _SENT)
            if not is_open:
                # Decisione 26: le differenze da segnalare e la rivendicazione di un lavoro chiuso non servono più.
                _forget_work(conn, row["id"])
                if row["issue"] not in open_issues:
                    for key in _card_keys(repo_key, row["issue"]):
                        memory.forget(key)
        submitted += _repo_card(conn, state, cfg, repo_key, open_rows, bool(closed), memory, now=now,
                                progress=progress, session=session)
    finally:
        memory.flush()
    return len(closed) + len(open_rows), submitted, effect_wait


def _slices(conn, state, cfg, repo_key: str, *, now, session, progress) -> int:
    """Il passo delle fette di `refresh` (decisioni 6 e 19): `slicing.advance` mette in coda collegamenti e
    dipendenze; con `[board] project_board` le fette collegate senza scheda ricevono la loro, `Status` `Da fare`, nel
    gruppo del lavoro madre. Un errore (un piano illeggibile, un guasto del DB) è una riga in `board-errors.log`
    e non ferma il giro; un `BaseException` (lo scadere dell'hook) passa. Dà le voci messe in coda."""
    submitted = 0
    try:
        submitted += slicing.advance(conn, state, cfg, repo_key, now=now, session=session)
    except Exception as e:
        _log_error(state, e, now)
    if not cfg.get("board.project_board"):
        return submitted
    try:
        for work, mother, k, number in slicing.pending_cards(conn, repo_key):
            results = submit_card(conn, state, cfg, repo_key, mother, number,
                                  {boardview.STATUS_FIELD: {"option": boardview.COLUMNS[0]}}, work=work, now=now,
                                  progress=progress, session=session)
            submitted += sum(1 for r in results if r.outcome in _SENT)
            # Segnata anche se il filtro l'ha rifiutata (la memoria dei rifiuti non la ripropone); non con la coda
            # spenta nel frattempo.
            if all(r.outcome in _ACCEPTED or r.problems for r in results):
                slicing.mark_cards(conn, work, [k])
    except Exception as e:
        _log_error(state, e, now)
    return submitted


def _log_error(state, error: Exception, now) -> None:
    from . import ghdrain           # `ghdrain` importa `boards`: niente import in testa (come `runner`)
    ghdrain.log_error(state, error, (), now)


def refresh(conn, state, cfg, repo_key: str, *, now, session: str | None = None,
            progress: RefreshProgress | None = None) -> RefreshResult:
    """Un giro del produttore sul repo (decisione 12): le schede e i segnali d'attesa dei lavori guardati, poi la
    scheda del repo, poi `board_seen:`. Se durante il giro è nato un evento (un altro hook insieme: F2 della parte 1)
    il giro si rifà una volta, con il `seq` nuovo: i valori calcolati prima dell'evento non restano in coda.
    Il passo delle fette (`_slices`) gira prima dell'uscita «nessun evento nuovo». Un'eccezione lascia
    `board_seen:` com'era: l'hook dopo rifà il giro."""
    progress = progress if progress is not None else RefreshProgress()
    if not board_on(conn, state, cfg, repo_key):
        return RefreshResult(0, 0, True, progress.signals)
    # Le fette prima dell'uscita rapida: un'issue creata dallo svuotatore non è un evento (decisione 6).
    sliced = _slices(conn, state, cfg, repo_key, now=now, session=session, progress=progress)
    seq = last_event_seq(conn)
    seen = _meta(conn, SEEN_PREFIX + repo_key)
    seen = seen if isinstance(seen, dict) and boardview.is_count(seen.get("seq")) else None
    if seen is not None and seen["seq"] == seq and not seen.get("effect_wait"):
        return RefreshResult(0, sliced, False, progress.signals)
    works, submitted, effect_wait = _round(conn, state, cfg, repo_key, seen, now=now, session=session,
                                           progress=progress)
    submitted += sliced
    if last_event_seq(conn) != seq:
        seq = last_event_seq(conn)
        works, more, effect_wait = _round(conn, state, cfg, repo_key, seen, now=now, session=session,
                                          progress=progress)
        submitted += more
    _set_meta(conn, SEEN_PREFIX + repo_key, {"seq": seq, "effect_wait": effect_wait})
    return RefreshResult(works, submitted, False, progress.signals)
