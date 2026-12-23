import unittest
from datetime import date
from pathlib import Path

from entries import load_entries
from weekly import summarize


class WeeklyTests(unittest.TestCase):
    def test_sample_cross_year_and_week_local_ties(self):
        entries = load_entries(Path(__file__).with_name("sample.csv"))
        self.assertEqual(summarize(entries, "2025-W01"), {
            "week": "2025-W01",
            "total_minutes": 310,
            "projects": [
                {"project": "开发", "minutes": 100},
                {"project": "设计, 评审", "minutes": 90},
                {"project": "文档", "minutes": 60},
                {"project": "Alpha", "minutes": 60},
            ],
        })

    def test_invalid_week_on_empty_input(self):
        for week in ("0000-W01", "2025-W00", "2025-W53", "2020-W54", "2025-w01",
                     "2025-W1", "２０２５-W01", "2025-W０１", "2025-W01\n", None):
            with self.subTest(week=week), self.assertRaises(ValueError):
                summarize([], week)

    def test_valid_week_53(self):
        entries = [(date(2021, 1, 3), "A", 5), (date(2021, 1, 4), "B", 10)]
        self.assertEqual(summarize(entries, "2020-W53")["projects"],
                         [{"project": "A", "minutes": 5}])

    def test_no_match(self):
        for entries in ([], [(date(2024, 1, 1), "A", 10)]):
            self.assertEqual(summarize(entries, "2025-W01"),
                             {"week": "2025-W01", "total_minutes": 0, "projects": []})

    def test_duplicates_case_and_order_by_sum(self):
        day = date(2025, 1, 1)
        entries = [(day, "A", 9), (day, "a", 5), (day, "a", 5)]
        self.assertEqual(summarize(entries, "2025-W01")["projects"], [
            {"project": "a", "minutes": 10},
            {"project": "A", "minutes": 9},
        ])
