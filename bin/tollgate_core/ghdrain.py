"""Lo svuotamento della coda verso GitHub (C4a, decisioni 12-14, 17-19): mai in linea, mai due insieme.

Hook e comandi mettono solo in coda. `kick` (alla fine di un hook) avvia lo svuotatore staccato, `board drain`,
con un doppio `fork`; `board sync` svuota in primo piano con `force`. `drain` prende `LOCK_FILE` con `flock`
non bloccante (chi non lo prende non fa niente: due svuotatori non mandano mai due volte), abbandona le voci con il
payload illeggibile, si ferma davanti a un blocco attivo, poi manda le voci scadute in ordine di `id`, ricontrollando
ogni payload con il filtro (`outbound.check`, senza `normalize`) prima della chiamata. Nessuna transazione resta
aperta durante una chiamata a `gh`: ogni scrittura della coda sta in una transazione breve con il suo evento.

Lo svuotatore richiama `due()` finché dà voci con un (`id`, `rev`) non ancora provato e si ferma appena un giro
non manda niente (O3, decisione 22): una riga sostituita ha un `rev` nuovo, quindi riparte nello stesso svuotamento;
all'uscita, lasciato il lucchetto, ricontrolla una volta (R). Un fallimento, o una creazione trattenuta dalla prima
attesa, ferma il resto del gruppo della voce (`ghqueue.group_of`) per tutto lo svuotamento, non gli altri gruppi;
una sostituzione durante la chiamata lo ferma solo per il giro in corso. Lo svuotatore vede solo il canale `github`
(C4b, decisione 24). Quando una voce va `done`, le chiavi che `AFTER_DONE` dà per il suo tipo si riaprono nella
stessa transazione (O1, decisione 22: solo voci `done`) e, con un `rev` nuovo, partono nello stesso svuotamento. Un
tipo con `Op.prepare` legge com'era prima di scrivere: il «prima» si salva in una transazione breve prima della
scrittura e vale per tutti i tentativi (decisione 21). `rate_limit`, `auth` e la rete assente
fermano tutto lo svuotamento. Il blocco si decide dal client della chiamata fallita
(`CallFailed.client`), mai da quello dell'operazione. Dell'errore restano solo la classe nella coda e negli eventi
`sync`; un'eccezione che non è `CallFailed` va in `ERRORS_LOG` con il tipo e il messaggio redatto. Una voce di un
repo di un altro account (`ghops.ForeignRepo`, decisione 18 di C4b) non è un fallimento: si chiude senza invio
(`ghqueue.FOREIGN_RESULT`) e segna il repo (`ghqueue.set_foreign`).

Le voci del canale `telegram` (gli avvisi, C4b decisione 23) le manda solo il notificatore, `board notify-wait`
(`notify_loop`), con un suo lucchetto (`NOTIFY_LOCK`): lo avvia `kick_notifier` alla fine di un hook, con lo stesso
doppio `fork`. Dorme fino alla scadenza della voce più vicina, senza il DB aperto, ed esce quando non ne ha entro
`horizon`."""
from __future__ import annotations

import fcntl
import os
import sys
import time
import unicodedata
from dataclasses import dataclass, replace
from datetime import timedelta
from pathlib import Path
from typing import Callable

from tollgate_analysis import boardview, outbound

from . import boards, boardtoken, clock, db, ghcli, ghops, ghqueue, paths, telegram
from .db import tx
from .events import record_event

DRAIN_BUDGET_S = 120
SYNC_BUDGET_S = 600
CALL_TIMEOUT_S = 20
KICK_INTERVAL_S = 30
RATE_LIMIT_MAX_S = 3600
LOCK_FILE = "board-drain.lock"
STAMP_FILE = "board-drain.stamp"
ERRORS_LOG = "board-errors.log"
KICK_ENV = "TOLLGATE_BOARD_KICK"
# Il notificatore degli avvisi su Telegram (C4b, decisione 23): il suo lucchetto, l'ora d'avvio scritta da
# `kick_notifier` e l'ora d'uscita scritta dal notificatore.
NOTIFY_LOCK = "board-notify.lock"
NOTIFY_STAMP = "board-notify.stamp"
NOTIFY_EXIT = "board-notify.exit"
# K1: nessun avvio se l'ultimo ha meno di tanti secondi e non ha un'uscita scritta dopo.
NOTIFY_KICK_S = 5
# N2: le prove del lucchetto del notificatore, e l'attesa tra una e l'altra.
NOTIFY_LOCK_TRIES = 5
NOTIFY_LOCK_WAIT_S = 0.2
# N5 (I2 della revisione): il notificatore esce dopo tanti passi falliti di fila senza un fallimento registrato su
# una voce (DB che non si apre, esito di un invio che non si scrive); K1 lo riavvia al prossimo hook.
NOTIFY_MAX_FAILURES = 5
# Al più tanti caratteri del messaggio di un errore in `ERRORS_LOG`.
ERROR_TEXT_MAX = 500
# Il limite dei descrittori da chiudere nel nipote.
_FD_LIMIT = 65536

_clock = time.monotonic          # sostituito nei test, come `ghops._clock`


def _repo_card_after(conn, item: ghqueue.QueueItem) -> list[str]:
    """La scheda del repo della voce (`Aspettano te` conta le issue assegnate): solo `item_key`, mai un errore."""
    return [ghqueue.item_key("repo_card", item.repo_key, None, {"main": boardview.MAIN_TITLE})]


