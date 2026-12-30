"""Real Git checkouts and the installed Skill. Desktop settings are synthetic."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from scripts.build_skill import NAME, build
from threadbaton.desktop_handoff import DesktopHandoffRequest, native_desktop_handoff_message
from threadbaton.worktree import expectation, inspect_checkout, review_checkout


class WorktreeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.root = self.base / "主 仓库"
        self.root.mkdir()
        self.env = dict(PATH=os.environ["PATH"], HOME=str(self.base),
                        CODEX_HOME=str(self.base), CODEX_THREAD_ID="a" * 36,
                        GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        self.git(self.root, "init", "-q", "-b", "main")
        (self.root / "code").write_text("original")
        self.git(self.root, "add", "code")
        self.git(self.root, "commit", "-qm", "baseline")
        self.head = self.git(self.root, "rev-parse", "HEAD").decode().strip()

    def git(self, cwd, *args):
        return subprocess.check_output(
            ["git", "--no-optional-locks", "-c", "core.hooksPath=/dev/null",
             "-c", "user.name=Test", "-c", "user.email=test@example.invalid", *args],
            cwd=cwd, env=self.env, stderr=subprocess.PIPE)

    def linked(self, name, *options):
        path = self.base / name
        self.git(self.root, "worktree", "add", "-q", *options, path, "HEAD")
        return path

    def install(self, root):
        build(self.base / "trial.zip")
        with ZipFile(self.base / "trial.zip") as archive:
            archive.extractall(self.base)
        subprocess.check_output(["/bin/bash", self.base / NAME / "安装.command", root],
                                env=self.env)
        self.script = root / ".agents/skills/threadbaton/scripts/commands.py"

    def command(self, cwd, *args, surface="desktop", ok=True):
        thread = self.env["CODEX_THREAD_ID"]
        folder = self.base / "sessions"
        folder.mkdir(exist_ok=True)
        events = [
            ("session_meta", dict(id=thread, cwd=str(cwd), originator="Codex Desktop")),
            ("event_msg", dict(type="task_started", turn_id="test")),
            ("turn_context", dict(turn_id="test", cwd=str(cwd), model="example",
                                  effort="medium", sandbox_policy={"type": "workspace-write"},
                                  approval_policy="on-request"))]
        (folder / ("trial-" + thread + ".jsonl")).write_text(
            "".join(json.dumps(dict(type=t, payload=p)) + "\n" for t, p in events))
        result = subprocess.run([sys.executable, "-IB", self.script, *args, "--surface", surface],
                                cwd=cwd, env=self.env, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0 if ok else 2, result.stderr)
        return json.loads(result.stdout) if ok else result.stderr

    def review(self, cwd, plan, **kwargs):
        return self.command(cwd, "review", "--expected", json.dumps(plan["expected_settings"]),
                            "--expected-checkout", json.dumps(plan["expected_checkout"]), **kwargs)

    def test_installed_linked_preserves_local_edits_and_index(self):
        root = self.linked("关联 工作树", "-b", "topic/修复")
        self.install(root)
        code = root / "code"
        code.write_text("staged")
        self.git(root, "add", "code")
        code.write_text("edited")
        (root / "draft").write_text("draft")
        index = Path(self.git(root, "rev-parse", "--absolute-git-dir").decode().strip()) / "index"

        def snapshot():
            return (index.read_bytes(), code.read_bytes(), (root / "draft").read_bytes(),
                    self.git(root, "status", "--porcelain", "-uall"),
                    self.git(root, "worktree", "list", "--porcelain", "-z"))

        before = snapshot()
        plan = self.command(root, "prepare")
        local = plan["checkout"]
        self.assertEqual((local["kind"], local["main_root"], local["worktree_root"]),
                         ("linked", str(self.root), str(root)))
        record = plan["expected_checkout"]
        self.assertEqual((record["branch"], record["head"]), ("topic/修复", self.head))
        self.assertNotIn(str(self.base), json.dumps(record, ensure_ascii=False))
        self.assertEqual(self.command(root, "handoff")["expected_checkout"], record)
        result = self.review(root, plan)
        self.assertTrue(result["review_verified"])
        self.assertEqual(result["after_review"], "wait")
        self.assertTrue(self.review(root, plan, surface="cli")["checkout_verified"])
        self.assertFalse(self.review(self.root, plan)["review_verified"])
        self.assertEqual(before, snapshot())

    def test_branch_detach_and_commit_drift_in_place(self):
        self.install(self.root)
        plan = self.command(self.root, "handoff")
        self.assertEqual(plan["expected_checkout"]["kind"], "main")
        self.assertTrue(self.review(self.root, plan)["review_verified"])
        self.git(self.root, "switch", "-qc", "other")
        result = self.review(self.root, plan)
        self.assertTrue(result["settings_verified"])
        self.assertFalse(result["review_verified"])
        self.assertEqual(result["checkout_issues"], {"branch": "mismatch"})
        self.git(self.root, "switch", "-q", "--detach")
        self.assertIn("head_state", self.review(self.root, plan)["checkout_issues"])
        self.git(self.root, "switch", "-q", "main")
        self.git(self.root, "commit", "-qm", "new", "--allow-empty")
        self.assertEqual(self.review(self.root, plan)["checkout_issues"], {"head": "mismatch"})

    def test_different_detached_worktrees_at_same_commit(self):
        first = self.linked("first", "--detach")
        second = self.linked("second", "--detach")
        self.install(first)
        plan = self.command(first, "prepare")
        self.assertEqual(plan["checkout"]["head_state"], "detached")
        self.assertIsNone(plan["checkout"]["branch"])
        self.assertTrue(self.review(first, plan)["review_verified"])
        result = self.review(second, plan)
        self.assertFalse(result["review_verified"])
        self.assertTrue(result["settings_verified"])
        self.assertEqual(set(result["checkout_issues"]),
                         {"project_root_id", "worktree_root_id", "git_dir_id"})

    def test_clone_and_subdirectory(self):
        clone = self.base / "copy"
        self.git(self.base, "clone", "-q", "--no-local", self.root, clone)
        subdir = self.root / "src"
        subdir.mkdir()
        raw = json.dumps(expectation(inspect_checkout(self.root)))
        copy = review_checkout(inspect_checkout(clone), raw)
        self.assertIn("common_dir_id", copy["checkout_issues"])
        self.assertIn("main_root_id", copy["checkout_issues"])
        sub = review_checkout(inspect_checkout(subdir), raw)
        self.assertEqual(sub["checkout_issues"], {"project_root_id": "mismatch"})
        with patch.dict(os.environ, GIT_DIR=str(clone / ".git"), GIT_WORK_TREE=str(clone)):
            self.assertTrue(review_checkout(inspect_checkout(self.root), raw)["checkout_verified"])

    def test_replacement_at_identical_path(self):
        before = expectation(inspect_checkout(self.root))
        original = self.root.rename(self.base / "original")
        self.git(self.base, "clone", "-q", "--no-local", original, self.root)
        after = inspect_checkout(self.root)
        self.assertEqual((after["branch"], after["head"]), ("main", self.head))
        result = review_checkout(after, json.dumps(before))
        self.assertFalse(result["checkout_verified"])
        self.assertIn("git_dir_id", result["checkout_issues"])

    def test_old_or_invalid_record_never_passes(self):
        self.install(self.root)
        plan = self.command(self.root, "prepare")
        args = ("review", "--expected", json.dumps(plan["expected_settings"]))
        old = self.command(self.root, *args)
        self.assertTrue(old["settings_verified"])
        self.assertFalse(old["review_verified"])
        self.assertEqual(old["checkout_issues"], {"checkout": "missing"})
        for raw in ("null", "{}", json.dumps(dict(plan["expected_checkout"], extra=1))):
            self.assertFalse(self.command(self.root, *args, "--expected-checkout", raw)["review_verified"])
        self.command(self.root, *args, "--expected-checkout", '{"head":1,"head":2}', ok=False)
        self.command(self.root, "prepare", "--expected-checkout", "{}", ok=False)
        plan["expected_settings"]["model"] = "different"
        result = self.review(self.root, plan)
        self.assertTrue(result["checkout_verified"])
        self.assertFalse(result["review_verified"])

    def test_non_git_unknown_and_unborn(self):
        empty = self.base / "empty"
        empty.mkdir()
        self.assertEqual(inspect_checkout(empty)["kind"], "non_git")
        self.git(empty, "init", "-q", "-b", "initial")
        unborn = expectation(inspect_checkout(empty))
        self.assertEqual((unborn["head_state"], unborn["branch"], unborn["head"]),
                         ("unborn", "initial", None))
        self.assertTrue(review_checkout(inspect_checkout(empty), json.dumps(unborn))["checkout_verified"])
        with patch.dict(os.environ, PATH=""):
            self.assertEqual(inspect_checkout(empty)["kind"], "unknown")
        broken = self.base / "broken"
        broken.mkdir()
        (broken / ".git").write_text("gitdir: nowhere\n")
        self.assertEqual(inspect_checkout(broken)["kind"], "unknown")
        for kind in ("unknown", "non_git"):
            self.assertFalse(review_checkout(dict(kind=kind), "null")["checkout_verified"])

    def test_native_message_binds_current_worktree(self):
        root = self.linked("linked", "-b", "topic")

        def message(git_root):
            return native_desktop_handoff_message(DesktopHandoffRequest(
                "project", "context", "read only", project_root=str(root),
                git_root=str(git_root), handoff_mode="manual"))

        text = message(root)
        record = text.split("expected_checkout=", 1)[1].splitlines()[0]
        self.assertEqual(json.loads(record), expectation(inspect_checkout(root)))
        self.assertIn("--expected-checkout", text)
        with self.assertRaisesRegex(ValueError, "worktree_root"):
            message(self.root)
