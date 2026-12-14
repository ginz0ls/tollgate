"""Ciò che esce verso GitHub (C4a, decisioni 12 e 19): i tipi di voce della coda, con i loro campi.

Un tipo (`Kind`) dichiara i campi del payload con il loro tipo, quelli obbligatori, quelli che formano la chiave
della voce (`ghqueue.item_key`) e come si comporta una seconda richiesta con la stessa chiave (`upsert`): `replace`
vale l'ultimo stato (bozze, valori dei campi, assegnatari: assegnare e togliere sono un solo tipo con una sola
chiave), `keep` non rifà una creazione. Il canale (`channel`, uno di `CHANNELS`; C4b, decisione 24) dice chi manda
la voce: `github` lo svuotatore, con la sua operazione in `ghops.OPS`; `telegram` il notificatore. C4b e C5
aggiungono qui i loro tipi, senza migrazione.

Il filtro (decisione 19; progetto di C, sezione 7: niente di delicato su GitHub) è puro: `normalize` spegne menzioni
e commenti HTML (`prbody.defuse`, una volta sola, in `ghqueue.submit`); `check` dà i problemi di un payload, ognuno
con il solo nome del campo e un codice, mai il valore. Su ogni stringa, divisa in parole, rifiuta i link fuori da
github.com, i percorsi della macchina, la home, il nome della macchina e dell'utente, le forme dei token e i caratteri
di controllo. Ciò che la macchina sa di sé (`Forbidden`) lo costruisce `ghqueue.forbidden_now()`: questo modulo non
importa niente di tollgate fuori dal suo pacchetto. Limite dichiarato: un percorso assoluto fuori dalla home e da
`SYSTEM_ROOTS` (`/data/lavoro/x`), o attaccato a una parola con un `:` (`casa:/tmp/x`), passa."""
from __future__ import annotations

import math
import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime
from types import MappingProxyType
from typing import Mapping

from .boardview import COLUMNS, PHASE_LABELS
from .prbody import defuse

TITLE_MAX = 256
TEXT_MAX = 2000
TITLES_MAX = 50
NAME_MIN = 3
SYSTEM_ROOTS = ("home", "Users", "root", "tmp", "var", "etc", "usr", "opt", "mnt", "media", "srv", "private",
                "Volumes", "run", "proc", "dev", "nix", "snap")
CODES = ("type", "field", "missing", "host", "abs_path", "url", "home", "user", "token", "control")
VALUE_KINDS = ("text", "number", "date", "option")
CHANNELS = ("github", "telegram")


@dataclass(frozen=True)
class Kind:
    """`fields`: nome del campo -> tipo (`int`, `title`, `titles`, `text`, `date`, `stamp`, `machine`,
    `enum:<a>|<b>`, `value`), in sola lettura come il resto del tipo. `stamp` è un minuto in ora UTC,
    `AAAA-MM-GG HH:MM` (C4b, decisione 6: la forma di `boardview.minute`); `machine` l'id opaco di una macchina, otto
    cifre esadecimali minuscole (decisione 25). `channel` è uno di `CHANNELS` (decisione 24)."""
    fields: Mapping[str, str]
    required: frozenset
    key_fields: tuple[str, ...]
    upsert: str
    channel: str = "github"

    def __post_init__(self):
        if self.channel not in CHANNELS:
            raise ValueError(f"canale sconosciuto: {self.channel}")
        object.__setattr__(self, "fields", MappingProxyType(dict(self.fields)))


def _kind(fields: dict[str, str], key_fields: tuple[str, ...], upsert: str, optional: tuple[str, ...] = (),
          channel: str = "github") -> Kind:
    return Kind(fields, frozenset(fields) - frozenset(optional), key_fields, upsert, channel)