# O1 (decisione 22): tipo -> le chiavi da riaprire quando una sua voce va `done`, nella transazione di `mark_done`:
# una funzione che solleva annulla anche la chiusura della voce, quindi qui solo letture e `item_key`. Nessun tipo
# riaperto è a sua volta una chiave (niente catene). C5 vi aggiunge le sue dipendenze.
AFTER_DONE: dict[str, Callable[[object, ghqueue.QueueItem], list[str]]] = {"assignee": _repo_card_after}
# Decisione 21: i tipi il cui «prima» (`ghqueue.prep`) si cancella quando una loro voce va `done`, e per quale
# payload. Un abbandono non lo cancella: `board retry` di un `no` abbandonato toglie ancora l'assegnazione.
CLEARS_PREP: dict[str, Callable[[dict], bool]] = {"assignee": lambda payload: payload.get("on") == "no"}


@dataclass(frozen=True)
class DrainResult:
    """Le voci di questo svuotamento: `done` chiuse, `retry` fallite e in attesa, `abandoned` abbandonate (anche
    con il payload illeggibile), `skipped` abbandonate dal filtro; `blocked` e `until` il blocco attivo alla fine.
    `locked` vero se un altro svuotatore aveva il lucchetto (niente fatto). Una voce chiusa senza invio perché il
    repo è di un altro account (decisione 18) non sta in nessun contatore."""
    done: int
    retry: int
    abandoned: int
    skipped: int
    blocked: str | None
    until: str | None
    locked: bool = False


