#!/usr/bin/env python3
"""Verifica di «Finito quando» del brief corto di C6 (storia, prova vera e chiusura di C), sui file.

Uso, dalla radice del repo:

    python3 -B docs/superpowers/plans/2026-12-18-tollgate-c6-verifica-fine.py --parte a|b [--senza-rete]

C6 si esegue in due parti, ognuna con la sua sessione, il suo ramo e il suo merge: C6a (worktree
`.claude/worktrees/c6a`, ramo `c6a-storia`, registro poi in `docs/sdd/2026-12-18-tollgate-c6a-storia/`)
e C6b (worktree `.claude/worktrees/c6b`, ramo `c6b-prova`, registro poi in
`docs/sdd/2026-12-18-tollgate-c6b-prova/`), che comincia solo dopo il merge di C6a. C6b ha due esiti:
prova riuscita (situazione A) oppure prova non riuscita chiusa dall'utente con «chiudi senza»
(situazione B).

Legge il ledger del workspace nel worktree della parte (una sola cartella sotto `.superpowers/sdd/`;
se il worktree non c'è più, la copia del registro su `main`), la revisione finale e il rapporto del
merge, il rapporto della prova in `docs/verifiche/` (C6b), il piano principale di C su `main`, la
memoria del progetto e il registro copiato su `main`, e stampa la situazione con l'esito di ogni
condizione. Esce con 0 se la parte è finita (anche «finita per ora», in attesa dell'utente), con 1
altrimenti. Non scrive niente e non usa la rete, salvo `git ls-remote` verso il repo del progetto
(`--senza-rete` lo salta, ma allora la condizione «GitHub allineato» non vale; `--remote` lo
sostituisce con un repo nudo locale). Il login viene da `git config user.name`, mai da GitHub, e non
si stampa mai: lo script dice solo SE un valore vietato c'è. `--repo`, `--home`, `--remote`,
`--utente` e `--host` servono alle prove a secco.
"""
from __future__ import annotations

import argparse
import getpass
import re
import socket
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

PIANO_PRINCIPALE = "docs/superpowers/plans/2026-11-20-tollgate-c-piano-principale.md"
PROJECT_REPO = "tollgate"
ROW_PREFIX = "| **C6"
PRESENCE = "Presenze prima del merge:"
CI_PREFIX = "CI di main: verde su "
WORKTREE_ANSWERS = ("rimuovi worktree e ramo", "rimuovi solo il worktree", "tieni tutto")
PROVA_RE = re.compile(r"^docs/verifiche/\d{4}-\d{2}-\d{2}-c6-prova-vera\.md$")
PROBE_REPO_SHAPE = re.compile(r"tollgate-prova-c6-[a-z0-9-]+")
SEP = r"[ \t]+[—–-][ \t]+"
FERMATA = re.compile(r"^Fermata (aperta|chiusa): (.+?)(?:%s(.*?))?[ \t]*$" % SEP)
SCAN = re.compile(r"^Scan pre-flight: chiuso su main ([0-9a-f]{7,40})\b")
ESITO = re.compile(r"^Esito: (riuscita|riuscita \(composita\)|non riuscita: .+)$", re.M)
ESITO_LEDGER = re.compile(r"^Esito della prova: (riuscita|riuscita \(composita\)|non riuscita: .+)$")
TOKEN_SHAPES = (
    ("una forma di token di GitHub", re.compile("gh[pousr]" + "_[A-Za-z0-9_]{20,}|"
                                                + re.escape("github" + "_pat_"))),
    ("una forma di chiave di un bot di Telegram",
     re.compile(r"(?<![0-9])[0-9]{5,}" + ":" + r"[A-Za-z0-9_-]{30,}")),
)

COMMON_STOPS = ("ambiente", "perimetro", "piano rotto", "scelta", "merge", "worktree")
# C6b: le fermate previste che aspettano l'utente (situazione C) e le altre (situazione D).
WAIT_STOPS = ("github repo", "github lavori", "domanda dal vivo", "github storia tollgate",
              "github pulizia")
OTHER_B_STOPS = ("token", "stato non vuoto", "prova", "prova non riuscita", "repo sparito")
MERGE_STOPS = ("merge", "worktree")
# I passi della prova (Task 12) con la loro riga «Prova: <passo> — <esito>».
PROVA_STEPS = ("controlla", "prepara", "repo", "gate", "piccolo", "medio", "giu", "su", "grande 1",
               "grande 2", "grande 3", "madre", "chiudi-issue", "domanda dal vivo", "storia",
               "registra", "rapporto", "pulisci")
