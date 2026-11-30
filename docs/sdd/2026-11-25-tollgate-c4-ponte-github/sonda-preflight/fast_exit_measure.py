"""Misura dell'uscita rapida del wrapper per un Read (Task 2, decisione 10), sulla copia.
Uso: python3 -B fast_exit_measure.py <copia git archive> <cartella temporanea di lavoro>"""
import json
import os
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
copy, work = Path(sys.argv[1]), Path(sys.argv[2])
sys.path[:0] = [str(copy), str(copy / "bin")]
sys.dont_write_bytecode = True
from tests.helpers import make_origin_repo  # noqa: E402

N = 60
TOML = 'schema_version = 1\n[gate]\nmode = "protected"\n'
FAKE = "#!/usr/bin/env python3\nimport sys\nsys.stdin.read()\nopen(sys.argv[0] + '.ran', 'a').write('x')\n"
home, state = work / "home", work / "state"
home.mkdir(parents=True)
state.mkdir()
(state / ".tollgate-test").write_text("")
os.environ.update(HOME=str(home), GIT_CONFIG_GLOBAL="/dev/null")
repo, _, _ = make_origin_repo(work / "r", {"a.txt": "a\n"}, TOML)
plain = work / "plain"
plain.mkdir()
snippet = (HERE / "fast_exit_snippet.sh").read_text()
orig = (copy / "hooks" / "run").read_text()
anchor_early = "# Le letture (PostToolUse di Read"
anchor_late = "# 4. Python >= 3.11."
assert anchor_early in orig and anchor_late in orig


def plugin(name, text, fake=True):
    p = work / name
    (p / "hooks").mkdir(parents=True)
    (p / "hooks" / "run").write_text(text)
    (p / "hooks" / "run").chmod(0o755)
    if fake:
        (p / "bin").mkdir()
        (p / "bin" / "tollgate").write_text(FAKE)
        (p / "bin" / "tollgate").chmod(0o755)
    return p


P_ORIG = plugin("orig", orig)
P_EARLY = plugin("early", orig.replace(anchor_early, snippet + "\n" + anchor_early, 1))
P_LATE = plugin("late", orig.replace(anchor_late, snippet + "\n" + anchor_late, 1))
env = dict(os.environ, HOME=str(home), TOLLGATE_STATE=str(state))


def payload(event, tool, tool_input, cwd):
    return json.dumps({"session_id": "s1", "transcript_path": str(home / "t.jsonl"),
                       "cwd": str(cwd), "permission_mode": "default", "hook_event_name": event,
                       "tool_name": tool, "tool_input": tool_input})


def measure(label, runner, event, tool, tool_input, cwd=repo, expect_python=False):
    ran = Path(str(runner) + ".ran") if not str(runner).endswith("run") else None
    marker = runner.parent.parent / "bin" / "tollgate.ran"
    if marker.exists():
        marker.unlink()
    data = payload(event, tool, tool_input, cwd)
    times, rcs = [], set()
    for _ in range(N):
        t0 = time.perf_counter()
        r = subprocess.run([str(runner), event], input=data, capture_output=True, text=True,
                           env=env, cwd=str(cwd))
        times.append((time.perf_counter() - t0) * 1000)
        rcs.add(r.returncode)
    times.sort()
    py = marker.exists()
    flag = "" if py == expect_python else "  <-- INATTESO"
    print(f"{label:<74} mediana {statistics.median(times):6.1f} ms  p90 {times[int(N * .9)]:6.1f} ms"
          f"  min {times[0]:6.1f}  uscite {sorted(rcs)}  python={'sì' if py else 'no'}{flag}")


run = lambda p: p / "hooks" / "run"
f = str(repo / "a.txt")
tok = str(home / ".config" / "tollgate" / "board-token")
print(f"N={N} per riga; tempo dell'intero processo del wrapper, visto da subprocess.run")
measure("A  oggi: PostToolUse Read, sessione principale (uscita rapida esistente)", run(P_ORIG), "PostToolUse", "Read", {"file_path": f})
measure("B  oggi: PreToolUse Bash, repo attivo, Python finto minimo", run(P_ORIG), "PreToolUse", "Bash", {"command": "ls"}, expect_python=True)
measure("C  prototipo in testa: PreToolUse Read di un file qualunque", run(P_EARLY), "PreToolUse", "Read", {"file_path": f})
measure("C2 prototipo in testa: PreToolUse Grep senza path", run(P_EARLY), "PreToolUse", "Grep", {"pattern": "x"})
measure("C3 prototipo in testa: PreToolUse Read, cartella non attiva", run(P_EARLY), "PreToolUse", "Read", {"file_path": str(plain / "x")}, cwd=plain)
measure("D  prototipo dopo il passo 3 (repo attivo): PreToolUse Read qualunque", run(P_LATE), "PreToolUse", "Read", {"file_path": f})
measure("E  prototipo in testa: Read che nomina il file del token (va a Python)", run(P_EARLY), "PreToolUse", "Read", {"file_path": tok}, expect_python=True)
for label, ti, tool, exp in (
        ("E2 /./ nel percorso", {"file_path": str(home / ".config" / "." / "tollgate") .replace("/.config/tollgate", "/.config/./tollgate") + "/board-token"}, "Read", True),
        ("E3 // nel percorso", {"file_path": str(home) + "/.config//tollgate/x"}, "Read", True),
        ("E4 Grep con path relativo `tollgate` da ~/.config", None, "Grep", True),
        ("E5 Grep su $HOME (limite dichiarato)", {"pattern": "x", "path": str(home)}, "Grep", False),
        ("E6 Grep su ~/.config/git/../tollgate (limite dichiarato)", {"pattern": "x", "path": str(home) + "/.config/git/../tollgate"}, "Grep", False),
        ("E7 Grep su un link alla cartella del token (Python negherebbe)", {"pattern": "x", "path": str(work / "lnk")}, "Grep", False),
        ("E8 Grep: pattern che contiene \"path\": \"…board-token\"", {"pattern": '"path": "/x/board-token"'}, "Grep", False)):
    cwd = repo
    if ti is None:
        (home / ".config").mkdir(exist_ok=True)
        cwd, ti = home / ".config", {"pattern": "x", "path": "tollgate"}
    global_n, N = N, 5
    measure(label, run(P_EARLY), "PreToolUse", tool, ti, cwd=cwd, expect_python=exp)
    N = global_n
