"""Sonde della revisione finale di C4b-1 (sola lettura: girano su una copia `git archive HEAD`).
S1: un hook di un subagente della stessa sessione dopo un veto degli effetti del coordinatore.
S2: `ghdrain.log_error` con un messaggio che `utf-8` non scrive.
S3: l'attesa per un effetto di un lavoro senza scheda (piccolo) tiene `effect_wait`."""
import json
import unittest
from datetime import timedelta
from unittest import mock

from tests.hookkit import sample
from tests.test_boards import REPO, BoardsCase, card, meta
from tollgate_core import boards, clock, ghdrain


class Sonda(BoardsCase):
    def pre_bash(self, lab, command, **kw):
        return sample("PreToolUse-Bash", session_id=lab.session, cwd=str(lab.wt),
                      tool_input={"command": command, "description": "x"}, **kw)

    def post_bash(self, lab, command="ls", **kw):
        return sample("PostToolUse-Bash", session_id=lab.session, cwd=str(lab.wt),
                      tool_input={"command": command, "description": "x"},
                      tool_response={"stdout": "", "stderr": "", "interrupted": False}, **kw)

    def test_s1_subagent_hook_ends_effect_wait(self):
        lab = self.lab()
        self.kicked()
        r = self.hook(lab, self.pre_bash(lab, "ssh a"))
        self.assertEqual(r.exit, 2)
        self.assertEqual(card(lab.conn)["Status"], {"option": "Aspetta te"})
        # il coordinatore è fermo; un subagente della stessa sessione finisce un suo comando
        self.hook(lab, self.post_bash(lab, "ls", agent_id="sub-1", agent_type="general-purpose"))
        print("S1 Status dopo l'hook del subagente:", card(lab.conn)["Status"],
              "effect_wait:", meta(lab.conn, boards.SEEN_PREFIX + REPO)["effect_wait"])

    def test_s2_log_error_surrogate(self):
        lab = self.lab()
        try:
            ghdrain.log_error(lab.ts.state, ValueError("percorso \udcff"), None, clock.now())
            print("S2 log_error: nessuna eccezione")
        except Exception as e:      # noqa: BLE001
            print("S2 log_error solleva:", type(e).__name__)
        with mock.patch.object(boards, "refresh", side_effect=ValueError("percorso \udcff")):
            r = self.hook(lab, self.post_bash(lab))
        print("S2 esito dell'hook non di controllo:", r.exit, repr(r.stdout[:80]), repr(r.stderr[:160]))

    def test_s3_small_work_effect_wait(self):
        lab = self.lab(size="small")
        self.kicked()
        r = self.hook(lab, self.pre_bash(lab, "ssh a"))
        self.assertEqual(r.exit, 2)
        print("S3 scheda del lavoro piccolo:", card(lab.conn), "board_seen:", meta(lab.conn, boards.SEEN_PREFIX + REPO))
        calls = self.spy()
        res = boards.refresh(lab.conn, lab.ts.state, __import__("tests.test_boards").test_boards.CFG, REPO, now=lab.now)
        print("S3 giro senza eventi nuovi:", res)


if __name__ == "__main__":
    unittest.main()