PROVA_STEPS_B = ("controlla", "prepara", "rapporto", "pulisci")


@dataclass(frozen=True)
class Part:
    key: str
    name: str
    wt: str
    sdd: str
    branch: str
    stops: tuple[str, ...]


PART_A = Part("a", "C6a", ".claude/worktrees/c6a", "docs/sdd/2026-12-18-tollgate-c6a-storia",
              "c6a-storia", COMMON_STOPS)
PART_B = Part("b", "C6b", ".claude/worktrees/c6b", "docs/sdd/2026-12-18-tollgate-c6b-prova",
              "c6b-prova", COMMON_STOPS + WAIT_STOPS + OTHER_B_STOPS)
# La parte in esame: la fissa `main` prima di ogni lettura.
P: Part = PART_A


@dataclass(frozen=True)
class Variant:
    label: str
    tasks: tuple[str, ...]
    sections: tuple[str, ...]
    words: tuple[tuple[str, tuple[str, ...]], ...]
    merge_full: str
    row_words: str
    memory: str
    closing: str
    absent: tuple[tuple[str, str], ...] = ()


A6A = Variant(
    label="A", tasks=tuple(f"Task {n}: complete" for n in range(1, 10)),
    sections=("Commit e test", "Cosa fa il recupero della storia", "Il gate nuovo in ogni repo",
              "Decisioni prese durante il lavoro", "Rilievi minori rinviati",
              "Cosa cambia nei progetti"),
    words=(("Il gate nuovo in ogni repo", ("init --update",)),
           ("Il gate nuovo in ogni repo", ("0.5.0",)),
           ("Cosa fa il recupero della storia", ("board history",))),
    merge_full="tollgate C6a: recupero della storia, fette e gate (versione 0.5.0)",
    row_words="C6a unita su", memory="- C6a eseguito", closing="Chiusura di C6a: consegnata")

B_SECTIONS = ("Commit e test", "La prova vera", "Cosa resta di C", "Decisioni prese durante il lavoro",
              "Rilievi minori rinviati", "Cosa cambia nei progetti")

A6B = Variant(
    label="A", tasks=tuple(f"Task {n}: complete" for n in range(10, 14)), sections=B_SECTIONS,
    words=(("La prova vera", ("riuscita",)),),
    merge_full="tollgate C6b: prova vera riuscita e chiusura di C",
    row_words="C6b unita su", memory="- C6b eseguito", closing="Chiusura di C6b: consegnata",
    absent=(("La prova vera", "non riuscita"),))

B6B = Variant(
    label="B", tasks=("Task 10: complete", "Task 11: complete"), sections=B_SECTIONS,
    words=(("La prova vera", ("non riuscita",)),),
    merge_full="tollgate C6b: prova vera non riuscita (rapporto e stato)",
    row_words="C6b unita (prova non riuscita) su", memory="- C6b non riuscita",
    closing="Chiusura di C6b: consegnata")


class Check:
    def __init__(self) -> None:
        self.rows: list[tuple[bool, str]] = []

    def __call__(self, ok: object, text: str) -> bool:
        self.rows.append((bool(ok), text))
        return bool(ok)

    @property
    def all_ok(self) -> bool:
        return all(ok for ok, _ in self.rows)


def git(repo: Path, *args: str) -> str | None:
    try:
        out = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                             timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return out.stdout if out.returncode == 0 else None


def git_bytes(repo: Path, *args: str) -> bytes | None:
    try:
        out = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return out.stdout if out.returncode == 0 else None


def read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def on_main(repo: Path, rel: str) -> str | None:
    return git(repo, "show", f"main:{rel}")


def product_file(repo: Path, rel: str) -> str | None:
    """Un file del lavoro: nel worktree della parte se c'è ancora, altrimenti su `main`."""
    if (repo / P.wt).is_dir():
        return read(repo / P.wt / rel)
    return on_main(repo, rel)


def prova_reports(repo: Path) -> list[str]:
    """I rapporti della prova di C6 (`docs/verifiche/<data>-c6-prova-vera.md`): nel worktree, o su
    `main` se il worktree non c'è più."""
    if (repo / P.wt).is_dir():
        base = repo / P.wt / "docs" / "verifiche"
        names = sorted(p.name for p in base.glob("*-c6-prova-vera.md")) if base.is_dir() else []
        rels = [f"docs/verifiche/{n}" for n in names]
    else:
        out = git(repo, "ls-tree", "--name-only", "main", "docs/verifiche/") or ""
        rels = sorted(line for line in out.splitlines())
    return [r for r in rels if PROVA_RE.match(r)]


