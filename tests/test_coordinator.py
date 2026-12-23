import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from scripts.build_skill import NAME, ROOT, build
from threadbaton import coordination, coordinator, handoff_files
from threadbaton.desktop_observer import Blocked
from zipfile import ZipFile


def uid():
    return str(uuid4())


SETTINGS = dict(model="example", reasoning_effort="medium", sandbox="workspace-write",
                approval_policy="on-request")


def fixture(folder):
    root = folder / "开发 with spaces"
    root.mkdir()
    (root / "draft").write_text("initial")
    (root / ".gitignore").write_text("ignored.py\n")
    (root / ".threadbaton.json").write_text(json.dumps(
        dict(mode="automatic", agent="codex", surface="desktop")))
    for args in (["init", "-q"], ["add", "."],
                 ["-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                  "commit", "-qm", "start"]):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    (root / "draft").write_text("uncommitted")
    (root / "other").write_text("untracked")
    return root


class CoordinatorTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name).resolve()
        self.root = fixture(self.folder)
        self.plan = dict(goal="deliver", switch="milestone", check="syntax", steps=[
            dict(task="one", files=["one.py"]),
            dict(task="two", files=["two.py"], change="keep case"),
            dict(task="three", files=["three.json"])])
        self.owner = uid()
        self.project = uid()
        self.result = {}
        for stub in (patch.object(coordination, "database", return_value=self.folder / "private/db"),
                     patch.object(coordinator, "read_log"),
                     patch.object(coordinator, "project_policy", return_value={
                         "compaction_round_limit": 2, "context_window_threshold_percent": 75})):
            stub.start()
            self.addCleanup(stub.stop)

    def step(self, action, **kw):
        data = dict(action=action, run=self.result.get("run"), seq=self.result.get("seq"), **kw)
        self.result = coordinator.execute(self.root, data, self.owner)
        return self.result

    def begin(self):
        return self.step("start", authorized=True, plan=self.plan,
                         settings=SETTINGS, project=self.project)

    def launch(self):
        start = self.step("intent")
        self.assertNotIn(self.plan["goal"], start["prompt"])
        self.thread = uid()
        self.step("receipt", thread=self.thread)
        state = coordination.lookup(self.root)
        self.ticket = state["ticket"]
        root = str(self.root)
        self.sample = dict(
            id=self.thread, cwd=root, hostId="local", complete=True, source=self.owner,
            clean=True, model="example", reasoningEffort="medium", status="idle",
            turns=[dict(id=uid(), status="completed", compactions=[])],
            answer="TB_READY_" + self.ticket,
            commands=[dict(cwd=root, status="completed", exitCode=0,
                           command="pwd -P && git rev-parse --show-toplevel && git rev-parse HEAD",
                           output=dict(text=f"{root}\n{root}\n{state['head']}\n", truncated=False))])

    def identify(self):
        self.launch()
        for _ in range(2):
            self.step("sample", sample=self.sample)
        self.assertEqual(self.result["phase"], "identified")

    def propose(self, names, compactions=(), commands=()):
        msg = self.step("intent")["prompt"]
        tid = uid()
        self.step("receipt", thread=self.thread, turn=tid)
        self.sample["turns"].insert(0, dict(id=tid, status="completed",
                                           compactions=list(compactions)))
        self.sample["answer"] = json.dumps(dict(ticket=self.ticket, summary="ready", files=names))
        self.sample["commands"] = list(commands)
        for _ in range(2):
            self.step("sample", sample=self.sample)
        self.assertEqual(self.result["phase"], "proposed")
        return msg

    def retire(self):
        self.step("intent")
        self.step("receipt", thread=self.thread, archived=True)
        self.step("archive_checked", thread=self.thread)

    def test_chain_requires_retirement_and_carries_exact_history(self):
        self.begin()
        result = {}
        for index, (name, body) in enumerate([("one.py", "one=1\n"), ("two.py", "two=2\n"),
                                               ("three.json", '{"ok":true}')]):
            self.identify()
            msg = self.propose({name: body})
            if index:
                self.assertIn("keep case", msg)
                self.assertIn(handoff_files.sha(b"one=1\n"), msg)
                self.assertIn("one=1", msg)
                self.assertNotIn("uncommitted", msg)
            self.assertFalse((self.root / name).exists())
            with self.assertRaises(Blocked):
                self.step("apply")
            self.retire()
            self.assertFalse((self.root / name).exists())
            result = self.step("apply")
            self.assertEqual((self.root / name).read_text(), body)
            self.assertEqual(result["steps_done"], index + 1)
        self.assertEqual(result["phase"], "done")
        self.assertEqual(len(set(result["workers"])), 3)
        self.assertEqual((self.root / "draft").read_text(), "uncommitted")
        self.assertEqual((self.root / "other").read_text(), "untracked")
        with self.assertRaises(Blocked):
            self.step("intent")

    def test_original_requirements_not_worker_controlled(self):
        self.begin()
        self.identify()
        with self.assertRaises(Blocked):
            self.propose({"other.py": "x=0"})
        self.assertFalse((self.root / "other.py").exists())
        self.assertEqual(coordination.lookup(self.root)["phase"], "working")

    def test_command_success_does_not_grant_access(self):
        self.begin()
        self.identify()
        with self.assertRaisesRegex(Blocked, "unexpected_worker_command"):
            self.propose({"one.py": "a=1"}, commands=[
                dict(command="unexpected_program", cwd=str(self.root), status="completed", exitCode=0)])
        self.assertFalse((self.root / "one.py").exists())

    def test_oversized_desktop_brief_rejected_before_sending(self):
        self.begin()
        self.identify()
        self.propose({"one.py": "#" + "x" * 32000})
        self.retire()
        self.step("apply")
        self.identify()
        with self.assertRaisesRegex(Blocked, "desktop_brief_too_large"):
            self.step("intent")
        self.assertEqual(coordination.lookup(self.root)["phase"], "identified")

    def test_proposal_shape_and_syntax(self):
        raw = dict(ticket="A", summary="done", files={"one.py": "v=1\n"})
        check = lambda data: handoff_files.proposal(data, "A", ["one.py"])
        self.assertEqual(check(json.dumps(raw)), raw)
        for bad in (dict(ticket="b"), dict(summary=""), dict(files={"one.py": ""}),
                    dict(files={"one.py": "not valid @@"}), dict(commands=["unsafe"])):
            with self.assertRaises((Blocked, SyntaxError)):
                check(json.dumps(dict(raw, **bad)))
        with self.assertRaises(Blocked):
            check('{"ticket":"B","ticket":"A","summary":"ok","files":{"one.py":"x=1"}}')

    def test_existing_dirty_ignored_and_traversal_rejected(self):
        (self.root / "link").symlink_to(self.folder)
        with self.assertRaises(Blocked):
            self.begin()
        (self.root / "link").unlink()
        for name in ("../out", "/out", "draft", "other", ".git/config", ".env", "ignored.py",
                     "TWO.py", "bad\n.py", "missing/file"):
            with self.subTest(name=name), self.assertRaises(Blocked):
                self.plan["steps"][0]["files"] = [name]
                self.begin()
        self.assertFalse((self.folder / "out").exists())

    def test_changed_input_stops_before_application(self):
        self.begin()
        self.identify()
        self.propose({"one.py": "v=1"})
        self.retire()
        (self.root / "draft").write_text("newer")
        with self.assertRaisesRegex(Blocked, "checkout_changed"):
            self.step("apply")
        self.assertFalse((self.root / "one.py").exists())

    def test_external_file_race_never_overwrites(self):
        self.begin()
        self.identify()
        self.propose({"one.py": "v=1"})
        self.retire()
        path = self.root / "one.py"
        original = handoff_files.write_new

        def interleave(*args):
            path.write_text("user")
            return original(*args)

        with patch.object(handoff_files, "write_new", side_effect=interleave):
            with self.assertRaises(Blocked):
                self.step("apply")
        self.assertEqual(path.read_text(), "user")
        self.assertEqual(coordination.lookup(self.root)["phase"], "applying")
        with self.assertRaises(Blocked):
            self.step("apply")

    def test_two_compactions_are_a_separate_gate(self):
        self.plan["switch"] = "compaction"
        self.begin()
        self.identify()
        self.propose({"one.py": "v=1"}, ["e1", "e2"])
        self.retire()
        self.assertEqual(self.step("apply")["phase"], "ready")
        self.identify()
        self.propose({"two.py": "v=2"}, ["e1"])
        self.retire()
        self.assertEqual(self.step("apply")["reason"], "compaction_not_observed")
        with self.assertRaises(Blocked):
            self.step("intent")

    def test_failed_or_absent_tests_do_not_publish(self):
        self.plan["check"] = "unittest"
        self.begin()
        self.identify()
        self.propose({"one.py": "v=1\n"})
        self.retire()
        with self.assertRaisesRegex(Blocked, "tests_not_passed"):
            self.step("apply")
        self.assertFalse((self.root / "one.py").exists())

    def test_real_tests_run_in_separate_copy(self):
        self.plan.update(check="unittest", steps=[
            dict(task="one", files=["one.py", "test_one.py"])])
        self.begin()
        self.identify()
        self.propose({"one.py": "v=1\n", "test_one.py": (
            "import unittest, os, one\nclass Check(unittest.TestCase):\n"
            " def test_value(self):\n  self.assertFalse(os.path.exists('draft'))\n"
            "  self.assertEqual(one.v, 1)\n")})
        self.retire()
        self.assertEqual(self.step("apply")["result"]["tests"], 1)

    def test_wrong_owner_and_duplicate_issuance(self):
        r = self.begin()
        request = dict(action="intent", run=r["run"], seq=r["seq"])
        with self.assertRaises(Blocked):
            coordinator.execute(self.root, request, uid())
        self.step("intent")
        with self.assertRaises(Blocked):
            coordinator.execute(self.root, request, self.owner)
        with self.assertRaises(Blocked):
            self.begin()

    def checkpoint(self):
        return coordination.public_status(self.root)["checkpoint"]

    def control(self, action):
        return coordination.control(self.root, action, self.owner, self.checkpoint())

    def resume(self):
        return self.step("resume", checkpoint=self.checkpoint(), project=self.project,
                         authorized=True)

    def test_pause_and_resume_same_worker_without_retransmission(self):
        self.begin()
        self.identify()
        self.propose({"one.py": "one=1"})
        self.control("pause")
        with self.assertRaises(Blocked):
            self.step("intent")
        self.assertEqual(self.resume()["phase"], "working")
        for _ in range(2):
            self.step("sample", sample=self.sample)
        self.assertEqual(self.result["phase"], "proposed")
        self.assertEqual(self.result["workers"], [self.thread])
        self.retire()
        self.step("apply")
        self.assertEqual((self.root / "one.py").read_text(), "one=1")

    def test_pause_rechecks_identity_and_revocation_is_permanent(self):
        self.begin()
        self.identify()
        self.control("pause")
        self.assertEqual(self.resume()["phase"], "identifying")
        self.control("stop")
        with self.assertRaisesRegex(Blocked, "revoked"):
            self.resume()
        self.assertEqual(self.control("close")["phase"], "stopped")
        with self.assertRaises(Blocked):
            self.resume()

    def test_pause_during_creation_preserves_single_late_receipt(self):
        self.begin()
        self.step("intent")
        self.control("pause")
        with self.assertRaisesRegex(Blocked, "unknown_outcome"):
            self.resume()
        thread = uid()
        request = dict(action="receipt", thread=thread, run=self.result["run"], seq=self.result["seq"])
        result = coordinator.execute(self.root, request, self.owner)
        self.assertTrue(result["paused"])
        with self.assertRaises(Blocked):
            coordinator.execute(self.root, request, self.owner)
        self.assertEqual(self.resume()["workers"], [thread])

    def test_stop_after_intent_prevents_dispatch(self):
        self.begin()
        self.step("intent")
        self.control("stop")
        with self.assertRaisesRegex(Blocked, "stale"):
            self.step("dispatch")

    def test_dispatch_once_and_preserve_late_receipt(self):
        self.begin()
        self.step("intent")
        self.step("dispatch")
        with self.assertRaisesRegex(Blocked, "unbound_dispatch"):
            self.step("dispatch")
        self.control("pause")
        thread = uid()
        self.step("receipt", thread=thread)
        self.assertEqual(self.resume()["workers"], [thread])

    def test_edit_after_intent_prevents_dispatch(self):
        self.begin()
        self.step("intent")
        (self.root / "draft").write_text("a new edit")
        with self.assertRaisesRegex(Blocked, "checkout_changed"):
            self.step("dispatch")

    def test_stop_during_test_aborts_write(self):
        self.plan["check"] = "unittest"
        self.begin()
        self.identify()
        self.propose({"one.py": "v=1"})
        self.retire()

        def stop(*args):
            self.control("stop")
            return 1

        with patch.object(handoff_files, "run_tests", side_effect=stop):
            with self.assertRaises(Blocked):
                self.step("apply")
        self.assertFalse((self.root / "one.py").exists())
        with self.assertRaises(Blocked):
            self.resume()

    def test_pause_before_apply_no_restart_when_checkout_changed(self):
        self.begin()
        self.identify()
        self.propose({"one.py": "v=1"})
        self.retire()
        self.control("pause")
        (self.root / "other").write_text("new")
        with self.assertRaisesRegex(Blocked, "checkout_changed"):
            self.resume()
        self.assertFalse((self.root / "one.py").exists())

    def test_stopped_ready_session_rejects_old_request_after_new_start(self):
        first = self.begin()
        self.assertEqual(self.control("stop")["phase"], "stopped")
        self.begin()
        with self.assertRaises(Blocked):
            coordinator.execute(self.root, dict(action="intent", run=first["run"],
                                               seq=first["seq"]), self.owner)

    def test_lost_send_or_archive_receipt_not_reissued(self):
        self.begin()
        self.identify()
        self.step("intent")
        self.control("pause")
        with self.assertRaisesRegex(Blocked, "unknown_outcome"):
            self.resume()
        self.step("receipt", thread=self.thread, turn=uid())
        self.assertTrue(self.result["paused"])
        self.assertEqual(self.resume()["phase"], "working")
        self.control("stop")
        self.control("close")
        self.begin()
        self.identify()
        self.propose({"one.py": "one=1"})
        self.step("intent")
        self.control("pause")
        with self.assertRaisesRegex(Blocked, "unknown_outcome"):
            self.resume()
        self.assertFalse((self.root / "one.py").exists())

    def test_wrong_checkpoint_owner_or_project_cannot_continue(self):
        self.begin()
        checkpoint = self.checkpoint()
        for owner, token in ((uid(), checkpoint), (self.owner, "unrelated")):
            with self.assertRaises(Blocked):
                coordination.control(self.root, "stop", owner, token)
        self.control("pause")
        for change in (dict(checkpoint="other"), dict(project=uid()), dict(authorized=False)):
            args = dict(checkpoint=checkpoint, project=self.project, authorized=True)
            with self.assertRaises(Blocked):
                self.step("resume", **dict(args, **change))

    def test_uncertain_application_cannot_replay(self):
        self.begin()
        self.identify()
        self.propose({"one.py": "x=1"})
        self.retire()
        with patch.object(handoff_files, "write_new", side_effect=OSError):
            with self.assertRaises(OSError):
                self.step("apply")
        self.control("pause")
        with self.assertRaisesRegex(Blocked, "unknown_outcome"):
            self.resume()

    def test_inactive_known_checkpoint_can_be_rechecked(self):
        self.begin()
        self.identify()
        with self.assertRaisesRegex(Blocked, "already_running"):
            self.resume()
        with patch("threadbaton.coordinator.time.time", return_value=coordination.lookup(
                self.root)["updated"] + 31):
            self.assertEqual(self.resume()["phase"], "identifying")

    def test_no_task_data_retained_after_completion(self):
        self.plan["steps"] = self.plan["steps"][:1]
        self.begin()
        self.identify()
        self.propose({"one.py": "v=1"})
        self.retire()
        self.assertEqual(self.step("apply")["phase"], "done")
        state = coordination.lookup(self.root)
        for field in ("plan", "changes", "proposal", "ticket"):
            self.assertNotIn(field, state)
        self.assertNotIn("summary", state["records"][0])

    def test_compaction_disagreement_cannot_advance(self):
        self.begin()
        self.identify()
        self.sample["timing"] = dict(count=1, max_gap=1)
        with self.assertRaisesRegex(Blocked, "watch_disagreement"):
            self.propose({"one.py": "x=1"})


    def test_mode_change_rechecked_before_sending(self):
        self.begin()
        self.identify()
        (self.root / ".threadbaton.json").write_text("{}")
        with self.assertRaisesRegex(Blocked, "automatic_disabled"):
            self.step("intent")


@unittest.skipUnless(shutil.which("node"), "Node required for the mock Desktop transport")
class AdapterTest(unittest.TestCase):
    def test_installed_adapter_without_checkout(self):
        self.run_adapter()

    def test_native_rejection_is_distinct_from_missing_receipt(self):
        for error in ("create", "send", "archive", "unknown"):
            with self.subTest(error=error):
                self.run_adapter(error)

    def run_adapter(self, error=None):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp).resolve()
            root = fixture(folder)
            archive = folder / "package.zip"
            build(archive)
            with ZipFile(archive) as z:
                z.extractall(folder)
            subprocess.run(["/bin/bash", str(folder / NAME / "安装.command"), str(root)],
                           capture_output=True, check=True)
            owner = uid()
            env = dict(os.environ, HOME=str(folder), CODEX_HOME=str(folder / "logs"),
                       CODEX_THREAD_ID=owner)
            try:
                args = ["node", str(ROOT / "tests/desktop_host.js")]
                run = subprocess.run(args + ([error] if error else []),
                                     env=env, cwd=root, capture_output=True, timeout=60, text=True)
                self.assertEqual(run.returncode, 0, run.stderr)
                if error:
                    status = coordination.public_status(root)
                    self.assertEqual(status["pending_receipt"], error == "unknown")
                    self.assertEqual(status["phase"], {"create": "stopped",
                        "unknown": "creating"}.get(error, "blocked"))
                    self.assertEqual(status["reason"], None if error == "unknown" else
                                     "desktop_approval_unavailable")
                    self.assertEqual(status["steps_done"], 0)
                    return
                self.assertEqual(json.loads(run.stdout)["phase"], "done")
                self.assertEqual((root / "second.py").read_text(), "value=2\n")
            finally:
                path = coordination.database(root)
                if path.exists() and coordination.lookup(root)["owner"] == owner:
                    path.unlink()
