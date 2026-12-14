"""Forma della spec L2 (spec 6.2): fette previste e sezioni da «pitch»."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .plan import _Fences

SLICES_SECTION = "Fette previste"
PITCH_SECTIONS = ("Tane di coniglio", "Cosa non fare")
MAX_SLICES = 100  # sotto-issue per issue: limite di GitHub
_H2 = re.compile(r"^## (.+)$")
# Il titolo (della sezione come della fetta) si ripulisce con `rstrip` e non con un `\s*$`
# dopo un `.*?`, che su una lunga serie di spazi nel titolo sarebbe quadratico.
_ITEM = re.compile(r"^(\d+)\.\s+(\S.*)$")
# L'annotazione «(dopo a, b)» in fondo al titolo: «dopo», spazi liberi e una cifra; il
# contenuto si convalida dopo. Nessuna ripetizione annidata: `[^()]*` si ferma alla
# parentesi seguente, quindi una riga lunga o piena di parentesi resta lineare.
_AFTER = re.compile(r"\(\s*dopo\s*([0-9][^()]*)\)$", re.IGNORECASE)
_DEP = re.compile(r"[0-9]+")


def _sections(text: str) -> list[tuple[str, list[str]]]:
    """Le sezioni `##` fuori dai recinti, con le righe che le seguono (anch'esse fuori dai
    recinti)."""
    out: list[tuple[str, list[str]]] = []
    fences = _Fences()
    for line in text.splitlines():
        if fences.inside(line):
            continue
        m = _H2.match(line)
        if m:
            out.append((m.group(1).rstrip(), []))
        elif out:
            out[-1][1].append(line)
    return out


def _items(text: str) -> list[tuple[str, str]]:
    """Le voci numerate della sezione `## Fette previste` (recinti saltati): numero e titolo."""
    for title, lines in _sections(text):
        if title == SLICES_SECTION:
            return [(m.group(1), m.group(2).rstrip()) for m in map(_ITEM.match, lines) if m]
    return []


def slice_titles(text: str) -> list[str]:
    """Il testo delle voci numerate («1. titolo») della sezione `## Fette previste`."""
    return [title for _, title in _items(text)]


class SliceFormatError(ValueError):
    """La sezione `## Fette previste` non ha la forma delle dipendenze (decisione 2 di C5)."""


@dataclass(frozen=True)
class SliceEntry:
    k: int
    title: str
    after: tuple[int, ...] | None  # None: la voce non ha l'annotazione «(dopo …)»


def _after(k: int, raw: str) -> tuple[int, ...]:
    """Il contenuto di un'annotazione della fetta k: numeri fra 1 e k-1, senza ripetizioni."""
    parts = [p.strip() for p in raw.split(",")]
    if not all(_DEP.fullmatch(p) for p in parts):
        raise SliceFormatError(f"fetta {k}: l'annotazione «(dopo …)» non è valida: "
                               "servono numeri di fetta separati da virgole")
    if k == 1:
        raise SliceFormatError("la fetta 1 non può avere dipendenze")
    out: list[int] = []
    for p in parts:
        d = p.lstrip("0")
        j = int(d) if d and len(d) <= 3 else 0  # più di tre cifre è comunque fuori da 1..k-1
        if not 1 <= j < k:
            raise SliceFormatError(f"fetta {k}: una dipendenza non è fra 1 e {k - 1}")
        if j in out:
            raise SliceFormatError(f"fetta {k}: la dipendenza {j} è ripetuta")
        out.append(j)
    return tuple(out)


def slice_entries(text: str) -> list[SliceEntry]:
    """Le voci di `## Fette previste` con le dipendenze scritte (decisione 2 di C5): le voci
    numerate 1..n in ordine, al più `MAX_SLICES`, ognuna con la sua annotazione valida."""
    items = _items(text)
    if len(items) > MAX_SLICES:
        raise SliceFormatError(f"più di {MAX_SLICES} fette ({len(items)}): "
                               "GitHub non ne collega di più a un'issue")
    out: list[SliceEntry] = []
    for k, (num, title) in enumerate(items, start=1):
        if not (num.isascii() and len(num) <= 3 and int(num) == k):
            raise SliceFormatError(f"numerazione delle fette: la voce {k} non ha il numero "
                                   f"{k} (le voci vanno numerate da 1 a n, in ordine)")
        after = None
        a = _AFTER.search(title)
        if a:
            after = _after(k, a.group(1))
            title = title[:a.start()].rstrip()
        if not title:
            raise SliceFormatError(f"manca il titolo della fetta {k}")
        out.append(SliceEntry(k, title, after))
    return out


def slice_deps(entries: list[SliceEntry]) -> dict[int, tuple[int, ...]]:
    """Le dipendenze che valgono per ogni fetta (decisione 2 di C5). Senza annotazioni ogni
    fetta k > 1 dipende dalla k-1; con almeno una, una voce senza annotazione dipende solo
    dalla fetta 1. La fetta 1 è sempre una dipendenza delle altre e non ne ha."""
    annotated = any(e.after is not None for e in entries)
    deps: dict[int, tuple[int, ...]] = {}
    for e in entries:
        if e.k == 1:
            deps[1] = ()
            continue
        own = set(e.after or ()) if annotated else {e.k - 1}
        deps[e.k] = tuple(sorted(own | {1}))
    return deps


def slices(text: str) -> int:
    """Il numero di fette previste; senza sezione o senza voci è una."""
    return len(slice_titles(text)) or 1


def pitch_problems(text: str) -> list[str]:
    """Una riga per ogni sezione di `PITCH_SECTIONS` che manca."""
    present = {title for title, _ in _sections(text)}
    return [f"manca la sezione «## {s}» (spec L2, 6.2)" for s in PITCH_SECTIONS
            if s not in present]