KINDS: dict[str, Kind] = {
    "project": _kind({"title": "title"}, ("title",), "keep"),
    "field": _kind({"project": "title", "name": "title", "data_type": "enum:TEXT|NUMBER|DATE|SINGLE_SELECT",
                    "options": "titles"}, ("project", "name"), "keep", optional=("options",)),
    "item": _kind({"project": "title", "issue": "int"}, ("project", "issue"), "keep"),
    "draft": _kind({"project": "title", "title": "title", "body": "text"}, ("project",), "replace"),
    # `issue` serve solo con `target = "issue"`: lo controlla `check` (Task 8).
    "field_value": _kind({"project": "title", "target": "enum:issue|draft", "issue": "int", "field": "title",
                          "value": "value"}, ("project", "target", "issue", "field"), "replace",
                         optional=("issue",)),
    # `episode` (C4b, decisione 21): l'episodio d'attesa che ha messo la voce; non è nella chiave.
    "assignee": _kind({"issue": "int", "on": "enum:yes|no", "episode": "int"}, ("issue",), "replace",
                      optional=("episode",)),
    "issue": _kind({"title": "title", "body": "text", "slot": "title"}, ("slot",), "keep"),
    "sub_issue": _kind({"parent": "int", "child": "int"}, ("parent", "child"), "keep"),
    "blocked_by": _kind({"issue": "int", "blocking": "int"}, ("issue", "blocking"), "keep"),
    "comment": _kind({"issue": "int", "body": "text", "slot": "title"}, ("issue", "slot"), "keep"),
    # C4b (decisione 6): la scheda del repo sulla bacheca principale `main`, una per repo (la chiave porta il
    # `repo_key`); `phase` è un'etichetta di `boardview.PHASE_LABELS`, vuota senza lavori aperti; `last` l'ultima
    # attività, `tick` l'ultimo evento che non è `sync`.
    "repo_card": _kind({"main": "title", "repo": "title", "phase": "enum:" + "|".join(("", *PHASE_LABELS.values())),
                        "last": "stamp", "tick": "int"}, ("main",), "replace"),
    # C4b (decisione 29): l'avviso su Telegram dopo 2 minuti d'attesa, uno per lavoro (la chiave è l'issue);
    # `reason` è il turno mostrato, `episode` l'episodio d'attesa che l'ha messo. Il testo lo compone
    # `boardview.notify_text` al momento dell'invio e passa da `check_text`.
    "notify": _kind({"issue": "int", "reason": "enum:decision|user", "episode": "int"}, ("issue",), "replace",
                    channel="telegram"),
    # C4b (decisione 26): l'allineamento di un lavoro, uno per lavoro (la chiave è l'issue). `project` e `status` (la
    # colonna che la scheda deve avere) solo per un lavoro con la scheda; `machine` l'id di questa macchina, che
    # `boards.request_align` manda sempre (facoltativo per le voci di prima); `tick` l'ultimo evento che non è `sync`.
    "align": _kind({"project": "title", "issue": "int", "status": "enum:" + "|".join(COLUMNS), "machine": "machine",
                    "tick": "int"}, ("issue",), "replace", optional=("project", "status", "machine")),
    # C5 (decisione 8): la chiusura della madre `issue` dopo il merge della fetta `child`, quando le `n` fette di
    # tollgate sono tutte chiuse; una per fetta unita (la chiave è la madre con la fetta).
    "parent_close": _kind({"issue": "int", "child": "int", "n": "int"}, ("issue", "child"), "keep"),
}

# Un campo che serve solo con un certo valore di un altro: `field_value.issue` con `target = "issue"`.
_REQUIRED_WHEN = {"field_value": (("target", "issue", "issue"),)}
# Le parole: spazi e `"'`()[]<>,;=`, più `{}|*` (tabelle e enfasi del Markdown davanti a un percorso) e le
# virgolette tipografiche `«»“”‘’`.
_WORD = re.compile(r"[^\s\"'`()\[\]<>,;={}|*«»“”‘’]+")
_SCHEME = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*://")
# Un indirizzo senza schema (`//host/x`) prende quello della pagina: è un link anche lui. «// nota» passa.
_SCHEMELESS = re.compile(r"//[^\W_]")
_GITHUB_LINK = re.compile(r"https://github\.com/[A-Za-z0-9\-._~/%#?&+:]*")
# La punteggiatura che chiude una frase dopo un link ammesso non ne fa parte.
_LINK_TAIL = "!.,)"
_GITHUB_PREFIX = "https://github.com/"
# Proprietario e repo di un link di github.com, con i soli caratteri dei nomi di GitHub: il login può coincidere con
# il nome utente della macchina, quindi lì i nomi non si cercano.
_GITHUB_OWNER_REPO = re.compile(r"https://github\.com/[A-Za-z0-9-]{1,39}(?:/[A-Za-z0-9._-]+)?(?=[/?#]|$)")
_ABS_PATH = re.compile(r"~[/A-Za-z]|[A-Za-z]:[\\/]|\\\\[^\W_]|/(?i:" + "|".join(SYSTEM_ROOTS) + r")(?:/|$)")
# Le forme dei token di GitHub e della chiave del bot di Telegram, come `ghcli` (che questo modulo
# non importa): un test le tiene uguali.
_TOKEN_SHAPE = re.compile(r"(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{16,}|\d{5,}:[A-Za-z0-9_-]{30,}")
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}")
_MACHINE = re.compile(r"[0-9a-f]{8}")
_FIELD_NAME = re.compile(r"[a-z_][a-z0-9_]{0,63}")
_REPO_KEY = re.compile(r"github\.com/([a-z0-9][a-z0-9-]{0,38})/([a-z0-9._-]{1,100})")


