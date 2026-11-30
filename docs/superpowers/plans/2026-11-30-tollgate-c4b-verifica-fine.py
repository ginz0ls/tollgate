#!/usr/bin/env python3
"""Verifica di «Finito quando» del brief corto di C4b, solo sui file, per una delle due parti.

Uso, dalla radice del repo:

    python3 -B docs/superpowers/plans/2026-11-30-tollgate-c4b-verifica-fine.py 1 [--senza-rete]
    python3 -B docs/superpowers/plans/2026-11-30-tollgate-c4b-verifica-fine.py 2 [--senza-rete]

La parte 1 è «C4b-1: le bacheche» (worktree `.claude/worktrees/c4b`, ramo `c4b-bacheche`), la
parte 2 è «C4b-2: avvisi, Telegram e allineamento» (worktree `.claude/worktrees/c4b2`, ramo
`c4b-avvisi`), che comincia solo dopo che la parte 1 è unita su `main`.

Legge il ledger del workspace nel worktree della parte (una sola cartella sotto
`.superpowers/sdd/`; se il worktree non c'è più, la copia del registro su `main`), `final-review.md`
e `rapporto-merge.md`, il piano principale di C su `main`, la memoria del progetto e il registro
copiato su `main`, e stampa la situazione con l'esito di ogni condizione. Esce con 0 se il lavoro
della parte è finito (anche «finito per ora», in attesa dell'utente), con 1 altrimenti. Non scrive
niente e non usa la rete, salvo `git ls-remote` verso il repo del progetto (`--senza-rete` lo salta,
ma allora la condizione 6.8 non vale: la verifica finale si lancia senza; `--remote` lo
sostituisce con un repo nudo locale). Per la parte 2 vuole anche la chiusura della parte 1 su
`main` (stato nel piano principale, registro, riga della memoria). Il login dell'account viene da
`git config user.name` del repo, mai da una chiamata a GitHub, e non si stampa mai: lo script dice
solo SE un valore vietato c'è, mai il valore. `--repo`, `--home`, `--remote`, `--utente` e `--host`
servono alle prove a secco.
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
MERGE_MARKER = "Rapporto del merge: consegnato"
CI_PREFIX = "CI di main: verde su "
COMMON_SECTIONS = ("Decisioni prese durante il lavoro", "Rilievi minori rinviati",
                   "Cosa cambia nei progetti")
WORKTREE_ANSWERS = ("rimuovi worktree e ramo", "rimuovi solo il worktree", "tieni tutto")
# I sei casi di fermata del piano (sezione «Fermate previste»); un altro nome non vale.
STOP_CASES = ("ambiente", "perimetro", "piano rotto", "scelta", "merge", "worktree")
SEP = r"[ \t]+[—–-][ \t]+"
FERMATA = re.compile(r"^Fermata (aperta|chiusa): (.+?)(?:%s(.*?))?[ \t]*$" % SEP)
SCAN = re.compile(r"^Scan pre-flight: chiuso su main ([0-9a-f]{7,40})\b")
# Il nome del repo di prova delle sonde, costruito a pezzi come nel modello di C4a.
PROBE_REPO = "tollgate-c4-" + "probe"
# Le forme di un token di GitHub e di una chiave di un bot di Telegram, costruite a pezzi perché la
# scansione dei segreti non scatti su questo file.
TOKEN_SHAPES = (
    ("una forma di token di GitHub", re.compile("gh[pousr]" + "_[A-Za-z0-9_]{20,}|"
                                                + re.escape("github" + "_pat_"))),
    ("una forma di chiave di un bot di Telegram",
     re.compile(r"(?<![0-9])[0-9]{5,}" + ":" + r"[A-Za-z0-9_-]{30,}")),
)


@dataclass(frozen=True)
class Part:
    key: str
    name: str
    wt: str
    branch: str
    sdd: str
    tasks: tuple[int, ...]
    merge_full: str
    sections: tuple[str, ...]
    words: tuple[tuple[str, tuple[str, ...]], ...]

    @property
    def merge_prefix(self) -> str:
        return f"tollgate {self.name}:"

    @property
    def memory(self) -> str:
        return f"- {self.name} eseguito"

    @property
    def closing(self) -> str:
        return f"Chiusura di {self.name}: consegnata"

    @property
    def row_words(self) -> str:
        return f"{self.name} unita su"


PARTS = {
    "1": Part(
        key="1", name="C4b-1", wt=".claude/worktrees/c4b", branch="c4b-bacheche",
        sdd="docs/sdd/2026-11-30-tollgate-c4b-1-bacheche", tasks=tuple(range(1, 9)),
        merge_full=("tollgate C4b-1: le bacheche (bacheca principale e di progetto, token con "
                    "project e repo)"),
        sections=("Commit e test", "Le bacheche", "Il token delle bacheche",
                  "La prima volta su GitHub vero") + COMMON_SECTIONS,
        # Le parole come il piano le scrive (decisione 19 dice «ramo predefinito», «Cosa prepara
        # l'utente» «ramo principale»): vale l'una o l'altra.
        words=(("Il token delle bacheche", ("accesso pieno",)),
               ("La prima volta su GitHub vero", ("enabled = false",)),
               ("La prima volta su GitHub vero", ("ramo predefinito", "ramo principale")))),
    "2": Part(
        key="2", name="C4b-2", wt=".claude/worktrees/c4b2", branch="c4b-avvisi",
        sdd="docs/sdd/2026-11-30-tollgate-c4b-2-avvisi", tasks=tuple(range(9, 17)),
        merge_full=("tollgate C4b-2: avvisi, Telegram e allineamento (assegnazione, notifica "
                    "dopo 2 minuti, macchina del lavoro)"),
        sections=("Commit e test", "Gli avvisi", "Telegram: cosa prepari tu",
                  "La macchina e l'allineamento") + COMMON_SECTIONS,
        # «Non incollare mai» è la frase del piano; «mai incollare» quella delle istruzioni di prima.
        words=(("Telegram: cosa prepari tu", ("board telegram set",)),
               ("Telegram: cosa prepari tu", ("non incollare mai", "mai incollare")))),
}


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


class Workspace:
    """La cartella del workspace nel worktree, o la copia del registro su `main`."""

    def __init__(self, repo: Path, part: Part, path: Path | None) -> None:
        self.repo, self.part, self.path = repo, part, path
        self.where = "del workspace" if path else f"della copia su main ({part.sdd}/)"

    def read(self, name: str) -> str | None:
        if self.path is not None:
            return read(self.path / name)
        return on_main(self.repo, f"{self.part.sdd}/{name}")


def ledger(repo: Path, part: Part) -> tuple[str | None, Path | None, str]:
    """Il ledger, la cartella del workspace (se nel worktree) e da dove viene."""
    sdd = repo / part.wt / ".superpowers" / "sdd"
    dirs = sorted(p for p in sdd.iterdir() if p.is_dir()) if sdd.is_dir() else []
    if len(dirs) > 1:
        return None, None, f"più di un workspace sotto {part.wt}/.superpowers/sdd/"
    if dirs and (dirs[0] / "progress.md").is_file():
        return read(dirs[0] / "progress.md"), dirs[0], "worktree"
    text = on_main(repo, f"{part.sdd}/progress.md")
    return text, None, "copia su main" if text is not None else "nessun ledger"


def stops(lines: list[str]) -> list[tuple[int, str, str, str | None]]:
    """Le righe delle fermate: indice, «aperta» o «chiusa», caso, risposta."""
    out = []
    for i, line in enumerate(lines):
        m = FERMATA.match(line)
        if m:
            out.append((i, m.group(1), m.group(2).strip().lower(), m.group(3)))
    return out


def open_stops(lines: list[str]) -> list[str]:
    """I casi delle fermate aperte e non ancora chiuse, in ordine."""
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
    """Le righe della tabella di triage la cui ultima cella (l'esito) comincia con «rinviato»."""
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


def worktree_listed(repo: Path, part: Part) -> bool:
    out = git(repo, "worktree", "list", "--porcelain") or ""
    target = (repo / part.wt).resolve()
    return any(line.startswith("worktree ") and Path(line[9:]).resolve() == target
               for line in out.splitlines())


def is_ancestor(repo: Path, older: str, newer: str) -> bool:
    return git(repo, "merge-base", "--is-ancestor", older, newer) is not None


def full_sha(repo: Path, given: str) -> str:
    if not re.fullmatch(r"[0-9a-f]{7,40}", given):
        return ""
    return (git(repo, "rev-parse", "--verify", "--quiet", f"{given}^{{commit}}") or "").strip()


def find_merge(repo: Path, part: Part) -> tuple[str, int, str] | None:
    """Il più vecchio commit della storia --first-parent di main con l'oggetto della parte."""
    log = git(repo, "log", "--first-parent", "main", "--format=%H %P%x09%s") or ""
    found = []
    for line in log.splitlines():
        head, _, subject = line.partition("\t")
        sha, *parents = head.split()
        if subject.startswith(part.merge_prefix):
            found.append((sha, len(parents), subject))
    return found[-1] if found else None


def forbidden_patterns(login: str, user: str, host: str) -> list[tuple[str, re.Pattern]]:
    out = [("il nome del repo di prova", re.compile(re.escape(PROBE_REPO), re.I))]
    if login:
        out.append(("il login dell'account", re.compile(re.escape(login), re.I)))
    if user:
        out.append(("un percorso sotto la cartella personale",
                    re.compile(re.escape("/".join(("", "home", user))))))
        out.append(("il nome utente della macchina", re.compile(r"\b%s\b" % re.escape(user))))
    if host:
        out.append(("il nome della macchina", re.compile(r"\b%s\b" % re.escape(host))))
    out.extend(TOKEN_SHAPES)
    return out


def part1_closed(repo: Path, home: Path) -> list[str]:
    """Per la parte 2: ciò che manca su main dei passi di chiusura della parte 1 (stato, registro,
    memoria). Lista vuota se c'è tutto."""
    p1 = PARTS["1"]
    missing = []
    plan = on_main(repo, PIANO_PRINCIPALE) or ""
    row = next((l for l in plan.splitlines() if l.startswith("| **C4b")), "")
    if p1.row_words not in row:
        missing.append("le parole «C4b-1 unita su» nella riga «| **C4b» del piano principale "
                       "(da rimettere se le ha tolte il lavoro della parte 2)")
    if on_main(repo, f"{p1.sdd}/README.md") is None:
        missing.append("il registro")
    mem = memory_text(repo, home) or ""
    if not any(l.startswith(p1.memory) for l in mem.splitlines()):
        missing.append("la riga della memoria")
    return missing


def check_tasks(c: Check, lines: list[str], part: Part) -> None:
    for n in part.tasks:
        c(has_line(lines, f"Task {n}: complete"), f"ledger: «Task {n}: complete»")


def check_scan(c: Check, repo: Path, lines: list[str], part: Part, m1: str | None) -> None:
    hit = next(((i, m.group(1)) for i, line in enumerate(lines) if (m := SCAN.match(line))), None)
    if hit is None:
        c(False, "ledger: «Scan pre-flight: chiuso su main <sha> …»")
        return
    at, given = hit
    c(True, "ledger: «Scan pre-flight: chiuso su main <sha> …»")
    firsts = [i for i, line in enumerate(lines)
              if any(line.startswith(f"Task {n}: complete") for n in part.tasks)]
    c(not firsts or at < min(firsts),
      "la riga dello scan pre-flight viene prima del primo «Task N: complete»")
    full = full_sha(repo, given)
    c(full, f"lo SHA dello scan pre-flight ({given[:12]}) esiste")
    if part.key == "2" and full:
        c(m1 is not None and is_ancestor(repo, m1, full),
          "lo scan pre-flight della parte 2 è fatto su un main che contiene il merge della "
          "parte 1")


def check_review_and_suite(c: Check, lines: list[str]) -> None:
    first = index_of(lines, "Revisione finale (Fable):")
    c(first is not None, "ledger: «Revisione finale (Fable): …»")
    c(first is not None and has_line(lines, "Revisione finale chiusa: 0 critical, "
                                            "0 important aperti", first),
      "ledger: «Revisione finale chiusa: 0 critical, 0 important aperti» dopo la revisione")
    for n in (1, 2, 3):
        c(has_line(lines, f"Suite finale corsa {n}: verde su python3.11 e python3"),
          f"ledger: «Suite finale corsa {n}: verde su python3.11 e python3 …»")


def check_merge_report(c: Check, lines: list[str], ws: Workspace, part: Part) -> None:
    report = ws.read("rapporto-merge.md")
    c(report is not None, f"rapporto-merge.md {ws.where} esiste")
    c(True, f"ledger: «{MERGE_MARKER}»")
    if report is None:
        return
    for title in part.sections:
        c(section(report, title) is not None, f"il rapporto del merge ha la sezione «## {title}»")
    for title, words in part.words:
        body = (section(report, title) or "").lower()
        c(any(w in body for w in words),
          f"la sezione «{title}» del rapporto del merge dice «{' » o «'.join(words)}»")
    marker = index_of(lines, MERGE_MARKER)
    if marker is not None:
        rulings = sum(1 for line in lines[:marker] if line.startswith("Ruling:"))
        got = bullets(section(report, "Decisioni prese durante il lavoro") or "")
        c(got == rulings, f"«Decisioni prese durante il lavoro» ha un elemento per ognuna delle "
                          f"{rulings} righe «Ruling:» prima del rapporto (trovati {got})")
    review = ws.read("final-review.md")
    c(review is not None, f"final-review.md {ws.where} esiste")
    if review is not None:
        want = deferred_rows(review)
        body = section(report, "Rilievi minori rinviati") or ""
        got = bullets(body)
        c(got == want and (want > 0 or "Nessuno." in body),
          f"«Rilievi minori rinviati» ha un elemento per ognuna delle {want} righe di triage "
          f"«rinviato» (trovati {got}; con zero righe serve «Nessuno.»)")
    c(report.rstrip().endswith("Posso unire su `main`?"),
      "il rapporto del merge finisce con «Posso unire su `main`?»")


def check_ci(c: Check, repo: Path, lines: list[str], merge: str | None, part: Part) -> None:
    ci = [line for line in lines if line.startswith(CI_PREFIX)]
    if not ci:
        c(False, f"6.6 ledger: «{CI_PREFIX}<sha>»")
        return
    words = ci[-1][len(CI_PREFIX):].split()
    given = words[0] if words else ""
    full = full_sha(repo, given)
    c(full, f"6.6 lo SHA dell'ultima riga «{CI_PREFIX}…» ({given[:12] or '?'}) esiste")
    if not full:
        return
    c(merge is not None and is_ancestor(repo, merge, full),
      f"6.6 il commit del merge è un antenato di {full[:12]} (o è lui)")
    c(is_ancestor(repo, full, "main"), f"6.6 {full[:12]} è un antenato di main (o è main)")
    out = git(repo, "log", "-m", "--first-parent", "--no-renames", "--format=", "--name-only",
              f"{full}..main")
    outside = [f for f in (out or "").splitlines()
               if f.strip() and not f.startswith(part.sdd + "/")]
    c(out is not None and not outside,
      f"6.6 i commit dopo {full[:12]} su main toccano solo {part.sdd}/ "
      f"({len(outside)} file fuori)")


def check_registry(c: Check, repo: Path, part: Part, login: str, user: str, host: str) -> None:
    c(on_main(repo, f"{part.sdd}/README.md") is not None, f"6.5 {part.sdd}/README.md è su main")
    tree = [p for p in (git(repo, "ls-tree", "-r", "--name-only", "main", "--", part.sdd)
                        or "").splitlines() if p.strip()]
    names = [Path(p).name for p in tree]
    c(not any(n.endswith(".diff") or re.match(r"suite-.*\.log$", n) for n in names),
      f"6.5 {part.sdd}/ su main non contiene pacchetti .diff né log della suite")
    c(login, "6.5 il login si ricava da git config user.name (per cercarlo nel registro)")
    c(user, "6.5 il nome utente della macchina è noto (per cercarlo nel registro; --utente non vuoto)")
    c(host, "6.5 il nome della macchina è noto (per cercarlo nel registro; --host non vuoto)")
    texts = []
    for p in tree:
        raw = git_bytes(repo, "show", f"main:{p}")
        texts.append(raw.decode("utf-8", "replace") if raw is not None else "")
    for label, pattern in forbidden_patterns(login, user, host):
        hits = sum(1 for t in texts if pattern.search(t))
        c(hits == 0, f"6.5 il registro su main non contiene {label} ({hits} file)")


def check_worktree(c: Check, repo: Path, lines: list[str], from_main: bool, part: Part) -> str:
    listed = worktree_listed(repo, part)
    branch = git(repo, "rev-parse", "--verify", "--quiet",
                 f"refs/heads/{part.branch}") is not None
    if not from_main and "worktree" in open_stops(lines):
        c(listed, "6.9 domanda sul worktree fatta e senza risposta, worktree presente: "
                  "finito per ora")
        return "unita su main, domanda sul worktree in attesa (finito per ora)"
    given = answers(lines, "worktree")
    if not given:
        c(False, "6.9 ledger: «Fermata chiusa: worktree — <risposta>»"
                 + (" (la copia su main non ha la copia finale del ledger)" if from_main else ""))
        return "unita su main"
    answer = given[-1].lower()
    choice = next((a for a in WORKTREE_ANSWERS if answer.startswith(a)), None)
    if not from_main:
        copy = [l.rstrip() for l in (on_main(repo, f"{part.sdd}/progress.md") or "").splitlines()]
        c(any(a.lower() == answer for a in answers(copy, "worktree")),
          "6.9 la copia del ledger su main ha la stessa riga «Fermata chiusa: worktree — …» "
          "(copia finale del ledger)")
    where = "presente" if listed else "rimosso"
    has = "presente" if branch else "assente"
    if choice == "tieni tutto":
        c(listed, f"6.9 risposta «tieni tutto»: worktree {where}")
    elif choice == "rimuovi solo il worktree":
        c(not listed and branch, f"6.9 risposta «rimuovi solo il worktree»: worktree {where}, "
                                 f"ramo {part.branch} {has}")
    elif choice == "rimuovi worktree e ramo":
        c(not listed and not branch, f"6.9 risposta «rimuovi worktree e ramo»: worktree {where}, "
                                     f"ramo {part.branch} {has}")
    else:
        c(False, "6.9 la risposta sul worktree non è una delle tre ammesse")
    return "unita su main, chiusura completa"


def check_after_merge(c: Check, args: argparse.Namespace, repo: Path, lines: list[str],
                      from_main: bool, part: Part, m1: str | None, login: str) -> str:
    found = find_merge(repo, part)
    merge = found[0] if found else None
    c(merge, f"6.1 git log --first-parent main ha un commit «{part.merge_prefix} …»"
             + (f" (il più vecchio: {merge[:12]})" if merge else ""))
    if found:
        _, parents, subject = found
        c(parents >= 2, f"6.1 il più vecchio commit «{part.merge_prefix} …» della storia "
                        f"--first-parent è un commit di merge (git merge --no-ff; genitori: "
                        f"{parents})")
        c(subject == part.merge_full, f"6.1 il commit del merge ha l'oggetto fissato nel piano "
                                      f"(«{part.merge_full}»)")
        if part.key == "2":
            c(m1 is not None and is_ancestor(repo, m1, merge),
              "6.1 il merge della parte 2 viene dopo il merge della parte 1")
    plan = on_main(repo, PIANO_PRINCIPALE) or ""
    row = next((l for l in plan.splitlines() if l.startswith("| **C4b")), "")
    c(part.row_words in row,
      f"6.2 il piano principale su main ha «{part.row_words}» nella riga «| **C4b»")
    mem = memory_text(repo, args.home) or ""
    c(any(l.startswith(part.memory) for l in mem.splitlines()),
      f"6.3 plugin-workflow-decisioni.md della memoria ha una riga «{part.memory} …»")
    closing = index_of(lines, part.closing)
    c(closing is not None, f"6.4 ledger: «{part.closing}»")
    c(closing is not None and any(i > closing and kind == "aperta" and case == "worktree"
                                  for i, kind, case, _ in stops(lines)),
      f"6.4 ledger: «Fermata aperta: worktree» dopo «{part.closing}»")
    check_registry(c, repo, part, login, args.utente, args.host)
    check_ci(c, repo, lines, merge, part)
    c(closing is not None and has_line(lines, "Subagenti: nessuno in corso", closing),
      f"6.7 ledger: «Subagenti: nessuno in corso» dopo «{part.closing}»")
    if args.senza_rete:
        c(False, "6.8 confronto con GitHub saltato (--senza-rete): la verifica finale si lancia "
                 "senza --senza-rete")
    else:
        remote = args.remote or (f"https://github.com/{login}/{PROJECT_REPO}.git" if login else "")
        local = (git(repo, "rev-parse", "main") or "").strip()
        out = git(repo, "ls-remote", remote, "main") if remote else None
        far = next((l.split("\t")[0] for l in (out or "").splitlines()
                    if l.endswith("\trefs/heads/main")), "")
        c(local and local == far, f"6.8 il remoto ha lo stesso main ({far[:12] or '?'} contro "
                                  f"{local[:12] or '?'})")
    return check_worktree(c, repo, lines, from_main, part)


def check_merge(c: Check, args: argparse.Namespace, repo: Path, lines: list[str],
                from_main: bool, part: Part, m1: str | None, login: str) -> str:
    merge_lines = [line for line in lines if line.startswith("Merge:")]
    if not merge_lines:
        waiting = "merge" in open_stops(lines)
        c(waiting,
          "6 rapporto consegnato, fermata «merge» aperta e nessuna riga «Merge:»: finito per ora")
        return ("merge in attesa della risposta dell'utente (finito per ora)" if waiting
                else "fermata «merge» non aperta e nessuna riga «Merge:»")
    last = merge_lines[-1]
    if last.startswith("Merge: no dell'utente"):
        c(True, "6 ultima riga «Merge: no dell'utente»: il lavoro è finito qui")
        return "merge rifiutato dall'utente (finito qui)"
    if last.startswith("Merge: OK dell'utente"):
        c(True, "6 ultima riga «Merge: OK dell'utente»: valgono i passi dopo il merge")
        return check_after_merge(c, args, repo, lines, from_main, part, m1, login)
    c(False, "6 l'ultima riga «Merge:» non è «Merge: OK dell'utente» né «Merge: no dell'utente»")
    return "riga «Merge:» non riconosciuta"


def default_user() -> str:
    try:
        return getpass.getuser()
    except (KeyError, OSError):
        return ""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("parte", choices=sorted(PARTS))
    ap.add_argument("--repo", type=Path, default=Path.cwd())
    ap.add_argument("--home", type=Path, default=Path.home())
    ap.add_argument("--remote", default="")
    ap.add_argument("--utente", default=None)
    ap.add_argument("--host", default=None)
    ap.add_argument("--senza-rete", action="store_true")
    args = ap.parse_args(argv)
    args.utente = default_user() if args.utente is None else args.utente
    args.host = socket.gethostname() if args.host is None else args.host
    part = PARTS[args.parte]
    repo = args.repo.resolve()
    login = (git(repo, "config", "user.name") or "").strip()
    m1 = None
    if part.key == "2":
        first = find_merge(repo, PARTS["1"])
        m1 = first[0] if first and first[1] >= 2 else None
    closure_missing = part1_closed(repo, args.home) if part.key == "2" and m1 else []
    text, ws_path, origin = ledger(repo, part)
    c = Check()
    print(f"Parte: {part.name}")
    print(f"Ledger: {origin}")
    if text is None:
        if origin.startswith("più di un"):
            situation = "nessuna: più di un workspace, ledger non verificabile"
            c(False, f"una sola cartella sotto {part.wt}/.superpowers/sdd/")
        elif part.key == "2" and m1 is None:
            situation = "nessuna: lavoro non cominciato (la parte 1 non è ancora unita su main)"
            c(False, "la parte 1 è unita su main con un commit di merge «tollgate C4b-1: …»")
        elif closure_missing:
            situation = "nessuna: lavoro non cominciato (la chiusura della parte 1 non è finita)"
            c(False, "la chiusura della parte 1 è su main (manca: " + ", ".join(closure_missing) + ")")
        else:
            situation = "nessuna: lavoro non cominciato"
            c(False, f"il ledger di {part.name} esiste (nel worktree o su main)")
    elif part.key == "2" and m1 is None:
        situation = "nessuna: c'è il ledger della parte 2 ma la parte 1 non è unita su main"
        c(False, "la parte 1 è unita su main con un commit di merge «tollgate C4b-1: …»")
    elif closure_missing:
        situation = "nessuna: c'è il ledger della parte 2 ma la chiusura della parte 1 non è finita"
        c(False, "la chiusura della parte 1 è su main (manca: " + ", ".join(closure_missing) + ")")
    else:
        lines = [line.rstrip() for line in text.splitlines()]
        unknown = sorted({case for _, _, case, _ in stops(lines) if case not in STOP_CASES})
        pending = [s for s in open_stops(lines) if s not in ("merge", "worktree")]
        if unknown:
            situation = "nessuna: fermata con un caso non riconosciuto"
            c(False, "caso di fermata non riconosciuto (i casi sono: " + ", ".join(STOP_CASES)
                     + "; trovati: " + ", ".join(unknown) + ")")
        elif pending:
            situation = f"C: fermata aperta ({pending[-1]}; finito per ora)"
            c(True, f"fermata «{pending[-1]}» aperta nel ledger, l'utente non ha ancora risposto")
        elif not has_line(lines, MERGE_MARKER):
            situation = "nessuna: lavoro in corso"
            done = sum(1 for n in part.tasks if has_line(lines, f"Task {n}: complete"))
            c(False, f"ledger: «{MERGE_MARKER}» (task chiusi finora: {done} su "
                     f"{len(part.tasks)})")
        else:
            check_scan(c, repo, lines, part, m1)
            check_tasks(c, lines, part)
            check_review_and_suite(c, lines)
            ws = Workspace(repo, part, ws_path)
            check_merge_report(c, lines, ws, part)
            state = check_merge(c, args, repo, lines, ws_path is None, part, m1, login)
            situation = f"A: lavoro completo, {state}"
    print(f"Situazione: {situation}")
    for ok, row in c.rows:
        print(f"[{'OK' if ok else 'NO'}] {row}")
    done = c.all_ok
    print(f"ESITO: {'finito' if done else 'non finito'}")
    return 0 if done else 1


if __name__ == "__main__":
    sys.exit(main())
