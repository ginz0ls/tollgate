"""I canarini di ciò che esce verso GitHub (C4a, decisione 19; progetto di C, sezione 7: niente di delicato su GitHub).

`canary_state()` costruisce, con le funzioni vere di C1 e del nucleo, uno stato con un canarino diverso
(`CANARINO-<n>`) in ogni posto delicato: nota di ricerca, motivo e comando negato di un veto, testo di un rilievo e di
una ruling, pagina di terzi (nota e lettura `fetch`), worktree di un lavoro, `host` degli eventi, nome utente e home
(`socket.gethostname`, `getpass.getuser` e `Path.home` sostituiti, così `ghqueue.forbidden_now()` è quello di
produzione). Nomi, home e percorsi sono finti: mai quelli della macchina vera.

Il filtro è strutturale: rifiuta percorsi, home, host, utente, token e link di terzi. Il testo delle note, dei veti,
dei rilievi e delle ruling è una stringa qualunque e resta fuori **perché nessun codice lo mette in un payload**:
`test_submit_callers_are_covered` lo verifica sull'AST di `bin/`. Un produttore nuovo (C4b, C5) aggiunge il suo
modulo a `COVERED_PRODUCERS` e qui il suo caso, che parte da `canary_state()` e passa dal codice vero che costruisce
il payload."""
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

# I moduli di `bin/` (percorso relativo, come `tollgate_core/x.py`) che chiamano `ghqueue.submit`, ognuno con il
# suo caso dei canarini in questo file. Vuoto in C4a.
COVERED_PRODUCERS: tuple[str, ...] = ()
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
STRING_TYPES = {"title": lambda v: v, "text": lambda v: v, "titles": lambda v: ["a", v],
                "value": lambda v: {"text": v}}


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


def submit_callers(source: str) -> bool:
    """Vero se il sorgente chiama (o prende) `ghqueue.submit`: `ghqueue.submit(...)`, `x.ghqueue.submit`, `from
    ….ghqueue import submit`, `getattr(ghqueue, "submit")`."""
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Attribute) and node.attr == "submit":
            base = node.value
            if (isinstance(base, ast.Name) and base.id == "ghqueue") or \
                    (isinstance(base, ast.Attribute) and base.attr == "ghqueue"):
                return True
        elif isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[-1] == "ghqueue":
            if any(a.name in ("submit", "*") for a in node.names):
                return True
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "getattr":
            if any(isinstance(a, ast.Constant) and a.value == "submit" for a in node.args):
                return True
    return False


class CanaryTest(unittest.TestCase):
    def setUp(self):
        self.cs = canary_state(self)

    def submit(self, kind, payload, repo_key=REPO):
        cs = self.cs
        return ghqueue.submit(cs.conn, cs.state, cs.cfg, kind, repo_key, 12, payload, work=cs.work, now=cs.now)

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
                for what, (value, expected) in hostile.items():
                    with self.subTest(kind=kind, field=name, canary=what):
                        result = self.submit(kind, {**clean, name: STRING_TYPES[typ](value)})
                        submitted += 1
                        self.assertEqual((result.outcome, result.key), ("skipped", None))
                        got = {p.code for p in result.problems if p.field == name}
                        self.assertTrue(got & expected, "il canarino non è rifiutato con il suo codice")
        self.assertGreaterEqual(submitted, 16 * 5)
        self.assertEqual(self.rows("SELECT count(*) FROM gh_queue")[0][0], 0)
        syncs = self.rows("SELECT work, session, data FROM events WHERE type = 'sync' ORDER BY seq")
        self.assertEqual(len(syncs), submitted)
        for row in syncs:
            data = json.loads(row["data"])
            self.assertEqual((row["work"], data["outcome"], data["reason"], data["item"]),
                             (cs.work, "skipped", "forbidden", None))
            self.assertEqual(set(data), {"item", "kind", "outcome", "attempts", "error_class", "reason", "problems"})
            self.assertTrue(data["problems"])
            self.assertTrue(all(set(p) == {"field", "code"} for p in data["problems"]))
            shown = row["data"] + str(row["session"])
            self.assertFalse([v for v in [*cs.canaries.values(), TOKEN_SHAPE, TOKEN] if v in shown],
                             "un canarino è in un evento sync")

    def test_submit_callers_are_covered(self):
        # Il rivelatore vede le forme di chiamata.
        self.assertTrue(submit_callers("from tollgate_core import ghqueue\nghqueue.submit(1)"))
        self.assertTrue(submit_callers("import tollgate_core.ghqueue\ntollgate_core.ghqueue.submit(1)"))
        self.assertTrue(submit_callers("from .ghqueue import submit\nsubmit(1)"))
        self.assertTrue(submit_callers("from tollgate_core.ghqueue import submit as s"))
        self.assertTrue(submit_callers("f = getattr(ghqueue, 'submit')"))
        self.assertFalse(submit_callers("from . import ghqueue\nghqueue.due(1)\nform.submit()"))
        callers = set()
        for path in sorted(BIN.rglob("*.py")):
            rel = path.relative_to(BIN).as_posix()
            if rel == "tollgate_core/ghqueue.py":
                continue
            if submit_callers(path.read_text(encoding="utf-8")):
                callers.add(rel)
        self.assertEqual(callers, set(COVERED_PRODUCERS),
                         "un modulo chiama ghqueue.submit senza il suo caso dei canarini (COVERED_PRODUCERS)")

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
