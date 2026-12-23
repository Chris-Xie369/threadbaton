"""CLI transport, file inheritance, stopping and installed-package regressions."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4
from zipfile import ZipFile

from scripts.build_skill import NAME, build
from threadbaton import cli_relay as cli, coordination as ledger, coordinator
from threadbaton.desktop_observer import Blocked


def uid():
    return str(uuid4())


def events(answer):
    return [dict(type="thread.started", thread_id=uid()), dict(type="turn.started"),
            dict(type="item.completed", item=dict(type="agent_message", text=answer,
                                                 phase="final_answer")),
            dict(type="turn.completed")]


def encoded(rows):
    return b"\n".join(json.dumps(row).encode() for row in rows)


def output(text, names, **kwargs):
    data = json.loads(text.splitlines()[-1])
    i = data["brief"]["step"]
    return uid(), json.dumps(dict(ticket=data["ticket"], summary="done" + str(i),
                                  files={name: "value = %d\n" % i for name in names}))


class TransportTests(unittest.TestCase):
    def test_complete_final_required(self):
        rows = events("hello")
        self.assertEqual(cli.parse_events(encoded(rows)), (rows[0]["thread_id"], "hello"))
        for bad in (rows[1:], rows[:-1], rows + rows, rows[:2] + rows[2:3] + rows[2:],
                    rows[:2] + [dict(type="error")] + rows[2:]):
            with self.assertRaises(Blocked):
                cli.parse_events(encoded(bad))

    def test_cli_refuses_unexpected_actions(self):
        for action in ("command_execution", "file_change", "mcp_tool_call", "web_search",
                       "collab_tool_call", "unknown"):
            rows = events("never")
            rows.insert(2, dict(type="item.completed", item=dict(type=action)))
            with self.assertRaisesRegex(Blocked, "unexpected_worker_action"):
                cli.parse_events(encoded(rows))

    def test_residual_group_means_not_retired(self):
        with patch("os.killpg") as kill:
            with self.assertRaisesRegex(Blocked, "worker_still_running"):
                cli.check_exit(12)
            kill.assert_called_once_with(12, 0)

    def test_failed_exit_even_with_json_output(self):
        with tempfile.TemporaryDirectory() as folder:
            exe = Path(folder) / "codex"
            exe.write_bytes(b"#!/bin/sh\ncat <<'END'\n" + encoded(events("ok")) + b"\nEND\nexit 1\n")
            exe.chmod(0o700)
            with patch("shutil.which", return_value=str(exe)):
                with self.assertRaisesRegex(Blocked, "codex_exec_failed"):
                    cli.invoke("no output", ["a.py"])

    def test_timeout_stops_only_the_own_worker(self):
        with tempfile.TemporaryDirectory() as folder:
            exe = Path(folder) / "codex"
            exe.write_text("#!/bin/sh\nexec /bin/sleep 20\n")
            exe.chmod(0o700)
            with patch("shutil.which", return_value=str(exe)):
                with self.assertRaises(subprocess.TimeoutExpired):
                    cli.invoke("timeout", ["a.py"], timeout=0.1)


class CLITests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name).resolve()
        self.root = self.folder / "测试 repo"
        self.root.mkdir()
        self.config = self.root / ".threadbaton.json"
        self.config.write_text(json.dumps(dict(mode="automatic", agent="codex", surface="cli")))
        self.draft = self.root / "notes.txt"
        self.draft.write_text("original")
        for args in (["init", "-q"], ["add", "."],
                     ["-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                      "commit", "-qm", "initial"]):
            subprocess.run(["git", *args], cwd=self.root, capture_output=True, check=True)
        self.draft.write_text("NOT-TO-BE-SHARED")
        (self.root / "draft").write_text("untouched")
        self.plan = dict(goal="keep this goal", switch="milestone", check="syntax", steps=[
            dict(task="one", files=["one.py"]),
            dict(task="two", change="now blue", files=["two.py"]),
            dict(task="three", files=["three.py"])])
        self.confirm = cli.preview(self.root, self.plan)["confirm"]
        self.addCleanup(ledger.database(self.root).unlink, missing_ok=True)

    def start(self, invoke=output, report=lambda data: None):
        with patch.object(cli, "invoke", side_effect=invoke):
            return cli.run(self.root, self.plan, self.confirm, report=report)

    def test_preview_does_not_authorize_another_plan(self):
        self.assertFalse(ledger.database(self.root).exists())
        self.plan["goal"] = "other"
        with self.assertRaisesRegex(Blocked, "preview_and_confirm_plan"):
            self.start()
        self.assertFalse(ledger.database(self.root).exists())

    def test_no_implicit_switch_or_test_permission(self):
        self.plan["switch"] = "compaction"
        with self.assertRaisesRegex(Blocked, "requires_milestones"):
            cli.preview(self.root, self.plan)
        self.plan.update(switch="milestone", check="unittest")
        self.confirm = cli.preview(self.root, self.plan)["confirm"]
        with self.assertRaisesRegex(Blocked, "tests_not_authorized"):
            self.start()

    def test_never_runs_for_desktop_or_manual(self):
        for surface, mode in (("desktop", "automatic"), ("cli", "manual"), ("cli", "assisted")):
            self.config.write_text(json.dumps(dict(agent="codex", surface=surface, mode=mode)))
            with self.assertRaisesRegex(Blocked, "automatic_disabled"):
                self.start()

    def test_three_workers_inherit_latest_brief(self):
        prompts = []

        def observe(text, names, **kwargs):
            self.assertNotIn("NOT-TO-BE-SHARED", text)
            prompts.append(json.loads(text.splitlines()[-1]))
            return output(text, names)

        result = self.start(observe)
        self.assertEqual(result["phase"], "done")
        self.assertEqual(result["steps_done"], 3)
        self.assertIsNone(result["count"])
        self.assertFalse(result["monitoring"])
        self.assertEqual(len({p["ticket"] for p in prompts}), 3)
        self.assertEqual(prompts[0]["brief"]["changes"], [])
        self.assertEqual(prompts[2]["brief"]["changes"], ["now blue"])
        self.assertEqual(prompts[2]["brief"]["goal"], "keep this goal")
        self.assertEqual(prompts[2]["history"][1]["summary"], "done2")
        self.assertEqual(prompts[2]["previous"], {"one.py": "value = 1\n", "two.py": "value = 2\n"})
        s = ledger.lookup(self.root)
        self.assertTrue(all(w["exited"] and "archived" not in w for w in s["workers"]))
        self.assertEqual([r["revision"] for r in s["records"]], [1, 2, 2])
        self.assertNotIn("plan", s)
        self.assertNotIn("done2", json.dumps(s))

    def test_changed_workspace_before_answer_freezes(self):
        def edit(text, names, **kwargs):
            self.draft.write_text("new user edit")
            return output(text, names)
        with self.assertRaisesRegex(Blocked, "checkout_changed"):
            self.start(edit)
        self.assertEqual(self.draft.read_text(), "new user edit")
        self.assertFalse((self.root / "one.py").exists())

    def test_duplicate_thread_refused(self):
        thread = uid()
        with self.assertRaisesRegex(Blocked, "not_fresh"):
            self.start(lambda text, names, **kwargs: (thread, output(text, names)[1]))
        self.assertTrue((self.root / "one.py").exists())
        self.assertFalse((self.root / "two.py").exists())

    def test_missing_outcome_is_not_retried(self):
        with self.assertRaisesRegex(Blocked, "lost_receipt"):
            self.start(Blocked("lost_receipt"))
        result = cli.status(self.root)
        self.assertTrue(result["pending_receipt"])
        checkpoint = result["checkpoint"]
        with self.assertRaisesRegex(Blocked, "unknown_outcome"):
            cli.resume(self.root, checkpoint)
        with self.assertRaisesRegex(Blocked, "checkout_busy"):
            self.start()
        with self.assertRaisesRegex(Blocked, "stop_before_close"):
            cli.control(self.root, "close", checkpoint)
        cli.control(self.root, "stop", checkpoint)
        self.assertEqual(cli.control(self.root, "close", checkpoint)["phase"], "stopped")

    def test_paused_receipt_resumes_without_second_call(self):
        def pause(text, names, **kwargs):
            cli.control(self.root, "pause", cli.status(self.root)["checkpoint"])
            return output(text, names)
        result = self.start(pause)
        self.assertTrue(result["paused"])
        self.assertFalse((self.root / "one.py").exists())
        s = ledger.lookup(self.root)
        with self.assertRaisesRegex(Blocked, "not_retired"):
            coordinator.apply_files(self.root, s, s["owner"])
        with patch.object(cli, "invoke", side_effect=output) as worker:
            done = cli.resume(self.root, result["checkpoint"])
        self.assertEqual(worker.call_count, 2)
        self.assertEqual(done["phase"], "done")

    def test_stopped_receipt_cannot_write_or_restart(self):
        def stop(text, names, **kwargs):
            cli.control(self.root, "stop", cli.status(self.root)["checkpoint"])
            return output(text, names)
        result = self.start(stop)
        self.assertEqual(result["phase"], "stopped")
        self.assertFalse((self.root / "one.py").exists())
        with self.assertRaises(Blocked):
            cli.resume(self.root, result["checkpoint"])

    def test_progress_callback_stop_prevents_even_invocation(self):
        def cancel(row):
            if row["phase"] == "executing":
                cli.control(self.root, "stop", row["checkpoint"])
        with patch.object(cli, "invoke", side_effect=output) as worker:
            result = cli.run(self.root, self.plan, self.confirm, report=cancel)
        worker.assert_not_called()
        self.assertEqual(result["phase"], "stopped")
        self.assertFalse((self.root / "one.py").exists())

    def test_paused_before_revision_does_not_duplicate_change(self):
        def pause(row):
            if row["phase"] == "executing" and row["steps_done"] == 1:
                cli.control(self.root, "pause", row["checkpoint"])
        result = self.start(report=pause)
        self.assertTrue(result["paused"])
        self.assertEqual(result["phase"], "ready")
        self.assertEqual(ledger.lookup(self.root)["changes"], [])
        with patch.object(cli, "invoke", side_effect=output) as worker:
            cli.resume(self.root, result["checkpoint"])
        self.assertEqual(worker.call_count, 2)
        self.assertEqual([r["revision"] for r in ledger.lookup(self.root)["records"]], [1, 2, 2])

    def test_cancel_during_command_setup_prevents_process_creation(self):
        def cancel(command):
            cli.control(self.root, "stop", cli.status(self.root)["checkpoint"])
            return "/no-worker-should-launch"
        with patch("shutil.which", side_effect=cancel):
            result = cli.run(self.root, self.plan, self.confirm)
        self.assertEqual(result["phase"], "stopped")
        self.assertEqual(result["workers"], 0)

    def test_workspace_change_during_cli_setup_blocks_launch(self):
        def edit(command):
            self.draft.write_text("local change")
            return "/no-worker-should-launch"
        with patch("shutil.which", side_effect=edit):
            with self.assertRaisesRegex(Blocked, "checkout_changed"):
                cli.run(self.root, self.plan, self.confirm)
        self.assertEqual(self.draft.read_text(), "local change")
        self.assertFalse((self.root / "one.py").exists())

    def test_changed_outputs_during_pause_block_resume(self):
        def pause(text, names, **kwargs):
            if names == ["two.py"]:
                cli.control(self.root, "pause", cli.status(self.root)["checkpoint"])
            return output(text, names)
        result = self.start(pause)
        (self.root / "one.py").write_text("# changed")
        with self.assertRaisesRegex(Blocked, "checkout_changed"):
            cli.resume(self.root, result["checkpoint"])
        self.assertFalse((self.root / "two.py").exists())

    def test_installed_command_uses_independent_working_dirs(self):
        archive = self.folder / "package.zip"
        build(archive)
        with ZipFile(archive) as z:
            z.extractall(self.folder)
        subprocess.run(["/bin/bash", str(self.folder / NAME / "安装.command"), str(self.root)],
                       capture_output=True, check=True)
        exe = self.folder / "codex"
        exe.write_text("#!" + sys.executable + "\n" + """
