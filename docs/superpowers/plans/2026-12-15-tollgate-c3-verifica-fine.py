#!/usr/bin/env python3
"""Verifica di «Finito quando» del brief corto di C3 (il profilo ci), solo sui file.

Uso, dalla radice del repo:

    python3 -B docs/superpowers/plans/2026-12-15-tollgate-c3-verifica-fine.py [--senza-rete]

C3 si esegue in una sola parte: worktree `.claude/worktrees/c3`, ramo `c3-profilo-ci`, registro poi
in `docs/sdd/2026-12-15-tollgate-c3-profilo-ci/`; con le regole rinviate, la variante del rinvio sul
ramo `c3-parziale` (worktree `.claude/worktrees/c3-parziale`), con il ledger che resta nel worktree
`c3`.

Legge il ledger del workspace nel worktree `c3` (una sola cartella sotto `.superpowers/sdd/`; se il
worktree non c'è più, la copia del registro su `main`), la revisione finale e il rapporto del merge,
la skill `rules-ci`, la pagina del profilo e il rapporto della prova (nel worktree `c3`, o su `main`
se il worktree non c'è più), il piano principale di C su `main`, la memoria del progetto e il
registro copiato su `main`, e stampa la situazione con l'esito di ogni condizione. Esce con 0 se il
lavoro è finito (anche «finito per ora», in attesa dell'utente), con 1 altrimenti. Non scrive niente
e non usa la rete, salvo `git ls-remote` verso il repo del progetto (`--senza-rete` lo salta, ma
allora la condizione «GitHub allineato» non vale: la verifica finale si lancia senza; `--remote` lo
sostituisce con un repo nudo locale). Il login dell'account viene da `git config user.name` del
repo, mai da una chiamata a GitHub, e non si stampa mai: lo script dice solo SE un valore vietato
c'è, mai il valore. `--repo`, `--home`, `--remote`, `--utente` e `--host` servono alle prove a secco.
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
NAME = "C3"
WT = ".claude/worktrees/c3"
SDD = "docs/sdd/2026-12-15-tollgate-c3-profilo-ci"
SKILL = "skills/rules-ci/SKILL.md"
PAGE = "docs/profili/ci.md"
PROVA = "docs/verifiche/2026-12-15-c3-prova-flusso.md"
ROW_PREFIX = "| **C3"
PRESENCE = "Presenze prima del merge:"
CI_PREFIX = "CI di main: verde su "
RINVIO = "Task 6: rinviato dall'utente"
WORKTREE_ANSWERS = ("rimuovi worktree e ramo", "rimuovi solo il worktree", "tieni tutto")
# I casi di fermata delle istruzioni («Quando fermarsi e chiedere»); un altro nome non vale.
STOP_CASES = ("regole", "fonti", "precedenza diversa dal piano", "prova",
              "revisione finale della prova", "ambiente", "perimetro", "piano rotto", "scelta",
              "merge", "worktree", "merge c3-parziale", "worktree c3-parziale")
MERGE_STOPS = ("merge", "worktree", "merge c3-parziale", "worktree c3-parziale")
SEP = r"[ \t]+[—–-][ \t]+"
FERMATA = re.compile(r"^Fermata (aperta|chiusa): (.+?)(?:%s(.*?))?[ \t]*$" % SEP)
SCAN = re.compile(r"^Scan pre-flight: chiuso su main ([0-9a-f]{7,40})\b")
APPROVED = re.compile(r"^approved: (\d{4}-\d{2}-\d{2})[ \t]*$", re.M)
REGOLE = re.compile(r"^Regole approvate: (\d{4}-\d{2}-\d{2})\b")
ESITO = re.compile(r"^Esito: (riuscita|riuscita \(composita\)|non riuscita: .+)$", re.M)
# Le forme di un token di GitHub e di una chiave di un bot di Telegram, costruite a pezzi perché la
# scansione dei segreti non scatti su questo file.
TOKEN_SHAPES = (
    ("una forma di token di GitHub", re.compile("gh[pousr]" + "_[A-Za-z0-9_]{20,}|"
                                                + re.escape("github" + "_pat_"))),
    ("una forma di chiave di un bot di Telegram",
     re.compile(r"(?<![0-9])[0-9]{5,}" + ":" + r"[A-Za-z0-9_-]{30,}")),
)


@dataclass(frozen=True)
class Variant:
    """Le parole che cambiano tra la situazione A (regole approvate) e la B (rinvio)."""
    label: str
    tasks: tuple[str, ...]
    review: str
    review_closed: str
    suite: str
    report: str
    final_review: str
    marker: str
    sections: tuple[str, ...]
    words: tuple[tuple[str, tuple[str, ...]], ...]
    merge_stop: str
    merge_head: str
    merge_full: str
    row_words: str
    memory: str
    closing: str
    worktree_stop: str
    wt: str
    branch: str


COMMON = ("Commit e test", "Il gate nuovo in ogni repo", "Decisioni prese durante il lavoro",
          "Rilievi minori rinviati", "Cosa cambia nei progetti")
GATE_WORDS = (("Il gate nuovo in ogni repo", ("init --update",)),
              ("Il gate nuovo in ogni repo", ("0.4.0",)))

A = Variant(
    label="A", tasks=tuple(f"Task {n}: complete" for n in range(1, 11)),
    review="Revisione finale (Fable):",
    review_closed="Revisione finale chiusa: 0 critical, 0 important aperti",
    suite="Suite finale corsa {n}: verde su python3.11 e python3",
    report="rapporto-merge.md", final_review="final-review.md",
    marker="Rapporto del merge: consegnato",
    sections=COMMON[:1] + ("Cosa fa il profilo ci", "La prova reale") + COMMON[1:],
    words=GATE_WORDS + (("Cosa fa il profilo ci", (".github/workflows",)),
                        ("Cosa fa il profilo ci", ("deroga",))),
    merge_stop="merge", merge_head="Merge:",
    merge_full="tollgate C3: profilo ci (regole approvate, agenti, final-security con rules-ci)",
    row_words="C3 unita su", memory="- C3 eseguito", closing="Chiusura di C3: consegnata",
    worktree_stop="worktree", wt=WT, branch="c3-profilo-ci")

B = Variant(
    label="B", tasks=tuple(f"Task {n}: complete" for n in range(1, 6))
    + (RINVIO, "Task 10 ridotto: complete"),
    review="Revisione finale c3-parziale (Fable):",
    review_closed="Revisione finale c3-parziale chiusa: 0 critical, 0 important aperti",
    suite="Suite finale c3-parziale corsa {n}: verde su python3.11 e python3",
    report="rapporto-merge-c3-parziale.md", final_review="final-review-c3-parziale.md",
    marker="Rapporto del merge c3-parziale: consegnato",
    sections=COMMON[:1] + ("Cosa entra senza il profilo", "Cosa resta sul ramo") + COMMON[1:],
    words=GATE_WORDS + (("Cosa resta sul ramo", ("c3-profilo-ci",)),),
    merge_stop="merge c3-parziale", merge_head="Merge c3-parziale:",
    merge_full="tollgate C3 (parziale): forma root_path, file di tollgate fuori dai profili, "
               "deroga ci sulle azioni",
    row_words="C3 unita in parte su", memory="- C3 parziale",
    closing="Chiusura di C3 parziale: consegnata", worktree_stop="worktree c3-parziale",
    wt=".claude/worktrees/c3-parziale", branch="c3-parziale")

SPEC_RIDOTTA = "tollgate C3 (parziale): spec rev 42 ridotta"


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
    """Un file del lavoro: nel worktree `c3` se c'è ancora, altrimenti su `main`."""
    if (repo / WT).is_dir():
        return read(repo / WT / rel)
    return on_main(repo, rel)


