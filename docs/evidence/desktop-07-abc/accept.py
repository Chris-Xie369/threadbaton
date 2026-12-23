"""Independent checks for the archived three-worker sample, never copied into the worker project."""

import csv
import json
from datetime import date
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent / "weeklog"
STAGE = "C"
if __name__ == "__main__" and len(sys.argv) > 1:
    ROOT = Path(sys.argv.pop(1)).resolve(strict=True)
    if len(sys.argv) > 1:
        STAGE = sys.argv.pop(1)
        if STAGE not in ("A", "B", "C"):
            raise SystemExit("stage must be A, B or C")

sys.path.insert(0, str(ROOT))
from entries import load_entries
if STAGE != "A":
    from weekly import summarize


HEADER = "date,project,minutes\n"
ROWS = [
    (date(2024, 12, 29), "Alpha", 800),
    (date(2024, 12, 30), "Zulu", 10),
    (date(2024, 12, 31), "Alpha", 50),
    (date(2025, 1, 1), "北区,设计", 80),
    (date(2025, 1, 3), "Zulu", 40),
    (date(2025, 1, 5), "资料", 3),
    (date(2025, 1, 5), "资料", 3),
    (date(2025, 1, 6), "Alpha", 900),
]
EXPECTED = {
    "week": "2025-W01", "total_minutes": 186,
    "projects": [
        {"project": "北区,设计", "minutes": 80},
        {"project": "Zulu", "minutes": 50},
        {"project": "Alpha", "minutes": 50},
        {"project": "资料", "minutes": 6},
    ],
}


class Fixture(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "输入 整理.csv"
        with self.path.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["date", "project", "minutes"])
            w.writerows(ROWS)


class Parse(Fixture):
    def test_bom_quoted_comma_duplicates(self):
        self.assertEqual(load_entries(self.path), ROWS)

    def test_trim_quotes_and_bounds(self):
        self.path.write_text(HEADER + '\n2024-02-29," 记录""一 "" ",1\n2024-03-01, Q ,1440\n', encoding="utf-8")
        self.assertEqual(load_entries(str(self.path)), [
            (date(2024, 2, 29), '记录"一 "', 1), (date(2024, 3, 1), "Q", 1440)])

    def test_header_only(self):
        self.path.write_text(HEADER, encoding="utf-8")
        self.assertEqual(load_entries(self.path), [])

    def test_invalid_header(self):
        for body in ("", "date,minutes,project\n", "date,project,minutes,other\n"):
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.path.write_text(body, encoding="utf-8")
                load_entries(self.path)

    def test_invalid_dates_and_columns(self):
        for row in ("2023-02-29,x,1", "2025-1-01,x,1", "20250101,x,1",
                    "2025-01-01, ,1", "2025-01-01,x", "2025-01-01,x,1,extra"):
            with self.subTest(row=row), self.assertRaises(ValueError):
                self.path.write_text(HEADER + row, encoding="utf-8")
                load_entries(self.path)

    def test_bad_minutes(self):
        for number in ("0", "-1", "1441", "1.5", "１２", "+2", ""):
            with self.subTest(minutes=number), self.assertRaises(ValueError):
                self.path.write_text(HEADER + "2025-01-04,Q," + number, encoding="utf-8")
                load_entries(self.path)


@unittest.skipIf(STAGE == "A", "not handed to B yet")
class Report(Fixture):
    def test_revision_two_and_cross_year(self):
        self.assertEqual(summarize(load_entries(self.path), "2025-W01"), EXPECTED)

    def test_same_week_ties_preserve_order(self):
        rows = [(date(2025, 1, 3), key, 5) for key in ("z", "a", "X", "x")]
        result = summarize(rows, "2025-W01")
        self.assertEqual([r["project"] for r in result["projects"]], ["z", "a", "X", "x"])

    def test_empty(self):
        self.assertEqual(summarize(ROWS, "2025-W03"),
                         {"week": "2025-W03", "total_minutes": 0, "projects": []})

    def test_valid_week_53(self):
        self.assertEqual(summarize([(date(2021, 1, 1), "A", 12)], "2020-W53")["total_minutes"], 12)

    def test_bad_week(self):
        for w in ("2025-W00", "2025-W53", "2025-W1", "0000-W01", "2025-w01", "2024-12-30"):
            with self.subTest(week=w), self.assertRaises(ValueError):
                summarize([], w)


@unittest.skipUnless(STAGE == "C", "not handed to C yet")
class Cli(Fixture):
    def call(self, *args, path=None, week="2025-W01"):
        return subprocess.run(
            [sys.executable, "-B", str(ROOT / "weeklog.py"), str(path or self.path),
             "--week", week, *args],
            capture_output=True, text=True, encoding="utf-8", timeout=8,
            cwd=self.path.parent,
        )

    def test_default_text(self):
        p = self.call()
        self.assertEqual((p.returncode, p.stderr), (0, ""))
        self.assertEqual(p.stdout, "2025-W01 合计 186 分钟\n北区,设计\t80\nZulu\t50\nAlpha\t50\n资料\t6\n")

    def test_json_exact_and_unicode(self):
        p = self.call("--json")
        self.assertEqual((p.returncode, p.stderr), (0, ""))
        self.assertIn("北区,设计", p.stdout)
        self.assertEqual(json.loads(p.stdout), EXPECTED)

    def test_empty_text(self):
        p = self.call(week="2025-W03")
        self.assertEqual((p.returncode, p.stdout), (0, "2025-W03 合计 0 分钟\n"))

    def test_drop_obsolete_flag(self):
        p = self.call("--text")
        self.assertEqual((p.returncode, p.stdout), (2, ""))
        self.assertTrue(p.stderr.strip())

    def test_bad_input_is_atomic(self):
        with self.path.open("a", encoding="utf-8") as f:
            f.write("2025-01-01,late,0\n")
        for p in (self.call(), self.call("--json"), self.call(path=self.path.with_name("missing.csv"))):
            self.assertEqual((p.returncode, p.stdout), (2, ""))
            self.assertTrue(p.stderr.strip())
            self.assertNotIn("Traceback", p.stderr)

    def test_bad_week_exit(self):
        p = self.call(week="2025-W53")
        self.assertEqual((p.returncode, p.stdout), (2, ""))
        self.assertTrue(p.stderr.strip())
        self.assertNotIn("Traceback", p.stderr)

    def test_no_side_effects(self):
        before = self.path.read_bytes()
        self.assertEqual(self.call("--json").returncode, 0)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])


if __name__ == "__main__":
    unittest.main(verbosity=2)
