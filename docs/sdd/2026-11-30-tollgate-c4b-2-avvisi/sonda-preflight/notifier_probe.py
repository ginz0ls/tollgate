"""Prova a secco, senza rete, del notificatore (decisione 23 del piano C4b: N2, K1), sul modello della prova del
figlio staccato di C4a.
Uso: python3 -B notifier_probe.py <copia git archive> <cartella temporanea di lavoro>
Lancia `hooks/run PreToolUse` della copia su un repo attivo di prova, con HOME e TOLLGATE_STATE temporanei e un
bin/tollgate finto (fake_tollgate_notify.py). Ferma il notificatore per gruppo di processi (il suo PID e il suo
gruppo letti dal file del PID), mai per nome."""
import fcntl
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
    return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] != "Z"


def lock_free(path):
    if not path.exists():
        return "assente (mai creato)"
    fd = os.open(path, os.O_RDWR)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return "libero"
    except BlockingIOError:
        return "PRESO"
    finally:
        os.close(fd)


def main():
    base = work / "n"
    plugin = base / "plugin"
    (plugin / "hooks").mkdir(parents=True)
    (plugin / "bin").mkdir()
    shutil.copy(copy / "hooks" / "run", plugin / "hooks" / "run")
    shutil.copy(HERE / "fake_tollgate_notify.py", plugin / "bin" / "tollgate")
    (plugin / "bin" / "tollgate").chmod(0o755)
    home, state = base / "home", base / "state"
    home.mkdir()
    state.mkdir()
    (state / ".tollgate-test").write_text("")
    os.environ["HOME"] = str(home)
    os.environ["GIT_CONFIG_GLOBAL"] = "/dev/null"
    repo, _, _ = make_origin_repo(base / "r", {"a.txt": "a\n"}, TOML)
    pidfile, sentinel, log = base / "notificatore.pid", base / "sentinella", base / "registro"
    env = dict(os.environ, HOME=str(home), TOLLGATE_STATE=str(state), PF_PIDFILE=str(pidfile),
               PF_SENTINEL=str(sentinel), PF_LOG=str(log), PF_NAP=str(NAP), PF_POLL="0.2",
               GIT_CONFIG_GLOBAL="/dev/null")
    for k in ("GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN"):
        env.pop(k, None)
    payload = json.dumps({"hook_event_name": "PreToolUse", "session_id": "s1", "cwd": str(repo),
                          "tool_name": "Bash", "tool_input": {"command": "ls"}})
    out = [f"== notificatore finto: resta vivo {NAP} s a passi di 0,2 s; cane da guardia del wrapper a 1+2 s"]
    pid = pgid = None
    ok = True
    try:
        t0 = time.monotonic()
        r = subprocess.run([str(plugin / "hooks" / "run"), "PreToolUse"], input=payload, capture_output=True,
                           text=True, env=env, cwd=str(repo), timeout=60)
        dt = time.monotonic() - t0
        out.append(f"1° hook: wrapper uscita {r.returncode} dopo {dt:.3f} s; stdout={r.stdout!r} "
                   f"stderr={r.stderr.strip()!r}")
        ok = ok and r.returncode == 0 and dt < 5
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and not (pidfile.exists() and pidfile.read_text().strip()):
            time.sleep(0.05)
        if not pidfile.exists():
            out.append("notificatore: MAI PARTITO")
            return out, False
        line = pidfile.read_text().strip()
        pid = int(line.split()[0])
        pgid = os.getpgid(pid)
        out.append(f"notificatore: pid sid pgid ppid fds = {line} (sid del driver {os.getsid(0)}, "
                   f"pgid del driver {os.getpgid(0)})")
        ok = ok and pgid != os.getpgid(0)
        out.append(f"PID nel file del lucchetto: "
                   f"{(state / 'board-notify.lock').read_text().strip() == str(pid)}")
        out.append(f"board-notify.stamp scritto prima dell'avvio: {(state / 'board-notify.stamp').exists()}")
        # secondo avvio, con il primo ancora vivo: N2
        t1 = time.monotonic()
        r2 = subprocess.run([str(plugin / "hooks" / "run"), "PreToolUse"], input=payload, capture_output=True,
                            text=True, env=env, cwd=str(repo), timeout=60)
        d2 = time.monotonic() - t1
        out.append(f"2° hook (notificatore vivo): wrapper uscita {r2.returncode} dopo {d2:.3f} s")
        ok = ok and r2.returncode == 0 and d2 < 5
        deadline = time.monotonic() + 4
        second = ""
        while time.monotonic() < deadline:
            lines = [l for l in log.read_text().splitlines() if "lucchetto preso da un altro" in l]
            if lines:
                second = lines[-1].split(" ", 2)[2]
                break
            time.sleep(0.05)
        out.append(f"2° notificatore: {second or 'NESSUNA RIGA (KO)'}")
        ok = ok and bool(second)
        out.append(f"board-notify.exit scritto dal secondo: {(state / 'board-notify.exit').exists()}")
        out.append(f"lucchetto dello svuotatore (board-drain.lock): {lock_free(state / 'board-drain.lock')}")
        out.append(f"lucchetto del notificatore visto da fuori: {lock_free(state / 'board-notify.lock')}")
        ok = ok and lock_free(state / "board-notify.lock") == "PRESO"
        time.sleep(max(0.0, 4.0 - (time.monotonic() - t0)))
        a4 = alive(pid)
        out.append(f"t={time.monotonic() - t0:.2f} s (oltre il cane da guardia di 3 s): notificatore vivo={a4}, "
                   f"sentinella={sentinel.exists()}")
        ok = ok and a4
        try:
            os.waitpid(-1, os.WNOHANG)
            out.append("il driver ha ancora figli")
        except ChildProcessError:
            out.append("il driver non ha figli (nessuno zombie suo)")
        # fermata per gruppo di processi, prima della sentinella
        os.killpg(pgid, signal.SIGTERM)
        deadline = time.monotonic() + 3
        while alive(pid) and time.monotonic() < deadline:
            time.sleep(0.05)
        dead = not alive(pid)
        out.append(f"fermato per gruppo di processi (pgid {pgid}) a t={time.monotonic() - t0:.2f} s: "
                   f"vivo={not dead}, sentinella={sentinel.exists()}")
        out.append(f"dopo la fermata il lucchetto del notificatore è: {lock_free(state / 'board-notify.lock')}")
        ok = ok and dead and not sentinel.exists()
        pid = None
        out.append("registro del finto:")
        out += ["  " + l.split(" ", 1)[1] for l in log.read_text().splitlines()]
        return out, ok
    finally:
        if pid is not None and alive(pid):
            os.killpg(os.getpgid(pid), signal.SIGTERM)
            out.append(f"notificatore {pid} fermato per gruppo nel finally")


lines, ok = main()
print("\n".join(lines))
print("ESITO:", "OK" if ok else "KO")
sys.exit(0 if ok else 1)