class Workspace:
    """La cartella del workspace nel worktree, o la copia del registro su `main`."""

    def __init__(self, repo: Path, path: Path | None) -> None:
        self.repo, self.path = repo, path
        self.where = "del workspace" if path else f"della copia su main ({P.sdd}/)"

    def read(self, name: str) -> str | None:
        if self.path is not None:
            return read(self.path / name)
        return on_main(self.repo, f"{P.sdd}/{name}")


def ledger(repo: Path) -> tuple[str | None, Path | None, str]:
    sdd = repo / P.wt / ".superpowers" / "sdd"
    dirs = sorted(p for p in sdd.iterdir() if p.is_dir()) if sdd.is_dir() else []
    if len(dirs) > 1:
        return None, None, f"più di un workspace sotto {P.wt}/.superpowers/sdd/"
    if dirs and (dirs[0] / "progress.md").is_file():
        return read(dirs[0] / "progress.md"), dirs[0], "worktree"
    text = on_main(repo, f"{P.sdd}/progress.md")
    return text, None, "copia su main" if text is not None else "nessun ledger"


def stops(lines: list[str]) -> list[tuple[int, str, str, str | None]]:
    out = []
    for i, line in enumerate(lines):
        m = FERMATA.match(line)
        if m:
            out.append((i, m.group(1), m.group(2).strip().lower(), m.group(3)))
    return out


def open_stops(lines: list[str]) -> list[str]:
    state: dict[str, bool] = {}
    for _, kind, case, _ in stops(lines):
        state.pop(case, None)
        state[case] = kind == "aperta"
    return [c for c, is_open in state.items() if is_open]


def answers(lines: list[str], case: str) -> list[str]:
    return [a.strip() for _, kind, c, a in stops(lines) if kind == "chiusa" and c == case and a]


def index_of(lines: list[str], prefix: str) -> int | None:
    return next((i for i, line in enumerate(lines) if line.startswith(prefix)), None)


def has_line(lines: list[str], prefix: str, after: int = -1) -> bool:
    return any(line.startswith(prefix) for line in lines[after + 1:])


def section(text: str, title: str) -> str | None:
    m = re.search(r"^## %s[ \t]*$(.*?)(?=^## |\Z)" % re.escape(title), text, re.M | re.S)
    return m.group(1) if m else None


def bullets(body: str) -> int:
    return sum(1 for line in body.splitlines() if line.startswith("- "))


def deferred_rows(review: str) -> int:
    count = 0
    for line in review.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if cells and cells[-1].lower().startswith("rinviato"):
            count += 1
    return count


def memory_text(repo: Path, home: Path) -> str | None:
    slug = re.sub(r"[^A-Za-z0-9]", "-", str(repo))
    return read(home / ".claude" / "projects" / slug / "memory" / "plugin-workflow-decisioni.md")


def worktree_listed(repo: Path, rel: str) -> bool:
    out = git(repo, "worktree", "list", "--porcelain") or ""
    target = (repo / rel).resolve()
    return any(line.startswith("worktree ") and Path(line[9:]).resolve() == target
               for line in out.splitlines())


def branch_exists(repo: Path, name: str) -> bool:
    return git(repo, "rev-parse", "--verify", "--quiet", f"refs/heads/{name}") is not None


def is_ancestor(repo: Path, older: str, newer: str) -> bool:
    return git(repo, "merge-base", "--is-ancestor", older, newer) is not None


def full_sha(repo: Path, given: str) -> str:
    if not re.fullmatch(r"[0-9a-f]{7,40}", given):
        return ""
    return (git(repo, "rev-parse", "--verify", "--quiet", f"{given}^{{commit}}") or "").strip()


def scan_sha(repo: Path, lines: list[str]) -> str:
    given = next((m.group(1) for line in lines if (m := SCAN.match(line))), "")
    return full_sha(repo, given) if given else ""


