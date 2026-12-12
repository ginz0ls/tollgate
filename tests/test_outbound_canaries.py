"""I canarini di ciò che esce verso GitHub (C4a, decisione 19; progetto di C, sezione 7: niente di delicato su GitHub).

`canary_state()` costruisce, con le funzioni vere di C1 e del nucleo, uno stato con un canarino diverso
(`CANARINO-<n>`) in ogni posto delicato: nota di ricerca, motivo e comando negato di un veto, testo di un rilievo e di
una ruling, pagina di terzi (nota e lettura `fetch`), worktree di un lavoro, `host` degli eventi, nome utente e home
(`socket.gethostname`, `getpass.getuser` e `Path.home` sostituiti, così `ghqueue.forbidden_now()` è quello di
produzione). Nomi, home e percorsi sono finti: mai quelli della macchina vera.

Il filtro è strutturale: rifiuta percorsi, home, host, utente, token e link di terzi. Il testo delle note, dei veti,
dei rilievi e delle ruling è una stringa qualunque e resta fuori **perché nessun codice lo mette in un payload**:
`test_submit_callers_are_covered` lo verifica sull'AST di `bin/`: ogni modulo che importa `ghqueue` sta in
`COVERED_PRODUCERS` o in `QUEUE_READERS` (che non scrivono mai). Un produttore nuovo (C4b, C5) aggiunge il suo modulo
a `COVERED_PRODUCERS` e qui il suo caso, che parte da `canary_state()` e passa dal codice vero che costruisce il
payload."""
import ast
import getpass
import io
import json
import os
import re
import shutil
import socket
import tempfile
import unittest
from dataclasses import dataclass, field
from datetime import timedelta
from pathlib import Path
from unittest import mock

from tests.helpers import BIN, ROOT, TempState
from tests.test_ghops import _row
from tollgate_analysis import outbound
from tollgate_analysis.specdoc import SliceEntry
from tollgate_core import (board_cli, boards, boardtoken, clock, config, db, events, ghcli, ghops, ghqueue, lookups,
                           phases, reviews, sizes, slicing, tasks)
from tollgate_flow import ruling_cmd

# I moduli di `bin/` (percorso relativo, come `tollgate_core/x.py`) che importano `ghqueue`, in qualunque forma: ognuno
# sta in uno dei due elenchi. `COVERED_PRODUCERS` chiamano `submit`, ognuno con il suo caso dei canarini in questo
# file; `QUEUE_READERS` non chiamano mai `submit` né `_enqueue` (lo verifica l'AST). In C4a nessun produttore; i
# lettori sono lo svuotatore e i comandi `board` (Task 9), poi la fotografia e l'avvio di sessione (Task 10). In C4b il
# produttore delle schede (`boards`), in C5 quello delle fette (`slicing`).
COVERED_PRODUCERS: tuple[str, ...] = ("tollgate_core/boards.py", "tollgate_core/slicing.py")
QUEUE_READERS: tuple[str, ...] = ("tollgate_checks/session.py", "tollgate_core/board_cli.py",
                                  "tollgate_core/ghdrain.py", "tollgate_core/snapshot.py")
WRITERS = ("submit", "_enqueue")
# Ciò che scrive su GitHub in `ghops`: le operazioni e le funzioni di scrittura. Le chiama solo `ghdrain`.
GHOPS_WRITES = ("OPS", "find_or_create_project", "find_or_create_field", "add_item", "upsert_draft", "set_field",
                "set_assignee", "create_issue", "link_sub_issue", "add_blocked_by", "comment", "ensure_columns",
                "link_repo", "update_repo_card", "close_parent")
# Una scrittura SQL della tabella della coda: solo in `ghqueue.py`.
QUEUE_SQL_WRITE = re.compile(r"\b(?:INSERT|UPDATE|DELETE|REPLACE)\b[^;]*\bgh_queue\b")
T0 = clock.parse("2026-11-29T10:00:00.000000Z")
REPO = "github.com/prova/flow"
TOKEN = "PROVA-123"
TOKEN_SHAPE = "gh" + "p_" + "A" * 36
CONFIG_TOML = 'schema_version = 1\n[gate]\nmode = "detect"\n'
# Un payload pulito per ogni tipo, e il valore ostile messo al posto di un campo stringa per ogni forma del tipo.
CLEAN = {
    "project": {"title": "Bacheca"},
    "field": {"project": "Bacheca", "name": "Fase", "data_type": "SINGLE_SELECT", "options": ["a", "b"]},
    "item": {"project": "Bacheca", "issue": 3},
    "draft": {"project": "Bacheca", "title": "Bozza", "body": "Testo"},
    "field_value": {"project": "Bacheca", "target": "issue", "issue": 3, "field": "Fase", "value": {"option": "a"}},
    "assignee": {"issue": 3, "on": "yes"},
    "issue": {"title": "T", "body": "B", "slot": "s1"},
    "sub_issue": {"parent": 1, "child": 2},
    "blocked_by": {"issue": 1, "blocking": 2},
    "comment": {"issue": 3, "body": "x", "slot": "c1"},
    "repo_card": {"main": "tollgate", "repo": "flow", "phase": "esecuzione", "last": "2026-11-30 14:00", "tick": 9},
    "notify": {"issue": 12, "reason": "decision", "episode": 1},
    # C4b, decisione 26: senza `status` né `machine` la scheda di `Bacheca` dell'issue 3 non ha differenze.
    "align": {"project": "Bacheca", "issue": 3, "tick": 9},
    # C5, decisione 8: la madre 4 è già chiusa nei dati di `fakegh` (`test_canaries_never_reach_github`): `already`.
    "parent_close": {"issue": 4, "child": 2, "n": 2},
}
# I tipi che manda lo svuotatore verso GitHub (canale `github`); `notify` la manda solo il notificatore.
GITHUB_CLEAN = [k for k in CLEAN if outbound.KINDS[k].channel == "github"]
STRING_TYPES = {"title": [lambda v: v], "text": [lambda v: v], "titles": [lambda v: ["a", v]],
                "value": [lambda v: {"text": v}, lambda v: {"option": v}]}


@dataclass
class CanaryState:
    state: object
    conn: object
    cfg: object
    work: int
    repo_key: str
    now: object
    home: str
    host: str
    user: str
    worktree: str
    canaries: dict = field(default_factory=dict)


