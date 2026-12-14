"""La fetta riconosciuta da GitHub (C5, decisione 11), non dallo stato locale: funziona da
qualunque computer.

Una sotto-issue di tollgate porta nel corpo la riga `tollgate: fetta k/n di #N`
(`slicing._issue_payload`) e ha per autore il proprietario del repo. La madre si legge da quella
riga, mai dalla cartella dell'approvazione (che dopo una nuova approvazione da una fetta
successiva è quella della fetta). Corpi e autori sono dati non fidati: si confrontano con la riga
e con il proprietario, e nei messaggi entrano al più i numeri letti dalla riga. La usano
`start --spec` e `adopt` (decisione 18), solo con la coda accesa (`slicing.queue_on`)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from tollgate_analysis import specdoc

from . import gh

# La riga intera, solo cifre ASCII: k e n al più tre cifre (al più `specdoc.MAX_SLICES` fette).
_LINE = re.compile(r"tollgate: fetta ([0-9]{1,3})/([0-9]{1,3}) di #([0-9]{1,10})", re.ASCII)


@dataclass(frozen=True)
class Recognition:
    """`status` fra `slice` (riconosciuta), `no_line` (il corpo non ha la riga), `not_owner` (la
    riga c'è ma `author_association` non è `OWNER`), `no_children` (N non ha sotto-issue di
    tollgate) e `not_listed` (N ne ha, ma M non è fra loro). `mother` e `k` vengono dalla riga
    di M, `n` è il massimo fra la riga di M e quelle delle sorelle (dopo una nuova approvazione
    con più fette le sotto-issue vecchie tengono la riga con l'n vecchio: come il piano della
    madre, decisione 18); tutti nulli con `no_line` e con `not_owner`, dove non sono fidati.
    `siblings` le sotto-issue di tollgate di N per numero di fetta (vuoto senza lettura). Il
    corpo delle sotto-issue non esce dal `repr` (`gh.SubIssue`)."""
    status: str
    mother: int | None
    k: int | None
    n: int | None
    siblings: dict[int, gh.SubIssue] = field(default_factory=dict)


def slice_line(body: str) -> tuple[int, int, int] | None:
    """`(k, n, N)` dalla prima riga `tollgate: fetta k/n di #N` valida del corpo:
    1 ≤ k ≤ n ≤ `specdoc.MAX_SLICES` e N ≥ 1. Così un piano ricostruito da GitHub non ha mai n
    oltre il limite né fette fuori da 1..n (Task 5)."""
    for text in body.splitlines():
        m = _LINE.fullmatch(text)
        if m is None:
            continue
        k, n, mother = (int(g) for g in m.groups())
        if 1 <= k <= n <= specdoc.MAX_SLICES and mother >= 1:
            return k, n, mother
    return None


def _ours(sub: gh.SubIssue, owner: str) -> bool:
    """L'autore è il proprietario del repo, senza maiuscole (D16, come `ghops._own_repo`)."""
    return sub.author is not None and sub.author.lower() == owner.lower()


def children(state, main, n: int, owner: str) -> dict[int, gh.SubIssue]:
    """Le sotto-issue di tollgate di `n`, per numero di fetta: autore il proprietario e la riga
    con la madre `n`. Con due issue per la stessa fetta (un doppione collegato a mano) vince
    quella col numero più basso. `GhError` se GitHub non risponde."""
    out: dict[int, gh.SubIssue] = {}
    for sub in gh.sub_issues(state, main, n):
        found = slice_line(sub.body) if _ours(sub, owner) else None
        if found is None or found[2] != n:
            continue
        k = found[0]
        if k not in out or sub.number < out[k].number:
            out[k] = sub
    return out


def recognize(state, main, issue: gh.Issue, owner: str) -> Recognition:
    """La fetta dell'issue M (già letta con `gh.issue`): con la riga e `author_association`
    `OWNER` legge le sotto-issue della madre e conferma che M c'è, con autore il proprietario.
    `GhError` se GitHub non risponde."""
    found = slice_line(issue.body)
    if found is None:
        return Recognition("no_line", None, None, None)
    k, n, mother = found
    if issue.author_association != "OWNER":       # i numeri non li ha scritti il proprietario
        return Recognition("not_owner", None, None, None)
    siblings = children(state, main, mother, owner)
    if not siblings:
        return Recognition("no_children", mother, k, n)
    # `children` tiene solo le sotto-issue con una riga valida: `slice_line` non è mai `None`.
    n = max(n, *(slice_line(sub.body)[1] for sub in siblings.values()))
    if not any(sub.number == issue.number for sub in siblings.values()):
        return Recognition("not_listed", mother, k, n, siblings)
    return Recognition("slice", mother, k, n, siblings)


def spec_deps(text: str | None, k: int) -> tuple[tuple[int, ...], str | None]:
    """Le dipendenze della fetta `k` dalla spec (decisione 2) e `None`; se la spec non si legge
    per le dipendenze (testo assente, forma non valida, nessuna voce o la fetta non elencata) la
    sola fetta 1, che è sempre una dipendenza delle altre, e il motivo. Il motivo ha solo numeri:
    i messaggi di `specdoc` non citano il testo della spec."""
    fallback = (1,) if k > 1 else ()
    if text is None:
        return fallback, "la spec non si legge per le dipendenze"
    try:
        entries = specdoc.slice_entries(text)
    except specdoc.SliceFormatError as e:
        return fallback, f"la spec non si legge per le dipendenze ({e})"
    if k > len(entries):        # anche nessuna voce: `slices` direbbe 1, qui la fetta non c'è
        return fallback, f"la spec non elenca la fetta {k}"
    return specdoc.slice_deps(entries)[k], None
