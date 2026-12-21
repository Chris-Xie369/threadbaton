import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.audit_cases import Page, build_audit
from scripts.local_copy import ROOT, install


class TrialTests(unittest.TestCase):
    def test_no_overwrite_or_unlisted_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp).resolve() / "copy"
            install(dest)
            self.assertEqual((dest / "LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())
            import re

            for link in re.findall(r"\]\(([^)]+)\)", (dest / "README.md").read_text()):
                self.assertTrue((dest / link).is_file())
            self.assertTrue((dest / "skills/threadbaton/SKILL.md").is_file())
            self.assertFalse((dest / "scripts/codex_relay.py").exists())
            existing = dest / "local.db"
            existing.write_text("FAKE-PRIVATE-DATA")
            with self.assertRaises(FileExistsError):
                install(dest)
            self.assertEqual(existing.read_text(), "FAKE-PRIVATE-DATA")

    def test_disposable_run(self):
        output = subprocess.check_output(
            [sys.executable, "-B", str(ROOT / "scripts/check_local.py")], text=True
        )
        report = json.loads(output)
        for key in ("removed", "home_unchanged", "marker_absent"):
            self.assertTrue(report[key])
        self.assertEqual(report["replay_rows"], 41)

    def test_page_bound_to_root_and_range(self):
        with tempfile.TemporaryDirectory() as tmp:
            cases = build_audit(Path(tmp))
        page = Page("session", cases, 1, 100)
        args = dict(threadId="session", tool="audit_page", arguments={})
        for wrong in (
            dict(threadId="foreign"),
            dict(arguments={"file": "outside"}),
            dict(tool="other"),
        ):
            with self.assertRaises(ValueError):
                page({**args, **wrong})
        rows = page(args)["contentItems"][0]["text"].splitlines()
        self.assertEqual(rows, cases[:100])
        self.assertNotEqual(*json.loads(rows[0])[-2:])
        with self.assertRaises(ValueError):
            page(args)
        with self.assertRaises(ValueError):
            Page("session", cases, 1199, 100)

    def test_replay_verified_trials_and_reject_mismatch(self):
        from scripts.compare_trials import compare, read, thresholds

        left = read("ch05-continue.jsonl")
        right = read("ch05-relay.jsonl")
        result = compare(left, right)
        self.assertEqual(result["delta_after_decision"]["tokens_after_decision"], 8745)
        self.assertEqual(result["relayed"]["old_count"], 2)
        self.assertEqual(result["relayed"]["rows"], 834)
        self.assertIsNone(result["relayed"]["thresholds"]["first_crossings"]["85"])
        self.assertTrue(thresholds(read("ch04-growth-overrun.jsonl"))["third"])
        left[0]["fixture"] = "changed"
        with self.assertRaises(ValueError):
            compare(left, right)
        with self.assertRaises(ValueError):
            compare(left, right[:-1])

    def test_threshold_replay(self):
        from scripts.thresholds import replay

        report = replay()
        self.assertTrue(report["65"]["short_finish"]["early"])
        self.assertFalse(report["75"]["short_finish"]["early"])
        self.assertTrue(report["85"]["sudden_overrun"]["missed"])
        for cases in report.values():
            self.assertTrue(cases["jump_overrun"]["missed"])
