import json
import unittest

from export import export


class ExportTests(unittest.TestCase):
    rows = [{"name": "Ada"}, {"name": "Ben"}]

    def test_default_csv(self):
        self.assertEqual(export(self.rows), "Ada\nBen\n")

    def test_explicit_jsonl(self):
        lines = export(self.rows, fmt="jsonl").splitlines()
        self.assertEqual([json.loads(line) for line in lines], self.rows)
