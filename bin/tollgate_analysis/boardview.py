"""Le regole pure delle bacheche (C4b, decisioni 4, 5, 6, 9 e 26): titoli, colonne, campi, etichette, il turno che le
bacheche mostrano e i codici delle differenze. Niente stato né I/O: lo usano il produttore (`tollgate_core.boards`) e
le operazioni verso GitHub (`tollgate_core.ghops`).

Il turno di un lavoro chiuso vale `agent` per regola, in un punto solo (`effective_turn`): il nucleo dà `decision`
anche a un lavoro chiuso con una domanda senza risposta. Il turno mostrato (`shown_turn`) è quello del nucleo
(`turn.waiting_on`) sulle sole cose che contano: i blocchi, le domande e l'ultimo veto degli effetti finché non è
superato (`WaitItem.superseded`, lo calcola `boards.wait_items`). `turn` non cambia.

Le etichette sono insiemi chiusi: un valore che non si conosce non esce mai verso GitHub, al suo posto c'è una forma
fissa (`—`, `nessuna`, la colonna «In corso»)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from types import MappingProxyType

from . import level, worksize
from .turn import TurnFacts, waiting_on

MAIN_TITLE = "tollgate"
STATUS_FIELD = "Status"
COLUMNS = ("Da fare", "In corso", "In revisione", "Aspetta te", "Fatto")
NONE_LABEL = "—"


def project_title(repo: str) -> str:
    """Il titolo della bacheca di progetto del repo (decisione 9): tollgate la riconosce da questo."""
    return f"{repo} · {MAIN_TITLE}"


@dataclass(frozen=True)
class ColumnOption:
    """Un'opzione di `Status`: `aliases` sono i nomi con cui GitHub la crea in un Project nuovo (C4b S1), che
    `ghops.ensure_columns` riconosce e rinomina tenendo `id` e colore."""
    name: str
    color: str
    description: str
    aliases: tuple[str, ...] = ()


# Nell'ordine di `COLUMNS`. I colori delle tre opzioni di GitHub sono quelli visti dalla sonda (C4b S1).
COLUMN_OPTIONS = (
    ColumnOption("Da fare", "GREEN", "Lavoro non ancora cominciato", ("Todo",)),
    ColumnOption("In corso", "YELLOW", "L'agente ci sta lavorando", ("In Progress",)),
    ColumnOption("In revisione", "BLUE", "Il lavoro è in revisione"),
    ColumnOption("Aspetta te", "RED", "Serve una tua decisione o un tuo passo"),
    ColumnOption("Fatto", "PURPLE", "Lavoro chiuso", ("Done",)),
)

# I campi creati da tollgate, con il loro tipo. `Status` è il campo incorporato del Project e non sta qui.
# `Macchina` (C4b, decisione 25) è l'id opaco della macchina che possiede il lavoro: lo riceve solo un lavoro
# rivendicato da questa macchina (`boards.claim`), e vuoto non è una differenza.
MACHINE_FIELD = "Macchina"
WORK_FIELDS = MappingProxyType({
    "Fase": "TEXT", "A chi tocca": "TEXT", "Livello": "TEXT", "Taglia": "TEXT", "Task": "TEXT", "Revisione": "TEXT",
    "Blocchi": "NUMBER", "Token (migliaia)": "NUMBER", "PR": "TEXT", "Ultima attività": "TEXT",
    MACHINE_FIELD: "TEXT"})
MAIN_FIELDS = MappingProxyType({
    "Issue chiuse": "TEXT", "Fette": "TEXT", "Fase": "TEXT", "Aspettano te": "NUMBER", "Ultima attività": "TEXT",
    "CI": "TEXT"})
# I campi morbidi della scheda del lavoro: rimandati finché non passa `boards.SOFT_MIN_S` o non cambia un altro campo.
SOFT_FIELDS = frozenset({"Token (migliaia)", "Ultima attività"})

PHASE_LABELS = MappingProxyType({
    "spec_audit": "spec", "plan": "piano", "approval": "approvazione del piano", "execution": "esecuzione",
    "review": "revisione", "pr_open": "PR aperta", "closed": "chiuso", "blocked": "bloccato"})
LEVEL_LABELS = MappingProxyType({lv: lv for lv in level.LEVELS})
SIZE_LABELS = MappingProxyType(dict(worksize.LABELS))
TURN_LABELS = MappingProxyType({"user": "te", "agent": "agente", "decision": "una tua decisione"})
_CI_LABELS = {"SUCCESS": "verde", "FAILURE": "rossa", "ERROR": "rossa", "PENDING": "in corso", "EXPECTED": "in corso"}
_CI_NONE = "nessuna"
_WAITING_TURNS = ("user", "decision")
# Decisione 29: le parole dell'avviso su Telegram per il turno mostrato.
NOTIFY_LABELS = MappingProxyType({"decision": "aspetta una tua decisione", "user": "tocca a te"})

WAIT_KINDS = ("block", "question", "effect_veto")

# C4b, decisione 26: le differenze tra lo stato locale e GitHub che l'allineamento (`ghops.align`) sa vedere, i soli
# valori del suo risultato. Le prime tre si sistemano riscrivendo la scheda (`FIXED_DIFFERENCES`); le altre si
# segnalano e non si toccano: l'issue chiusa su GitHub, la scheda di un'altra macchina (il lavoro è ceduto), più
# Project con il titolo della bacheca.
DIFFERENCE_CODES = ("card_missing", "status_moved", "board_missing", "issue_closed", "other_machine",
                    "duplicate_board")
FIXED_DIFFERENCES = ("card_missing", "status_moved", "board_missing")


@dataclass(frozen=True)
class WaitItem:
    """Una cosa che può tenere il lavoro in attesa dell'utente: `kind` in `WAIT_KINDS`, `ident` (l'id del blocco, il
    `tool_use_id` della domanda, l'id del veto), `seq` dell'evento che l'ha aperta (0 se archiviato), `superseded`
    (solo per l'ultimo veto degli effetti: dopo di lui è successo altro)."""
    kind: str
    ident: str
    seq: int
    superseded: bool


def effective_turn(phase: str, turn: str) -> str:
    """Il turno di un lavoro chiuso vale `agent`; altrimenti quello dato."""
    return "agent" if phase == "closed" else turn


def _live(items) -> list[WaitItem]:
    return [i for i in items if not i.superseded]


def shown_turn(phase: str, items: list[WaitItem]) -> str:
    """Il turno che le bacheche mostrano: quello del nucleo sulle cose non superate, `agent` per un lavoro chiuso.
    `TurnFacts.waiting` guarda solo se la lista è vuota: i `WaitItem` vanno bene così."""
    return effective_turn(phase, waiting_on(TurnFacts(phase, _live(items))))


def wait_episode(phase: str, items: list[WaitItem], phase_seq: int) -> int | None:
    """L'episodio d'attesa: il `seq` più alto tra le cose che contano o, senza cose ma in una fase dell'utente,
    `phase_seq` (il cambio di fase). `None` se il turno mostrato non aspetta l'utente."""
    if shown_turn(phase, items) not in _WAITING_TURNS:
        return None
    live = _live(items)
    return max(i.seq for i in live) if live else phase_seq


def column(phase: str, turn: str) -> str:
    """La colonna (`Status`) di una scheda: `Fatto` per un lavoro chiuso, poi `Aspetta te` se il turno effettivo è
    dell'utente, `In revisione` in revisione, `In corso` altrimenti. `Da fare` resta per le schede a mano."""
    if phase == "closed":
        return "Fatto"
    if effective_turn(phase, turn) in _WAITING_TURNS:
        return "Aspetta te"
    if phase == "review":
        return "In revisione"
    return "In corso"


def is_count(n) -> bool:
    """Un conteggio: intero non negativo, non booleano."""
    return isinstance(n, int) and not isinstance(n, bool) and n >= 0


def ratio(done: int, total: int) -> str:
    """`<fatti>/<totali> (<p>%)`, con la percentuale per difetto (99,9% non è 100%); `—` senza totale o con numeri
    che non tornano."""
    if not (is_count(done) and is_count(total)) or total == 0 or done > total:
        return NONE_LABEL
    return f"{done}/{total} ({done * 100 // total}%)"


def ci_label(state: str | None) -> str:
    """Lo stato complessivo dei controlli di GitHub (`statusCheckRollup.state`) in parole: `verde`, `rossa`,
    `in corso`, o `nessuna` (nessun controllo, o uno stato che non si conosce)."""
    return _CI_LABELS.get(state, _CI_NONE) if isinstance(state, str) else _CI_NONE


def minute(at: str) -> str:
    """Un'ora ISO 8601 (quelle di tollgate, `…Z`) come `AAAA-MM-GG HH:MM` in ora UTC: la forma del tipo `stamp`.
    Un'ora senza fuso è già UTC. `ValueError` o `TypeError` per un valore che non è un'ora."""
    if not isinstance(at, str):
        raise TypeError("l'ora deve essere una stringa")
    moment = datetime.fromisoformat(at)
    if moment.tzinfo is not None:
        moment = moment.astimezone(timezone.utc)
    return moment.strftime("%Y-%m-%d %H:%M")


def review_label(review: tuple[str, int] | None) -> str:
    """L'ultima revisione (`outcome`, rilievi confermati): `—` senza revisione o con un esito che non si conosce,
    `ok`, `da correggere (<n> rilievi)`, `aspetta te`."""
    if not isinstance(review, tuple) or len(review) != 2:
        return NONE_LABEL
    outcome, findings = review
    if outcome == "ok":
        return "ok"
    if outcome == "needs_you":
        return "aspetta te"
    if outcome != "needs_fix":
        return NONE_LABEL
    if not is_count(findings):
        return "da correggere"
    return f"da correggere ({findings} {'rilievo' if findings == 1 else 'rilievi'})"


def pr_label(number: int | None, phase: str, closed_reason: str | None) -> str:
    """La PR del lavoro: `—` senza numero, `#<n> unita` se il lavoro si è chiuso col merge, `#<n> chiusa` se si è
    chiuso altrimenti, `#<n> aperta` in ogni altra fase."""
    if not is_count(number):
        return NONE_LABEL
    if phase != "closed":
        return f"#{number} aperta"
    return f"#{number} unita" if closed_reason == "merged" else f"#{number} chiusa"


def notify_text(owner: str, name: str, issue: int, reason: str) -> str:
    """Il testo dell'avviso su Telegram (decisione 29): il turno in parole e il link all'issue del lavoro."""
    return f"tollgate: {NOTIFY_LABELS[reason]}: https://github.com/{owner}/{name}/issues/{issue}"
