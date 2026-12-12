"""`tollgate_flow.slicegh` (C5, decisione 11): la fetta riconosciuta da GitHub, non dallo stato locale."""
import unittest

from tests.test_gh import FakeGhCase
from tollgate_flow import gh, slicegh

MOTHER = 5


def line(k, n, mother=MOTHER):
    return (f"Fetta {k} di {n} del lavoro #{mother}.\n\ntollgate: fetta {k}/{n} di #{mother}\n\n"
            "<!-- tollgate:issue:ab -->")


def child(number, k, n=3, *, state="open", login="prova", body=None, mother=MOTHER):
    return {"number": number, "id": 7000 + number, "title": f"Fetta {k}", "state": state,
            "body": line(k, n, mother) if body is None else body, "user": {"login": login}, "parent": mother}


def mother_rows(*kids):
    return [{"number": MOTHER, "id": 7000 + MOTHER, "title": "Madre", "body": "", "user": {"login": "prova"},
             "sub_issues": [c["id"] for c in kids]}, *kids]


def issue(number, body, association="OWNER"):
    return gh.Issue(number=number, title="Titolo qualunque", body=body, state="OPEN", labels=(),
                    author_association=association)


class SliceGhCase(FakeGhCase):
    def sub_issue_reads(self):
        return [argv for argv in self.calls() if any("/sub_issues" in a for a in argv)] if self.log.exists() else []


class RecognizeTest(SliceGhCase):
    def test_recognize_slice(self):
        kids = [child(101, 1, state="closed"), child(102, 2), child(103, 3)]
        self.set(open_issues=mother_rows(*kids))
        # L'issue letta dal flusso come la legge `start`: `author_association` lo calcola il finto dall'autore.
        got = slicegh.recognize(self.state, self.tmp, gh.issue(self.state, self.tmp, 103), "prova")
        self.assertEqual((got.status, got.mother, got.k, got.n), ("slice", MOTHER, 3, 3))
        self.assertEqual(sorted(got.siblings), [1, 2, 3])
        self.assertEqual((got.siblings[1].number, got.siblings[1].state), (101, "CLOSED"))
        self.assertEqual((got.siblings[2].number, got.siblings[2].state), (102, "OPEN"))
        self.assertEqual(len(self.sub_issue_reads()), 1)

    def test_recognize_statuses(self):
        listed = [child(101, 1), child(102, 2), child(103, 3)]
        cases = {
            # il corpo non ha la riga (issue creata a mano): niente letture
            "no_line": (issue(103, "Fetta 3 di 3 del lavoro #5."), mother_rows(*listed), "prova",
                        ("no_line", None, None, None), 0),
            # una riga malformata non è una riga delle fette (k oltre n, n oltre il limite di GitHub, madre 0)
            "riga oltre n": (issue(103, "tollgate: fetta 4/3 di #5"), mother_rows(*listed), "prova",
                             ("no_line", None, None, None), 0),
            "oltre 100": (issue(103, "tollgate: fetta 3/101 di #5"), mother_rows(*listed), "prova",
                          ("no_line", None, None, None), 0),
            "madre zero": (issue(103, "tollgate: fetta 3/3 di #0"), mother_rows(*listed), "prova",
                           ("no_line", None, None, None), 0),
            "riga dentro una frase": (issue(103, "vedi tollgate: fetta 3/3 di #5 qui"), mother_rows(*listed),
                                      "prova", ("no_line", None, None, None), 0),
            # la riga c'è ma non l'ha scritta il proprietario: niente letture
            # i numeri li ha scritti chi non è il proprietario: non escono (M3)
            "not_owner": (issue(103, line(3, 3), "CONTRIBUTOR"), mother_rows(*listed), "prova",
                          ("not_owner", None, None, None), 0),
            # la madre non ha sotto-issue di tollgate: nessuna, d'altri, senza riga o con la riga d'altra madre
            "no_children": (issue(103, line(3, 3)), mother_rows(), "prova", ("no_children", MOTHER, 3, 3), 1),
            "figlie d'altri": (issue(103, line(3, 3)),
                               mother_rows(child(101, 1, login="altro"), child(102, 2, body="a mano"),
                                           child(104, 1, mother=9)),
                               "prova", ("no_children", MOTHER, 3, 3), 1),
            # la madre ne ha, ma M non c'è (voce `sub_issue` abbandonata, doppione) o c'è con un altro autore
            "not_listed": (issue(103, line(3, 3)), mother_rows(child(101, 1), child(102, 2)), "prova",
                           ("not_listed", MOTHER, 3, 3), 1),
            "elencata d'altri": (issue(103, line(3, 3)), mother_rows(child(101, 1), child(103, 3, login="altro")),
                                 "prova", ("not_listed", MOTHER, 3, 3), 1),
            # D16: il proprietario del repo si confronta senza maiuscole, come `_own_repo`
            "maiuscole": (issue(103, line(3, 3)), mother_rows(*listed), "Prova", ("slice", MOTHER, 3, 3), 1),
        }
        for name, (iss, rows, owner, want, reads) in cases.items():
            with self.subTest(name):
                self.log.unlink(missing_ok=True)
                self.set(open_issues=rows)
                got = slicegh.recognize(self.state, self.tmp, iss, owner)
                self.assertEqual((got.status, got.mother, got.k, got.n), want)
                self.assertEqual(len(self.sub_issue_reads()), reads)
                if got.status in ("no_line", "not_owner", "no_children"):
                    self.assertEqual(got.siblings, {})

    def test_recognize_github_error(self):
        path = f"repos/{{owner}}/{{repo}}/issues/{MOTHER}/sub_issues?per_page=100"
        self.set(open_issues=mother_rows(child(103, 3)), api_status={path: {"status": 500, "message": "boom"}})
        with self.assertRaises(gh.GhError):
            slicegh.recognize(self.state, self.tmp, issue(103, line(3, 3)), "prova")


