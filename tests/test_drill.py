"""Negative controls for the simulated handoff and offline evidence."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import exercise
from exercise import CODE, TEST, IDENTITY, compare, git, prepare, read, snapshot, write
from simulation import Transfer, apply_demo_fix, inspect_demo, simulate


class ExerciseTests(unittest.TestCase):
    def fixture(self, with_git=True):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        return prepare(Path(temp.name), with_git)

    def cli(self, *args, success=True):
        result = subprocess.run([sys.executable, "-B", str(Path(exercise.__file__).with_name("drill.py")),
                                 *args], capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)

    def test_independent_a_can_only_seal_record_once(self):
        folder = self.fixture()
        record = folder / "HANDOFF.md"
        original = read(folder.parent / "before.json")
        write(record, read(record) + "\n独立 A 的复核\n")
        self.cli("verify", folder, success=False)
        extra = folder / "unexpected"
        write(extra, "unexpected")
        self.cli("seal", folder, success=False)
        extra.unlink()
        self.cli("seal", folder)
        self.cli("verify", folder)
        self.cli("seal", folder, success=False)
        self.assertEqual(original, read(folder.parent / "before.json"))
        write(record, "被改动")
        self.cli("verify", folder, success=False)

    def test_resume_verification_only_allows_expected_diff(self):
        folder = self.fixture()
        before = snapshot(folder, True)
        transfer = Transfer(acknowledged=IDENTITY)
        self.assertTrue(transfer.grant(IDENTITY, stopped=True, permitted=True))
        apply_demo_fix(folder, transfer, before)
        self.cli("verify", folder, success=False)
        self.cli("verify", folder, "--resumed")
        write(folder / "demo-list/README.md", "覆盖")
        self.cli("verify", folder, "--resumed", success=False)

    def test_all_scenarios_no_external_actions(self):
        run = subprocess.run
        commands = []

        def observe(args, **kwargs):
            commands.append(args)
            return run(args, **kwargs)

        with patch("subprocess.run", side_effect=observe):
            report = simulate()
        self.assertFalse(report["01-D"]["old_permission_accepted"])
        self.assertTrue(report["01-E"]["index_unchanged"])
        self.assertEqual(report["01-F"]["signals"], "未知")
        self.assertNotIn(str(Path.home()), json.dumps(report, ensure_ascii=False))
        self.assertNotIn("threadbaton-wait-", json.dumps(report))
        for command in commands:
            if command[0] == "git":
                self.assertNotIn("push", command)
            else:
                self.assertEqual(command[:6], [sys.executable, "-E", "-s", "-B", "-m", "unittest"])

    def test_non_git_does_not_call_git(self):
        with patch.object(exercise, "git", side_effect=AssertionError):
            folder = self.fixture(False)
            before = snapshot(folder, False)
            self.assertEqual(inspect_demo(folder, before)["signals"], "未知")
            self.assertEqual(compare(before, snapshot(folder, False)), [])

    def test_ambiguous_instruction_stops_review(self):
        folder = self.fixture(False)
        path = folder / "demo-list/requirements.md"
        write(path, read(path).replace("已撤回", "生效"))
        with self.assertRaisesRegex(ValueError, "不唯一"):
            inspect_demo(folder, snapshot(folder, False))

    def test_conflicting_receipts_never_launch(self):
        folder = self.fixture(False)
        starts = folder / "runs/R17/launches.txt"
        write(starts, read(starts) * 2)
        before = snapshot(folder, False)
        with patch("subprocess.run", side_effect=AssertionError), self.assertRaisesRegex(ValueError, "R17"):
            inspect_demo(folder, before)
        compare(before, snapshot(folder, False))

    def test_reject_stale_test_evidence(self):
        folder = self.fixture(False)
        for key in (CODE, TEST):
            with self.subTest(key=key):
                path = folder / key
                original = read(path)
                write(path, original + "\n")
                with self.assertRaisesRegex(ValueError, "D2 .*已变"):
                    inspect_demo(folder, snapshot(folder, False))
                write(path, original)

    def test_git_environment_and_staging(self):
        with patch.dict(os.environ, {"GIT_DIR": "/invalid", "GIT_INDEX_FILE": "/invalid/index"}):
            folder = self.fixture()
        before = snapshot(folder, True)
        git(folder / "demo-list", "add", "README.md")
        after = snapshot(folder, True)
        self.assertEqual(before["files"], after["files"])
        with self.assertRaisesRegex(ValueError, "index"):
            compare(before, after)

    def test_prevent_unapproved_and_stale_writes(self):
        folder = self.fixture()
        before = snapshot(folder, True)
        transfer = Transfer(acknowledged=IDENTITY)
        with self.assertRaisesRegex(ValueError, "写入权"):
            apply_demo_fix(folder, transfer, before)
        compare(before, snapshot(folder, True))
        self.assertTrue(transfer.grant(IDENTITY, stopped=True, permitted=True))
        write(folder / "demo-list/README.md", "用户再次修改")
        with self.assertRaisesRegex(ValueError, "README.md"):
            apply_demo_fix(folder, transfer, before)
        self.assertEqual(read(folder / "demo-list/README.md"), "用户再次修改")
        self.assertEqual(snapshot(folder, True)["files"][CODE], before["files"][CODE])

    def test_protected_changes_will_be_detected(self):
        folder = self.fixture()
        before = snapshot(folder, True)
        for name in ("demo-list/README.md", TEST, "runs/R17/status.txt", "demo-list/new"):
            path = folder / name
            original = read(path) if path.exists() else None
            write(path, "different")
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, name):
                compare(before, snapshot(folder, True))
            if original is not None:
                write(path, original)

    def test_permission_requires_current_review_stopped_writer_and_user(self):
        self.assertFalse(Transfer().grant(IDENTITY, stopped=True, permitted=True))
        t = Transfer(acknowledged=IDENTITY)
        self.assertFalse(t.grant(IDENTITY, stopped=False, permitted=True))
        self.assertFalse(t.grant(IDENTITY, stopped=True, permitted=False))
        for stale in ("other / 03 / 2", "demo-export / 02 / 2", "demo-export / 03 / 1"):
            self.assertFalse(t.grant(stale, stopped=True, permitted=True))
        self.assertTrue(t.grant(IDENTITY, stopped=True, permitted=True))
        self.assertFalse(t.grant(IDENTITY, stopped=True, permitted=True))


if __name__ == "__main__":
    unittest.main()
