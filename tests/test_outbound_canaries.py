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
import json
import os
import shutil
import socket
import tempfile
import unittest
from dataclasses import dataclass, field
from pathlib import Path
from unittest import mock

from tests.helpers import BIN, TempState
from tollgate_analysis import outbound
from tollgate_core import boardtoken, clock, config, db, events, ghqueue, lookups, phases, reviews, tasks
from tollgate_flow import ruling_cmd

# I moduli di `bin/` (percorso relativo, come `tollgate_core/x.py`) che importano `ghqueue`, in qualunque forma: ognuno
# sta in uno dei due elenchi. `COVERED_PRODUCERS` chiamano `submit`, ognuno con il suo caso dei canarini in questo
# file; `QUEUE_READERS` non chiamano mai `submit` né `_enqueue` (lo verifica l'AST). Vuoti in C4a: i Task 9 e 10
# aggiungono i lettori (`ghdrain`, `board_cli`, `snapshot`, …).
COVERED_PRODUCERS: tuple[str, ...] = ()
QUEUE_READERS: tuple[str, ...] = ()
WRITERS = ("submit", "_enqueue")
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
}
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


def _is_queue_module(name: str | None) -> bool:
    return bool(name) and name.split(".")[-1] == "ghqueue"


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
    tree = ast.parse(source)
    bound: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            bound |= {a.asname for a in node.names if a.asname and _is_queue_module(a.name)}
        elif isinstance(node, ast.ImportFrom):
            bound |= {a.asname or a.name for a in node.names if a.name == "ghqueue"}
    found: set[str] = set()

    def is_module(expr) -> bool:
        return (isinstance(expr, ast.Name) and expr.id in bound) or \
            (isinstance(expr, ast.Attribute) and expr.attr == "ghqueue")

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
        if isinstance(node, ast.Attribute) and node.attr in WRITERS and is_module(node.value):
            found.add(node.attr)
        elif isinstance(node, ast.ImportFrom) and _is_queue_module(node.module):
            for a in node.names:
                if a.name == "*":
                    found |= set(WRITERS)
                elif a.name in WRITERS:
                    found.add(a.name)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "getattr":
            found |= {a.value for a in node.args if isinstance(a, ast.Constant) and a.value in WRITERS}
    return found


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
        for path in sorted(BIN.rglob("*.py")):
            rel = path.relative_to(BIN).as_posix()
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
