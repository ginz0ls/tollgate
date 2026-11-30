"""Prova a secco, senza rete, del figlio staccato (decisione 17 del piano C4a).
Uso: python3 -B detached_probe.py <copia git archive> <cartella temporanea di lavoro>
Lancia hooks/run SessionStart della copia su un repo attivo di prova, con HOME e TOLLGATE_STATE
temporanei e un bin/tollgate finto (fake_tollgate.py). Ferma ogni nipote per PID."""
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
copy, work = Path(sys.argv[1]), Path(sys.argv[2])
sys.path[:0] = [str(copy), str(copy / "bin")]
sys.dont_write_bytecode = True
from tests.helpers import make_origin_repo  # noqa: E402

TOML = 'schema_version = 1\n[gate]\nmode = "protected"\n[hooks]\ntimeout_s = 1\n'
NAP = 8.0


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    stat = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    return stat[0] != "Z"


def one(name, mode, event="SessionStart"):
    base = work / name
    plugin = base / "plugin"
    (plugin / "hooks").mkdir(parents=True)
    (plugin / "bin").mkdir()
    shutil.copy(copy / "hooks" / "run", plugin / "hooks" / "run")
    shutil.copy(HERE / "fake_tollgate.py", plugin / "bin" / "tollgate")
    (plugin / "bin" / "tollgate").chmod(0o755)
    home, state = base / "home", base / "state"
    home.mkdir()
    state.mkdir()
    (state / ".tollgate-test").write_text("")
    os.environ["HOME"] = str(home)
    os.environ["GIT_CONFIG_GLOBAL"] = "/dev/null"
    repo, _, _ = make_origin_repo(base / "r", {"a.txt": "a\n"}, TOML)
    pidfile, sentinel = base / "nipote.pid", base / "sentinella"
    env = dict(os.environ, HOME=str(home), TOLLGATE_STATE=str(state), PF_MODE=mode,
               PF_GRANDCHILD=str(HERE / "grandchild.py"), PF_PIDFILE=str(pidfile),
               PF_SENTINEL=str(sentinel), PF_NAP=str(NAP), GIT_CONFIG_GLOBAL="/dev/null")
    for k in ("GH_TOKEN", "GITHUB_TOKEN"):
        env.pop(k, None)
    payload = {"hook_event_name": event, "session_id": "s1", "cwd": str(repo)}
    out = [f"== {name} (PF_MODE={mode}, evento {event}, nipote dorme {NAP} s, "
           f"cane da guardia a 1+2 s)"]
    pid = None
    try:
        t0 = time.monotonic()
        # capture_output: stdout e stderr del wrapper sono pipe, come con Claude Code. Se il
        # nipote ne tenesse una aperta, communicate() tornerebbe solo alla sua fine.
        r = subprocess.run([str(plugin / "hooks" / "run"), event], input=json.dumps(payload),
                           capture_output=True, text=True, env=env, cwd=str(repo), timeout=60)
        dt = time.monotonic() - t0
        out.append(f"wrapper: uscita {r.returncode} dopo {dt:.3f} s; stdout={r.stdout!r} "
                   f"stderr={r.stderr.strip()!r}")
        deadline = time.monotonic() + 5
        while not pidfile.exists() or not pidfile.read_text().strip():
            if time.monotonic() > deadline:
                break
            time.sleep(0.05)
        if not pidfile.exists():
            out.append("nipote: MAI PARTITO (nessun file del PID)")
            return out, False
        line = pidfile.read_text().strip()
        pid = int(line.split()[0])
        out.append(f"nipote: pid sid ppid fds = {line} (sid del driver {os.getsid(0)})")
        out.append(f"t={time.monotonic() - t0:.2f} s: nipote vivo={alive(pid)}, "
                   f"sentinella={sentinel.exists()}")
        time.sleep(max(0.0, 4.0 - (time.monotonic() - t0)))      # oltre il cane da guardia (3 s)
        a4 = alive(pid)
        out.append(f"t={time.monotonic() - t0:.2f} s (oltre il cane da guardia): nipote "
                   f"vivo={a4}, sentinella={sentinel.exists()}")
        try:
            os.waitpid(-1, os.WNOHANG)
            kids = "il driver ha ancora figli"
        except ChildProcessError:
            kids = "il driver non ha figli (nessuno zombie suo)"
        out.append(kids)
        deadline = t0 + NAP + 6
        while not sentinel.exists() and time.monotonic() < deadline:
            time.sleep(0.1)
        ts = time.monotonic() - t0
        out.append(f"t={ts:.2f} s: sentinella={sentinel.exists()}"
                   + (f" ({sentinel.read_text().strip()})" if sentinel.exists() else ""))
        time.sleep(0.3)
        out.append(f"dopo la sentinella: nipote vivo={alive(pid)}")
        ok = r.returncode == 0 and dt < 5 and a4 and sentinel.exists()
        out.append(f"ESITO {name}: {'OK' if ok else 'KO'}")
        return out, ok
    finally:
        if pid is not None and alive(pid):
            os.kill(pid, signal.SIGTERM)                      # per PID, mai per nome
            out.append(f"nipote {pid} fermato per PID")


results = []
for name, mode in (("a-full", "full"), ("b-noclose", "noclose")):
    lines, ok = one(name, mode)
    results.append(ok)
    print("\n".join(lines))
print("TOTALE:", "OK" if all(results) else "KO")