def find_merge(repo: Path, lines: list[str], v: Variant) -> tuple[str, int] | None:
    """Il più vecchio commit di `git log --first-parent <sha dello scan>..main` con l'oggetto esatto
    del merge della parte: i commit del piano e dei brief stanno prima dello scan; i commit di
    documenti dopo il merge hanno un altro oggetto. Un avanti veloce non ha quell'oggetto nella
    storia --first-parent; uno «--squash» ha un genitore solo."""
    base = scan_sha(repo, lines)
    span = f"{base}..main" if base else "main"
    log = git(repo, "log", "--first-parent", span, "--format=%H %P%x09%s") or ""
    found = []
    for line in log.splitlines():
        head, _, subject = line.partition("\t")
        sha, *parents = head.split()
        if subject == v.merge_full:
            found.append((sha, len(parents)))
    return found[-1] if found else None


def forbidden_patterns(login: str, user: str, host: str) -> list[tuple[str, re.Pattern]]:
    out: list[tuple[str, re.Pattern]] = []
    if login:
        out.append(("il login dell'account", re.compile(re.escape(login), re.I)))
    if user:
        out.append(("un percorso sotto la cartella personale",
                    re.compile(re.escape("/".join(("", "home", user))))))
        out.append(("il nome utente della macchina", re.compile(r"\b%s\b" % re.escape(user))))
    if host:
        out.append(("il nome della macchina", re.compile(r"\b%s\b" % re.escape(host))))
    out.append(("il nome reale del repo di prova", PROBE_REPO_SHAPE))
    out.extend(TOKEN_SHAPES)
    return out


def row_c6(repo: Path) -> str:
    plan = on_main(repo, PIANO_PRINCIPALE) or ""
    return next((l for l in plan.splitlines() if l.startswith(ROW_PREFIX)), "")


def c6a_on_main(repo: Path) -> bool:
    """C6a è unita se la riga C6 lo dice o se `main` ha il commit del suo merge (la riga può essere riscritta
    da C6b)."""
    if A6A.row_words in row_c6(repo):
        return True
    subjects = git(repo, "log", "--first-parent", "--format=%s", "main") or ""
    return A6A.merge_full in subjects.splitlines()


# ---------------------------------------------------------------- condizioni comuni


def check_scan(c: Check, repo: Path, lines: list[str]) -> None:
    hit = next(((i, m.group(1)) for i, line in enumerate(lines) if (m := SCAN.match(line))), None)
    if hit is None:
        c(False, "1 ledger: «Scan pre-flight: chiuso su main <sha> …»")
        return
    at, given = hit
    c(True, "1 ledger: «Scan pre-flight: chiuso su main <sha> …»")
    firsts = [i for i, line in enumerate(lines) if re.match(r"^Task \d+: complete", line)]
    c(not firsts or at < min(firsts),
      "1 la riga dello scan pre-flight viene prima del primo «Task N: complete»")
    c(full_sha(repo, given), f"1 lo SHA dello scan pre-flight ({given[:12]}) esiste")


def check_tasks(c: Check, lines: list[str], v: Variant) -> None:
    for prefix in v.tasks:
        c(has_line(lines, prefix), f"2 ledger: «{prefix}»")


def code_changed(lines: list[str]) -> bool | None:
    """C6b: `True` con «Codice cambiato in C6b: sì …», `False` con «… no», `None` senza la riga."""
    row = next((l for l in reversed(lines) if l.startswith("Codice cambiato in C6b: ")), None)
    if row is None:
        return None
    rest = row[len("Codice cambiato in C6b: "):].lower()
    return True if rest.startswith(("sì", "si")) else (False if rest.startswith("no") else None)


def check_review_and_suite(c: Check, lines: list[str]) -> None:
    first = index_of(lines, "Revisione finale (Fable):")
    c(first is not None, "5 ledger: «Revisione finale (Fable): …»")
    c(first is not None and has_line(lines, "Revisione finale chiusa: 0 critical, 0 important "
                                            "aperti", first),
      "5 ledger: «Revisione finale chiusa: 0 critical, 0 important aperti» dopo la revisione")
    runs = (1, 2, 3)
    if P is PART_B:
        changed = code_changed(lines)
        c(changed is not None, "5 ledger: «Codice cambiato in C6b: no» oppure «… sì — <cosa>»")
        runs = (1, 2, 3) if changed else (1,)
    for n in runs:
        prefix = f"Suite finale corsa {n}: verde su python3.11 e python3"
        c(has_line(lines, prefix), f"5 ledger: «{prefix} …»")


