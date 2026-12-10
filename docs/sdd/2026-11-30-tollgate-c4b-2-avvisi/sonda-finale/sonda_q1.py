"""Sonda Q1 e comandi in parallelo (revisione finale C4b-2): solo sulla copia, stato temporaneo."""
import json
import sys
import unittest
from datetime import timedelta

from tests.test_boards import HookTest, card, meta, EFFECTS_TOML, REPO
from tollgate_core import boards


class Q1(HookTest):
    def test_task_notification_closes_wait(self):
        lab = self.lab(toml=EFFECTS_TOML)
        self.kicked()
        r = self.hook(lab, self.pre_bash(lab, "ssh a"))
        print("Q1 veto uscita:", r.exit, "colonna:", card(lab.conn)["Status"]["option"], file=sys.stderr)
        payload = {"hook_event_name": "UserPromptSubmit", "session_id": lab.session, "cwd": str(lab.wt),
                   "prompt": "<task-notification><task-id>x</task-id></task-notification>"}
        r = self.hook(lab, payload)
        print("Q1 dopo <task-notification>: uscita", r.exit, "colonna:", card(lab.conn)["Status"]["option"],
              "effect_wait:", meta(lab.conn, boards.SEEN_PREFIX + REPO)["effect_wait"], file=sys.stderr)

    def test_parallel_call_closes_wait(self):
        lab = self.lab(toml=EFFECTS_TOML)
        self.kicked()
        t = lab.now + timedelta(seconds=1)
        r = self.hook(lab, self.pre_bash(lab, "ssh a"), now=t)
        # un altro strumento dello stesso messaggio: il suo PostToolUse arriva 50 ms dopo
        self.hook(lab, self.post_bash(lab, "ls"), now=t + timedelta(milliseconds=50))
        print("PARALLELO: colonna dopo il PostToolUse dell'altro comando:", card(lab.conn)["Status"]["option"],
              file=sys.stderr)


if __name__ == "__main__":
    unittest.main(argv=["x", "Q1"], verbosity=1)
