import unittest

from app import report


class ReportTest(unittest.TestCase):
    def test_count_by_category(self):
        self.assertEqual(report.count_by_category(["casa", "lavoro", "casa"]), {"casa": 2, "lavoro": 1})

    def test_render_sorts_by_name(self):
        self.assertEqual(report.render({"lavoro": 1, "casa": 2}), "casa: 2\nlavoro: 1")

    def test_render_empty(self):
        self.assertEqual(report.render({}), "")


if __name__ == "__main__":
    unittest.main()
