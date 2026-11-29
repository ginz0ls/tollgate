"""Lo svuotamento della coda verso GitHub (C4a, decisioni 12-14, 17-19): mai in linea, mai due insieme.

Hook e comandi mettono solo in coda. `kick` (alla fine di un hook) avvia lo svuotatore staccato, `board drain`,
con un doppio `fork`; `board sync` svuota in primo piano con `force`. `drain` prende `LOCK_FILE` con `flock`
non bloccante (chi non lo prende non fa niente: due svuotatori non mandano mai due volte), abbandona le voci con il
payload illeggibile, si ferma davanti a un blocco attivo, poi manda le voci scadute in ordine di `id`, ricontrollando
ogni payload con il filtro (`outbound.check`, senza `normalize`) prima della chiamata. Nessuna transazione resta
aperta durante una chiamata a `gh`: ogni scrittura della coda è una transazione breve di `ghqueue`.

Un fallimento ferma il resto del gruppo della voce (`repo_key`, `issue`), non gli altri gruppi; `rate_limit`, `auth`
e la rete assente fermano tutto lo svuotamento. Il blocco si decide dal client della chiamata fallita
(`CallFailed.client`), mai da quello dell'operazione. Dell'errore restano solo la classe nella coda e negli eventi
`sync`; un'eccezione che non è `CallFailed` va in `ERRORS_LOG` con il tipo e il messaggio redatto."""
from __future__ import annotations

import fcntl
import os
import sys
import time
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

from tollgate_analysis import outbound

from . import boardtoken, clock, db, ghcli, ghops, ghqueue, paths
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
# Il limite dei descrittori da chiudere nel nipote.
_FD_LIMIT = 65536

_clock = time.monotonic          # sostituito nei test, come `ghops._clock`


@dataclass(frozen=True)
class DrainResult:
    """Le voci di questo svuotamento: `done` chiuse, `retry` fallite e in attesa, `abandoned` abbandonate (anche
    con il payload illeggibile), `skipped` abbandonate dal filtro; `blocked` e `until` il blocco attivo alla fine.
    `locked` vero se un altro svuotatore aveva il lucchetto (niente fatto)."""
    done: int
    retry: int
    abandoned: int
    skipped: int
    blocked: str | None
    until: str | None
    locked: bool = False


