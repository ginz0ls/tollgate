import time
import unittest

from tollgate_analysis import specdoc

SPEC = """# Spec

## Fette previste

1. Prima fetta: il nucleo
2. Seconda fetta
3. Terza fetta

## Tane di coniglio

Niente.
"""


class SlicesTest(unittest.TestCase):
    def test_slices_counts_numbered_items(self):
        self.assertEqual(specdoc.slices(SPEC), 3)

    def test_no_section_is_one(self):
        self.assertEqual(specdoc.slices("# Spec\n\n## Altro\n\n1. a\n2. b\n"), 1)

    def test_section_without_items_is_one(self):
        self.assertEqual(specdoc.slices("## Fette previste\n\nSolo prosa.\n\n## Altro\n1. a\n"), 1)

    def test_items_inside_fence_ignored(self):
        text = "## Fette previste\n1. Vera\n```\n2. finta\n3. finta\n```\n\n## Altro\n4. fuori\n"
        self.assertEqual(specdoc.slices(text), 1)
        self.assertEqual(specdoc.slice_titles(text), ["Vera"])

    def test_heading_in_fence_does_not_end_section(self):
        text = "## Fette previste\n1. a\n```\n## Finta\n```\n2. b\n"
        self.assertEqual(specdoc.slices(text), 2)

    def test_slice_titles(self):
        self.assertEqual(specdoc.slice_titles(SPEC),
                         ["Prima fetta: il nucleo", "Seconda fetta", "Terza fetta"])
        self.assertEqual(specdoc.slice_titles("# Spec\n"), [])


def _fette(*items: str) -> str:
    return "## Fette previste\n\n" + "".join(f"{item}\n" for item in items) + "\n## Altro\n"