def check_merge_report(c: Check, lines: list[str], ws: Workspace, v: Variant) -> None:
    report = ws.read("rapporto-merge.md")
    c(report is not None, f"6 rapporto-merge.md {ws.where} esiste")
    c(True, "6 ledger: «Rapporto del merge: consegnato»")
    if report is None:
        return
    for title in v.sections:
        c(section(report, title) is not None, f"6 il rapporto del merge ha «## {title}»")
    for title, words in v.words:
        body = (section(report, title) or "").lower()
        c(any(w.lower() in body for w in words),
          f"6 la sezione «{title}» del rapporto del merge dice «{' » o «'.join(words)}»")
    for title, word in v.absent:
        body = (section(report, title) or "").lower()
        c(word not in body, f"6 la sezione «{title}» del rapporto del merge non dice «{word}»")
    marker = index_of(lines, "Rapporto del merge: consegnato")
    if marker is not None:
        rulings = sum(1 for line in lines[:marker] if line.startswith("Ruling:"))
        got = bullets(section(report, "Decisioni prese durante il lavoro") or "")
        c(got == rulings, f"6 «Decisioni prese durante il lavoro» ha un elemento per ognuna delle "
                          f"{rulings} righe «Ruling:» prima del rapporto (trovati {got})")
    review = ws.read("final-review.md")
    c(review is not None, f"6 final-review.md {ws.where} esiste")
    if review is not None:
        want = deferred_rows(review)
        body = section(report, "Rilievi minori rinviati") or ""
        got = bullets(body)
        c(got == want and (want > 0 or "Nessuno." in body),
          f"6 «Rilievi minori rinviati» ha un elemento per ognuna delle {want} righe di triage "
          f"«rinviato» (trovati {got}; con zero righe serve «Nessuno.»)")
    c(report.rstrip().endswith("Posso unire su `main`?"),
      "6 il rapporto del merge finisce con «Posso unire su `main`?»")


def check_presence(c: Check, lines: list[str]) -> None:
    marker = index_of(lines, "Rapporto del merge: consegnato")
    first_merge = next((i for i, kind, case, _ in stops(lines)
                        if marker is not None and i > marker and kind == "aperta"
                        and case == "merge"), None)
    hit = next((i for i, line in enumerate(lines) if line.startswith(PRESENCE)
                and marker is not None and i > marker), None)
    c(hit is not None and first_merge is not None and hit < first_merge,
      f"7 ledger: «{PRESENCE} …» dopo il rapporto e prima di «Fermata aperta: merge»")


def check_ci(c: Check, repo: Path, lines: list[str], merge: str | None) -> None:
    ci = [line for line in lines if line.startswith(CI_PREFIX)]
    if not ci:
        c(False, f"8.6 ledger: «{CI_PREFIX}<sha>»")
        return
    words = ci[-1][len(CI_PREFIX):].split()
    given = words[0] if words else ""
    full = full_sha(repo, given)
    c(full, f"8.6 lo SHA dell'ultima riga «{CI_PREFIX}…» ({given[:12] or '?'}) esiste")
    if not full:
        return
    c(merge is not None and is_ancestor(repo, merge, full),
      f"8.6 il commit del merge è un antenato di {full[:12]} (o è lui)")
    c(is_ancestor(repo, full, "main"), f"8.6 {full[:12]} è un antenato di main (o è main)")
    out = git(repo, "log", "-m", "--first-parent", "--no-renames", "--format=", "--name-only",
              f"{full}..main")
    outside = [f for f in (out or "").splitlines()
               if f.strip() and not f.startswith(P.sdd + "/")]
    c(out is not None and not outside,
      f"8.6 i commit dopo {full[:12]} su main toccano solo {P.sdd}/ ({len(outside)} file fuori)")


def check_registry(c: Check, repo: Path, login: str, user: str, host: str) -> None:
    c(on_main(repo, f"{P.sdd}/README.md") is not None, f"8.5 {P.sdd}/README.md è su main")
    tree = [p for p in (git(repo, "ls-tree", "-r", "--name-only", "main", "--", P.sdd)
                        or "").splitlines() if p.strip()]
    if P is PART_B:
        tree += prova_reports(repo)
    names = [Path(p).name for p in tree]
    c(not any(n.endswith(".diff") or re.match(r"suite-.*\.log$", n) for n in names),
      f"8.5 {P.sdd}/ su main non contiene pacchetti .diff né log della suite")
    c(login, "8.5 il login si ricava da git config user.name (per cercarlo nel registro)")
    c(user, "8.5 il nome utente della macchina è noto (--utente non vuoto)")
    c(host, "8.5 il nome della macchina è noto (--host non vuoto)")
    texts = []
    for p in tree:
        raw = git_bytes(repo, "show", f"main:{p}")
        texts.append(raw.decode("utf-8", "replace") if raw is not None else "")
    where = "il registro (e il rapporto della prova)" if P is PART_B else "il registro"
    for label, pattern in forbidden_patterns(login, user, host):
        hits = sum(1 for t in texts if pattern.search(t))
        c(hits == 0, f"8.5 {where} su main non contiene {label} ({hits} file)")


