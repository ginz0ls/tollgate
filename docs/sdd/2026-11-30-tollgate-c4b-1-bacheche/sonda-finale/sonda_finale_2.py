"""S4: il veto degli effetti nasce in un subagente, che si ferma e torna al coordinatore (`SubagentStop`)."""
import unittest

from tests.hookkit import sample
from tests.test_boards import REPO, BoardsCase, card, meta
from tollgate_core import boards


class Sonda(BoardsCase):
    def test_s4_veto_in_subagent_then_stop(self):
        lab = self.lab()
        self.kicked()
        r = self.hook(lab, sample("PreToolUse-Bash", session_id=lab.session, cwd=str(lab.wt), agent_id="sub-1",
                                  agent_type="general-purpose",
                                  tool_input={"command": "ssh a", "description": "x"}))
        print("S4 veto:", r.exit, card(lab.conn)["Status"])
        try:
            stop = sample("SubagentStop-none", session_id=lab.session, cwd=str(lab.wt), agent_id="sub-1",
                          agent_type="general-purpose")
        except Exception as e:      # noqa: BLE001
            print("S4 nessun campione SubagentStop:", type(e).__name__, e)
            return
        r = self.hook(lab, stop)
        print("S4 dopo SubagentStop:", r.exit, card(lab.conn)["Status"], card(lab.conn)["A chi tocca"],
              meta(lab.conn, boards.SEEN_PREFIX + REPO))


if __name__ == "__main__":
    unittest.main()