def log_error(state, error: BaseException, secret, at) -> None:
    """Una riga in `ERRORS_LOG`: l'ora, il tipo dell'eccezione e il messaggio redatto (mai il valore del token)."""
    secrets = (secret,) if secret is not None else ()
    text = ghcli.redact(str(error), secrets).replace("\n", " ")
    try:
        fd = os.open(state.root / ERRORS_LOG, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as f:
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
    """S22 sotto `force`: una creazione che ricontrolla prima (`check_first`) e che è già fallita aspetta la prima
    attesa dall'ultimo fallimento: dopo un 500 GitHub può averla applicata senza mostrarla ancora nella lettura."""
    if ghops.OPS[item.kind].repeat != "check_first" or item.error_class is None:
        return False
    failed_at = clock.parse(_row(conn, item.id)["updated_at"])
    return failed_at + timedelta(seconds=ghqueue.RETRY_DELAYS_S[0]) > at


def _take_lock(state):
    """Il descrittore del lucchetto con il PID scritto, o `None` se lo tiene un altro svuotatore."""
    fd = os.open(state.root / LOCK_FILE, os.O_RDWR | os.O_CREAT | os.O_CLOEXEC, 0o600)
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
    Senza token delle bacheche non manda niente (decisione 6)."""
    paths.ensure_dirs(state)
    lock = _take_lock(state)
    if lock is None:
        return DrainResult(0, 0, 0, 0, None, None, locked=True)
    try:
        return _drain(state, budget=budget, force=force, now=now)
    finally:
        _release_lock(lock)


def _drain(state, *, budget: float, force: bool, now) -> DrainResult:
    def at():
        return now if now is not None else clock.now()

    deadline = _clock() + budget
    secret = boardtoken.read(state)
    if secret is None:
        return DrainResult(0, 0, 0, 0, None, None)
    done = retry = abandoned = skipped = 0
    conn = db.open_db(state)
    try:
        # Un payload illeggibile fermerebbe il suo gruppo in silenzio: si abbandona, con il `rev` letto.
        for ident, rev in ghqueue.broken(conn):
            row = _row(conn, ident)
            if ghqueue.abandon(conn, ident, now=at(), rev=rev):
                _sync(conn, ident, row["kind"], row["work"], "abandoned", row["attempts"], None, at())
                abandoned += 1
        active = ghqueue.active_block(conn, now=at())
        if active is not None and (active["reason"] == "rate_limit" or not force):
            return DrainResult(done, retry, abandoned, skipped, active["reason"], active["until"])
        tmp = state.root / "tmp"
        tmp.mkdir(mode=0o700, exist_ok=True)
        os.chmod(tmp, 0o700)
        # Un solo `Clients` per svuotamento: la sua `cache` tiene i `Viewer`, i Project, i campi e l'ora
        # dell'ultima scrittura (l'attesa di `WRITE_GAP_S` vale anche tra due voci).
        cl = ghops.Clients(state, secret, tmp, CALL_TIMEOUT_S, {})
        stopped: set[tuple] = set()
        for item in ghqueue.due(conn, now=at(), force=force):
            # Un'operazione fa più chiamate, ognuna con il suo timeout: può sforare il budget. Qui si evita solo
            # di cominciarne una che non ha nemmeno il tempo di una chiamata.
            if deadline - _clock() < CALL_TIMEOUT_S:
                break
            group = (item.repo_key, item.issue)
            if group in stopped:
                continue
            slug = outbound.repo_slug(item.repo_key)
            if item.kind not in outbound.KINDS or item.kind not in ghops.OPS or slug is None:
                # Un tipo che questa versione non sa mandare, o un repo che non è di github.com.
                if ghqueue.abandon(conn, item.id, now=at(), rev=item.rev):
                    _sync(conn, item.id, item.kind, item.work, "abandoned", item.attempts, None, at())
                    abandoned += 1
                else:
                    stopped.add(group)
                continue
            if force and _held_by_first_wait(conn, item, at()):
                stopped.add(group)
                continue
            problems = outbound.check(item.kind, item.payload, ghqueue.forbidden_now())
            if problems:
                if ghqueue.abandon(conn, item.id, now=at(), rev=item.rev):
                    _sync(conn, item.id, item.kind, item.work, "skipped", 0, None, at(), reason="forbidden",
                          problems=[{"field": p.field, "code": p.code} for p in problems])
                    skipped += 1
                else:
                    stopped.add(group)          # sostituita dopo la lettura: la testa del gruppo è ancora lì
                continue
            ref_key = None
            if item.kind == "field_value" and item.payload.get("target") == "draft":
                ref_key = ghqueue.item_key("draft", item.repo_key, item.issue, {"project": item.payload.get("project")})
            target = ghops.Target(slug[0], slug[1], item.repo_key, item.issue, item.key, ref_key)
            # La classe, lo stato nullo («rete assente», solo per `transient`), il client e l'attesa del fallimento.
            failure = None
            try:
                result = ghops.OPS[item.kind].run(cl, target, item.payload)
            except ghops.CallFailed as e:
                failure = (e.error_class, e.error_class == "transient" and e.status is None, e.client,
                           e.retry_after_s)
            except Exception as e:      # un payload di forma sbagliata o un errore di programma: `transient`
                log_error(state, e, secret, at())
                failure = ("transient", False, ghops.OPS[item.kind].client, None)
            if failure is None:
                if ghqueue.mark_done(conn, item.id, item.rev, result, now=at()):
                    _sync(conn, item.id, item.kind, item.work, "done", item.attempts, None, at())
                    done += 1
                    # Un successo azzera gli `strikes` di un limite scaduto e toglie il blocco `auth`/`auth_agent`
                    # che `force` ha scavalcato.
                    if ghqueue.block(conn) is not None:
                        ghqueue.clear_block(conn)
                else:
                    stopped.add(group)          # sostituita durante la chiamata: ripassa con il payload nuovo
                continue
            stopped.add(group)
            cls, offline, client, retry_after_s = failure
            whole = cls in ("rate_limit", "auth") or offline      # ferma tutto lo svuotamento
            if cls == "rate_limit":
                until, strikes = _rate_limit_until(conn, retry_after_s, at())
                ghqueue.set_block(conn, "rate_limit", until=until, strikes=strikes)
            elif cls == "auth":
                # Il client della chiamata fallita: `item` e `field_value` leggono l'issue con l'agente.
                ghqueue.set_block(conn, "auth" if client == "board" else "auth_agent", until=None, strikes=1)
            # `rate_limit` e `auth` non contano un tentativo; la rete assente sì, salvo sotto `force` (il modello
            # nella sandbox senza rete non abbandona le voci).
            count = cls in ("transient", "rejected") and not (offline and force)
            outcome = ghqueue.mark_failed(conn, item.id, cls, now=at(), count=count)
            if outcome != "ignored":
                attempts = _row(conn, item.id)["attempts"]
                if outcome == "abandoned":
                    _sync(conn, item.id, item.kind, item.work, "abandoned", attempts, cls, at())
                    abandoned += 1
                else:
                    if item.error_class is None:    # il primo `retry` della voce, non ogni tentativo
                        _sync(conn, item.id, item.kind, item.work, "retry", attempts, cls, at())
                    retry += 1
            if whole:
                break
        final = ghqueue.active_block(conn, now=at())
        return DrainResult(done, retry, abandoned, skipped, final and final["reason"], final and final["until"])
    finally:
        conn.close()


def _stamp_recent(path: Path, now) -> bool:
    try:
        last = clock.parse(path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return False
    return abs((now - last).total_seconds()) < KICK_INTERVAL_S


def kick(conn, state, *, now) -> bool:
    """Avvia lo svuotatore staccato se il token è presente, una voce è scaduta, nessun blocco è attivo e l'ultimo
    avvio ha più di `KICK_INTERVAL_S` secondi; in modo di test solo con `TOLLGATE_BOARD_KICK=1`. Non chiama mai
    `gh` e non solleva mai: dice se l'ha avviato."""
    try:
        if state.test_mode and paths.test_env(state, KICK_ENV) != "1":
            return False
        stamp = state.root / STAMP_FILE
        if _stamp_recent(stamp, now):
            return False
        if boardtoken.status(state)[0] != "present":
            return False
        if ghqueue.active_block(conn, now=now) is not None or not ghqueue.due(conn, now=now):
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
