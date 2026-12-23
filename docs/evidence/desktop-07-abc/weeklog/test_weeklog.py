import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent


class CommandTests(unittest.TestCase):
    def invoke(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, "-B", "weeklog.py", *args],
            cwd=ROOT, capture_output=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, code, result.stderr)
        if code:
            self.assertEqual(result.stdout, "")
            self.assertTrue(result.stderr.strip())
            self.assertNotIn("Traceback", result.stderr)
        else:
            self.assertEqual(result.stderr, "")
        return result.stdout

    def test_default_text(self):
        self.assertEqual(self.invoke("sample.csv", "--week", "2025-W01"),
                         "2025-W01 合计 310 分钟\n开发\t100\n设计, 评审\t90\n文档\t60\nAlpha\t60\n")

    def test_json(self):
        output = self.invoke("sample.csv", "--week", "2025-W02", "--json")
        self.assertIn("开发", output)
        self.assertEqual(json.loads(output), {
            "week": "2025-W02", "total_minutes": 600,
            "projects": [{"project": "开发", "minutes": 600}],
        })

    def test_empty_week(self):
        self.assertEqual(self.invoke("sample.csv", "--week", "2025-W03"),
                         "2025-W03 合计 0 分钟\n")

    def test_invalid_week(self):
        self.invoke("sample.csv", "--week", "2025-W53", "--json", code=2)

    def test_invalid_options(self):
        for flag in ("--text", "--js", "--unknown"):
            with self.subTest(flag=flag):
                self.invoke("sample.csv", "--week", "2025-W01", flag, code=2)
        self.invoke("sample.csv", code=2)

    def test_missing_and_invalid_input(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "input.csv"
            self.invoke(path, "--week", "2025-W01", code=2)
            path.write_text("date,project,minutes\n2025-01-01,A,2\nbad\n", encoding="utf-8")
            self.invoke(path, "--week", "2025-W01", code=2)
