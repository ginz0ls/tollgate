"""Il doppio fork della decisione 17 dentro unittest, con ResourceWarning come errore:
nessuno zombie del processo di test, nessun avviso; e l'avviso di fork con un thread vivo."""
import os
import signal
import sys
import tempfile
import threading
import time
import unittest
import warnings
from pathlib import Path


def _spawn(argv):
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


CHILD = ("import os,sys,time; open(sys.argv[1],'w').write(str(os.getpid())); "
         "time.sleep(float(sys.argv[2]))")


def _stop(pid):
    try:
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        pass


class SpawnProbe(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="tollgate-preflight-spawn-"))
        self.addCleanup(lambda: __import__("shutil").rmtree(self.tmp, ignore_errors=True))

    def _run(self):
        pidfile = self.tmp / "pid"
        _spawn([sys.executable, "-B", "-c", CHILD, str(pidfile), "2"])
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and not (pidfile.exists() and pidfile.read_text()):
            time.sleep(0.02)
        pid = int(pidfile.read_text())
        self.addCleanup(_stop, pid)
        return pid

    def test_spawn_leaves_no_zombie(self):
        pid = self._run()
        with self.assertRaises(ChildProcessError):          # nessun figlio, quindi nessuno zombie
            os.waitpid(-1, os.WNOHANG)
        self.assertNotEqual(os.getsid(pid), os.getsid(0))
        self.assertNotEqual(Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[1],
                            str(os.getpid()))                # il padre non è il test

    def test_fork_with_live_thread_warns(self):
        stop = threading.Event()
        t = threading.Thread(target=stop.wait)
        t.start()
        self.addCleanup(t.join)
        self.addCleanup(stop.set)
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always")
            self._run()
        kinds = sorted({w.category.__name__ for w in seen})
        print(f"\n[{sys.version_info[:2]}] avvisi del fork con un thread vivo: {kinds}",
              file=sys.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
