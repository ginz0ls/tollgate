"""`tollgate_analysis.outbound`: i tipi di voce della coda verso GitHub (C4a, decisioni 12 e 19). Il rischio da
chiudere: un tipo della coda senza un'operazione che lo esegua (o il contrario), o una sostituzione dichiarata male."""
import unittest

from tollgate_analysis import outbound
from tollgate_core import ghops

UPSERT = {"project": "keep", "field": "keep", "item": "keep", "draft": "replace",
          "field_value": "replace", "assignee": "replace", "issue": "keep", "sub_issue": "keep",
          "blocked_by": "keep", "comment": "keep"}
KEY_FIELDS = {"project": ("title",), "field": ("project", "name"), "item": ("project", "issue"),
              "draft": ("project",), "field_value": ("project", "target", "issue", "field"),
              "assignee": ("issue",), "issue": ("slot",), "sub_issue": ("parent", "child"),
              "blocked_by": ("issue", "blocking"), "comment": ("issue", "slot")}
FIELDS = {
    "project": {"title": "title"},
    "field": {"project": "title", "name": "title",
              "data_type": "enum:TEXT|NUMBER|DATE|SINGLE_SELECT", "options": "titles"},
    "item": {"project": "title", "issue": "int"},
    "draft": {"project": "title", "title": "title", "body": "text"},
    "field_value": {"project": "title", "target": "enum:issue|draft", "issue": "int",
                    "field": "title", "value": "value"},
    "assignee": {"issue": "int", "on": "enum:yes|no"},
    "issue": {"title": "title", "body": "text", "slot": "title"},
    "sub_issue": {"parent": "int", "child": "int"},
    "blocked_by": {"issue": "int", "blocking": "int"},
    "comment": {"issue": "int", "body": "text", "slot": "title"},
}


class KindsTest(unittest.TestCase):
    def test_limits(self):
        self.assertEqual((outbound.TITLE_MAX, outbound.TEXT_MAX), (256, 2000))

    def test_kinds_match_ops(self):
        # `ghops` lo importa il test: il modulo puro non importa niente di tollgate fuori dal suo pacchetto.
        self.assertEqual(set(outbound.KINDS), set(ghops.OPS))
        self.assertEqual({k: v.upsert for k, v in outbound.KINDS.items()}, UPSERT)

    def test_fields_required_and_key_fields(self):
        for name, kind in outbound.KINDS.items():
            with self.subTest(kind=name):
                self.assertIsInstance(kind, outbound.Kind)
                self.assertEqual(kind.fields, FIELDS[name])
                self.assertEqual(kind.key_fields, KEY_FIELDS[name])
                self.assertTrue(set(kind.key_fields) <= set(kind.fields))
                optional = {"field": {"options"}, "field_value": {"issue"}}.get(name, set())
                self.assertIsInstance(kind.required, frozenset)
                self.assertEqual(kind.required, frozenset(kind.fields) - optional)

    def test_kind_is_frozen(self):
        with self.assertRaises(AttributeError):
            outbound.KINDS["project"].upsert = "replace"
        with self.assertRaises(TypeError):
            outbound.KINDS["project"].fields["altro"] = "text"
        kind = outbound.Kind({"a": "int"}, frozenset({"a"}), ("a",), "keep")
        with self.assertRaises(TypeError):
            kind.fields["b"] = "int"


if __name__ == "__main__":
    unittest.main()