def check_worktree(c: Check, repo: Path, lines: list[str], from_main: bool) -> str:
    listed = worktree_listed(repo, P.wt)
    branch = branch_exists(repo, P.branch)
    if not from_main and "worktree" in open_stops(lines):
        c(listed, f"8.9 domanda «worktree» fatta e senza risposta, worktree {P.wt} presente: "
                  f"finito per ora")
        return ("unita su main, domanda sul worktree in attesa (finito per ora)" if listed
                else f"unita su main, domanda sul worktree in attesa ma {P.wt} assente")
    given = answers(lines, "worktree")
    if not given:
        c(False, "8.9 ledger: «Fermata chiusa: worktree — <risposta>»"
                 + (" (la copia su main non ha la copia finale del ledger)" if from_main else ""))
        return "unita su main"
    answer = given[-1].lower()
    choice = next((a for a in WORKTREE_ANSWERS if answer.startswith(a)), None)
    if not from_main:
        copy = [l.rstrip() for l in (on_main(repo, f"{P.sdd}/progress.md") or "").splitlines()]
        c(any(a.lower() == answer for a in answers(copy, "worktree")),
          "8.9 la copia del ledger su main ha la stessa riga «Fermata chiusa: worktree — …» "
          "(copia finale del ledger)")
    where = "presente" if listed else "rimosso"
    has = "presente" if branch else "assente"
    if choice == "tieni tutto":
        c(listed, f"8.9 risposta «tieni tutto»: worktree {where}")
    elif choice == "rimuovi solo il worktree":
        c(not listed and branch, f"8.9 risposta «rimuovi solo il worktree»: worktree {where}, "
                                 f"ramo {P.branch} {has}")
    elif choice == "rimuovi worktree e ramo":
        c(not listed and not branch, f"8.9 risposta «rimuovi worktree e ramo»: worktree {where}, "
                                     f"ramo {P.branch} {has}")
    else:
        c(False, "8.9 la risposta sul worktree non è una delle tre ammesse")
    return "unita su main, chiusura completa"


def check_after_merge(c: Check, args: argparse.Namespace, repo: Path, lines: list[str],
                      from_main: bool, login: str, v: Variant, found: tuple[str, int] | None
                      ) -> str:
    merge = found[0] if found else None
    c(merge, f"8.1 git log --first-parent <scan>..main ha un commit «{v.merge_full}»"
             + (f" (il più vecchio: {merge[:12]})" if merge else ""))
    if found:
        c(found[1] >= 2, f"8.1 quel commit è un commit di merge (git merge --no-ff; genitori: "
                         f"{found[1]})")
    c(v.row_words in row_c6(repo), f"8.2 il piano principale su main ha «{v.row_words}» nella "
                                   f"riga «{ROW_PREFIX}»")
    mem = memory_text(repo, args.home) or ""
    c(any(l.startswith(v.memory) for l in mem.splitlines()),
      f"8.3 plugin-workflow-decisioni.md della memoria ha una riga «{v.memory} …»")
    closing = index_of(lines, v.closing)
    c(closing is not None, f"8.4 ledger: «{v.closing}»")
    c(closing is not None and any(i > closing and kind == "aperta" and case == "worktree"
                                  for i, kind, case, _ in stops(lines)),
      f"8.4 ledger: «Fermata aperta: worktree» dopo «{v.closing}»")
    check_registry(c, repo, login, args.utente, args.host)
    check_ci(c, repo, lines, merge)
    c(closing is not None and has_line(lines, "Subagenti: nessuno in corso", closing),
      f"8.7 ledger: «Subagenti: nessuno in corso» dopo «{v.closing}»")
    if args.senza_rete:
        c(False, "8.8 confronto con GitHub saltato (--senza-rete): la verifica finale si lancia "
                 "senza --senza-rete")
    else:
        remote = args.remote or (f"https://github.com/{login}/{PROJECT_REPO}.git" if login else "")
        local = (git(repo, "rev-parse", "main") or "").strip()
        out = git(repo, "ls-remote", remote, "main") if remote else None
        far = next((l.split("\t")[0] for l in (out or "").splitlines()
                    if l.endswith("\trefs/heads/main")), "")
        c(local and local == far, f"8.8 il remoto ha lo stesso main ({far[:12] or '?'} contro "
                                  f"{local[:12] or '?'})")
    return check_worktree(c, repo, lines, from_main)


