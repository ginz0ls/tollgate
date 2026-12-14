"""Sonda P3 (scan pre-flight C5): il costo dell'uscita rapida di `boards.refresh` oggi, e quanto aggiungerebbe un
`slicing.advance` minimo (prototipo di sola lettura, scritto qui: `slicing.py` non esiste ancora) con zero piani,
con un piano `complete` e con un piano aperto di tre fette. Conta le istruzioni SQL con `set_trace_callback` e il
tempo medio su 2000 giri. Si lancia dalla radice di una COPIA: `python3 -B <questo file>` con `PYTHONPATH=bin:.`.
Stato solo `TempState`, token finto `PROVA-123` in una cartella temporanea, nessuna rete."""
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path
from unittest import mock

assert os.getcwd().startswith("/tmp/tollgate-scan-"), "solo sulla copia temporanea"
sys.path[:0] = ["bin", "."]
from tests.helpers import TempState  # noqa: E402
from tollgate_core import boards, boardtoken, clock, config, db, ghqueue, phases  # noqa: E402

REPO = "github.com/prova/flow"
CFG = config.load_config_text('schema_version = 1\n[gate]\nmode = "detect"\n')
ts = TempState()
conf = Path(tempfile.mkdtemp(prefix="tollgate-token-"))
try:
    token = conf / boardtoken.TOKEN_NAME
    token.write_text("PROVA-123\n")
    os.chmod(conf, 0o700)
    os.chmod(token, 0o600)
    with mock.patch.dict(os.environ, {boardtoken.TOKEN_ENV: str(token)}):
        conn = db.open_db(ts.state)
        now = clock.now()
        work = phases.create_work(conn, repo_key=REPO, issue=7, level="L2", now=now, session="s", branch="tg/7-x",
                                  worktree="/tmp/tollgate-scan-finto", work_base_sha="0" * 40, gate_mode="detect",
                                  research=True)
        print("board_on:", boards.board_on(conn, ts.state, CFG, REPO))
        boards.refresh(conn, ts.state, CFG, REPO, now=now)
        first = boards.refresh(conn, ts.state, CFG, REPO, now=now)
        print("secondo giro (uscita rapida):", first)

        def count(fn):
            seen = []
            conn.set_trace_callback(seen.append)
            try:
                fn()
            finally:
                conn.set_trace_callback(None)
            return seen

        def timed(fn, rounds=2000):
            t0 = time.perf_counter()
            for _ in range(rounds):
                fn()
            return (time.perf_counter() - t0) / rounds * 1e6

        def quick():
            return boards.refresh(conn, ts.state, CFG, REPO, now=now)

        def advance_proto():
            """Il minimo che `advance` deve leggere a ogni hook (decisioni 6 e 8): le chiavi `slice_plan:` e
            `slice_of:`; per un piano non `complete` le voci della coda; per ogni chiave con `close_sent` falso la fase
            del lavoro e l'evento `merge_detected`."""
            rows = conn.execute("SELECT key, value FROM meta WHERE substr(key, 1, 6) = 'slice_' ORDER BY key").fetchall()
            for row in rows:
                data = json.loads(row["value"])
                wid = int(row["key"].partition(":")[2])
                if row["key"].startswith("slice_plan:") and not data.get("complete"):
                    for k in range(1, data["n"] + 1):
                        key = ghqueue.item_key("issue", data["repo_key"], data["mother"], {"slot": f"fetta {k}"})
                        if str(k) not in data["issues"]:
                            ghqueue.peek(conn, key)
                        elif k not in data["linked"]:
                            ghqueue.peek(conn, ghqueue.item_key("sub_issue", data["repo_key"], data["mother"],
                                                                {"parent": data["mother"], "child": data["issues"][str(k)]}))
                if not data.get("close_sent"):
                    w = conn.execute("SELECT phase, repo_key FROM work_items WHERE id = ?", (wid,)).fetchone()
                    if w is not None and w["phase"] == "closed":
                        conn.execute("SELECT 1 FROM events WHERE work = ? AND type = 'merge_detected' LIMIT 1",
                                     (wid,)).fetchone()

        def plan(complete, issues):
            return {"v": 1, "repo_key": REPO, "mother": 7, "spec": "docs/superpowers/specs/x.md", "n": 3,
                    "deps": {"1": [], "2": [1], "3": [1, 2]}, "fallback": [], "issues": issues, "failed": [],
                    "linked": [], "blocked": [], "cards": [], "close_sent": False, "complete": complete}

        base = count(quick)
        print(f"uscita rapida oggi: {len(base)} istruzioni SQL, {timed(quick):.0f} µs")
        for sql in base:
            print("   ", " ".join(sql.split())[:110])
        cases = (("zero piani", None), ("un piano complete (madre aperta)", plan(True, {"1": 11, "2": 12, "3": 13})),
                 ("un piano aperto, 3 fette senza numero", plan(False, {})),
                 ("un piano aperto, 3 numeri noti e nessun collegamento", plan(False, {"1": 11, "2": 12, "3": 13})))
        for label, value in cases:
            conn.execute("DELETE FROM meta WHERE substr(key, 1, 6) = 'slice_'")
            if value is not None:
                conn.execute("INSERT INTO meta (key, value) VALUES (?, ?)", (f"slice_plan:{work}", json.dumps(value)))
            conn.commit()
            extra = count(advance_proto)
            print(f"{label}: +{len(extra)} istruzioni SQL, +{timed(advance_proto):.0f} µs")
        # con 200 chiavi di altri prefissi in `meta` (board_seen, gh_prep, …): la scansione per prefisso
        conn.execute("DELETE FROM meta WHERE substr(key, 1, 6) = 'slice_'")
        for i in range(200):
            conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, '{}')", (f"gh_prep:finta-{i}",))
        conn.commit()
        print(f"zero piani, 200 chiavi d'altro in meta: +{len(count(advance_proto))} istruzioni SQL, "
              f"+{timed(advance_proto):.0f} µs")
        conn.close()
finally:
    shutil.rmtree(conf, ignore_errors=True)
    ts.cleanup()
