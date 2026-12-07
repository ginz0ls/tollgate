"""Il produttore delle schede (C4b, decisioni 4, 6, 9, 12, 13 e 18): dallo stato locale ai valori delle bacheche,
messi in coda con `ghqueue.submit`. L'unico produttore di C4b (`COVERED_PRODUCERS` dei canarini).

`refresh` gira alla fine degli hook (`run_hook`, dopo `render`). Esce subito senza token, con `[board] enabled`
falso, con un remoto che non è di github.com, con un repo di un altro account (`ghqueue.foreign`) o se l'ultimo
evento che non è `sync` di tutto il DB (`last_event_seq`) è quello dell'ultimo giro riuscito (`board_seen:`), salvo
un'attesa per un effetto aperta (decisione 4: la sua fine può venire da un hook senza eventi). Nessuna scelta si fa
con un'ora: il `seq` letto all'inizio del giro si scrive alla fine, quindi un evento nato durante il giro lo vede il
giro dopo, e un giro interrotto si rifà. Guarda i lavori del repo non chiusi e quelli chiusi dopo l'ultimo giro (un
`phase_change` verso `closed` con `seq` più alto), prima i chiusi. La scheda del lavoro (bacheca di progetto,
`[board] project_board`) la ricevono i lavori `medium` e `large` e quelli che ne hanno già una; la scheda del repo
(bacheca principale) parte al più ogni `REPO_CARD_MIN_S` se cambiano solo `last` e `tick`, subito per un cambio di
`phase` o una chiusura.

Nei campi solo valori da elenchi chiusi (`boardview`), numeri, ore `AAAA-MM-GG HH:MM` e `#<n>`: mai titoli di task,
rilievi, ruling, note, veti, motivi dei blocchi, percorsi. Un payload rifiutato dal filtro si ricorda per chiave
(`board_refused:`, decisione 13) e non si ripropone finché non cambia. `refresh` non nomina mai lo svuotatore: il
via lo dà `run_hook` con `RefreshProgress.signals`."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from tollgate_analysis import boardview, outbound
from tollgate_analysis.boardview import WaitItem

from . import boardtoken, clock, ghqueue, snapshot
from .db import DbError, load_json, tx

REPO_CARD_MIN_S = 600
SOFT_MIN_S = 600
SEEN_PREFIX = "board_seen:"
REFUSED_PREFIX = "board_refused:"
FOREIGN_PREFIX = ghqueue.FOREIGN_PREFIX
CARD_AT_PREFIX = "board_card_at:"
# Le taglie che hanno la scheda sulla bacheca di progetto (decisione 9); un lavoro sceso più giù la tiene.
CARD_SIZES = ("medium", "large")
_ACCEPTED = ("queued", "kept", "replaced")
_SENT = ("queued", "replaced")
_CARD_FIELDS = (boardview.STATUS_FIELD, *boardview.WORK_FIELDS)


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
    """Il conto dei segnali (voci di `Status` e `repo_card` con `phase` cambiata, messe in coda come `queued` o
    `replaced`): lo tiene chi chiama, che lo legge anche se `refresh` finisce con un'eccezione (K2)."""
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
            session):
    """`submit` con la memoria dei rifiuti: la chiave si calcola con `item_key` sul payload che si passa (i suoi
    campi sono titoli e numeri che `normalize` non cambia). `None` se la chiave è già stata rifiutata con gli stessi
    valori nei campi rifiutati."""
    key = ghqueue.item_key(kind, repo_key, issue, payload)
    if memory.remembered(key, payload):
        return None
    result = ghqueue.submit(conn, state, cfg, kind, repo_key, issue, payload, work=work, now=now, session=session)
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


def _effect_veto(conn, work: int) -> WaitItem | None:
    """L'ultimo veto degli effetti del lavoro (`veto` con `rule` `effects`, anche nato da un controllo che non si
    carica o va in errore), superato da un evento del lavoro dopo di lui che non è `sync` o da un hook della stessa
    sessione dopo la sua ora (`session_seen`)."""
    for row in conn.execute("SELECT seq, at, session, data FROM events WHERE work = ? AND type = 'veto' "
                            "ORDER BY seq DESC", (work,)).fetchall():
        try:
            data = load_json(row["data"], "events.data", dict)
        except DbError:
            continue
        if data.get("rule") != "effects":
            continue
        later = conn.execute("SELECT 1 FROM events WHERE work = ? AND seq > ? AND type <> 'sync' LIMIT 1",
                             (work, row["seq"])).fetchone()
        seen = None
        if row["session"]:
            seen = conn.execute("SELECT last_seen FROM session_seen WHERE session = ?",
                                (row["session"],)).fetchone()
        superseded = later is not None or (seen is not None and seen["last_seen"] > row["at"])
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


def _card_keys(repo_key: str, issue: int) -> list[str]:
    title = _project_title(repo_key)
    return [ghqueue.item_key("field_value", repo_key, issue, _card_payload(title, issue, name, {}))
            for name in _CARD_FIELDS]


def _has_card(conn, repo_key: str, row) -> bool:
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


def refresh(conn, state, cfg, repo_key: str, *, now, session: str | None = None,
            progress: RefreshProgress | None = None) -> RefreshResult:
    """Un giro del produttore sul repo (decisione 12): le schede dei lavori guardati, poi la scheda del repo, poi
    `board_seen:`. Un'eccezione lascia `board_seen:` com'era: l'hook dopo rifà il giro."""
    progress = progress if progress is not None else RefreshProgress()
    if boardtoken.status(state)[0] != "present" or not cfg.get("board.enabled") \
            or outbound.repo_slug(repo_key) is None or repo_key in ghqueue.foreign(conn):
        return RefreshResult(0, 0, True, progress.signals)
    seq = last_event_seq(conn)
    seen = _meta(conn, SEEN_PREFIX + repo_key)
    seen = seen if isinstance(seen, dict) and boardview.is_count(seen.get("seq")) else None
    if seen is not None and seen["seq"] == seq and not seen.get("effect_wait"):
        return RefreshResult(0, 0, False, progress.signals)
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
            items = wait_items(conn, row, answered)
            if is_open:
                effect_wait = effect_wait or any(i.kind == "effect_veto" and not i.superseded for i in items)
            if project_board and _has_card(conn, repo_key, row):
                values = _values(conn, row, items, answered)
                results = _card(conn, state, cfg, repo_key, row["issue"], row["issue"], values,
                                memory, work=row["id"], now=now, progress=progress, session=session)
                submitted += sum(1 for r in results if r.outcome in _SENT)
            if not is_open and row["issue"] not in open_issues:
                for key in _card_keys(repo_key, row["issue"]):
                    memory.forget(key)
        submitted += _repo_card(conn, state, cfg, repo_key, open_rows, bool(closed), memory, now=now,
                                progress=progress, session=session)
    finally:
        memory.flush()
    _set_meta(conn, SEEN_PREFIX + repo_key, {"seq": seq, "effect_wait": effect_wait})
    return RefreshResult(len(closed) + len(open_rows), submitted, False, progress.signals)
