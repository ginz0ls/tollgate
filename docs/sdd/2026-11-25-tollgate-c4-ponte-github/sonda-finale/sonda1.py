"""Sonda finale 1: doppione dopo un 500 a corpo vuoto sotto `board sync`, seguito da uno svuotamento normale."""
import json
import sys
import unittest
from datetime import timedelta

from tests.test_ghdrain import DrainCase
from tollgate_core import ghqueue


class Sonda(DrainCase):
    def marked(self):
        data = json.loads(self.data.read_text())
        return [r["number"] for r in data["open_issues"] if "tollgate:issue:" in (r.get("body") or "")]

    def test_sync_500_then_background_drain(self):
        self.update(api_500_after={"POST repos/prova/flow/issues": 1}, list_lag=True)
        ident = self.queue("issue", {"title": "T", "body": "B", "slot": "s1"})
        at = self.t0 + timedelta(hours=1)
        r1 = self.drain(at, force=True)
        row = self.item(ident)
        print("dopo sync:", r1, dict(state=row["state"], attempts=row["attempts"], cls=row["error_class"],
                                     next_at_passato=row["next_at"] <= ghqueue.clock.fmt(at)), self.marked(),
              file=sys.stderr)
        r2 = self.drain(at + timedelta(seconds=5), force=False)
        row = self.item(ident)
        print("dopo drain:", r2, dict(state=row["state"], attempts=row["attempts"]), self.marked(), file=sys.stderr)
        print("issue col marcatore:", len(self.marked()), file=sys.stderr)

    def test_background_500_then_background_drain(self):
        # confronto: senza force la prima attesa di 60 s copre
        self.update(api_500_after={"POST repos/prova/flow/issues": 1}, list_lag=True)
        ident = self.queue("issue", {"title": "T", "body": "B", "slot": "s1"})
        at = self.t0 + timedelta(hours=1)
        self.drain(at)
        self.drain(at + timedelta(seconds=5))
        print("confronto senza force, issue col marcatore:", len(self.marked()), self.item(ident)["attempts"],
              file=sys.stderr)


if __name__ == "__main__":
    unittest.main()