def canary_state(test: unittest.TestCase) -> CanaryState:
    """Lo stato dei canarini, con il token delle bacheche presente (`PROVA-123`, in `TOLLGATE_BOARD_TOKEN_FILE`) e
    `[board] enabled`: `submit` non è spento. Tutto si chiude con `addCleanup` del test."""
    tmp = Path(tempfile.mkdtemp(prefix="tollgate-canary-"))
    test.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
    home, worktree = tmp / "CANARINO-9", tmp / "CANARINO-7" / "wt"
    home.mkdir()
    worktree.mkdir(parents=True)
    conf = tmp / "conf"
    conf.mkdir(mode=0o700)
    token = conf / boardtoken.TOKEN_NAME
    token.write_text(TOKEN + "\n")
    os.chmod(token, 0o600)
    host, user = "CANARINO-8", "CANARINO-10"
    for patch in (mock.patch.dict(os.environ, {boardtoken.TOKEN_ENV: str(token)}),
                  mock.patch.object(Path, "home", lambda: home),
                  mock.patch.object(socket, "gethostname", lambda: host),
                  mock.patch.object(getpass, "getuser", lambda: user)):
        patch.start()
        test.addCleanup(patch.stop)
    ts = TempState()
    test.addCleanup(ts.cleanup)
    conn = db.open_db(ts.state)
    test.addCleanup(conn.close)
    page = "https://example.com/pagina-CANARINO-6"
    canaries = {
        "research_note": "CANARINO-1", "veto_reason": "CANARINO-2", "finding": "CANARINO-3",
        "ruling": "CANARINO-4", "veto_command": "CANARINO-5", "third_party_page": "CANARINO-6",
        "worktree": str(worktree), "host": host, "home": str(home), "user": user,
    }
    work = phases.create_work(conn, repo_key=REPO, issue=12, level="L1", now=T0, worktree=str(worktree),
                              research=True)
    tasks.add_task(conn, work, 1, source="plan", now=T0)
    tasks.add_task(conn, work, 2, source="plan", now=T0)
    lookups.set_note(conn, work, 1, text="CANARINO-1: la libreria scelta regge il carico", ok=True)
    lookups.set_note(conn, work, 2, text=f"letto {page}: «CANARINO-6 testo copiato dalla pagina»", ok=True)
    lookups.record(conn, work=work, task=2, agent_id=None, session=None, kind="fetch", target=page, now=T0)
    events.record_event(conn, "veto", {"event": "pre_tool_use", "rule": "bash",
                                       "reason": "CANARINO-2: comando negato «CANARINO-5 --forza»"},
                        now=T0, work=work, host=host)
    cycle = reviews.open_cycle(conn, work, sha="0" * 40, patch_id=None, code="c", reviewers=["revisore"], now=T0)
    reviews.add_report(conn, work, cycle, source="revisore", outcome="needs_fix",
                       findings=[{"severity": "major", "text": "CANARINO-3: il rilievo del revisore"}],
                       rejected=[], blocking_rules=set(), known_rules=set(), now=T0)
    ruled = ruling_cmd.add(ts.state, worktree, "cosa: CANARINO-4 la scelta\nperché: per prova\ncosto: nessuno",
                           task=None, by="agent", now=T0)
    test.assertEqual(ruled.code, ruling_cmd.OK, "la ruling della fixture non è registrata")
    return CanaryState(ts.state, conn, config.load_config_text(CONFIG_TOML), work, REPO, T0, str(home), host, user,
                       str(worktree), canaries)


def db_text(conn) -> str:
    """Tutte le righe di tutte le tabelle, come testo (per il controllo positivo della fixture)."""
    names = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
    return "\n".join(repr(tuple(row)) for n in names for row in conn.execute(f'SELECT * FROM "{n}"'))


def bin_sources(root: Path = BIN) -> list[tuple[str, Path]]:
    """I file Python di `root` per le guardie, come `(percorso relativo, percorso)`: i `*.py` e i file senza
    estensione che cominciano con una riga `#!` di Python (il punto d'ingresso `bin/tollgate`): un produttore messo lì
    sfuggirebbe a un `rglob("*.py")`."""
    found = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts:
            continue
        if path.suffix == "":
            with path.open("rb") as f:
                first = f.readline()
            if not (first.startswith(b"#!") and b"python" in first):
                continue
        elif path.suffix != ".py":
            continue
        found.append((path.relative_to(root).as_posix(), path))
    return found


def _is_queue_module(name: str | None, module: str = "ghqueue") -> bool:
    return bool(name) and name.split(".")[-1] == module


def imports_queue(source: str) -> bool:
    """Vero se il sorgente importa `ghqueue` in qualunque forma (`import …ghqueue [as x]`, `from … import ghqueue
    [as x]`, `from …ghqueue import <nome>`, anche relativa) o lo nomina in una stringa (`import_module`)."""
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import) and any(_is_queue_module(a.name) for a in node.names):
            return True
        if isinstance(node, ast.ImportFrom):
            if _is_queue_module(node.module) or any(a.name == "ghqueue" for a in node.names):
                return True
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and _is_queue_module(node.value) \
                and "." in node.value:
            return True
    return False


def queue_writes(source: str) -> set[str]:
    """I nomi di `WRITERS` che il sorgente usa sul modulo `ghqueue`: attraverso ogni nome legato al modulo (import
    con o senza `as`, `x = ghqueue` e catene di assegnazioni semplici), una catena `….ghqueue.<nome>`, un import per
    nome (`from …ghqueue import submit`, `*`) o `getattr(…, "submit")`."""
    return module_uses(source, "ghqueue", WRITERS)


def module_uses(source: str, module: str, names: tuple[str, ...]) -> set[str]:
    """I nomi di `names` che il sorgente usa sul modulo `module`, nelle forme di `queue_writes`."""
    tree = ast.parse(source)
    bound: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            bound |= {a.asname for a in node.names if a.asname and _is_queue_module(a.name, module)}
        elif isinstance(node, ast.ImportFrom):
            bound |= {a.asname or a.name for a in node.names if a.name == module}
    found: set[str] = set()

    def is_module(expr) -> bool:
        return (isinstance(expr, ast.Name) and expr.id in bound) or \
            (isinstance(expr, ast.Attribute) and expr.attr == module)

    changed = True
    while changed:
        changed = False
        for node in ast.walk(tree):
            if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None and is_module(node.value):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for t in targets:
                    if isinstance(t, ast.Name) and t.id not in bound:
                        bound.add(t.id)
                        changed = True
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr in names and is_module(node.value):
            found.add(node.attr)
        elif isinstance(node, ast.ImportFrom) and _is_queue_module(node.module, module):
            for a in node.names:
                if a.name == "*":
                    found |= set(names)
                elif a.name in names:
                    found.add(a.name)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "getattr":
            found |= {a.value for a in node.args if isinstance(a, ast.Constant) and a.value in names}
    return found


def queue_sql_writes(source: str) -> list[str]:
    """Le stringhe del sorgente che scrivono la tabella `gh_queue` in SQL (anche dentro una f-string)."""
    return [node.value for node in ast.walk(ast.parse(source))
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and QUEUE_SQL_WRITE.search(node.value)]