import json, os, sys
from pathlib import Path
from uuid import uuid4
args = sys.argv[1:]
assert args[0] == "exec" and args[-1] == "-"
assert "--ephemeral" in args and "--ignore-user-config" in args
assert args[args.index("--sandbox")+1] == "read-only"
assert "shell_tool" in args and "hooks" in args
assert "CODEX_THREAD_ID" not in os.environ and not Path("draft").exists()
assert Path(".git").is_dir()
data = json.loads(sys.stdin.read().splitlines()[-1])
names = data["brief"]["files"]
shape = json.loads(Path(args[args.index("--output-schema")+1]).read_text())
assert names == shape["properties"]["files"]["required"]
reply = dict(ticket=data["ticket"], summary="simulated", files={n:"# OK" for n in names})
print(json.dumps(dict(type="thread.started", thread_id=str(uuid4()))))
print(json.dumps(dict(type="turn.started")))
print(json.dumps(dict(type="item.completed", item=dict(type="agent_message",
                 text=json.dumps(reply), phase="final_answer"))))
print(json.dumps(dict(type="turn.completed")))
""")
        exe.chmod(0o700)
        plan = self.root / "plan.json"
        plan.write_text(json.dumps(self.plan))
        env = dict(os.environ, PATH=str(self.folder) + os.pathsep + os.environ["PATH"],
                   HOME=str(self.folder), CODEX_THREAD_ID=uid())
        result = subprocess.run(
            [sys.executable, "-IB", ".agents/skills/threadbaton/scripts/cli_relay.py", "run",
             str(plan), "--confirm", self.confirm], env=env, cwd=self.root,
            text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(json.loads(result.stdout.splitlines()[-1])["phase"], "done")
        self.assertEqual((self.root / "three.py").read_text(), "# OK")
        self.assertNotIn("NOT-TO-BE-SHARED", result.stdout)
