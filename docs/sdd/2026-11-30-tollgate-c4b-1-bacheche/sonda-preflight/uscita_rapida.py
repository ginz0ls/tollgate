"""Sonda pre-flight (decisione 12): quanto costa, per hook, l'uscita rapida di `boards.refresh` simulata con le
letture che il piano elenca: `lstat` del token di test (`boardtoken.status`), `git remote get-url origin` (solo per un
hook senza lavoro), tre letture (`meta` board_foreign, ultimo `seq` non `sync`, `meta` board_seen).
Uso: python3 -B uscita_rapida.py <radice della copia>. Solo stato e token temporanei (prefisso tollgate)."""
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

root = Path(sys.argv[1])
assert str(root).startswith("/tmp/tollgate-preflight-"), "solo sulla copia"
sys.path.insert(0, str(root / "bin"))
sys.path.insert(0, str(root))
from tests.helpers import TempState  # noqa: E402
from tollgate_core import boardtoken, clock, db, git, paths  # noqa: E402
from tollgate_core.events import record_event  # noqa: E402

ts = TempState()
conf = Path(tempfile.mkdtemp(prefix="tollgate-token-"))
repo = Path(tempfile.mkdtemp(prefix="tollgate-repo-"))
try:
    token = conf / boardtoken.TOKEN_NAME
    token.write_text("PROVA-123\n")
    os.chmod(token, 0o600)
    os.chmod(conf, 0o700)
    os.environ[boardtoken.TOKEN_ENV] = str(token)
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "remote", "add", "origin", "https://github.com/prova/flow.git"], check=True)
    conn = db.open_db(ts.state)
    now = clock.now()
    for size, tail_sync in ((2000, 0), (20000, 0), (20000, 500)):
        have = conn.execute("SELECT count(*) FROM events").fetchone()[0]
        with db.tx(conn):
            for i in range(size - have):
                record_event(conn, "commit", {"sha": "a" * 40}, now=now)
            for i in range(tail_sync):
                record_event(conn, "sync", {"item": i, "kind": "field_value", "outcome": "done", "attempts": 0,
                                            "error_class": None}, now=now)
        conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('board_seen:github.com/prova/flow', '{\"seq\": 1}')")

        def reads():
            assert boardtoken.status(ts.state)[0] == "present"
            conn.execute("SELECT value FROM meta WHERE key = ?", ("board_foreign:github.com/prova/flow",)).fetchone()
            conn.execute("SELECT seq FROM events WHERE type <> 'sync' ORDER BY seq DESC LIMIT 1").fetchone()
            conn.execute("SELECT value FROM meta WHERE key = ?", ("board_seen:github.com/prova/flow",)).fetchone()

        def with_git():
            assert paths.repo_key(git.origin_url(repo)) == "github.com/prova/flow"
            reads()

        for name, fn, n in (("lstat + tre letture", reads, 300), ("git origin + lstat + tre letture", with_git, 60)):
            times = []
            for _ in range(n):
                t = time.perf_counter()
                fn()
                times.append((time.perf_counter() - t) * 1000)
            print(f"eventi={size} sync in coda={tail_sync}: {name}: mediana {statistics.median(times):.3f} ms, "
                  f"massimo {max(times):.3f} ms")
    t = time.perf_counter()
    conn.close()
finally:
    for d in (ts.dir, conf, repo):
        shutil.rmtree(d, ignore_errors=True)
