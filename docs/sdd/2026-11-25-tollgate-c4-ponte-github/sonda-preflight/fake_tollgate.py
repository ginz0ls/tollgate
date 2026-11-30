#!/usr/bin/env python3
"""Finto bin/tollgate dello scan pre-flight di C4a: risponde al hook e poi avvia un nipote
staccato con il doppio fork della decisione 17. PF_MODE: full (0-2 su /dev/null, descrittori
da 3 in su chiusi), noclose (controllo: nessuna chiusura), none (nessun nipote)."""
import os
import sys

sys.stdin.read()
mode = os.environ.get("PF_MODE", "full")
print("OUT")
sys.stdout.flush()


def spawn(argv):
    pid = os.fork()
    if pid:
        os.waitpid(pid, 0)          # il primo figlio esce subito: nessuno zombie
        return
    try:
        os.setsid()
        if os.fork():
            os._exit(0)
        if mode == "full":
            devnull = os.open(os.devnull, os.O_RDWR)
            for fd in (0, 1, 2):
                os.dup2(devnull, fd)
            os.closerange(3, 65536)
        os.execv(argv[0], argv)
    finally:
        os._exit(127)


if mode != "none":
    spawn([sys.executable, "-B", os.environ["PF_GRANDCHILD"], os.environ["PF_PIDFILE"],
           os.environ["PF_SENTINEL"], os.environ.get("PF_NAP", "8")])
sys.exit(0)