@dataclass(frozen=True)
class Forbidden:
    """Ciò che la macchina sa di sé e che non esce: la home, il nome della macchina, il nome utente (vuoto se non si
    ricava: la regola non scatta)."""
    home: str
    host: str
    user: str


@dataclass(frozen=True)
class Problem:
    """Il campo (il nome dichiarato, `host`, `payload`, o `?` per un nome non dichiarato che non si mostra) e il
    codice (`CODES`). Mai il valore."""
    field: str
    code: str


def _visible(text: str) -> str:
    """Il testo senza i caratteri di formato Unicode (`Cf`: lo spazio invisibile di `defuse`, BOM, ZWNJ, trattino
    morbido…): non contano nelle lunghezze e non spezzano un percorso, un nome o un token. Non si rifiutano (lo ZWJ
    serve alle emoji)."""
    return "".join(c for c in text if unicodedata.category(c) != "Cf")


def _length_ok(v: str, limit: int) -> bool:
    # `defuse` aggiunge al più un carattere invisibile per carattere: oltre il doppio non è più `defuse`.
    return len(v) <= 2 * limit and len(_visible(v)) <= limit


def _title_ok(v) -> bool:
    return isinstance(v, str) and "\n" not in v and "\r" not in v and _length_ok(v, TITLE_MAX)


def _date_ok(v) -> bool:
    if not isinstance(v, str) or not _DATE.fullmatch(v):
        return False
    try:
        date.fromisoformat(v)
    except ValueError:
        return False
    return True


def _stamp_ok(v) -> bool:
    if not isinstance(v, str) or not _STAMP.fullmatch(v):
        return False
    try:
        datetime.strptime(v, "%Y-%m-%d %H:%M")
    except ValueError:
        return False
    return True


def _value_ok(v) -> bool:
    if not isinstance(v, dict) or len(v) != 1:
        return False
    (name, inner), = v.items()
    if name == "text":
        return isinstance(inner, str) and _length_ok(inner, TEXT_MAX)
    if name == "number":
        return isinstance(inner, (int, float)) and not isinstance(inner, bool) and math.isfinite(inner)
    if name == "date":
        return _date_ok(inner)
    return name == "option" and _title_ok(inner)


def _type_ok(typ: str, v) -> bool:
    if typ == "int":
        return isinstance(v, int) and not isinstance(v, bool) and v >= 0
    if typ == "title":
        return _title_ok(v)
    if typ == "titles":
        return isinstance(v, list) and len(v) <= TITLES_MAX and all(_title_ok(x) for x in v)
    if typ == "text":
        return isinstance(v, str) and _length_ok(v, TEXT_MAX)
    if typ == "date":
        return _date_ok(v)
    if typ == "stamp":
        return _stamp_ok(v)
    if typ == "value":
        return _value_ok(v)
    if typ == "machine":
        return isinstance(v, str) and _MACHINE.fullmatch(v) is not None
    if typ.startswith("enum:"):
        return isinstance(v, str) and v in typ[len("enum:"):].split("|")
    raise ValueError(f"tipo di campo sconosciuto: {typ}")


def _names(forbidden: Forbidden) -> list[tuple[str, str]]:
    """(codice, nome in minuscolo) dei nomi della macchina e dell'utente da cercare come parola; per la macchina
    anche il nome corto, prima del primo punto."""
    host = forbidden.host.lower()
    names = [("host", n) for n in dict.fromkeys((host, host.split(".")[0]))]
    names.append(("user", forbidden.user.lower()))
    return [(code, n) for code, n in names if len(n) >= NAME_MIN]


