"""Sonde della revisione finale di C4b-2 (solo sulla copia `git archive`, stato e HOME temporanei, finti)."""
import json
import os
import sys
import unittest
from datetime import timedelta
from unittest import mock

from tests.test_notifier import NotifierCase, NR, REPO, CFG
from tests.test_check_stops import TUID
from tollgate_checks import session
from tollgate_core import boards, boardtoken, clock, ghdrain, ghqueue, phases


class Sonde(NotifierCase):
    def test_o1_abandoned_notify_of_closed_work_stays(self):
        self.ask()
        self.fail_next(401, 401, 401)
        res = self.loop()
        row = self.row()
        print("O1 loop:", res, "stato:", row["state"], "classe:", row["error_class"], file=sys.stderr)
        conn = self.lab.conn
        work = conn.execute("SELECT id FROM work_items").fetchone()[0]
        # il lavoro si chiude: fase closed, poi un giro del produttore
        conn.execute("UPDATE work_items SET phase = 'closed' WHERE id = ?", (work,))
        from tollgate_core.events import record_event
        record_event(conn, "phase_change", {"from": "execution", "to": "closed"}, now=self.clock[0], work=work)
        r = boards.refresh(conn, self.state, CFG, REPO, now=self.clock[0] + timedelta(seconds=5))
        print("O1 refresh:", r, file=sys.stderr)
        s = ghqueue.summary(conn, now=self.clock[0] + timedelta(days=30), token="present")
        print("O1 summary.notify dopo la chiusura:", s["notify"], file=sys.stderr)
        print("O1 riga:", session.queue_line(s, "tollgate", boards.reported(conn)), file=sys.stderr)
        print("O1 board retry senza id rimette:", ghqueue.retry(conn, None, now=self.clock[0]), file=sys.stderr)
        self.assertEqual(s["notify"]["abandoned"], 1)

    def test_ceded_work_pending_notify_is_sent(self):
        self.ask()
        conn = self.lab.conn
        work = conn.execute("SELECT id FROM work_items").fetchone()[0]
        boards._set_reported(conn, work, ["other_machine"])
        self.assertTrue(boards.ceded(conn, work))
        res = self.loop()
        print("CEDUTO loop:", res, "invii:", len(self.sends()), file=sys.stderr)

    def test_q1_task_notification_closes_effect_wait(self):
        lab = self.lab
        from tests.test_boards import BoardCase  # noqa: F401
        pre = lab.pre_bash("ssh a") if hasattr(lab, "pre_bash") else None
        print("Q1 lab ha pre_bash:", pre is not None, file=sys.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=1)