class Workspace:
    """La cartella del workspace nel worktree, o la copia del registro su `main`."""

    def __init__(self, repo: Path, path: Path | None) -> None:
        self.repo, self.path = repo, path
        self.where = "del workspace" if path else f"della copia su main ({SDD}/)"

    def read(self, name: str) -> str | None:
        if self.path is not None:
            return read(self.path / name)
        return on_main(self.repo, f"{SDD}/{name}")


def ledger(repo: Path) -> tuple[str | None, Path | None, str]:
    """Il ledger, la cartella del workspace (se nel worktree) e da dove viene."""
    sdd = repo / WT / ".superpowers" / "sdd"
    dirs = sorted(p for p in sdd.iterdir() if p.is_dir()) if sdd.is_dir() else []
    if len(dirs) > 1:
        return None, None, f"più di un workspace sotto {WT}/.superpowers/sdd/"
    if dirs and (dirs[0] / "progress.md").is_file():
        return read(dirs[0] / "progress.md"), dirs[0], "worktree"
    text = on_main(repo, f"{SDD}/progress.md")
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
    """Il più vecchio commit della storia --first-parent di main, dopo il commit dello scan
    pre-flight, con l'oggetto del merge fissato nelle istruzioni: i commit del piano, dei brief e
    di questo script stanno su main prima dello scan con lo stesso prefisso, e i commit di
    documenti dopo il merge hanno un altro oggetto. Un merge in avanti veloce non ha quell'oggetto
    nella storia --first-parent; uno «--squash» ha un genitore solo."""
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
    out.extend(TOKEN_SHAPES)
    return out