def log_error(state, error: BaseException, secrets: tuple, at) -> None:
    """Una riga in `ERRORS_LOG`: l'ora, il tipo dell'eccezione e il messaggio redatto (mai il valore dei segreti di
    `secrets`, i `Secret` del token, della chiave del bot e della chat; i nulli non contano), senza caratteri di
    controllo e al più `ERROR_TEXT_MAX` caratteri."""
    secrets = tuple(s for s in secrets if s is not None)
    text = "".join(" " if unicodedata.category(c) == "Cc" else c for c in ghcli.redact(str(error), secrets))
    text = text[:ERROR_TEXT_MAX]
    try:
        fd = os.open(state.root / ERRORS_LOG, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8", errors="backslashreplace") as f:
            f.write(f"{clock.fmt(at)} {type(error).__name__}: {text}\n")
    except OSError:
        pass


def _sync(conn, item_id: int, kind: str, work, outcome: str, attempts: int, error_class, at, **extra) -> None:
    """L'evento `sync` di una voce (decisione 18): mai testo libero, mai il payload."""
    data = {"item": item_id, "kind": kind, "outcome": outcome, "attempts": attempts, "error_class": error_class,
            **extra}
    try:
        record_event(conn, "sync", data, now=at, work=work)
    except ValueError:              # il lavoro della voce non c'è più: l'evento resta, senza lavoro
        record_event(conn, "sync", data, now=at)


def _row(conn, ident: int):
    """Le colonne che `QueueItem` non porta (solo `SELECT`)."""
    return conn.execute("SELECT kind, work, attempts, updated_at FROM gh_queue WHERE id = ?", (ident,)).fetchone()


def _rate_limit_until(conn, retry_after_s, at):
    """La scadenza del blocco `rate_limit` e i suoi `strikes`: il blocco di prima (anche scaduto) porta i suoi."""
    previous = ghqueue.block(conn)
    strikes = (previous["strikes"] if previous is not None and previous["reason"] == "rate_limit" else 0) + 1
    wait = max(retry_after_s or 0, ghcli.RATE_LIMIT_MIN_S * 2 ** (max(strikes, 1) - 1))
    return at + timedelta(seconds=min(wait, RATE_LIMIT_MAX_S)), strikes


def _held_by_first_wait(conn, item: ghqueue.QueueItem, at) -> bool:
    """S22, in ogni svuotamento: una creazione che ricontrolla prima (`check_first`) e che è già fallita aspetta la
    prima attesa dall'ultimo fallimento, ma solo dopo un guasto passeggero (`transient`: un 500, un timeout), quando
    GitHub può averla applicata senza mostrarla ancora nella lettura. Serve anche senza `force`: un fallimento non
    contato sotto `force` (stato nullo) lascia `next_at` nel passato, e lo svuotamento che l'hook avvia subito dopo
    `board sync` la troverebbe scaduta (nei 60 s `kick` avvia al più uno svuotatore ogni `KICK_INTERVAL_S`, che non
    fa niente). Dopo `auth`, `rate_limit` o `rejected` non l'ha applicata: rimediato il guasto, `board sync` la
    ritenta subito."""
    if ghops.OPS[item.kind].repeat != "check_first" or item.error_class != "transient":
        return False
    failed_at = clock.parse(_row(conn, item.id)["updated_at"])
    return failed_at + timedelta(seconds=ghqueue.RETRY_DELAYS_S[0]) > at


def _take_lock(state, name: str = LOCK_FILE):
    """Il descrittore del lucchetto `name` (quello dello svuotatore, o `NOTIFY_LOCK`) con il PID scritto, o `None`
    se lo tiene un altro processo."""
    fd = os.open(state.root / name, os.O_RDWR | os.O_CREAT | os.O_CLOEXEC, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        return None
    except BaseException:
        os.close(fd)
        raise
    os.ftruncate(fd, 0)
    os.write(fd, f"{os.getpid()}\n".encode())
    return fd


def _release_lock(fd) -> None:
    try:
        os.ftruncate(fd, 0)
    finally:
        os.close(fd)                # chiudere toglie il lucchetto


def drain(state, *, budget: float, force: bool, now=None) -> DrainResult:
    """Uno svuotamento. `force` (`board sync`) prova anche con un blocco `auth` o `auth_agent` (mai con un
    `rate_limit` non scaduto), ignora le attese salvo la prima di una creazione già fallita (S22), e un fallimento
    senza stato HTTP non conta il tentativo. Con `now` dato vale quell'ora per tutto lo svuotamento (test).
    Senza token delle bacheche non manda niente (decisione 6).

    I giri (O3) finiscono quando `due()` non dà più voci non provate, o quando un giro non manda niente; allora,
    lasciato il lucchetto, il ricontrollo (R, una volta sola) guarda se nel frattempo è arrivata una voce non provata
    (anche una riga sostituita dopo il suo invio) e, se il lucchetto è libero, riprende i giri. Non dopo un blocco,
    la rete assente, il budget finito o un giro che non ha mandato niente."""
    paths.ensure_dirs(state)
    lock = _take_lock(state)
    if lock is None:
        return DrainResult(0, 0, 0, 0, None, None, locked=True)
    deadline = _clock() + budget
    conn = None
    try:
        try:
            secret = boardtoken.read(state)
            if secret is None:
                if boardtoken.status(state)[0] == "present":
                    # Un file sicuro con un contenuto che `set` non accetterebbe: `kick` non avvia per questo.
                    log_error(state, ValueError("token delle bacheche non leggibile: rifallo con board token set"),
                              (), now if now is not None else clock.now())
                return DrainResult(0, 0, 0, 0, None, None)
            conn = db.open_db(state)
            run = _Run(state, conn, secret, deadline=deadline, force=force, now=now)
            end = run.passes()
        finally:
            _release_lock(lock)
        if end == DRAINED and run.untried():
            lock = _take_lock(state)
            # Libero: si riprende con i giri. Preso da un altro svuotatore: le voci nuove le manda lui.
            if lock is not None:
                try:
                    run.passes()
                finally:
                    _release_lock(lock)
        return run.result()
    finally:
        if conn is not None:
            conn.close()


# Come `_one` lascia il gruppo della voce (D7): `None` il gruppo va avanti; `FAILED` (voce fallita) e `HELD`
# (trattenuta dalla prima attesa, non mandata) lo fermano per tutto lo svuotamento; `REPLACED` (riga sostituita dopo
# la lettura o durante la chiamata) solo per il giro in corso: nel giro dopo la riga nuova non è provata e parte.
FAILED, HELD, REPLACED = "failed", "held", "replaced"
# Come finiscono i giri: solo `DRAINED` (l'ultima chiamata a `due()` non ha dato voci non provate) vale il
# ricontrollo; `STALLED` un giro che non ha mandato niente, `CLOSED` un blocco, la rete assente o il budget.
DRAINED, STALLED, CLOSED = "drained", "stalled", "closed"


class _Run:
    """Uno svuotamento: la connessione, un solo `Clients`, la scadenza del budget e ciò che i giri ricordano, anche
    dopo il ricontrollo: le voci provate (`id`, `rev`) e i gruppi fermi."""

    def __init__(self, state, conn, secret, *, deadline: float, force: bool, now):
        self.state, self.conn, self.secret = state, conn, secret
        self.deadline, self.force, self.now = deadline, force, now
        self.counts = {"done": 0, "retry": 0, "abandoned": 0, "skipped": 0}
        self.tried: set[tuple[int, int]] = set()
        self.stopped: set[tuple] = set()
        self.cl = None

    def at(self):
        return self.now if self.now is not None else clock.now()

    def untried(self) -> list[ghqueue.QueueItem]:
        """Una chiamata a `due()`: le voci scadute con un (`id`, `rev`) non ancora provato in questo svuotamento."""
        return [item for item in ghqueue.due(self.conn, now=self.at(), force=self.force)
                if (item.id, item.rev) not in self.tried]

    def passes(self) -> str:
        """Gli scarti illeggibili, il blocco, poi i giri: `DRAINED`, `STALLED` o `CLOSED`."""
        conn, at = self.conn, self.at
        # Un payload illeggibile fermerebbe il suo gruppo in silenzio: si abbandona, con il `rev` letto.
        for ident, rev in ghqueue.broken(conn):
            row = _row(conn, ident)
            with tx(conn):
                if ghqueue.abandon(conn, ident, now=at(), rev=rev):
                    _sync(conn, ident, row["kind"], row["work"], "abandoned", row["attempts"], None, at())
                    self.counts["abandoned"] += 1
        active = ghqueue.active_block(conn, now=at())
        if active is not None and (active["reason"] == "rate_limit" or not self.force):
            return CLOSED
        if self.cl is None:
            tmp = self.state.root / "tmp"
            tmp.mkdir(mode=0o700, exist_ok=True)
            os.chmod(tmp, 0o700)
            # Un solo `Clients` per svuotamento: la sua `cache` tiene i `Viewer`, i Project, i campi e l'ora
            # dell'ultima scrittura (l'attesa di `WRITE_GAP_S` vale anche tra due voci).
            self.cl = ghops.Clients(self.state, self.secret, tmp, CALL_TIMEOUT_S, {})
        while True:
            items = self.untried()
            if not items:
                return DRAINED
            sent, paused = False, set()
            for item in items:
                # Si comincia una voce solo se resta almeno il tempo di una chiamata. Lo svuotamento può sforare il
                # budget: un'operazione fa più chiamate (di solito da 2 a 6, ognuna con il suo `CALL_TIMEOUT_S`), e
                # una lista paginata letta prima di una creazione arriva a `ghops.MAX_PAGES` pagine. Un timeout
                # chiude lo svuotamento (rete assente), quindi lo sforamento viene da chiamate lente che riescono:
                # di solito qualche decina di secondi, al limite molti minuti.
                if self.deadline - _clock() < CALL_TIMEOUT_S:
                    return CLOSED
                group = ghqueue.group_of(item.kind, item.repo_key, item.issue)
                if group in self.stopped or group in paused:
                    continue
                try:
                    outcome, effect, whole = _one(conn, self.cl, self.state, item, force=self.force, at=at)
                except Exception as e:      # in qualunque punto della voce: la voce fallisce, gli altri gruppi vanno
                    log_error(self.state, e, (self.secret,), at())
                    outcome, effect, whole = _failed(conn, item, ("transient", False, None, None), force=self.force,
                                                     at=at())
                if effect != HELD:
                    self.tried.add((item.id, item.rev))
                    sent = True
                if outcome is not None:
                    self.counts[outcome] += 1
                if effect in (FAILED, HELD):
                    self.stopped.add(group)
                elif effect == REPLACED:
                    paused.add(group)
                if whole:
                    return CLOSED
            if not sent:
                return STALLED

    def result(self) -> DrainResult:
        final = ghqueue.active_block(self.conn, now=self.at())
        c = self.counts
        return DrainResult(c["done"], c["retry"], c["abandoned"], c["skipped"], final and final["reason"],
                           final and final["until"])


# Il client di cui un blocco `auth` dice che l'accesso è negato: un successo lo toglie solo se l'operazione lo usa.
_BLOCK_CLIENT = {"auth": "board", "auth_agent": "agent"}


def _one(conn, cl, state, item: ghqueue.QueueItem, *, force: bool, at) -> tuple[str | None, str | None, bool]:
    """Una voce: `(contatore o None, effetto sul gruppo, ferma lo svuotamento)`, con l'effetto `None`, `FAILED`,
    `HELD` o `REPLACED`. Ogni riga della coda si scrive insieme al suo evento `sync`, in una transazione breve, mai
    durante la chiamata a `gh`."""
    slug = outbound.repo_slug(item.repo_key)
    if item.kind not in outbound.KINDS or item.kind not in ghops.OPS or slug is None:
        # Un tipo che questa versione conosce ma non sa mandare, o un repo che non è di github.com (un tipo
        # sconosciuto `due` non lo dà: decisione 11).
        with tx(conn):
            if ghqueue.abandon(conn, item.id, now=at(), rev=item.rev):
                _sync(conn, item.id, item.kind, item.work, "abandoned", item.attempts, None, at())
                return "abandoned", None, False
        return None, REPLACED, False            # sostituita dopo la lettura: la testa del gruppo è ancora lì
    if _held_by_first_wait(conn, item, at()):
        return None, HELD, False
    problems = outbound.check(item.kind, item.payload, ghqueue.forbidden_now())
    if problems:
        with tx(conn):
            if ghqueue.abandon(conn, item.id, now=at(), rev=item.rev):
                _sync(conn, item.id, item.kind, item.work, "skipped", 0, None, at(), reason="forbidden",
                      problems=[{"field": p.field, "code": p.code} for p in problems])
                return "skipped", None, False
        return None, REPLACED, False            # sostituita dopo la lettura: la testa del gruppo è ancora lì
    ref_key = None
    if item.kind == "field_value" and item.payload.get("target") == "draft":
        ref_key = ghqueue.item_key("draft", item.repo_key, item.issue, {"project": item.payload.get("project")})
    op = ghops.OPS[item.kind]
    target = ghops.Target(slug[0], slug[1], item.repo_key, item.issue, item.key, ref_key, item.error_class)
    try:
        target = _prepared(conn, cl, op, target, item.payload)
        result = op.run(cl, target, item.payload)
    except ghops.ForeignRepo:
        # Un repo di un altro account (decisione 18): non è un fallimento. La voce si chiude senza invio, il repo
        # si segna e `boards.refresh` non lavora più su di lui; nessun contatore la conta.
        with tx(conn):
            if not ghqueue.mark_done(conn, item.id, item.rev, ghqueue.FOREIGN_RESULT, now=at()):
                return None, REPLACED, False    # sostituita durante la chiamata: ripassa con il payload nuovo
            _sync(conn, item.id, item.kind, item.work, "skipped", item.attempts, None, at(), reason="foreign")
            ghqueue.set_foreign(conn, item.repo_key, now=at())
        return None, None, False
    except ghops.CallFailed as e:
        # La classe, lo stato nullo («rete assente», solo per `transient`), il client e l'attesa.
        return _failed(conn, item, (e.error_class, e.error_class == "transient" and e.status is None, e.client,
                                    e.retry_after_s), force=force, at=at())
    with tx(conn):
        if not ghqueue.mark_done(conn, item.id, item.rev, result, now=at()):
            return None, REPLACED, False        # sostituita durante la chiamata: ripassa con il payload nuovo
        # C4b, decisione 26: le differenze di un allineamento (solo codici) nell'evento, e le correzioni (le voci
        # della scheda riaperte, che ripartono in questo svuotamento) nella stessa transazione.
        extra = {"differences": boards.apply_align(conn, item, result, now=at())} if item.kind == "align" else {}
        _sync(conn, item.id, item.kind, item.work, "done", item.attempts, None, at(), **extra)
        clears = CLEARS_PREP.get(item.kind)
        if clears is not None and clears(item.payload):
            ghqueue.clear_prep(conn, item.key)
        # O1: le voci da riaprire dopo questo successo, nella stessa transazione; un'abbandonata resta ferma.
        after = AFTER_DONE.get(item.kind)
        for key in after(conn, item) if after is not None else ():
            ghqueue.reopen(conn, key, now=at())
        # Un successo azzera gli `strikes` di un limite scaduto (ogni successo verso GitHub) e toglie il blocco
        # `auth`/`auth_agent` che `force` ha scavalcato, solo se l'operazione usa quel client (F5, decisione 10).
        current = ghqueue.block(conn)
        if current is not None and (current["reason"] == "rate_limit"
                                    or _BLOCK_CLIENT[current["reason"]] in op.clients):
            ghqueue.clear_block(conn)
    return "done", None, False


def _prepared(conn, cl, op: ghops.Op, target: ghops.Target, payload: dict) -> ghops.Target:
    """Il bersaglio con il «prima» (decisione 21): quello salvato per la chiave, altrimenti `op.prepare`, il cui
    risultato non nullo si salva subito, in una transazione sua, prima della scrittura. Un fallimento di `prepare` è
    un fallimento della voce, senza «prima»."""
    if op.prepare is None:
        return target
    before = ghqueue.prep(conn, target.key)
    if before is None:
        before = op.prepare(cl, target, payload)
        if before is not None:
            ghqueue.set_prep(conn, target.key, before)
    return replace(target, prepared=before)


def _failed(conn, item: ghqueue.QueueItem, failure: tuple, *, force: bool, at) -> tuple[str | None, str, bool]:
    """Il fallimento di una voce: blocco, tentativo, evento. Ferma sempre il gruppo (`FAILED`); `rate_limit`, `auth`
    e la rete assente fermano lo svuotamento."""
    cls, offline, client, retry_after_s = failure
    whole = cls in ("rate_limit", "auth") or offline
    # `rate_limit` e `auth` non contano un tentativo; la rete assente sì, salvo sotto `force` (il modello nella
    # sandbox senza rete non abbandona le voci).
    count = cls in ("transient", "rejected") and not (offline and force)
    with tx(conn):
        if cls == "rate_limit":
            until, strikes = _rate_limit_until(conn, retry_after_s, at)
            ghqueue.set_block(conn, "rate_limit", until=until, strikes=strikes)
        elif cls == "auth":
            # Il client della chiamata fallita: `item` e `field_value` leggono l'issue con l'agente.
            ghqueue.set_block(conn, "auth" if client == "board" else "auth_agent", until=None, strikes=1)
        outcome = ghqueue.mark_failed(conn, item.id, cls, now=at, count=count, rev=item.rev)
        if outcome == "ignored":
            return None, FAILED, whole
        attempts = _row(conn, item.id)["attempts"]
        if outcome == "abandoned":
            _sync(conn, item.id, item.kind, item.work, "abandoned", attempts, cls, at)
            return "abandoned", FAILED, whole
        if item.error_class is None:            # il primo `retry` della voce, non ogni tentativo
            _sync(conn, item.id, item.kind, item.work, "retry", attempts, cls, at)
    return "retry", FAILED, whole


def _stamp_recent(path: Path, now) -> bool:
    try:
        last = clock.parse(path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return False
    return abs((now - last).total_seconds()) < KICK_INTERVAL_S


def kick(conn, state, *, now, urgent: bool = False) -> bool:
    """Avvia lo svuotatore staccato se il token è presente, una voce è scaduta, nessun blocco è attivo e l'ultimo
    avvio ha più di `KICK_INTERVAL_S` secondi; con `urgent` (un segnale sulla bacheca in coda, K2) il timbro non
    conta: il lucchetto tiene comunque uno svuotatore solo. In modo di test solo con `TOLLGATE_BOARD_KICK=1`. Non
    chiama mai `gh` e non solleva mai: dice se l'ha avviato."""
    try:
        if state.test_mode and paths.test_env(state, KICK_ENV) != "1":
            return False
        stamp = state.root / STAMP_FILE
        if not urgent and _stamp_recent(stamp, now):
            return False
        if boardtoken.status(state)[0] != "present":
            return False
        if ghqueue.active_block(conn, now=now) is not None or not ghqueue.due(conn, now=now):
            return False
        if boardtoken.read(state) is None:      # un contenuto non valido: uno svuotatore non farebbe niente
            return False
        stamp.write_text(clock.fmt(now) + "\n", encoding="utf-8")
        _spawn([sys.executable, "-B", str(db.BIN_PATH), "board", "drain"])
        return True
    except Exception:
        return False


def _spawn(argv: list[str]) -> None:
    """Lancia `argv` staccato con un doppio `fork`. Non `subprocess.Popen`: l'oggetto resterebbe vivo nel hook, che
    dovrebbe aspettarlo (o lasciare uno zombie e un `ResourceWarning`), e il figlio resterebbe nel gruppo del hook,
    che il cane da guardia del wrapper può fermare. Qui il primo figlio apre una sessione sua, rifà `fork` ed esce
    subito con `os._exit` (mai `sys.exit`, che rieseguirebbe la chiusura del padre: `unittest`, la connessione); il
    padre lo raccoglie con `waitpid`, quindi nessuno zombie. Il nipote, figlio di nessuno, mette 0-2 su `/dev/null`,
    chiude il resto ed esegue `argv`. Ogni ramo figlio finisce in `os._exit`: se `execv` fallisce, il nipote non
    torna mai nel codice del chiamante (D3)."""
    pid = os.fork()
    if pid:
        os.waitpid(pid, 0)
        return
    try:
        os.setsid()
        if os.fork():
            os._exit(0)
        devnull = os.open(os.devnull, os.O_RDWR)
        for fd in (0, 1, 2):
            os.dup2(devnull, fd)
        try:
            limit = os.sysconf("SC_OPEN_MAX")
        except (ValueError, OSError):
            limit = _FD_LIMIT
        # Al più `_FD_LIMIT`: senza `close_range` (Python 3.11) `closerange` chiude uno per uno.
        os.closerange(3, min(limit, _FD_LIMIT) if limit > 3 else _FD_LIMIT)
        os.execv(argv[0], argv)
    finally:
        os._exit(127)


# --- Il notificatore degli avvisi su Telegram (C4b, decisione 23) ------------------------------------------------

@dataclass(frozen=True)
class NotifyResult:
    """Le voci `telegram` di un notificatore: `sent` mandate, `skipped` saltate (decisione 23, N4: non sono
    fallimenti), `retried` i fallimenti con un'attesa (ognuno), `abandoned` abbandonate (anche illeggibili o di un repo
    che non è di github.com); `exit_reason` `none` (nessuna voce entro `horizon`), `life` (al tetto, con un
    successore se legge una voce entro `horizon`), `locked` (un altro notificatore), `no_token` (senza token delle
    bacheche), `errors` (`NOTIFY_MAX_FAILURES` passi falliti di fila senza un fallimento registrato). `sent` conta
    i messaggi partiti, anche se l'esito non si è scritto."""
    sent: int
    skipped: int
    retried: int
    abandoned: int
    exit_reason: str


# Gli esiti di un passo del notificatore (oltre a un numero di secondi da dormire).
_EXIT, _AGAIN = "exit", "again"


def _read_line(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8").strip()
    except (OSError, ValueError):
        return None


def _write_exit(state, at) -> None:
    """N2: l'ora d'uscita del notificatore in `NOTIFY_EXIT` (K1 la confronta con `NOTIFY_STAMP`)."""
    try:
        (state.root / NOTIFY_EXIT).write_text(clock.fmt(at) + "\n", encoding="utf-8")
    except OSError:
        pass


class _Notifier:
    """Un notificatore: i tempi, l'orologio, i contatori e i segreti dell'ultimo passo (per redigere il registro).
    Il DB si apre e si chiude a ogni passo e intorno a ogni invio (N6)."""

    def __init__(self, state, times: boards.NotifyTimes, now_fn, sleep_fn, opener):
        self.state, self.times, self.now_fn, self.sleep_fn, self.opener = state, times, now_fn, sleep_fn, opener
        self.counts = {"sent": 0, "skipped": 0, "retried": 0, "abandoned": 0}
        self.secrets: tuple = ()
        self.item: ghqueue.QueueItem | None = None      # la voce del passo in corso (N5)
        # I1 della revisione: (`id`, `rev`) -> risultato delle voci mandate il cui `mark_done` non si è scritto: non
        # si rimandano, si riprova solo `mark_done`.
        self.sent: dict[tuple[int, int], dict] = {}
        self.failures = 0                               # passi falliti di fila senza registrazione (I2)
        self.start = now_fn()

    def result(self, reason: str) -> NotifyResult:
        c = self.counts
        return NotifyResult(c["sent"], c["skipped"], c["retried"], c["abandoned"], reason)

    def upcoming(self) -> bool:
        """N7: una voce `telegram` `pending` entro `horizon` (un'eccezione vale come nessuna)."""
        try:
            conn = db.open_db(self.state)
        except Exception:
            return False
        try:
            item = ghqueue.next_notify(conn)
            return item is not None and clock.parse(item.next_at) <= \
                self.now_fn() + timedelta(seconds=self.times.horizon)
        except Exception:
            return False
        finally:
            conn.close()

    def run(self) -> str:
        """N3-N6 finché c'è una voce entro `horizon`: `none`, `life`, `no_token` o `errors`. Il tetto `life` si
        guarda prima di ogni passo, anche quando i passi falliscono (I2 della revisione)."""
        while True:
            if boardtoken.status(self.state)[0] != "present":
                return "no_token"
            if self.now_fn() >= self.start + timedelta(seconds=self.times.life):
                return "life"
            self.item = None
            try:
                outcome = self.step()
            except Exception as e:      # N5: un passo che solleva (non un fallimento d'invio)
                if self.step_failed(e, self.item):
                    self.failures = 0
                else:
                    self.failures += 1
                    if self.failures >= NOTIFY_MAX_FAILURES:
                        return "errors"
                self.sleep_fn(self.times.poll)
                continue
            self.failures = 0
            if outcome == _EXIT:
                return "none"
            if outcome != _AGAIN:
                self.sleep_fn(outcome)

    def step(self):
        """Un passo: `_EXIT`, `_AGAIN` o i secondi da dormire. Legge i segreti, abbandona le voci
        illeggibili, poi guarda la voce con il `next_at` più vicino (in `self.item`): la salta, la manda o aspetta."""
        bot = boardtoken.read(self.state, boardtoken.TG_BOT)
        chat = boardtoken.read(self.state, boardtoken.TG_CHAT)
        self.secrets = (bot, chat)
        conn = db.open_db(self.state)
        try:
            now = self.now_fn()
            for ident, rev in ghqueue.broken(conn, "telegram"):
                row = _row(conn, ident)
                with tx(conn):
                    if ghqueue.abandon(conn, ident, now=now, rev=rev):
                        _sync(conn, ident, row["kind"], row["work"], "abandoned", row["attempts"], None, now)
                        self.counts["abandoned"] += 1
            item = self.item = ghqueue.next_notify(conn)
            if item is None:
                return _EXIT
            sent = self.sent.get((item.id, item.rev))
            if sent is not None:
                # I1: già mandata, l'esito non si era scritto: solo `mark_done`, subito, mai un secondo invio.
                with tx(conn):
                    if ghqueue.mark_done(conn, item.id, item.rev, sent, now=now):
                        _sync(conn, item.id, item.kind, item.work, "done", item.attempts, None, now)
                del self.sent[(item.id, item.rev)]
                return _AGAIN
            due = clock.parse(item.next_at)
            if due > now + timedelta(seconds=self.times.horizon):
                self.item = None
                return _EXIT
            if due > now:
                return min((due - now).total_seconds(), self.times.poll)
            reason = boards.notify_skip(conn, item, now=now, delay=self.times.delay)
            if reason is None and (bot is None or chat is None):
                reason = "no_telegram"
            if reason is not None:
                with tx(conn):
                    if ghqueue.mark_done(conn, item.id, item.rev, {"sent": False, "reason": reason}, now=now):
                        _sync(conn, item.id, item.kind, item.work, "skipped", item.attempts, None, now,
                              reason=reason)
                        self.counts["skipped"] += 1
                return _AGAIN
            slug = outbound.repo_slug(item.repo_key)
            if item.kind not in telegram.OPS or slug is None:
                with tx(conn):
                    if ghqueue.abandon(conn, item.id, now=now, rev=item.rev):
                        _sync(conn, item.id, item.kind, item.work, "abandoned", item.attempts, None, now)
                        self.counts["abandoned"] += 1
                return _AGAIN
        finally:
            conn.close()
        self.send(item, slug, bot, chat)
        return _AGAIN

    def send(self, item: ghqueue.QueueItem, slug: tuple[str, str], bot, chat) -> None:
        """L'invio, con il DB chiuso (N6), poi l'esito con il `rev` letto (`mark_done`, N4 bis `mark_failed`)."""
        cl = ghops.Clients(self.state, None, self.state.root / "tmp", telegram.TIMEOUT_S, {},
                           telegram=telegram.Bot(bot, chat, self.opener), forbidden=ghqueue.forbidden_now())
        target = ghops.Target(slug[0], slug[1], item.repo_key, item.issue, item.key, last_error=item.error_class)
        failure = None
        try:
            result = telegram.OPS[item.kind].run(cl, target, item.payload)
        except telegram.TelegramError as e:
            failure = e.error_class
        if failure is None:
            # Ricordato prima di aprire il DB: se l'esito non si scrive, il passo dopo non rimanda (I1).
            self.sent[(item.id, item.rev)] = result
            self.counts["sent"] += 1
        conn = db.open_db(self.state)
        try:
            at = self.now_fn()
            if failure is not None:
                self.record_failure(conn, item, failure, at)
                return
            with tx(conn):
                if ghqueue.mark_done(conn, item.id, item.rev, result, now=at):
                    _sync(conn, item.id, item.kind, item.work, "done", item.attempts, None, at)
            del self.sent[(item.id, item.rev)]
        finally:
            conn.close()

    def record_failure(self, conn, item: ghqueue.QueueItem, error_class: str, at) -> None:
        """Un fallimento con le attese di C4a e il `rev` letto: sostituita nel frattempo, `ignored` e niente evento."""
        with tx(conn):
            outcome = ghqueue.mark_failed(conn, item.id, error_class, now=at, rev=item.rev)
            if outcome == "ignored":
                return
            attempts = _row(conn, item.id)["attempts"]
            if outcome == "abandoned":
                _sync(conn, item.id, item.kind, item.work, "abandoned", attempts, error_class, at)
                self.counts["abandoned"] += 1
                return
            if item.error_class is None:        # il primo `retry` della voce, non ogni tentativo
                _sync(conn, item.id, item.kind, item.work, "retry", attempts, error_class, at)
            self.counts["retried"] += 1

    def step_failed(self, error: Exception, item) -> bool:
        """N5: l'eccezione nel registro (redatta con il token, la chiave e la chat) e, se la voce è nota e non è già
        partita, un fallimento `transient`. Dice se il fallimento si è registrato sulla voce: no senza voce, per una
        voce già mandata (I1: non si conta un tentativo per un avviso arrivato) o se la registrazione fallisce (allora
        solo il registro)."""
        at = self.now_fn()
        secrets = (boardtoken.read(self.state), *self.secrets)
        log_error(self.state, error, secrets, at)
        if item is None or (item.id, item.rev) in self.sent:
            return False
        try:
            conn = db.open_db(self.state)
            try:
                self.record_failure(conn, item, "transient", at)
            finally:
                conn.close()
        except Exception as e:
            log_error(self.state, e, secrets, at)
            return False
        return True


def notify_loop(state, *, now_fn, sleep_fn, opener=None, spawn=None, stamp: str | None = None) -> NotifyResult:
    """Il notificatore (`board notify-wait`, decisione 23). N2: prende `NOTIFY_LOCK` (5 prove ogni 0,2 s, con
    `sleep_fn`), poi scrive a ogni uscita l'ora in `NOTIFY_EXIT`; con il lucchetto preso esce con `locked`, e scrive
    l'uscita solo se `stamp` (l'ora d'avvio che `kick_notifier` gli passa) è quella di `NOTIFY_STAMP` (D13). N3-N6 in
    `_Notifier.run`. N7: senza voci entro `horizon` lascia il lucchetto e ricontrolla una volta (con il lucchetto
    libero lo riprende e ricomincia); al tetto `life` lascia il lucchetto e, se legge una voce entro `horizon`, avvia
    un successore (`spawn`, di base `_spawn`). Dopo `NOTIFY_MAX_FAILURES` passi falliti di fila senza registrazione
    esce con `errors`. I tempi sono di `boards.notify_times` (o `boards.NOTIFY_TIMES`); `opener` va al client Telegram."""
    spawn = spawn if spawn is not None else _spawn
    paths.ensure_dirs(state)
    times = boards.notify_times(state) or boards.NOTIFY_TIMES
    lock = None
    for _ in range(NOTIFY_LOCK_TRIES):
        lock = _take_lock(state, NOTIFY_LOCK)
        if lock is not None:
            break
        sleep_fn(NOTIFY_LOCK_WAIT_S)
    if lock is None:
        if stamp is not None and _read_line(state.root / NOTIFY_STAMP) == stamp:
            _write_exit(state, now_fn())
        return NotifyResult(0, 0, 0, 0, "locked")
    notifier = _Notifier(state, times, now_fn, sleep_fn, opener)
    reason = "none"
    try:
        while True:
            reason = notifier.run()
            _release_lock(lock)
            lock = None
            if reason == "life":
                # Il successore solo se una voce entro `horizon` si legge (I2: non con il DB guasto).
                if notifier.upcoming():
                    spawn([sys.executable, "-B", str(db.BIN_PATH), "board", "notify-wait"])
                break
            if reason != "none" or not notifier.upcoming():
                break
            lock = _take_lock(state, NOTIFY_LOCK)
            if lock is None:            # un altro notificatore: la voce la manda lui
                break
    finally:
        if lock is not None:
            _release_lock(lock)
        _write_exit(state, now_fn())
    return notifier.result(reason)


def _notify_started_recently(state, now) -> bool:
    """K1: un avvio (`NOTIFY_STAMP`) di meno di `NOTIFY_KICK_S` secondi fa senza un'uscita (`NOTIFY_EXIT`) scritta
    dopo."""
    try:
        started = clock.parse(_read_line(state.root / NOTIFY_STAMP) or "")
    except ValueError:
        return False
    if (now - started).total_seconds() >= NOTIFY_KICK_S:
        return False
    try:
        exited = clock.parse(_read_line(state.root / NOTIFY_EXIT) or "")
    except ValueError:
        return True
    return exited < started


def _lock_free(state, name: str) -> bool:
    """Una prova non bloccante del lucchetto, subito rilasciata (il notificatore che nasce in quell'istante riprova,
    N2). Non tocca il PID scritto."""
    path = state.root / name
    try:
        fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC)
    except FileNotFoundError:
        return True
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except BlockingIOError:
        return False
    finally:
        os.close(fd)


def kick_notifier(conn, state, *, now) -> bool:
    """K1 (decisione 23): avvia `board notify-wait --stamp <ora>` se il token delle bacheche è presente, c'è una voce
    `telegram` `pending` con `next_at` entro `horizon`, la chiave e la chat sono presenti oppure quella voce è già
    scaduta (N4 la chiude con `no_telegram`), il lucchetto del notificatore è libero (guardato per primo, D13) e non
    c'è un avvio di meno di `NOTIFY_KICK_S` s senza un'uscita scritta dopo. Non guarda i blocchi di GitHub né il
    timbro dello svuotatore. L'ora d'avvio la scrive qui, prima di `_spawn`. In modo di test solo con
    `TOLLGATE_BOARD_KICK=1` e una `TOLLGATE_NOTIFY_TIMES` valida. Non solleva mai: dice se l'ha avviato."""
    try:
        times = boards.notify_times(state)
        if times is None or (state.test_mode and paths.test_env(state, KICK_ENV) != "1"):
            return False
        if boardtoken.status(state)[0] != "present":
            return False
        item = ghqueue.next_notify(conn)
        if item is None:
            return False
        due = clock.parse(item.next_at)
        if due > now + timedelta(seconds=times.horizon):
            return False
        if due > now and not all(boardtoken.status(state, spec)[0] == "present"
                                 for spec in (boardtoken.TG_BOT, boardtoken.TG_CHAT)):
            return False
        if not _lock_free(state, NOTIFY_LOCK) or _notify_started_recently(state, now):
            return False
        stamp = clock.fmt(now)
        (state.root / NOTIFY_STAMP).write_text(stamp + "\n", encoding="utf-8")
        _spawn([sys.executable, "-B", str(db.BIN_PATH), "board", "notify-wait", "--stamp", stamp])
        return True
    except Exception:
        return False