def check_merge(c: Check, args: argparse.Namespace, repo: Path, lines: list[str],
                from_main: bool, login: str, v: Variant, found: tuple[str, int] | None) -> str:
    merge_lines = [line for line in lines if line.startswith("Merge:")]
    if not merge_lines:
        waiting = "merge" in open_stops(lines)
        c(waiting, "8 rapporto consegnato, fermata «merge» aperta e nessuna riga «Merge:»: "
                   "finito per ora")
        return ("merge in attesa della risposta dell'utente (finito per ora)" if waiting
                else "fermata «merge» non aperta e nessuna riga «Merge:»")
    last = merge_lines[-1]
    if last.startswith("Merge: no dell'utente"):
        c(True, "8 ultima riga «Merge: no dell'utente»: il lavoro è finito qui")
        return "merge rifiutato dall'utente (finito qui)"
    if last.startswith("Merge: OK dell'utente"):
        c(True, "8 ultima riga «Merge: OK dell'utente»: valgono i passi dopo il merge")
        return check_after_merge(c, args, repo, lines, from_main, login, v, found)
    c(False, "8 l'ultima riga «Merge:» non è «OK dell'utente» né «no dell'utente»")
    return "riga «Merge:» non riconosciuta"


# ---------------------------------------------------------------- condizioni di C6b


def check_proof(c: Check, repo: Path, lines: list[str], v: Variant) -> None:
    """3 di C6b: presenze, stato vuoto, i passi della prova, l'esito uguale al rapporto, la storia."""
    pres = index_of(lines, "Presenze: ")
    scan = next((i for i, line in enumerate(lines) if SCAN.match(line)), None)
    c(pres is not None and scan is not None and pres < scan,
      "3 ledger: «Presenze: …» del Task 10, prima della riga dello scan")
    goes_on = any(a.lower().startswith("avanti") for a in answers(lines, "stato non vuoto"))
    c(has_line(lines, "Stato vero: vuoto") or goes_on,
      "3 ledger: «Stato vero: vuoto», oppure «Fermata chiusa: stato non vuoto — avanti …»")
    steps = PROVA_STEPS if v is A6B else PROVA_STEPS_B
    for step in steps:
        pat = re.compile(r"^Prova: %s%s" % (re.escape(step), SEP))
        c(any(pat.match(line) for line in lines), f"3 ledger: «Prova: {step} — <esito>»")
    rows = [m.group(1) for line in lines if (m := ESITO_LEDGER.match(line))]
    last = rows[-1] if rows else None
    ok_outcome = (last is not None and (last.startswith("non riuscita") if v is B6B
                                        else not last.startswith("non riuscita")))
    c(ok_outcome, "3 ledger: «Esito della prova: "
                  + ("non riuscita: <motivo>»" if v is B6B else "riuscita» o «riuscita (composita)»"))
    reports = prova_reports(repo)
    c(len(reports) == 1, f"3 un solo rapporto docs/verifiche/<data>-c6-prova-vera.md "
                         f"(trovati {len(reports)})")
    if len(reports) == 1:
        text = product_file(repo, reports[0]) or ""
        m = ESITO.search("\n".join(text.splitlines()[:5]))
        c(m is not None and last is not None and m.group(1) == last,
          f"3 la riga «Esito:» del rapporto (prime 5 righe) è uguale a «Esito della prova:» del "
          f"ledger")
    if v is A6B:
        rinviata = has_line(lines, "Storia di tollgate: rinviata dall'utente")
        done = any(re.match(r"^Storia di tollgate: \d+ lavori in coda, seconda corsa 0 nuove", l)
                   for l in lines)
        c(done or rinviata, "4 ledger: «Storia di tollgate: <n> lavori in coda, seconda corsa 0 "
                            "nuove» oppure «Storia di tollgate: rinviata dall'utente»")
    else:
        c(any(a.lower().startswith("chiudi senza") for a in answers(lines, "prova non riuscita")),
          "4 ledger: «Fermata chiusa: prova non riuscita — chiudi senza …»")