def check_scan(c: Check, repo: Path, lines: list[str], v: Variant) -> None:
    hit = next(((i, m.group(1)) for i, line in enumerate(lines) if (m := SCAN.match(line))), None)
    if hit is None:
        c(False, "1 ledger: «Scan pre-flight: chiuso su main <sha> …»")
        return
    at, given = hit
    c(True, "1 ledger: «Scan pre-flight: chiuso su main <sha> …»")
    firsts = [i for i, line in enumerate(lines)
              if re.match(r"^Task \d+( ridotto)?: complete", line)]
    c(not firsts or at < min(firsts),
      "1 la riga dello scan pre-flight viene prima del primo «Task N: complete»")
    c(full_sha(repo, given), f"1 lo SHA dello scan pre-flight ({given[:12]}) esiste")


def check_tasks(c: Check, lines: list[str], v: Variant) -> None:
    for prefix in v.tasks:
        c(has_line(lines, prefix), f"2 ledger: «{prefix}»")


def check_rules_a(c: Check, repo: Path, lines: list[str], skill_date: str) -> None:
    hit = next((m.group(1) for line in lines if (m := REGOLE.match(line))), None)
    c(hit is not None, "3 ledger: «Regole approvate: <AAAA-MM-GG> — …»")
    c(hit == skill_date, f"3 la data di «Regole approvate» è quella di «approved:» in {SKILL} "
                         f"({hit or '?'} contro {skill_date})")
    page = product_file(repo, PAGE) or ""
    c(f"Approvata dall'utente il {skill_date}." in page,
      f"3 {PAGE} ha «Approvata dall'utente il {skill_date}.»")
    c(has_line(lines, "Prova:"), "4 ledger: almeno una riga «Prova: …»")
    prova = product_file(repo, PROVA)
    c(prova is not None and ESITO.search(prova) is not None,
      f"4 {PROVA} ha la riga «Esito: riuscita», «Esito: riuscita (composita)» o "
      f"«Esito: non riuscita: <motivo>»")


def check_branch_b(c: Check, repo: Path, lines: list[str], merge: str | None) -> None:
    """3 di B: una riga «c3-parziale: <sha> <oggetto>» per ogni commit del ramo c3-parziale."""
    rows = [l for l in lines if l.startswith("c3-parziale: ")]
    tokens = [r.split()[1] for r in rows if len(r.split()) > 1]
    c(any(SPEC_RIDOTTA in r for r in rows), f"3 ledger: «c3-parziale: …» con «{SPEC_RIDOTTA}»")
    if not branch_exists(repo, B.branch):
        c(True, f"3 ramo {B.branch} non più presente: i commit si controllano solo nel ledger")
        return
    span = f"{merge}^1..{B.branch}" if merge else f"main..{B.branch}"
    shas = (git(repo, "rev-list", span) or "").split()
    missing = [s for s in shas if not any(len(t) >= 7 and s.startswith(t) for t in tokens)]
    c(shas and not missing, f"3 ledger: una riga «c3-parziale: …» per ognuno dei {len(shas)} "
                            f"commit del ramo {B.branch} ({len(missing)} mancanti)")


