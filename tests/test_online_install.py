"""An online install gets one directory, without the source tree or the ZIP wrapper."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from scripts.build_skill import NAME, ROOT
from scripts.sync_skill import check_skill


class OnlineInstallTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name).resolve()
        self.project = home / "项目 with spaces"
        self.project.mkdir()
        codex = home / "custom Codex home"
        self.env = dict(HOME=str(home), CODEX_HOME=str(codex), PATH=os.environ["PATH"],
                        GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        self.skill = codex / "skills/threadbaton"
        shutil.copytree(ROOT / "skills/threadbaton", self.skill, symlinks=True,
                        ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
        self.archive = ROOT / "dist" / (NAME + ".zip")

    def test_only_installed_directory_required(self):
        self.assertEqual(check_skill(self.archive, self.skill), 12)
        subprocess.run(["git", "init", "-q", "-b", "trial"], cwd=self.project,
                       env=self.env, check=True, capture_output=True)
        for surface in ("desktop", "cli"):
            with self.subTest(surface=surface):
                def run(*args):
                    return json.loads(subprocess.check_output(
                        [sys.executable, "-IB", self.skill / "scripts/commands.py",
                         *args, "--surface", surface], cwd=self.project, env=self.env))
                self.assertEqual(run("check")["effective_mode"], "manual")
                plan = run("prepare")
                self.assertEqual(plan["expected_checkout"]["branch"], "trial")
                review = run("review", "--expected-checkout", json.dumps(plan["expected_checkout"]))
                self.assertTrue(review["checkout_verified"])
                self.assertFalse(review["review_verified"])  # No live chat in this test.
                self.assertEqual(review["after_review"], "wait")
        self.assertEqual(list(self.project.iterdir()), [self.project / ".git"])
        self.assertEqual(check_skill(self.archive, self.skill), 12)

    def test_missing_changed_and_extra_files_are_detected(self):
        module = self.skill / "scripts/store.py"
        module.unlink()
        with self.assertRaisesRegex(ValueError, "store.py"):
            check_skill(self.archive, self.skill)
        module.write_text("stale")
        with self.assertRaisesRegex(ValueError, "store.py"):
            check_skill(self.archive, self.skill)
        shutil.copyfile(ROOT / "threadbaton/store.py", module)
        (self.skill / "extra.txt").write_text("local")
        with self.assertRaisesRegex(ValueError, "extra.txt"):
            check_skill(self.archive, self.skill)