def check_situation(c: Check, args: argparse.Namespace, repo: Path, lines: list[str],
                    ws_path: Path | None, login: str, v: Variant) -> str:
    check_scan(c, repo, lines)
    check_tasks(c, lines, v)
    if P is PART_B:
        check_proof(c, repo, lines, v)
    found = find_merge(repo, lines, v)
    check_review_and_suite(c, lines)
    check_merge_report(c, lines, Workspace(repo, ws_path), v)
    check_presence(c, lines)
    return check_merge(c, args, repo, lines, ws_path is None, login, v, found)


def default_user() -> str:
    try:
        return getpass.getuser()
    except (KeyError, OSError):
        return ""


def pick_variant(lines: list[str]) -> Variant:
    if P is PART_A:
        return A6A
    closed = answers(lines, "prova non riuscita")
    return B6B if closed and closed[-1].lower().startswith("chiudi senza") else A6B


def main(argv: list[str] | None = None) -> int:
    global P
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--parte", choices=("a", "b"), required=True)
    ap.add_argument("--repo", type=Path, default=Path.cwd())
    ap.add_argument("--home", type=Path, default=Path.home())
    ap.add_argument("--remote", default="")
    ap.add_argument("--utente", default=None)
    ap.add_argument("--host", default=None)
    ap.add_argument("--senza-rete", action="store_true")
    args = ap.parse_args(argv)
    P = PART_A if args.parte == "a" else PART_B
    args.utente = default_user() if args.utente is None else args.utente
    args.host = socket.gethostname() if args.host is None else args.host
    repo = args.repo.resolve()
    login = (git(repo, "config", "user.name") or "").strip()
    c = Check()
    print(f"Lavoro: {P.name}")
    if P is PART_B and not c6a_on_main(repo):
        print("Ledger: non letto")
        situation = "nessuna: C6a non ancora unita su main (C6b non comincia)"
        c(False, f"main ha il merge «{A6A.merge_full}» o «{A6A.row_words}» nella riga «{ROW_PREFIX}»")
    else:
        text, ws_path, origin = ledger(repo)
        print(f"Ledger: {origin}")
        if text is None:
            if origin.startswith("più di un"):
                situation = "nessuna: più di un workspace, ledger non verificabile"
                c(False, f"una sola cartella sotto {P.wt}/.superpowers/sdd/")
            else:
                situation = "nessuna: lavoro non cominciato"
                c(False, f"il ledger di {P.name} esiste (nel worktree o su main)")
        else:
            lines = [line.rstrip() for line in text.splitlines()]
            unknown = sorted({case for _, _, case, _ in stops(lines) if case not in P.stops})
            pending = [s for s in open_stops(lines) if s not in MERGE_STOPS]
            if unknown:
                situation = "nessuna: fermata con un caso non riconosciuto"
                c(False, "caso di fermata non riconosciuto (i casi sono: " + ", ".join(P.stops)
                         + "; trovati: " + ", ".join(unknown) + ")")
            elif pending and pending[-1] in WAIT_STOPS:
                situation = f"C: in attesa dell'utente ({pending[-1]}; finito per ora)"
                c(True, f"fermata «{pending[-1]}» aperta nel ledger, l'utente non ha ancora "
                        f"risposto")
            elif pending:
                situation = f"D: fermata aperta ({pending[-1]}; finito per ora)"
                c(True, f"fermata «{pending[-1]}» aperta nel ledger, l'utente non ha ancora "
                        f"risposto")
            else:
                v = pick_variant(lines)
                if not has_line(lines, "Rapporto del merge: consegnato"):
                    situation = "nessuna: lavoro in corso"
                    done = sum(1 for t in v.tasks if has_line(lines, t))
                    c(False, f"ledger: «Rapporto del merge: consegnato» (task chiusi finora: "
                             f"{done} su {len(v.tasks)})")
                else:
                    state = check_situation(c, args, repo, lines, ws_path, login, v)
                    head = {A6A: "A: C6a", A6B: "A: prova riuscita",
                            B6B: "B: prova non riuscita"}[v]
                    situation = f"{head}, {state}"
    print(f"Situazione: {situation}")
    for ok, row in c.rows:
        print(f"[{'OK' if ok else 'NO'}] {row}")
    done = c.all_ok
    print(f"ESITO: {'finito' if done else 'non finito'}")
    return 0 if done else 1


if __name__ == "__main__":
    sys.exit(main())
