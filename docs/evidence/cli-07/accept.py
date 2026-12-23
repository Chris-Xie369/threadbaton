"""Independent functional checks on the three reviewed, synthetic submissions."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

BASE = Path(__file__).resolve().parent
for project in ("books", "names", "rides"):
    sys.path.insert(0, str(BASE / project))


class Acceptance(unittest.TestCase):
    def test_billing_boundaries(self):
        from late_fee import fee
        for day in range(101):
            expected = 0 if day <= 2 else 300 if day >= 14 else 25 * (day - 2)
            self.assertEqual(fee(day), expected)
            self.assertIs(type(fee(day)), int)

    def test_reject_invalid_days(self):
        from library_totals import report
        for invalid in [True, False, -2, 0.5, None, "2"]:
            with self.assertRaises(ValueError):
                report([0, invalid, 0])

    def test_book_count_and_cap(self):
        from library_totals import report
        self.assertEqual(report([]), {"books": 0, "cents": 0})
        self.assertEqual(report([1, 3, 14, 500]), {"books": 4, "cents": 625})

    def test_latest_library_output_and_errors(self):
        def call(*args):
            return subprocess.run([sys.executable, "-B", "library_app.py", *args],
                                  cwd=BASE / "books", text=True, capture_output=True,
                                  timeout=10)
        result = call("4", "12", "14", "3")
        self.assertEqual((result.returncode, result.stdout), (0, "青禾 4 本 625 分\n"))
        self.assertEqual(json.loads(call("--json", "4", "12", "14", "3").stdout),
                         {"books": 4, "cents": 625})
        for args in [(), ("--json", "-3"), ("1.2",), ("x", "2")]:
            result = call(*args)
            self.assertEqual((result.returncode, result.stdout), (2, ""))
            self.assertNotIn("Traceback", result.stderr)

    def test_unicode_and_spaces(self):
        from attendees import normalize
        self.assertEqual(normalize("\r\nA\t\tLu　X  "), "A Lu X")

    def test_bad_name(self):
        from attendance_csv import render
        for name in [0, False, None, " \t ", "\u3000"]:
            with self.assertRaises(ValueError):
                render(["A", name])

    def test_sort_and_merge(self):
        from attendance import counts
        self.assertEqual(counts(["A", "b", "B", "ss", "ß", "B", "a"]),
                         [("b", 3), ("A", 2), ("ss", 2)])

    def test_latest_column_order_and_escaping(self):
        from attendance_csv import render
        self.assertEqual(render([]), "次数,姓名\n")
        self.assertEqual(render(['云,"南"', '云,"南"', 'Albert']),
                         '次数,姓名\n2,"云,""南"""\n1,Albert\n')

    def test_whole_clock(self):
        from ride_time import minutes
        for m in range(1440):
            self.assertEqual(minutes("%02d:%02d" % divmod(m, 60)), m)

    def test_invalid_clock(self):
        from ride_report import daily
        for invalid in (False, "２３:４５", "07:60", "24:00", "2:12", "05:00\n", None):
            with self.assertRaises(ValueError):
                daily([("00:00", invalid)])

    def test_overnight(self):
        from rides import duration
        for a in range(0, 1440, 37):
            for b in range(0, 1440, 41):
                clock = lambda x: "%02d:%02d" % divmod(x, 60)
                self.assertEqual(duration(clock(a), clock(b)), (b - a) % 1440)

    def test_latest_ride_target(self):
        from ride_report import daily
        self.assertEqual(daily([]), "骑行0次，共0分钟，未达标")
        self.assertEqual(daily([("23:22", "00:06")]), "骑行1次，共44分钟，未达标")
        self.assertEqual(daily([("23:22", "00:06"), ("12:00", "12:01"),
                                ("14:00", "14:00")]), "骑行3次，共45分钟，已达标")


if __name__ == "__main__":
    unittest.main()