class SliceEntriesTest(unittest.TestCase):
    def test_slice_entries_plain(self):
        entries = specdoc.slice_entries(SPEC)
        self.assertEqual(entries, [
            specdoc.SliceEntry(1, "Prima fetta: il nucleo", None),
            specdoc.SliceEntry(2, "Seconda fetta", None),
            specdoc.SliceEntry(3, "Terza fetta", None),
        ])
        self.assertEqual(specdoc.slice_entries("# Spec\n"), [])
        fenced = ("## Fette previste\n1. Vera\n```\n2. finta\n3. finta\n```\n\n## Altro\n4. fuori\n",
                  "## Fette previste\n1. a\n```\n## Finta\n```\n2. b\n")
        for t in (SPEC, *fenced):
            with self.subTest(t=t):
                self.assertEqual(len(specdoc.slice_entries(t)), specdoc.slices(t))
        self.assertEqual([e.title for e in specdoc.slice_entries(fenced[1])], ["a", "b"])

    def test_slice_entries_with_after(self):
        for line in ("3. Titolo (dopo 1, 2)", "3. Titolo (Dopo 1, 2)", "3. Titolo ( dopo 1,2 )"):
            with self.subTest(line=line):
                entries = specdoc.slice_entries(_fette("1. A", "2. B", line))
                self.assertEqual(entries[2], specdoc.SliceEntry(3, "Titolo", (1, 2)))
                self.assertIsNone(entries[0].after)
                self.assertIsNone(entries[1].after)
        entries = specdoc.slice_entries(_fette("1. A", "2. B (Dopo 1)"))
        self.assertEqual(entries[1], specdoc.SliceEntry(2, "B", (1,)))
        for line in ("2. B (dopo1)", "2. B (dopo  1)", "2. B (dopo\t1)"):
            with self.subTest(line=line):
                entries = specdoc.slice_entries(_fette("1. A", line))
                self.assertEqual(entries[1], specdoc.SliceEntry(2, "B", (1,)))
        entries = specdoc.slice_entries(_fette("1. A", "2. B", "3. C (dopo 0002)"))
        self.assertEqual(entries[2], specdoc.SliceEntry(3, "C", (2,)))

    def test_parenthesis_not_after_stays_in_title(self):
        entries = specdoc.slice_entries(_fette("1. A", "2. API (REST)"))
        self.assertEqual(entries[1], specdoc.SliceEntry(2, "API (REST)", None))

    def test_natural_language_dopo_stays_in_title(self):
        entries = specdoc.slice_entries(_fette("1. A", "2. B", "3. Pulizia (dopo il rilascio)"))
        self.assertEqual(entries[2], specdoc.SliceEntry(3, "Pulizia (dopo il rilascio)", None))

    def test_slice_entries_rejects(self):
        cases = [
            (("1. A", "3. B"), "numerazione"),
            (("1. A", "1. B"), "numerazione"),
            (("1. A", "2. X (dopo 2)"), r"fra 1 e 1"),
            (("1. A", "2. X (dopo 3)"), r"fra 1 e 1"),
            (("1. A", "2. B", "3. X (dopo 1, 1)"), "ripetuta"),
            (("1. A", "2. X (dopo 0)"), r"fra 1 e 1"),
            (("1. A", "2. B", "3. X (dopo 1, x)"), "non è valida"),
            (("1. A", "2. B", "3. X (dopo 1,)"), "non è valida"),
            (("1. A (dopo 1)",), "^la fetta 1 non può avere dipendenze$"),
            (("1. A", "2. B", "3. Pulizia (dopo 2 settimane)"), "non è valida"),
            (("1. A", "2. B", "3. X (dopo 0000)"), r"fra 1 e 2"),
            (("1. A", "2. (dopo 1)"), "manca il titolo della fetta 2"),
            (tuple(f"{k}. F{k}" for k in range(1, 102)), r"più di 100 fette"),
        ]
        for items, reason in cases:
            with self.subTest(items=items[:3]):
                with self.assertRaisesRegex(specdoc.SliceFormatError, reason):
                    specdoc.slice_entries(_fette(*items))
        self.assertTrue(issubclass(specdoc.SliceFormatError, ValueError))
        self.assertEqual(specdoc.MAX_SLICES, 100)
        self.assertEqual(len(specdoc.slice_entries(
            _fette(*(f"{k}. F{k}" for k in range(1, 101))))), 100)

    def test_huge_numbers_are_rejected_not_crashing(self):
        big = "9" * 5000
        with self.assertRaisesRegex(specdoc.SliceFormatError, "numerazione"):
            specdoc.slice_entries(_fette("1. A", f"{big}. B"))
        with self.assertRaisesRegex(specdoc.SliceFormatError, r"fra 1 e 1"):
            specdoc.slice_entries(_fette("1. A", f"2. B (dopo {big})"))

    def test_long_line_with_many_parentheses_is_fast(self):
        title = "(" * 50000 + " dopo 1" + ")" * 50000 + "(dopo 1" * 20000
        start = time.monotonic()
        entries = specdoc.slice_entries(_fette("1. A", f"2. {title}"))
        self.assertLess(time.monotonic() - start, 1.0)
        self.assertEqual(entries[1].title, title)
        self.assertIsNone(entries[1].after)
        spaced = "2. a" + " " * 200000 + "b"
        start = time.monotonic()
        entries = specdoc.slice_entries(_fette("1. A", spaced + "   "))
        titles = specdoc.slice_titles(_fette("1. A", spaced + "   "))
        self.assertLess(time.monotonic() - start, 1.0)
        self.assertEqual(titles[1], spaced[3:])
        self.assertEqual(entries[1].title, spaced[3:])
        # Minore 6 della revisione finale: un titolo `##` con molti spazi in mezzo resta lineare, e uno con spazi
        # in fondo vale ancora come la sua sezione.
        heading = "## a" + " " * 30000 + "b\n"
        start = time.monotonic()
        self.assertEqual(specdoc.slices(heading * 3 + _fette("1. A", "2. B")), 2)
        trailing = _fette("1. A", "2. B").replace("previste\n", "previste" + " " * 30000 + "\n", 1)
        self.assertEqual(specdoc.slices(trailing), 2)
        self.assertLess(time.monotonic() - start, 1.0)

    def test_slice_deps_chain_without_annotations(self):
        entries = specdoc.slice_entries(_fette("1. A", "2. B", "3. C", "4. D"))
        self.assertEqual(specdoc.slice_deps(entries),
                         {1: (), 2: (1,), 3: (1, 2), 4: (1, 3)})
        self.assertEqual(specdoc.slice_deps(specdoc.slice_entries(_fette("1. A"))), {1: ()})
        self.assertEqual(specdoc.slice_deps([]), {})

    def test_slice_deps_with_annotations(self):
        entries = specdoc.slice_entries(_fette("1. A", "2. B", "3. C (dopo 2)", "4. D"))
        self.assertEqual(specdoc.slice_deps(entries),
                         {1: (), 2: (1,), 3: (1, 2), 4: (1,)})
        entries = specdoc.slice_entries(_fette("1. A", "2. B", "3. C", "4. D (dopo 3, 2, 1)"))
        self.assertEqual(specdoc.slice_deps(entries),
                         {1: (), 2: (1,), 3: (1,), 4: (1, 2, 3)})


class PitchTest(unittest.TestCase):
    def test_pitch_problems(self):
        both = "## Tane di coniglio\nx\n\n## Cosa non fare\ny\n"
        self.assertEqual(specdoc.pitch_problems(both), [])
        only_rabbit = specdoc.pitch_problems("## Tane di coniglio\nx\n")
        self.assertEqual(only_rabbit, ["manca la sezione «## Cosa non fare» (spec L2, 6.2)"])
        self.assertEqual(len(specdoc.pitch_problems("# Spec\n")), 2)

    def test_section_in_fence_does_not_count(self):
        text = "## Tane di coniglio\n```\n## Cosa non fare\n```\n"
        self.assertEqual(len(specdoc.pitch_problems(text)), 1)


if __name__ == "__main__":
    unittest.main()
