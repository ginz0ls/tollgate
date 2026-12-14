"""Sonda P7 (scan pre-flight C5): tre svuotamenti con `force` di fila (il ciclo di `board sync` della decisione 6)
su una voce che GitHub rifiuta con un 422: quanti tentativi consuma un solo comando. Usa il banco di
`tests/test_board_cli.py` (stato `TempState`, `fakegh`, token finto), dalla radice di una COPIA:
`python3 -B -m unittest <questo file>` con `PYTHONPATH=.:bin`."""
import os
import sys
import unittest

assert os.getcwd().startswith("/tmp/tollgate-scan-"), "solo sulla copia temporanea"
sys.path[:0] = [".", "bin"]
from tests.test_board_cli import QueueCommandsTest  # noqa: E402
from tollgate_core import ghdrain, ghqueue  # noqa: E402


class ThreeDrains(QueueCommandsTest):
    def test_three_forced_drains_on_a_rejected_item(self):
        self.set_token()
        conn = self.open()
        ident = self.queue(conn, 99, group=13)          # il 422 del banco: `rejected`
        seen = []
        for _ in range(3):
            result = ghdrain.drain(self.state, budget=ghdrain.SYNC_BUDGET_S, force=True)
            row = conn.execute("SELECT state, attempts, error_class FROM gh_queue WHERE id = ?", (ident,)).fetchone()
            seen.append((result.retry, result.abandoned, row["state"], row["attempts"], row["error_class"]))
        print("\n(retry, abandoned, stato, tentativi, classe) dopo ogni svuotamento:", seen, file=sys.stderr)
        print("MAX_REJECTED =", ghqueue.MAX_REJECTED, file=sys.stderr)

    def test_one_forced_then_two_plain_drains(self):
        """La variante proposta: solo il primo svuotamento con `force`; una voce nuova (non in attesa) parte lo stesso."""
        self.set_token()
        conn = self.open()
        ident = self.queue(conn, 99, group=13)
        seen = []
        for n, force in enumerate((True, False, False)):
            if n == 1:
                fresh = self.queue(conn, 7, group=12)   # come una `sub_issue` messa in coda dal secondo `advance`
            result = ghdrain.drain(self.state, budget=ghdrain.SYNC_BUDGET_S, force=force)
            row = conn.execute("SELECT state, attempts FROM gh_queue WHERE id = ?", (ident,)).fetchone()
            seen.append((force, result.done, result.retry, result.abandoned, row["state"], row["attempts"]))
        state = conn.execute("SELECT state FROM gh_queue WHERE id = ?", (fresh,)).fetchone()["state"]
        print("\n(force, done, retry, abandoned, stato, tentativi della voce rifiutata):", seen,
              "| voce nuova:", state, file=sys.stderr)


# solo il test della sonda: la classe ereditata porterebbe i suoi
del QueueCommandsTest
for name in [n for n in dir(ThreeDrains) if n.startswith("test_") and n not in ("test_three_forced_drains_on_a_rejected_item", "test_one_forced_then_two_plain_drains")]:
    setattr(ThreeDrains, name, None)

if __name__ == "__main__":
    unittest.main()
