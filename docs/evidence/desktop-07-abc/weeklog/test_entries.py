import tempfile
import unittest
from datetime import date
from pathlib import Path

from entries import load_entries


HEADER = "date,project,minutes\n"


class EntryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "input.csv"

    def read(self, text):
        self.path.write_text(text, encoding="utf-8")
        return load_entries(self.path)

    def test_header_and_empty_lines(self):
        self.assertEqual(self.read(HEADER), [])
        self.assertEqual(self.read(HEADER + "\n\r\n"), [])
        for header in ("", "\n" + HEADER, "date, project,minutes", "date,project,minutes,"):
            with self.subTest(header=header), self.assertRaises(ValueError):
                self.read(header)

    def test_bom_quotes_and_trim(self):
        self.path.write_text('\ufeff' + HEADER + ' 2024-02-29 ," 设计, ""评审"" ", 001 \n',
                             encoding="utf-8")
        self.assertEqual(load_entries(str(self.path)), [(date(2024, 2, 29), '设计, "评审"', 1)])

    def test_order_case_and_duplicates(self):
        row = "2025-01-02,a,1440\n"
        result = self.read(HEADER + row + "\n2024-12-31,A,1\n" + row)
        item = (date(2025, 1, 2), "a", 1440)
        self.assertEqual(result, [item, (date(2024, 12, 31), "A", 1), item])

    def test_invalid_dates(self):
        for day in ("2025-02-29", "2024-2-01", "２０２４-01-01", "20240101", "0000-01-01"):
            with self.subTest(day=day), self.assertRaises(ValueError):
                self.read(HEADER + day + ",A,1")

    def test_invalid_minutes(self):
        for value in ("", "0", "1441", "+1", "-1", "1.5", "１", "1_2"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.read(HEADER + "2025-01-01,A," + value)

    def test_bad_row_after_valid_entry(self):
        for row in ("2025-01-01, ,2", "2025-01-01,A", "2025-01-01,A,1,", ",,", '2025-01-01,"A,1'):
            with self.subTest(row=row), self.assertRaises(ValueError):
                self.read(HEADER + "2025-01-01,A,1\n" + row)