def _string_codes(text: str, forbidden: Forbidden) -> list[str]:
    text = _visible(text)
    found: list[str] = []
    if any(c not in "\n\t" and unicodedata.category(c) == "Cc" for c in text):
        found.append("control")
    if _TOKEN_SHAPE.search(text):
        found.append("token")
    home = forbidden.home.rstrip("/")
    if home and home.casefold() in text.casefold():
        found.append("home")
    # I nomi si cercano nel testo intero, senza proprietario e repo dei link ammessi.
    named = list(text)
    for m in _WORD.finditer(text):
        word = m.group()
        if _SCHEME.search(word) or _SCHEMELESS.match(word) or word.lower().startswith("www."):
            link = word.rstrip(_LINK_TAIL)
            if not _GITHUB_LINK.fullmatch(link):
                found.append("url")
                continue
            exempt = _GITHUB_OWNER_REPO.match(link)
            if exempt is not None:
                start = m.start() + len(_GITHUB_PREFIX)
                named[start:m.start() + exempt.end()] = " " * (exempt.end() - len(_GITHUB_PREFIX))
        elif _ABS_PATH.match(word):
            found.append("abs_path")
    lowered = "".join(named).lower()
    for code, name in _names(forbidden):
        if re.search(r"(?<![^\W_])" + re.escape(name) + r"(?![^\W_])", lowered):
            found.append(code)
    return found


def check_text(text: str, forbidden: Forbidden) -> list[str]:
    """I codici delle regole sulle stringhe per un testo che esce intero (l'avviso su Telegram, decisione 29), senza
    doppioni, nell'ordine in cui si trovano. Lista vuota: il testo può uscire."""
    return list(dict.fromkeys(_string_codes(text, forbidden)))


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for inner in value.values():
            yield from _strings(inner)
    elif isinstance(value, list):
        for inner in value:
            yield from _strings(inner)


def _has_host_key(value) -> bool:
    if isinstance(value, dict):
        return "host" in value or any(_has_host_key(v) for v in value.values())
    if isinstance(value, list):
        return any(_has_host_key(v) for v in value)
    return False


def _shown(name, forbidden: Forbidden) -> str:
    """Il nome di un campo non dichiarato, se è un identificatore che non dice niente di delicato; altrimenti `?`."""
    if isinstance(name, str) and _FIELD_NAME.fullmatch(name) and not _string_codes(name, forbidden):
        return name
    return "?"


def _kind_of(kind: str) -> Kind:
    if kind not in KINDS:
        raise ValueError(f"tipo di voce sconosciuto: {kind}")
    return KINDS[kind]


def normalize(kind: str, payload: dict) -> dict:
    """Una copia del payload con `defuse` sui campi `title`, `titles` e `text`. Non è idempotente: la chiama solo
    `ghqueue.submit`, una volta. I valori di un tipo sbagliato restano come sono (li rifiuta `check`)."""
    fields = _kind_of(kind).fields
    if not isinstance(payload, dict):
        return payload
    out = {}
    for name, value in payload.items():
        typ = fields.get(name)
        if typ in ("title", "text") and isinstance(value, str):
            value = defuse(value)
        elif typ == "titles" and isinstance(value, list):
            value = [defuse(x) if isinstance(x, str) else x for x in value]
        out[name] = value
    return out


def check(kind: str, payload: dict, forbidden: Forbidden) -> list[Problem]:
    """I problemi del payload, senza doppioni, nell'ordine dei campi: `field`, `type`, `missing`, `host` (una
    chiave `host` a qualunque profondità) e i codici delle regole sulle stringhe. Lista vuota: il payload può
    uscire."""
    spec = _kind_of(kind)
    if not isinstance(payload, dict):
        return [Problem("payload", "type")]
    out: list[Problem] = []

    def add(name: str, code: str) -> None:
        if Problem(name, code) not in out:
            out.append(Problem(name, code))

    for name, value in payload.items():
        shown = name if name in spec.fields else _shown(name, forbidden)
        if name not in spec.fields:
            add(shown, "field")
        elif not _type_ok(spec.fields[name], value):
            add(name, "type")
        if name == "host":
            add("host", "host")
        if _has_host_key(value):
            add(shown, "host")
        for text in _strings(value):
            for code in _string_codes(text, forbidden):
                add(shown, code)
    for name in spec.fields:
        if name in spec.required and name not in payload:
            add(name, "missing")
    for other, wanted, name in _REQUIRED_WHEN.get(kind, ()):
        if payload.get(other) == wanted and name not in payload:
            add(name, "missing")
    return out


def repo_slug(repo_key: str) -> tuple[str, str] | None:
    """`(proprietario, repo)` di un `repo_key` di github.com (minuscolo, caratteri di GitHub); `None` per un remoto
    locale o un altro host, che non mandano niente (decisione 20)."""
    m = _REPO_KEY.fullmatch(repo_key) if isinstance(repo_key, str) else None
    if m is None or m.group(2) in (".", ".."):
        return None
    return m.group(1), m.group(2)