def check_review_and_suite(c: Check, lines: list[str], v: Variant) -> None:
    first = index_of(lines, v.review)
    c(first is not None, f"5 ledger: «{v.review} …»")
    c(first is not None and has_line(lines, v.review_closed, first),
      f"5 ledger: «{v.review_closed}» dopo la revisione")
    for n in (1, 2, 3):
        prefix = v.suite.format(n=n)
        c(has_line(lines, prefix), f"5 ledger: «{prefix} …»")


def check_merge_report(c: Check, lines: list[str], ws: Workspace, v: Variant) -> None:
    report = ws.read(v.report)
    c(report is not None, f"6 {v.report} {ws.where} esiste")
    c(True, f"6 ledger: «{v.marker}»")
    if report is None:
        return
    for title in v.sections:
        c(section(report, title) is not None, f"6 il rapporto del merge ha «## {title}»")
    for title, words in v.words:
        body = (section(report, title) or "").lower()
        c(any(w.lower() in body for w in words),
          f"6 la sezione «{title}» del rapporto del merge dice «{' » o «'.join(words)}»")
    marker = index_of(lines, v.marker)
    if marker is not None:
        rulings = sum(1 for line in lines[:marker] if line.startswith("Ruling:"))
        got = bullets(section(report, "Decisioni prese durante il lavoro") or "")
        c(got == rulings, f"6 «Decisioni prese durante il lavoro» ha un elemento per ognuna delle "
                          f"{rulings} righe «Ruling:» prima del rapporto (trovati {got})")
    review = ws.read(v.final_review)
    c(review is not None, f"6 {v.final_review} {ws.where} esiste")
    if review is not None:
        want = deferred_rows(review)
        body = section(report, "Rilievi minori rinviati") or ""
        got = bullets(body)
        c(got == want and (want > 0 or "Nessuno." in body),
          f"6 «Rilievi minori rinviati» ha un elemento per ognuna delle {want} righe di triage "
          f"«rinviato» (trovati {got}; con zero righe serve «Nessuno.»)")
    c(report.rstrip().endswith("Posso unire su `main`?"),
      "6 il rapporto del merge finisce con «Posso unire su `main`?»")


def check_presence(c: Check, lines: list[str], v: Variant) -> None:
    marker = index_of(lines, v.marker)
    first_merge = next((i for i, kind, case, _ in stops(lines)
                        if marker is not None and i > marker and kind == "aperta"
                        and case == v.merge_stop), None)
    hit = next((i for i, line in enumerate(lines) if line.startswith(PRESENCE)
                and marker is not None and i > marker), None)
    c(hit is not None and first_merge is not None and hit < first_merge,
      f"7 ledger: «{PRESENCE} …» dopo il rapporto e prima di «Fermata aperta: {v.merge_stop}»")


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
               if f.strip() and not f.startswith(SDD + "/")]
    c(out is not None and not outside,
      f"8.6 i commit dopo {full[:12]} su main toccano solo {SDD}/ ({len(outside)} file fuori)")


def check_registry(c: Check, repo: Path, login: str, user: str, host: str) -> None:
    c(on_main(repo, f"{SDD}/README.md") is not None, f"8.5 {SDD}/README.md è su main")
    tree = [p for p in (git(repo, "ls-tree", "-r", "--name-only", "main", "--", SDD)
                        or "").splitlines() if p.strip()]
    names = [Path(p).name for p in tree]
    c(not any(n.endswith(".diff") or re.match(r"suite-.*\.log$", n) for n in names),
      f"8.5 {SDD}/ su main non contiene pacchetti .diff né log della suite")
    c(login, "8.5 il login si ricava da git config user.name (per cercarlo nel registro)")
    c(user, "8.5 il nome utente della macchina è noto (--utente non vuoto)")
    c(host, "8.5 il nome della macchina è noto (--host non vuoto)")
    texts = []
    for p in tree:
        raw = git_bytes(repo, "show", f"main:{p}")
        texts.append(raw.decode("utf-8", "replace") if raw is not None else "")
    for label, pattern in forbidden_patterns(login, user, host):
        hits = sum(1 for t in texts if pattern.search(t))
        c(hits == 0, f"8.5 il registro su main non contiene {label} ({hits} file)")