class ChildrenTest(SliceGhCase):
    def test_children_by_slice_number(self):
        rows = mother_rows(child(101, 1, n=2, state="closed"), child(102, 2, n=2), child(110, 3, n=4),
                           child(111, 2, login="Altro"), child(112, 5, n=4), child(113, 9, mother=8),
                           child(120, 4, n=4), child(121, 4, n=4))
        self.set(open_issues=rows)
        got = slicegh.children(self.state, self.tmp, MOTHER, "PROVA")
        # per numero di fetta; d'altri autori, con la riga di un'altra madre o con k oltre n non contano; con due
        # issue per la stessa fetta (un doppione collegato a mano) vince la più vecchia
        self.assertEqual({k: s.number for k, s in got.items()}, {1: 101, 2: 102, 3: 110, 4: 120})
        self.assertEqual([slicegh.slice_line(s.body) for s in got.values()],
                         [(1, 2, MOTHER), (2, 2, MOTHER), (3, 4, MOTHER), (4, 4, MOTHER)])

    def test_body_not_in_repr(self):
        """M9: il corpo di una sotto-issue (dato non fidato) non esce dal `repr`, nemmeno dentro un `Recognition`."""
        self.set(open_issues=mother_rows(child(103, 3, body=line(3, 3) + "\nCANARINO-CORPO")))
        got = slicegh.recognize(self.state, self.tmp, issue(103, line(3, 3)), "prova")
        self.assertEqual(got.status, "slice")
        self.assertNotIn("CANARINO-CORPO", repr(got))
        self.assertNotIn("CANARINO-CORPO", repr(got.siblings[3]))

    def test_slice_line(self):
        self.assertEqual(slicegh.slice_line("x\r\ntollgate: fetta 2/7 di #40\r\n"), (2, 7, 40))
        self.assertEqual(slicegh.slice_line("tollgate: fetta 100/100 di #1"), (100, 100, 1))
        for body in ("", "tollgate: fetta 0/3 di #5", "tollgate: fetta ²/3 di #5", "tollgate: fetta 1/3 di 5",
                     "tollgate: fetta 1/3 di #5 ", " tollgate: fetta 1/3 di #5", "tollgate: fetta 1/0003 di #5"):
            with self.subTest(body=body):
                self.assertIsNone(slicegh.slice_line(body))


if __name__ == "__main__":
    unittest.main()