def queue_internal_calls(source: str) -> dict[str, set[str]]:
    """Per `ghqueue.py`: dove si nominano `submit` e `_enqueue` (fuori dalla loro definizione), per funzione di primo
    livello; `<module>` per il resto del file."""
    where: dict[str, set[str]] = {}
    for node in ast.parse(source).body:
        owner = node.name if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else "<module>"
        for inner in ast.walk(node):
            name = inner.id if isinstance(inner, ast.Name) else inner.attr if isinstance(inner, ast.Attribute) \
                else None
            if name in WRITERS and name != owner:
                where.setdefault(name, set()).add(owner)
    return where


class CanaryTest(unittest.TestCase):
    def setUp(self):
        self.cs = canary_state(self)

    def submit(self, kind, payload, repo_key=REPO, **kw):
        cs = self.cs
        kw = {"issue": 12, "work": cs.work, **kw}
        issue = kw.pop("issue")
        return ghqueue.submit(cs.conn, cs.state, cs.cfg, kind, repo_key, issue, payload, now=cs.now, **kw)

    def rows(self, sql, *args):
        return self.cs.conn.execute(sql, args).fetchall()

    def test_fixture_holds_every_canary(self):
        # Controllo positivo: ogni canarino scritto nello stato c'è davvero, scritto dalle funzioni vere; nome
        # utente e home vengono dalla macchina (sostituita), e li vede `forbidden_now`.
        text = db_text(self.cs.conn)
        for name, value in self.cs.canaries.items():
            if name in ("home", "user"):
                continue
            with self.subTest(canary=name):
                self.assertTrue(value in text, "un canarino della fixture non è nello stato")
        f = ghqueue.forbidden_now()
        self.assertEqual((f.home, f.host, f.user), (self.cs.home, self.cs.host, self.cs.user))

    def test_structural_canaries_refused(self):
        cs = self.cs
        hostile = {"worktree": (cs.worktree, {"abs_path", "home"}), "home": (cs.home + "/x", {"home"}),
                   "host": (f"pronto su {cs.host}", {"host"}), "user": (f"da {cs.user}", {"user"}),
                   "token": (TOKEN_SHAPE, {"token"})}
        submitted = 0
        for kind, clean in CLEAN.items():
            for name, typ in outbound.KINDS[kind].fields.items():
                if typ not in STRING_TYPES:
                    continue
                for (what, (value, expected)), wrap in ((h, w) for h in hostile.items() for w in STRING_TYPES[typ]):
                    with self.subTest(kind=kind, field=name, canary=what):
                        result = self.submit(kind, {**clean, name: wrap(value)}, session="sessione-prova")
                        submitted += 1
                        self.assertEqual((result.outcome, result.key), ("skipped", None))
                        got = {p.code for p in result.problems if p.field == name}
                        self.assertTrue(got & expected, "il canarino non è rifiutato con il suo codice")
        self.assertGreaterEqual(submitted, 17 * 5)
        self.assertEqual(self.rows("SELECT count(*) FROM gh_queue")[0][0], 0)
        syncs = self.rows("SELECT work, session, data FROM events WHERE type = 'sync' ORDER BY seq")
        self.assertEqual(len(syncs), submitted)
        for row in syncs:
            data = json.loads(row["data"])
            self.assertEqual((row["work"], row["session"], data["outcome"], data["reason"], data["item"]),
                             (cs.work, "sessione-prova", "skipped", "forbidden", None))
            self.assertEqual(set(data), {"item", "kind", "outcome", "attempts", "error_class", "reason", "problems"})
            self.assertTrue(data["problems"])
            self.assertTrue(all(set(p) == {"field", "code"} for p in data["problems"]))
            shown = row["data"] + str(row["session"])
            self.assertFalse([v for v in [*cs.canaries.values(), TOKEN_SHAPE, TOKEN] if v in shown],
                             "un canarino è in un evento sync")

    def test_submit_callers_are_covered(self):
        # Il rivelatore vede ogni forma d'import e d'uso (tabella della revisione del Task 8).
        writes = {
            "from tollgate_core import ghqueue\nghqueue.submit(1)": {"submit"},
            "from tollgate_core import ghqueue as queue\nqueue.submit(1)": {"submit"},
            "from . import ghqueue as gq\ngq.submit(1)": {"submit"},
            "import tollgate_core.ghqueue as gq\ngq.submit(1)": {"submit"},
            "import tollgate_core.ghqueue\ntollgate_core.ghqueue.submit(1)": {"submit"},
            "from . import ghqueue\nq = ghqueue\nr = q\nr.submit(1)": {"submit"},
            "from . import ghqueue\nq: object = ghqueue\nq._enqueue(1)": {"_enqueue"},
            "from .ghqueue import _enqueue\n_enqueue(1)": {"_enqueue"},
            "from tollgate_core import ghqueue\nghqueue._enqueue(1)": {"_enqueue"},
            "from .ghqueue import submit as s\ns(1)": {"submit"},
            "from tollgate_core.ghqueue import *": {"submit", "_enqueue"},
            "f = getattr(ghqueue, 'submit')": {"submit"},
            "from . import ghqueue\nghqueue.due(1)\nform.submit()": set(),
        }
        for source, expected in writes.items():
            with self.subTest(source=source):
                self.assertEqual(queue_writes(source), expected)
        for source in [*writes][:-2] + ["from tollgate_core.ghqueue import due", "from ..tollgate_core import ghqueue",
                                         "importlib.import_module('tollgate_core.ghqueue')",
                                         "def f():\n    from . import ghqueue"]:
            with self.subTest(imports=source):
                self.assertTrue(imports_queue(source))
        self.assertFalse(imports_queue("from . import ghops, events\nimport json\nx = 'ghqueue'"))
        # Ogni modulo di `bin/` che importa la coda sta in uno dei due elenchi, e un lettore non scrive.
        self.assertFalse(set(COVERED_PRODUCERS) & set(QUEUE_READERS))
        importers, readers_writing, producers_enqueue = set(), [], []
        for rel, path in bin_sources():
            if rel == "tollgate_core/ghqueue.py":
                continue
            source = path.read_text(encoding="utf-8")
            if not imports_queue(source):
                continue
            importers.add(rel)
            used = queue_writes(source)
            if rel in QUEUE_READERS and used:
                readers_writing.append(rel)
            if "_enqueue" in used:
                producers_enqueue.append(rel)
        self.assertEqual(importers, set(COVERED_PRODUCERS) | set(QUEUE_READERS),
                         "un modulo importa ghqueue senza stare in COVERED_PRODUCERS o QUEUE_READERS")
        self.assertEqual(readers_writing, [], "un lettore della coda chiama submit o _enqueue")
        self.assertEqual(producers_enqueue, [], "un modulo chiama _enqueue, che salta il filtro")
        # Dentro `ghqueue.py`: `_enqueue` solo da `submit`, `submit` da nessuno (nessun involucro).
        self.assertEqual(queue_internal_calls("def submit():\n    _enqueue()\ndef board():\n    submit()\n"),
                         {"_enqueue": {"submit"}, "submit": {"board"}})
        own = queue_internal_calls((BIN / "tollgate_core" / "ghqueue.py").read_text(encoding="utf-8"))
        self.assertEqual(own, {"_enqueue": {"submit"}})

    def test_only_submit_and_drain_write(self):
        # N1: un modulo che arriva alla coda senza importarla (`tollgate_core.ghqueue.submit`) sfugge a
        # `imports_queue`: `queue_writes` gira su ogni modulo di `bin/`, non solo su chi importa la coda.
        sneaky = "import tollgate_core\ntollgate_core.ghqueue.submit(1)"
        self.assertFalse(imports_queue(sneaky))
        self.assertEqual(queue_writes(sneaky), {"submit"})
        ops = {
            "from . import ghops\nghops.OPS['issue'].run(1, 2, 3)": {"OPS"},
            "from tollgate_core import ghops as g\ng.create_issue(1)": {"create_issue"},
            "from .ghops import set_field, viewer": {"set_field"},
            "import tollgate_core\ntollgate_core.ghops.comment(1)": {"comment"},
            "from .ghops import *": set(GHOPS_WRITES),
            "from . import ghops\nghops.viewer(1)\nghops.repo_counts(1)": set(),
        }
        for source, expected in ops.items():
            with self.subTest(ops=source):
                self.assertEqual(module_uses(source, "ghops", GHOPS_WRITES), expected)
        self.assertEqual(queue_sql_writes('conn.execute("UPDATE gh_queue SET state = 1")\n'
                                          'conn.execute(f"DELETE FROM gh_queue WHERE id = {x}")'),
                         ["UPDATE gh_queue SET state = 1", "DELETE FROM gh_queue WHERE id = "])
        self.assertEqual(queue_sql_writes('conn.execute("SELECT updated_at FROM gh_queue")'), [])
        queue_writing, ops_users, sql_writers = [], [], []
        for rel, path in bin_sources():
            source = path.read_text(encoding="utf-8")
            if rel != "tollgate_core/ghqueue.py" and rel not in COVERED_PRODUCERS and queue_writes(source):
                queue_writing.append(rel)
            if rel not in ("tollgate_core/ghops.py", "tollgate_core/ghdrain.py") \
                    and module_uses(source, "ghops", GHOPS_WRITES):
                ops_users.append(rel)
            if rel != "tollgate_core/ghqueue.py" and queue_sql_writes(source):
                sql_writers.append(rel)
        self.assertEqual(queue_writing, [], "un modulo scrive nella coda senza passare da submit")
        self.assertEqual(ops_users, [], "un modulo usa le scritture di ghops senza passare dallo svuotatore")
        self.assertEqual(sql_writers, [], "un modulo scrive la tabella gh_queue con SQL suo")
        # Controllo positivo: lo svuotatore usa le operazioni, la coda le sue scritture SQL.
        drainer = (BIN / "tollgate_core" / "ghdrain.py").read_text(encoding="utf-8")
        self.assertIn("OPS", module_uses(drainer, "ghops", GHOPS_WRITES))
        self.assertTrue(queue_sql_writes((BIN / "tollgate_core" / "ghqueue.py").read_text(encoding="utf-8")))

    def test_only_notifier_calls_telegram_ops(self):
        """I3 della revisione: le operazioni del canale `telegram` (`telegram.OPS`) le chiama solo il notificatore
        (`ghdrain`), così ogni avviso passa da `check_text`, dal lucchetto del notificatore e da N4."""
        cases = {
            "from . import telegram\ntelegram.OPS['notify'].run(1, 2, 3)": {"OPS"},
            "from tollgate_core import telegram as t\nt.OPS": {"OPS"},
            "from .telegram import OPS": {"OPS"},
            "from . import telegram\ntelegram.send(1, 2, 3, 'x')": set(),
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                self.assertEqual(module_uses(source, "telegram", ("OPS",)), expected)
        users = [rel for rel, path in bin_sources()
                 if rel not in ("tollgate_core/telegram.py", "tollgate_core/ghdrain.py")
                 and module_uses(path.read_text(encoding="utf-8"), "telegram", ("OPS",))]
        self.assertEqual(users, [], "un modulo usa telegram.OPS senza passare dal notificatore")
        # Controllo positivo: il notificatore le usa.
        notifier = (BIN / "tollgate_core" / "ghdrain.py").read_text(encoding="utf-8")
        self.assertEqual(module_uses(notifier, "telegram", ("OPS",)), {"OPS"})

    def test_clean_covers_every_kind(self):
        # D12: un tipo nuovo senza il suo payload pulito sfuggirebbe ai canarini
        self.assertEqual(set(CLEAN), set(outbound.KINDS))

    def test_only_drain_calls_new_writes(self):
        # Le scritture nuove di C4b (decisione 5, 6): solo lo svuotatore, attraverso `OPS`
        for name in ("ensure_columns", "link_repo", "update_repo_card"):
            with self.subTest(name=name):
                self.assertIn(name, GHOPS_WRITES)
                self.assertTrue(callable(getattr(ghops, name)))
                self.assertEqual(module_uses(f"from . import ghops\nghops.{name}(1)", "ghops", GHOPS_WRITES), {name})
                self.assertEqual(module_uses(f"from .ghops import {name}", "ghops", GHOPS_WRITES), {name})
        # le letture nuove non sono scritture
        self.assertEqual(module_uses("from . import ghops\nghops.find_project(1)\nghops.item_values(1)", "ghops",
                                     GHOPS_WRITES), set())
        users = [rel for rel, path in bin_sources()
                 if rel not in ("tollgate_core/ghops.py", "tollgate_core/ghdrain.py")
                 and module_uses(path.read_text(encoding="utf-8"), "ghops", ("ensure_columns", "link_repo",
                                                                             "update_repo_card"))]
        self.assertEqual(users, [])

    def test_entry_script_is_checked(self):
        # Le guardie leggono anche i file senza estensione di `bin/` scritti in Python: un produttore nel punto
        # d'ingresso (`bin/tollgate`) non sfugge.
        tmp = Path(tempfile.mkdtemp(prefix="tollgate-canary-bin-"))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        (tmp / "pkg").mkdir()
        (tmp / "pkg" / "mod.py").write_text("x = 1\n")
        (tmp / "pkg" / "__pycache__").mkdir()
        (tmp / "pkg" / "__pycache__" / "mod").write_text("#!/usr/bin/env python3\n")
        (tmp / "tool").write_text("#!/usr/bin/env python3\nfrom tollgate_core import ghqueue\nghqueue.submit(1)\n")
        (tmp / "run.sh").write_text("#!/bin/bash\nexit 0\n")
        (tmp / "script").write_text("#!/bin/sh\nexit 0\n")
        (tmp / "dati").write_bytes(b"\x00\x01")
        found = dict(bin_sources(tmp))
        self.assertEqual(set(found), {"pkg/mod.py", "tool"})
        self.assertEqual(queue_writes(found["tool"].read_text(encoding="utf-8")), {"submit"})
        self.assertTrue(imports_queue(found["tool"].read_text(encoding="utf-8")))
        # Sul `bin/` vero il punto d'ingresso c'è, insieme ai moduli.
        real = dict(bin_sources())
        self.assertIn("tollgate", real)
        self.assertIn("tollgate_core/ghqueue.py", real)
        self.assertEqual(real["tollgate"], BIN / "tollgate")

    def test_boards_canaries(self):
        # Il produttore delle schede (C4b, Task 6) sullo stato dei canarini, con in più un blocco, un veto degli
        # effetti e una domanda con il loro canarino: nessuno esce in un campo, in `meta` o in un evento `sync`.
        cs = self.cs
        sizes.set_by_user(cs.conn, cs.work, "medium", "prova", now=cs.now)
        phases.open_block(cs.conn, cs.state, cs.work, "needs_you", "CANARINO-11: il motivo del blocco", now=cs.now)
        events.record_event(cs.conn, "veto", {"event": "pre_bash", "rule": "effects",
                                              "reason": "CANARINO-12: effetto esterno «CANARINO-12 --via»"},
                            now=cs.now, session="sessione-prova", work=cs.work, host=cs.host)
        events.record_event(cs.conn, "stop_asked", {"tool_use_id": "toolu_1", "questions": [
            {"header": "CANARINO-13", "question": "CANARINO-13?", "options": ["CANARINO-13 sì"]}]},
                            now=cs.now, session="sessione-prova", work=cs.work)
        canaries = [*cs.canaries.values(), "CANARINO-11", "CANARINO-12", "CANARINO-13", TOKEN]
        self.assertTrue(all(c in db_text(cs.conn) for c in canaries[-4:-1]))
        values = boards.card_values(cs.conn, phases.get_work(cs.conn, cs.work), now=cs.now)
        result = boards.refresh(cs.conn, cs.state, cs.cfg, cs.repo_key, now=cs.now + timedelta(seconds=1),
                                session="sessione-prova")
        # Undici campi, la scheda del repo e, dalla parte 2, il segnale d'attesa (`assignee`, solo numeri).
        self.assertEqual((result.off, result.works, result.submitted), (False, 1, 13))
        self.assertEqual(self.rows("SELECT count(*) FROM gh_queue WHERE kind = 'assignee'")[0][0], 1)
        self.assertEqual(values["Status"], {"option": "Aspetta te"})
        shown = json.dumps(values, ensure_ascii=False) + "\n".join(
            r["payload"] for r in self.rows("SELECT payload FROM gh_queue")) + "\n".join(
            r["value"] for r in self.rows("SELECT value FROM meta WHERE key LIKE 'board_%'")) + "\n".join(
            r["data"] for r in self.rows("SELECT data FROM events WHERE type = 'sync'"))
        self.assertFalse([c for c in canaries if c in shown], "un canarino è uscito verso la coda")
        self.assertEqual(self.rows("SELECT count(*) FROM events WHERE type = 'sync'")[0][0], 0)

    def test_align_canaries(self):
        """L'allineamento (C4b, D4): il payload messo da `claim` (titolo della bacheca, colonna, id della macchina,
        numeri) e il risultato di `ghops.align` letto da una scheda piena di testo di GitHub, con quello che
        `apply_align` ne scrive in `meta` e nell'evento: nessun canarino, nessun testo di GitHub, solo codici."""
        cs = self.cs
        sizes.set_by_user(cs.conn, cs.work, "medium", "prova", now=cs.now)
        events.record_event(cs.conn, "veto", {"event": "pre_bash", "rule": "effects",
                                              "reason": "CANARINO-12: effetto esterno «CANARINO-12 --via»"},
                            now=cs.now, session="sessione-prova", work=cs.work, host=cs.host)
        boards.claim(cs.conn, cs.state, cs.cfg, phases.get_work(cs.conn, cs.work), now=cs.now)
        [row] = self.rows("SELECT * FROM gh_queue WHERE kind = 'align'")
        payload = json.loads(row["payload"])
        self.assertEqual(set(payload), {"project", "issue", "status", "machine", "tick"})
        canaries = [*cs.canaries.values(), "CANARINO-12", TOKEN]
        shown = "\n".join(r["payload"] for r in self.rows("SELECT payload FROM gh_queue"))
        self.assertFalse([c for c in canaries if c in shown], "un canarino è uscito verso la coda")
        # Il risultato: una scheda con testo di GitHub in ogni campo che l'allineamento legge.
        tmp = Path(tempfile.mkdtemp(prefix="tollgate-canary-align-"))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        data, log = tmp / "data.json", tmp / "log.jsonl"
        github_texts = ["GITHUB-TESTO-1", "GITHUB-TESTO-2", "GITHUB-TESTO-3"]
        issue = _row(12, title=github_texts[2])
        data.write_text(json.dumps({
            "viewer": {"id": "U_prova", "login": "prova"}, "board_token": TOKEN, "board_scopes": "project",
            "agent_scopes": "repo", "open_issues": [issue], "projects": [{
                "id": "PVT_41", "number": 41, "title": payload["project"], "public": False, "deleted": False,
                "links": [], "n": 1,
                "fields": [{"id": "F_status", "name": "Status", "dataType": "SINGLE_SELECT",
                            "options": [{"id": "O_1", "name": github_texts[1], "color": "GRAY", "description": ""}]},
                           {"id": "F_macchina", "name": "Macchina", "dataType": "TEXT"}],
                "items": [{"id": "PVTI_1", "type": "ISSUE", "content": issue["node_id"],
                           "values": {"F_status": {"singleSelectOptionId": "O_1"},
                                      "F_macchina": {"text": github_texts[0]}}}]}]}))
        for patch in (mock.patch.dict(os.environ, {"TOLLGATE_GH": str(ROOT / "tests" / "fakegh.py"),
                                                   "TOLLGATE_FAKEGH_DATA": str(data),
                                                   "TOLLGATE_FAKEGH_LOG": str(log)}),
                      mock.patch.object(ghops, "_sleep", lambda seconds: None)):
            patch.start()
            self.addCleanup(patch.stop)
        for name in (*ghcli.TOKEN_ENV_DROP, ghcli.RETRY_DELAYS_ENV):
            os.environ.pop(name, None)
        cl = ghops.Clients(cs.state, ghcli.Secret(TOKEN), tmp, 30, {})
        target = ghops.Target("prova", "flow", REPO, 12, row["key"])
        result = ghops.OPS["align"].run(cl, target, payload)
        self.assertEqual(result, {"differences": ["status_moved", "other_machine"]})
        item = ghqueue.QueueItem(row["id"], "align", row["key"], REPO, 12, cs.work, payload, row["rev"], "pending",
                                 0, row["next_at"], None)
        with db.tx(cs.conn):
            differences = boards.apply_align(cs.conn, item, result, now=cs.now)
        self.assertEqual(differences, [{"code": "status_moved", "action": "reported"},
                                       {"code": "other_machine", "action": "reported"}])
        shown = json.dumps([result, differences], ensure_ascii=False) + "\n".join(
            r["value"] for r in self.rows("SELECT value FROM meta WHERE key LIKE 'board_%'"))
        self.assertIn("other_machine", shown)
        self.assertFalse([t for t in [*canaries, *github_texts] if t in shown], "testo di GitHub nello stato")

    def test_slicing_canaries(self):
        """Il produttore delle fette (C5, Task 5): i titoli della spec con i canarini del file. Un canarino strutturale
        (worktree, home, host, utente, forma di token) è rifiutato e la fetta prende il ripiego; il testo che passa il
        filtro sta solo nel campo `title`, difeso. Il corpo è testo fisso con soli numeri; `slot`, `meta`, gli eventi
        e i collegamenti non portano niente della spec."""
        cs = self.cs
        titles = ["CANARINO-1: la libreria @tutti <!-- nota -->", f"vedi {cs.worktree}", f"pronto su {cs.host}",
                  f"da {cs.user}", TOKEN_SHAPE, cs.home + "/x", "CANARINO-3 il rilievo"]
        entries = [SliceEntry(k, t, None) for k, t in enumerate(titles, start=1)]
        n = len(entries)
        result = slicing.plan_slices(cs.conn, cs.state, cs.cfg, phases.get_work(cs.conn, cs.work),
                                     spec_path="docs/spec.md", entries=entries, now=cs.now, session="sessione-prova")
        self.assertEqual(result, slicing.PlanResult("queued", n, (), (2, 3, 4, 5, 6)))
        rows = self.rows("SELECT key, payload FROM gh_queue WHERE kind = 'issue' ORDER BY id")
        payloads = [json.loads(r["payload"]) for r in rows]
        self.assertEqual([set(p) for p in payloads], [{"title", "body", "slot"}] * n)
        body = re.compile(r"Fetta (\d+) di (\d+) del lavoro #12\.\n\ntollgate: fetta \1/\2 di #12")
        for k, p in enumerate(payloads, start=1):
            with self.subTest(k=k):
                self.assertTrue(body.fullmatch(p["body"]), "il corpo non è il testo fisso")
                self.assertEqual(p["slot"], f"fetta {k}")
        self.assertEqual([p["title"] for p in payloads[1:6]], [f"Fetta {k} di {n}" for k in range(2, 7)])
        # Il testo che passa il filtro esce solo nel `title`, spento (`defuse`: niente menzioni né commenti HTML).
        self.assertEqual(payloads[0]["title"], outbound.normalize("issue", {"title": f"{titles[0]} (fetta 1/{n})"})
                         ["title"])
        self.assertNotIn("<!--", payloads[0]["title"])
        self.assertEqual(payloads[6]["title"], f"CANARINO-3 il rilievo (fetta 7/{n})")
        # Le sotto-issue create (numeri finti) e i collegamenti: solo numeri.
        for k, row in enumerate(rows, start=1):
            ident = self.rows("SELECT id, rev FROM gh_queue WHERE key = ?", row["key"])[0]
            ghqueue.mark_done(cs.conn, ident["id"], ident["rev"], {"number": 100 + k, "id": k, "node_id": "I_x"},
                              now=cs.now)
        self.assertGreater(slicing.advance(cs.conn, cs.state, cs.cfg, cs.repo_key, now=cs.now), n)
        for row in self.rows("SELECT kind, payload FROM gh_queue WHERE kind IN ('sub_issue', 'blocked_by')"):
            self.assertTrue(all(isinstance(v, int) for v in json.loads(row["payload"]).values()), row["kind"])
        canaries = [*cs.canaries.values(), "CANARINO-1", "CANARINO-3", TOKEN, TOKEN_SHAPE]
        outside = "\n".join([*(json.dumps({k: v for k, v in p.items() if k != "title"}) for p in payloads),
                              *(r["key"] for r in rows),
                              *(r["payload"] for r in self.rows("SELECT payload FROM gh_queue WHERE kind <> 'issue'")),
                              *(r["value"] for r in self.rows("SELECT value FROM meta WHERE key LIKE 'slice_%'")),
                              *(r["data"] for r in self.rows("SELECT data FROM events WHERE type = 'sync'"))])
        self.assertFalse([c for c in canaries if c in outside], "un titolo della spec è uscito dal campo title")
        inside = "\n".join(p["title"] for p in payloads)
        structural = [cs.worktree, cs.home, cs.host, cs.user, TOKEN_SHAPE]
        self.assertFalse([c for c in structural if c in inside], "un canarino strutturale è nel titolo")
        # Controllo positivo: il testo non strutturale c'è, ma solo nel titolo; i rifiuti sono eventi `sync`.
        self.assertIn("CANARINO-1", inside)
        self.assertEqual(len(self.rows("SELECT seq FROM events WHERE type = 'sync'")), 5)

    def test_submit_forbidden_without_work(self):
        # F6 (decisione 10): un payload rifiutato con un `work` che non c'è più registra lo `skipped` senza lavoro;
        # il produttore non cade.
        cs = self.cs
        hostile = {**CLEAN["issue"], "title": "vedi /tmp/x"}
        missing = cs.work + 1000
        self.assertIsNone(cs.conn.execute("SELECT id FROM work_items WHERE id = ?", (missing,)).fetchone())
        result = self.submit("issue", hostile, work=missing, session="sessione-prova")
        self.assertEqual((result.outcome, result.key), ("skipped", None))
        self.assertEqual([(p.field, p.code) for p in result.problems], [("title", "abs_path")])
        rows = self.rows("SELECT work, session, data FROM events WHERE type = 'sync' ORDER BY seq")
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["work"], rows[0]["session"]), (None, "sessione-prova"))
        data = json.loads(rows[0]["data"])
        self.assertEqual((data["outcome"], data["reason"], data["problems"]),
                         ("skipped", "forbidden", [{"field": "title", "code": "abs_path"}]))
        # Controllo positivo: con il lavoro che c'è l'evento lo porta.
        self.submit("issue", hostile, work=cs.work)
        self.assertEqual(self.rows("SELECT work FROM events WHERE type = 'sync' ORDER BY seq")[-1]["work"], cs.work)
        self.assertEqual(self.rows("SELECT count(*) FROM gh_queue")[0][0], 0)

    def test_canaries_never_reach_github(self):
        cs = self.cs
        tmp = Path(tempfile.mkdtemp(prefix="tollgate-canary-gh-"))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        data, log = tmp / "data.json", tmp / "log.jsonl"
        data.write_text(json.dumps({
            "viewer": {"id": "U_prova", "login": "prova"}, "board_token": TOKEN, "board_scopes": "project",
            "agent_scopes": "repo, read:org, gist", "open_issues": [_row(1), _row(2), _row(3), _row(4, state="closed")],
            "projects": []}))
        env = mock.patch.dict(os.environ, {"TOLLGATE_GH": str(ROOT / "tests" / "fakegh.py"),
                                           "TOLLGATE_FAKEGH_DATA": str(data), "TOLLGATE_FAKEGH_LOG": str(log)})
        env.start()
        self.addCleanup(env.stop)
        for name in (*ghcli.TOKEN_ENV_DROP, ghcli.RETRY_DELAYS_ENV):
            os.environ.pop(name, None)
        sleep = mock.patch.object(ghops, "_sleep", lambda seconds: None)
        sleep.start()
        self.addCleanup(sleep.stop)
        # Le voci pulite, una per tipo, dal solo ingresso della coda.
        for kind, clean in CLEAN.items():
            self.assertEqual(self.submit(kind, clean).outcome, "queued", kind)
        # Le voci ostili, scritte a mano nella tabella (come le lascerebbe un filtro più vecchio): un canarino
        # strutturale in ogni campo di testo di ogni tipo.
        hostile = {"worktree": cs.worktree, "home": cs.home + "/x", "host": f"pronto su {cs.host}",
                   "user": f"da {cs.user}", "token": TOKEN_SHAPE}
        at = clock.fmt(cs.now)
        planted = []
        for kind, clean in CLEAN.items():
            for name, typ in outbound.KINDS[kind].fields.items():
                for what, value in hostile.items():
                    for n, wrap in enumerate(STRING_TYPES.get(typ, ())):
                        payload = json.dumps({**outbound.normalize(kind, clean), name: wrap(value)})
                        cur = cs.conn.execute(
                            "INSERT INTO gh_queue (kind, key, repo_key, issue, work, payload, state, next_at, "
                            "created_at, updated_at) VALUES (?, ?, ?, 99, ?, ?, 'pending', ?, ?, ?)",
                            (kind, f"{kind}|{REPO}|99|{name}|{what}|{n}", REPO, cs.work, payload, at, at, at))
                        planted.append(cur.lastrowid)
        self.assertGreaterEqual(len(planted), 17 * 5)
        out, err = io.StringIO(), io.StringIO()
        self.assertEqual(board_cli.sync(cs.state, out=out, err=err), 0, err.getvalue())
        # Controllo positivo: il test passa davvero dallo svuotamento, e ogni voce pulita è arrivata a GitHub.
        clean_rows = self.rows("SELECT kind, state FROM gh_queue WHERE issue = 12 ORDER BY id")
        self.assertEqual([(r["kind"], r["state"]) for r in clean_rows],
                         [(k, "done" if k in GITHUB_CLEAN else "pending") for k in CLEAN])
        # la madre era già chiusa: la voce è chiusa senza scrivere (decisione 8)
        closing = ghqueue.item_key("parent_close", REPO, 12, CLEAN["parent_close"])
        self.assertEqual(ghqueue.result(cs.conn, closing),
                         {"closed": False, "reason": "already", "found": 0, "open": 0})
        sent =[json.loads(line) for line in log.read_text().splitlines()]
        self.assertGreaterEqual(len(sent), len(GITHUB_CLEAN))
        shown = json.dumps([[e["argv"], e.get("inputs", [])] for e in sent], ensure_ascii=False)
        self.assertIn("Bacheca", shown)
        leaked = [name for name, v in [*cs.canaries.items(), ("token", TOKEN), ("shape", TOKEN_SHAPE)] if v in shown]
        self.assertEqual(leaked, [], "un canarino è arrivato a GitHub")
        marks = ",".join("?" * len(planted))
        states = {r["state"] for r in self.rows(f"SELECT state FROM gh_queue WHERE id IN ({marks})", *planted)}
        self.assertEqual(states, {"abandoned"})
        syncs = [json.loads(r["data"]) for r in self.rows("SELECT data FROM events WHERE type = 'sync'")]
        refused = {d["item"]: d for d in syncs if d["outcome"] == "skipped"}
        self.assertEqual(set(refused), set(planted))
        for d in refused.values():
            self.assertEqual((d["reason"], d["attempts"], d["error_class"]), ("forbidden", 0, None))
            self.assertTrue(d["problems"])
        self.assertIn(f"{len(GITHUB_CLEAN)} scritte, 0 da riprovare, {len(planted)} abbandonate", out.getvalue())

    def test_notify_canaries(self):
        """L'avviso su Telegram (decisione 29): i campi sono numeri ed elenchi chiusi, un canarino al loro posto non
        entra in coda; il testo composto passa da `check_text` prima dell'invio (un canarino o la forma di una chiave
        → `rejected`, nessun `sendMessage`); quello pulito esce senza canarini né token."""
        from tests.helpers import no_network, telegram_calls, telegram_fake, telegram_files
        from tollgate_analysis import boardview
        from tollgate_core import ghdrain
        cs = self.cs
        self.enterContext(no_network())
        telegram_files(self)
        fake = telegram_fake(self)
        hostile = {"worktree": cs.worktree, "home": cs.home + "/x", "host": f"pronto su {cs.host}",
                   "user": f"da {cs.user}", "token": TOKEN_SHAPE}
        for name in outbound.KINDS["notify"].fields:
            for what, value in hostile.items():
                with self.subTest(field=name, canary=what):
                    result = self.submit("notify", {**CLEAN["notify"], name: value})
                    self.assertEqual((result.outcome, result.key), ("skipped", None))
        self.assertEqual(self.rows("SELECT count(*) FROM gh_queue")[0][0], 0)
        clock_now = [cs.now]

        def loop():
            return ghdrain.notify_loop(cs.state, now_fn=lambda: clock_now[0],
                                       sleep_fn=lambda s: clock_now.__setitem__(0, clock_now[0] + timedelta(seconds=s)),
                                       spawn=lambda argv: self.fail("successore avviato"))
        # Una domanda vera del lavoro: l'episodio e il turno dell'utente.
        events.record_event(cs.conn, "stop_asked", {"tool_use_id": "toolu_1", "questions": []}, now=cs.now,
                            session="sessione-prova", work=cs.work)
        episode = cs.conn.execute("SELECT max(seq) FROM events").fetchone()[0]
        payload = {"issue": 12, "reason": "decision", "episode": episode}
        for what, value in hostile.items():
            with self.subTest(text=what):
                clock_now[0] = cs.now
                self.assertEqual(self.submit("notify", payload, not_before=cs.now).outcome, "queued")
                with mock.patch.object(boardview, "notify_text", lambda *a, v=value: f"tollgate: {v}"):
                    result = loop()
                self.assertEqual((result.sent, result.abandoned), (0, 1))
                self.assertEqual(self.rows("SELECT error_class FROM gh_queue")[0][0], "rejected")
                cs.conn.execute("DELETE FROM gh_queue")
        self.assertEqual(telegram_calls(fake), [])
        clock_now[0] = cs.now
        self.assertEqual(self.submit("notify", payload, not_before=cs.now).outcome, "queued")
        self.assertEqual(loop().sent, 1)
        [call] = telegram_calls(fake)
        shown = json.dumps(call, ensure_ascii=False)
        self.assertEqual(call["body"]["text"],
                         "tollgate: aspetta una tua decisione: https://github.com/prova/flow/issues/12")
        leaked = [name for name, v in [*cs.canaries.items(), ("token", TOKEN), ("shape", TOKEN_SHAPE)] if v in shown]
        self.assertEqual(leaked, [], "un canarino è arrivato a Telegram")

    def test_local_remote_skipped(self):
        for key in ("/tmp/x/remote", "gitlab.com/o/r", "github.com/o", str(Path(self.cs.worktree) / "origin.git")):
            with self.subTest(key=key):
                result = self.submit("issue", CLEAN["issue"], repo_key=key)
                self.assertEqual(result, ghqueue.SubmitResult("skipped", None, ()))
        self.assertEqual(self.rows("SELECT count(*) FROM gh_queue")[0][0], 0)
        self.assertEqual(self.rows("SELECT count(*) FROM events WHERE type = 'sync'")[0][0], 0)

    def test_submit_off(self):
        cs = self.cs
        token = Path(os.environ[boardtoken.TOKEN_ENV])
        off_cfg = config.load_config_text(CONFIG_TOML + "[board]\nenabled = false\n")
        before = self.rows("SELECT count(*) FROM events")[0][0]

        def all_off(cfg, label):
            for kind, clean in CLEAN.items():
                with self.subTest(case=label, kind=kind):
                    result = ghqueue.submit(cs.conn, cs.state, cfg, kind, REPO, 12, clean, work=cs.work, now=cs.now)
                    self.assertEqual(result, ghqueue.SubmitResult("off", None, ()))
            # Spento vince anche sul remoto locale e sul filtro (D23): niente evento.
            for key, payload in (("/tmp/x/remote", CLEAN["issue"]), (REPO, {"title": "/tmp/x", "body": "B"})):
                result = ghqueue.submit(cs.conn, cs.state, cfg, "issue", key, 12, payload, work=cs.work, now=cs.now)
                self.assertEqual(result.outcome, "off", label)

        all_off(off_cfg, "enabled = false")
        os.chmod(token, 0o644)
        self.assertEqual(boardtoken.status(cs.state)[0], "unsafe")
        all_off(cs.cfg, "token non sicuro")
        token.unlink()
        self.assertEqual(boardtoken.status(cs.state)[0], "absent")
        all_off(cs.cfg, "senza token")
        with mock.patch.dict(os.environ):
            os.environ.pop(boardtoken.TOKEN_ENV)
            all_off(cs.cfg, "senza la variabile")
        self.assertEqual(self.rows("SELECT count(*) FROM gh_queue")[0][0], 0)
        self.assertEqual(self.rows("SELECT count(*) FROM events")[0][0], before)

    def test_submit_queues_clean_payload(self):
        cs = self.cs
        for kind, clean in CLEAN.items():
            with self.subTest(kind=kind):
                result = self.submit(kind, clean)
                self.assertEqual((result.outcome, result.problems), ("queued", ()))
                self.assertEqual(result.key, ghqueue.item_key(kind, REPO, 12, outbound.normalize(kind, clean)))
                row = cs.conn.execute("SELECT * FROM gh_queue WHERE key = ?", (result.key,)).fetchone()
                self.assertEqual((row["kind"], row["repo_key"], row["issue"], row["work"], row["state"]),
                                 (kind, REPO, 12, cs.work, "pending"))
                self.assertEqual(json.loads(row["payload"]), outbound.normalize(kind, clean))
                self.assertEqual(self.submit(kind, clean).outcome, "kept")
        # Un tipo `replace` con un valore diverso sostituisce.
        changed = self.submit("assignee", {**CLEAN["assignee"], "on": "no"})
        self.assertEqual(changed.outcome, "replaced")
        self.assertEqual(self.rows("SELECT count(*) FROM gh_queue")[0][0], len(CLEAN))
        self.assertEqual(self.rows("SELECT count(*) FROM events WHERE type = 'sync'")[0][0], 0)
        with self.assertRaises(ValueError):
            self.submit("boh", {})

    def test_submit_checks_arguments(self):
        for kw in ({"issue": True}, {"issue": -1}, {"issue": 1.5}, {"issue": "12"}, {"work": 0}, {"work": True},
                   {"work": "1"}, {"work": -2}):
            with self.subTest(kw=kw):
                with self.assertRaises(ValueError):
                    self.submit("issue", CLEAN["issue"], **kw)
        self.assertEqual(self.submit("issue", CLEAN["issue"], issue=None, work=None).outcome, "queued")
        self.assertEqual(self.submit("comment", CLEAN["comment"], issue=0).outcome, "queued")
        self.assertEqual(self.rows("SELECT count(*) FROM gh_queue")[0][0], 2)

    def test_submit_joins_open_transaction(self):
        cs = self.cs
        hostile = {"title": "/tmp/x", "body": "B", "slot": "s9"}
        with self.assertRaises(RuntimeError):
            with db.tx(cs.conn):
                self.assertEqual(self.submit("issue", CLEAN["issue"]).outcome, "queued")
                self.assertEqual(self.submit("issue", hostile).outcome, "skipped")
                raise RuntimeError("annulla")
        self.assertEqual(self.rows("SELECT count(*) FROM gh_queue")[0][0], 0)
        self.assertEqual(self.rows("SELECT count(*) FROM events WHERE type = 'sync'")[0][0], 0)
        with db.tx(cs.conn):
            self.assertEqual(self.submit("issue", CLEAN["issue"]).outcome, "queued")
            self.assertEqual(self.submit("issue", hostile).outcome, "skipped")
        self.assertEqual(self.rows("SELECT count(*) FROM gh_queue")[0][0], 1)
        self.assertEqual(self.rows("SELECT count(*) FROM events WHERE type = 'sync'")[0][0], 1)

    def test_forbidden_now_without_user(self):
        # D17: senza nome utente la regola `user` non scatta e `submit` non fallisce.
        for exc in (KeyError("utente"), OSError("utente")):
            with self.subTest(exc=type(exc).__name__):
                def boom():
                    raise exc
                with mock.patch.object(getpass, "getuser", boom):
                    f = ghqueue.forbidden_now()
                    self.assertEqual((f.user, f.host, f.home), ("", self.cs.host, self.cs.home))
                    self.assertEqual(self.submit("project", {"title": f"Bacheca {type(exc).__name__}"}).outcome,
                                     "queued")


if __name__ == "__main__":
    unittest.main()