def check_worktree(c: Check, repo: Path, lines: list[str], from_main: bool, v: Variant) -> str:
    listed = worktree_listed(repo, v.wt)
    branch = branch_exists(repo, v.branch)
    if v is B:
        c(branch_exists(repo, A.branch),
          f"8.9 il ramo {A.branch} esiste ancora (bozza, pagina e frammento restano lì)")
    if not from_main and v.worktree_stop in open_stops(lines):
        c(listed, f"8.9 domanda «{v.worktree_stop}» fatta e senza risposta, worktree {v.wt} "
                  f"presente: finito per ora")
        return "unita su main, domanda sul worktree in attesa (finito per ora)"
    given = answers(lines, v.worktree_stop)
    if not given:
        c(False, f"8.9 ledger: «Fermata chiusa: {v.worktree_stop} — <risposta>»"
                 + (" (la copia su main non ha la copia finale del ledger)" if from_main else ""))
        return "unita su main"
    answer = given[-1].lower()
    choice = next((a for a in WORKTREE_ANSWERS if answer.startswith(a)), None)
    if not from_main:
        copy = [l.rstrip() for l in (on_main(repo, f"{SDD}/progress.md") or "").splitlines()]
        c(any(a.lower() == answer for a in answers(copy, v.worktree_stop)),
          f"8.9 la copia del ledger su main ha la stessa riga «Fermata chiusa: {v.worktree_stop} "
          f"— …» (copia finale del ledger)")
    where = "presente" if listed else "rimosso"
    has = "presente" if branch else "assente"
    if choice == "tieni tutto":
        c(listed, f"8.9 risposta «tieni tutto»: worktree {where}")
    elif choice == "rimuovi solo il worktree":
        c(not listed and branch, f"8.9 risposta «rimuovi solo il worktree»: worktree {where}, "
                                 f"ramo {v.branch} {has}")
    elif choice == "rimuovi worktree e ramo":
        c(not listed and not branch, f"8.9 risposta «rimuovi worktree e ramo»: worktree {where}, "
                                     f"ramo {v.branch} {has}")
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
    plan = on_main(repo, PIANO_PRINCIPALE) or ""
    row = next((l for l in plan.splitlines() if l.startswith(ROW_PREFIX)), "")
    c(v.row_words in row, f"8.2 il piano principale su main ha «{v.row_words}» nella riga "
                          f"«{ROW_PREFIX}»")
    mem = memory_text(repo, args.home) or ""
    c(any(l.startswith(v.memory) for l in mem.splitlines()),
      f"8.3 plugin-workflow-decisioni.md della memoria ha una riga «{v.memory} …»")
    closing = index_of(lines, v.closing)
    c(closing is not None, f"8.4 ledger: «{v.closing}»")
    c(closing is not None and any(i > closing and kind == "aperta" and case == v.worktree_stop
                                  for i, kind, case, _ in stops(lines)),
      f"8.4 ledger: «Fermata aperta: {v.worktree_stop}» dopo «{v.closing}»")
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
    return check_worktree(c, repo, lines, from_main, v)


def check_merge(c: Check, args: argparse.Namespace, repo: Path, lines: list[str],
                from_main: bool, login: str, v: Variant, found: tuple[str, int] | None) -> str:
    merge_lines = [line for line in lines if line.startswith(v.merge_head)]
    if not merge_lines:
        waiting = v.merge_stop in open_stops(lines)
        c(waiting, f"8 rapporto consegnato, fermata «{v.merge_stop}» aperta e nessuna riga "
                   f"«{v.merge_head}»: finito per ora")
        return ("merge in attesa della risposta dell'utente (finito per ora)" if waiting
                else f"fermata «{v.merge_stop}» non aperta e nessuna riga «{v.merge_head}»")
    last = merge_lines[-1]
    if last.startswith(f"{v.merge_head} no dell'utente"):
        c(True, f"8 ultima riga «{v.merge_head} no dell'utente»: il lavoro è finito qui")
        return "merge rifiutato dall'utente (finito qui)"
    if last.startswith(f"{v.merge_head} OK dell'utente"):
        c(True, f"8 ultima riga «{v.merge_head} OK dell'utente»: valgono i passi dopo il merge")
        return check_after_merge(c, args, repo, lines, from_main, login, v, found)
    c(False, f"8 l'ultima riga «{v.merge_head}» non è «OK dell'utente» né «no dell'utente»")
    return f"riga «{v.merge_head}» non riconosciuta"


