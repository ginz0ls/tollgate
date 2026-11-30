"""Sonda finale 2: (a) dopo un `board sync` fallito senza stato HTTP su una creazione, `kick` (l'hook dopo il comando)
avvierebbe subito lo svuotatore; (b) le chiamate del client `agent` non fissano l'host e tengono GH_HOST/GH_DEBUG."""
import os
import sys
import unittest
from datetime import timedelta
from unittest import mock

from tests.test_ghdrain import DrainCase
from tollgate_core import ghdrain, ghcli


class Sonda(DrainCase):
    def test_kick_right_after_failed_sync(self):
        self.update(api_500_after={"POST repos/prova/flow/issues": 1}, list_lag=True)
        self.queue("issue", {"title": "T", "body": "B", "slot": "s1"})
        at = self.t0 + timedelta(hours=1)
        self.drain(at, force=True)
        os.environ[ghdrain.KICK_ENV] = "1"
        spawned = []
        with mock.patch.object(ghdrain, "_spawn", lambda argv: spawned.append(argv[-2:])):
            started = ghdrain.kick(self.conn, self.state, now=at + timedelta(seconds=2))
        print("kick 2 s dopo il sync fallito:", started, spawned, file=sys.stderr)

    def test_agent_calls_keep_host_env(self):
        seen = []
        real = ghcli.subprocess.run

        def spy(argv, **kw):
            env = kw.get("env") or {}
            seen.append(("--hostname" in argv, "GH_HOST" in env, "GH_DEBUG" in env, "GH_TOKEN" in env))
            return real(argv, **kw)
        os.environ["GH_HOST"] = "altro.example.invalid"
        os.environ["GH_DEBUG"] = "api"
        self.addCleanup(os.environ.pop, "GH_HOST", None)
        self.addCleanup(os.environ.pop, "GH_DEBUG", None)
        self.queue("assignee", {"issue": 7, "on": "yes"})
        with mock.patch.object(ghcli.subprocess, "run", spy):
            r = self.drain(self.t0 + timedelta(hours=1))
        print("esito:", r.done, "chiamate (hostname fissato, GH_HOST, GH_DEBUG, GH_TOKEN nell'ambiente):", seen,
              file=sys.stderr)


if __name__ == "__main__":
    unittest.main()
