#!/usr/bin/env python3
"""Finto bin/tollgate dello scan pre-flight di C4b-2 (decisione 23 del piano, regole N2 e K1).

`hook <evento>`: legge l'input, risponde come un hook senza esito e avvia staccato (doppio fork di C4a, come
`ghdrain._spawn`) sé stesso con `board notify-wait`.
`board notify-wait`: prende `board-notify.lock` con un `flock` non bloccante; se è preso riprova 5 volte ogni 0,2 s
e poi esce con 0 (N2); se lo prende scrive il PID nel lucchetto, resta vivo a passi corti (PF_POLL) per PF_NAP
secondi, poi scrive la sentinella. A ogni uscita scrive l'ora in `board-notify.exit` e una riga nel registro."""
import fcntl
import os
import sys
import time

STATE = os.environ["TOLLGATE_STATE"]
LOG = os.environ["PF_LOG"]


def log(text):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.time():.3f} pid={os.getpid()} {text}\n")


def spawn(argv):
    pid = os.fork()
    if pid:
        os.waitpid(pid, 0)
        return
    try:
        os.setsid()
        if os.fork():
            os._exit(0)
        devnull = os.open(os.devnull, os.O_RDWR)
        for fd in (0, 1, 2):
            os.dup2(devnull, fd)
        os.closerange(3, 65536)
        os.execv(argv[0], argv)
    finally:
        os._exit(127)


def notify_wait():
    t0 = time.monotonic()
    fd = os.open(os.path.join(STATE, "board-notify.lock"), os.O_RDWR | os.O_CREAT | os.O_CLOEXEC, 0o600)
    got = False
    for attempt in range(6):                    # una prova più 5 riprove, 0,2 s l'una: al più circa 1 s
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            got = True
            break
        except BlockingIOError:
            if attempt < 5:
                time.sleep(0.2)
    if not got:
        os.close(fd)
        with open(os.path.join(STATE, "board-notify.exit"), "w") as f:
            f.write(f"{time.time():.3f}\n")
        log(f"lucchetto preso da un altro: esco con 0 dopo {time.monotonic() - t0:.3f} s")
        sys.exit(0)
    os.ftruncate(fd, 0)
    os.write(fd, f"{os.getpid()}\n".encode())
    with open(os.environ["PF_PIDFILE"], "w") as f:
        f.write(f"{os.getpid()} sid={os.getsid(0)} pgid={os.getpgid(0)} ppid={os.getppid()} "
                f"fds={sorted(int(x) for x in os.listdir('/proc/self/fd'))}\n")
    log("lucchetto preso: resto vivo")
    nap, poll = float(os.environ.get("PF_NAP", "8")), float(os.environ.get("PF_POLL", "0.2"))
    end = time.monotonic() + nap
    while time.monotonic() < end:
        time.sleep(min(poll, max(0.0, end - time.monotonic())))
    with open(os.environ["PF_SENTINEL"], "w") as f:
        f.write(f"{time.time():.3f} ppid={os.getppid()}\n")
    os.ftruncate(fd, 0)
    os.close(fd)
    with open(os.path.join(STATE, "board-notify.exit"), "w") as f:
        f.write(f"{time.time():.3f}\n")
    log("sentinella scritta, lucchetto lasciato")


if sys.argv[1:3] == ["board", "notify-wait"]:
    notify_wait()
elif sys.argv[1:2] == ["hook"]:
    sys.stdin.read()
    with open(os.path.join(STATE, "board-notify.stamp"), "w") as f:      # K1: l'avvio lo scrive chi avvia, prima
        f.write(f"{time.time():.3f}\n")
    spawn([sys.executable, "-B", os.path.abspath(__file__), "board", "notify-wait"])
sys.exit(0)