def check_situation(c: Check, args: argparse.Namespace, repo: Path, lines: list[str],
                    ws_path: Path | None, login: str, v: Variant, skill_date: str) -> str:
    check_scan(c, repo, lines, v)
    check_tasks(c, lines, v)
    found = find_merge(repo, lines, v)
    if v is A:
        check_rules_a(c, repo, lines, skill_date)
    else:
        check_branch_b(c, repo, lines, found[0] if found else None)
    check_review_and_suite(c, lines, v)
    check_merge_report(c, lines, Workspace(repo, ws_path), v)
    check_presence(c, lines, v)
    return check_merge(c, args, repo, lines, ws_path is None, login, v, found)


def default_user() -> str:
    try:
        return getpass.getuser()
    except (KeyError, OSError):
        return ""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--repo", type=Path, default=Path.cwd())
    ap.add_argument("--home", type=Path, default=Path.home())
    ap.add_argument("--remote", default="")
    ap.add_argument("--utente", default=None)
    ap.add_argument("--host", default=None)
    ap.add_argument("--senza-rete", action="store_true")
    args = ap.parse_args(argv)
    args.utente = default_user() if args.utente is None else args.utente
    args.host = socket.gethostname() if args.host is None else args.host
    repo = args.repo.resolve()
    login = (git(repo, "config", "user.name") or "").strip()
    text, ws_path, origin = ledger(repo)
    c = Check()
    print(f"Lavoro: {NAME}")
    print(f"Ledger: {origin}")
    if text is None:
        if origin.startswith("più di un"):
            situation = "nessuna: più di un workspace, ledger non verificabile"
            c(False, f"una sola cartella sotto {WT}/.superpowers/sdd/")
        else:
            situation = "nessuna: lavoro non cominciato"
            c(False, f"il ledger di {NAME} esiste (nel worktree o su main)")
    else:
        lines = [line.rstrip() for line in text.splitlines()]
        unknown = sorted({case for _, _, case, _ in stops(lines) if case not in STOP_CASES})
        pending = [s for s in open_stops(lines) if s not in MERGE_STOPS]
        skill = APPROVED.search(product_file(repo, SKILL) or "")
        if unknown:
            situation = "nessuna: fermata con un caso non riconosciuto"
            c(False, "caso di fermata non riconosciuto (i casi sono: " + ", ".join(STOP_CASES)
                     + "; trovati: " + ", ".join(unknown) + ")")
        elif "regole" in pending:
            situation = "C: in attesa dell'utente sulle regole (finito per ora)"
            c(True, "fermata «regole» aperta nel ledger, l'utente non ha ancora risposto")
        elif pending:
            situation = f"D: fermata aperta ({pending[-1]}; finito per ora)"
            c(True, f"fermata «{pending[-1]}» aperta nel ledger, l'utente non ha ancora risposto")
        else:
            v = A if skill else (B if has_line(lines, RINVIO) else None)
            if v is None or not has_line(lines, v.marker):
                situation = "nessuna: lavoro in corso"
                done = sum(1 for n in range(1, 11) if has_line(lines, f"Task {n}: complete"))
                c(False, f"ledger: «{(v or A).marker}» (task chiusi finora: {done} su 10"
                         + ("; regole approvate" if skill else
                            "; regole rinviate" if v is B else "") + ")")
            else:
                date = skill.group(1) if skill else ""
                state = check_situation(c, args, repo, lines, ws_path, login, v, date)
                head = "A: regole approvate" if v is A else "B: regole rinviate (c3-parziale)"
                situation = f"{head}, {state}"
    print(f"Situazione: {situation}")
    for ok, row in c.rows:
        print(f"[{'OK' if ok else 'NO'}] {row}")
    done = c.all_ok
    print(f"ESITO: {'finito' if done else 'non finito'}")
    return 0 if done else 1


if __name__ == "__main__":
    sys.exit(main())
