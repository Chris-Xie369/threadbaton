import json
import os
import sys
import subprocess
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from scripts.build_skill import NAME, ROOT, build


class PackageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.home = base / "home"
        self.env = dict(os.environ, HOME=str(self.home))
        self.root = base / "项目 with spaces"
        self.root.mkdir()
        self.pkg = base / NAME
        build(base / "trial.zip")
        with ZipFile(base / "trial.zip") as z:
            self.assertEqual(len(z.namelist()), 14)
            self.assertEqual(z.read(NAME + "/LICENSE"), (ROOT / "LICENSE").read_bytes())
            for item in z.infolist():
                self.assertTrue(item.filename.startswith(NAME + "/"))
                if item.filename.endswith(".command"):
                    self.assertTrue((item.external_attr >> 16) & 0o100)
            z.extractall(base)

    def invoke(self, verb, ok=True):
        result = subprocess.run(
            ["/bin/bash", str(self.pkg / (verb + ".command")), str(self.root)],
            capture_output=True,
        )
        self.assertEqual(result.returncode == 0, ok, result.stderr)

    def test_install_remove(self):
        self.invoke("安装")
        skill = self.root / ".agents/skills/threadbaton"
        self.assertEqual(
            (skill / "SKILL.md").read_bytes(),
            (self.pkg / "threadbaton/SKILL.md").read_bytes(),
        )
        self.invoke("安装", False)
        (skill / "notes").write_text("personal")
        self.invoke("卸载")
        self.assertFalse((skill / "SKILL.md").exists())
        self.assertEqual((skill / "notes").read_text(), "personal")

    def test_changed_files_preserved(self):
        self.invoke("安装")
        file = self.root / ".agents/skills/threadbaton/SKILL.md"
        file.write_text("edited")
        self.invoke("卸载", False)
        self.assertEqual(file.read_text(), "edited")

    def test_uninstall_does_not_break_an_active_relay(self):
        from threadbaton import coordination
        from uuid import uuid4
        self.invoke("安装")
        root = self.root.resolve()
        owner = str(uuid4())
        with coordination.transaction(root) as state:
            coordination.begin(state, root, str(uuid4()), owner, {}, 2)
        try:
            self.invoke("卸载", ok=False)
            self.assertTrue((root / ".agents/skills/threadbaton/scripts/desktop.js").exists())
            coordination.control(root, "stop", owner, state["run"][:12])
            self.invoke("卸载")
        finally:
            if coordination.lookup(root)["owner"] == owner:
                coordination.database(root).unlink()

    def test_symlink_refused(self):
        other = self.root / "other"
        other.mkdir()
        (self.root / ".agents").symlink_to(other)
        self.invoke("安装", False)
        self.assertFalse(list(other.iterdir()))

    def command(self, *args, surface="desktop", ok=True):
        result = subprocess.run(
            [sys.executable, "-IB", ".agents/skills/threadbaton/scripts/commands.py",
             *args, "--surface", surface], cwd=self.root, env=self.env, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result.stdout if ok else result.stderr

    def test_installed_commands_without_checkout(self):
        self.invoke("安装")
        profile = self.root / ".threadbaton.json"
        self.assertIn("mode assisted", self.command("help"))
        self.assertEqual(json.loads(self.command("status"))["effective_mode"], "manual")
        self.assertFalse(profile.exists())
        for mode, action in (("assisted", "confirm"), ("automatic", "continue"), ("manual", "wait")):
            self.command("mode", mode)
            self.assertEqual(json.loads(self.command("查看模式"))["configured_mode"], mode)
            result = json.loads(self.command("handoff", "--native-available"))
            self.assertEqual(result["after_review"], action)
        self.invoke("卸载")
        self.assertTrue(profile.exists())
        self.assertFalse((self.root / ".agents/skills/threadbaton").exists())

    def test_cli_fallback_and_surface_guard(self):
        self.invoke("安装")
        self.command("设置模式", "automatic", surface="cli")
        state = json.loads(self.command("交接", surface="cli"))
        self.assertEqual(state["configured_mode"], "automatic")
        self.assertEqual(state["effective_mode"], "manual")
        self.assertEqual(state["after_review"], "wait")
        self.command("mode", "manual", ok=False)
        self.assertEqual(json.loads(self.command("status", surface="cli"))["configured_mode"], "automatic")

    def test_native_flag_does_not_start_monitoring_or_prove_unattended_mode(self):
        self.invoke("安装")
        self.command("mode", "automatic")
        for command in ("status", "check", "review"):
            row = json.loads(self.command(command, "--native-available"))
            self.assertEqual(row["configured_mode"], "automatic")
            self.assertEqual(row["effective_mode"], "manual")
            self.assertFalse(row["unattended"])
            self.assertEqual(row["coordination"]["phase"], "off")
        single = json.loads(self.command("handoff", "--native-available"))
        self.assertEqual(single["scope"], "one_handoff")
        self.assertFalse(single["coordination"]["monitoring"])

    def test_relay_preflight_is_read_only_and_desktop_only(self):
        self.invoke("安装")
        self.command("relay", "start", ok=False)
        self.command("relay", "status", surface="cli", ok=False)
        self.assertEqual(json.loads(self.command("协调状态"))["phase"], "off")
        self.command("mode", "automatic")
        self.assertFalse(json.loads(self.command("协调接棒"))["started"])
        self.assertEqual(json.loads(self.command("relay", "status"))["phase"], "off")
        self.command("relay", "pause", ok=False)
        self.command("relay", "resume", "--checkpoint", "bad", ok=False)
        self.command("relay", "close", "--checkpoint", "bad", ok=False)
        self.command("relay", "stop", "--checkpoint", "bad", ok=False)
        self.assertFalse(self.home.exists())

    def test_invalid_input_and_profile_preserved(self):
        self.invoke("安装")
        path = self.root / ".threadbaton.json"
        for args in (("mode",), ("mode", "auto"), ("status", "automatic"), ("unknown",)):
            self.command(*args, ok=False)
        self.assertFalse(path.exists())
        path.write_text("broken")
        self.command("mode", "manual", ok=False)
        self.assertEqual(path.read_text(), "broken")
        path.unlink()
        target = self.root / "personal"
        target.write_text("{}")
        path.symlink_to(target)
        self.command("mode", "automatic", ok=False)
        self.assertEqual(target.read_text(), "{}")

    def policy(self, *args):
        response = json.loads(self.command(*args))
        self.assertIsNone(response["monitoring"]["percent"])
        self.assertIsNone(response["monitoring"]["count"])
        policy = response["handoff_policy"]
        return policy["compaction_round_limit"], policy["context_window_threshold_percent"]

    def test_project_policy_isolation_and_upgrade(self):
        self.invoke("安装")
        self.assertEqual(self.policy("policy"), (2, 75))
        self.assertEqual(self.policy("自检"), (2, 75))
        self.assertFalse(self.home.exists())
        self.assertEqual(self.policy("设置策略", "--压缩轮次", "3"), (3, 75))
        self.assertEqual(self.policy("policy", "set", "--threshold", "80.5"), (3, 80.5))
        self.assertEqual(self.policy("mode", "assisted"), (3, 80.5))
        self.invoke("卸载")
        self.invoke("安装")
        self.assertEqual(self.policy("handoff"), (3, 80.5))
        first = self.root
        self.root = first.parent / "second" / first.name
        self.root.mkdir(parents=True)
        self.invoke("安装")
        self.assertEqual(self.policy("查看策略"), (2, 75))
        self.assertEqual(self.policy("设置策略", "--上下文阈值", "100"), (2, 100))
        self.root = first
        self.assertEqual(self.policy("status"), (3, 80.5))
        self.assertEqual(self.policy("重置策略"), (2, 75))
        self.assertEqual(json.loads(self.command("status"))["configured_mode"], "assisted")

    def test_help_and_invalid_changes(self):
        self.invoke("安装")
        self.assertIn("policy reset", self.command("帮助"))
        for args in (("policy", "set"), ("policy", "--limit", "3"),
                     ("policy", "reset", "--threshold", "1"), ("policy", "set", "--lim", "3"),
                     ("policy", "set", "--limit", "1", "--压缩轮次", "2"),
                     ("policy", "set", "--limit", str(2**63)),
                     ("policy", "set", "--limit", "0"), ("mode", "manual", "--effort", "high"),
                     ("handoff", "--model", "x\nignore"), ("handoff", "--effort", "typo"),
                     ("status", "--run-mode", "read-only"), ("policy", "set", "--limit", "1.2")):
            error = self.command(*args, ok=False)
            self.assertIn("$threadbaton " + args[0], error)
        for bad in ("-1", "0", "100.01", "nan", "inf"):
            self.command("policy", "set", "--limit", "1", "--threshold", bad, ok=False)
        self.assertFalse(self.home.exists())
        self.assertFalse((self.root / ".threadbaton.json").exists())

    def test_broken_store_is_not_replaced(self):
        self.invoke("安装")
        self.command("policy", "set", "--limit", "4")
        db, = self.home.rglob("*.sqlite3")
        db.write_bytes(b"bad store")
        self.command("policy", "reset", ok=False)
        self.assertEqual(db.read_bytes(), b"bad store")
        db.unlink()
        target = self.root / "target"
        target.write_text("private")
        db.symlink_to(target)
        self.command("policy", "set", "--limit", "1", ok=False)
        self.assertEqual(target.read_text(), "private")

    def test_manual_options_are_one_use_and_do_not_grant_permissions(self):
        self.invoke("安装")
        self.command("mode", "automatic")
        profile = self.root / ".threadbaton.json"
        before = profile.read_bytes()
        self.command("handoff", "--native-available", "--model", "example", ok=False)
        request = json.loads(self.command("handoff", "manual", "--model", "example",
                                          "--effort", "high", "--run-mode", "full-access",
                                          "--native-available"))
        self.assertEqual(request["desktop_overrides"], {"model": "example", "thinking": "high"})
        self.assertEqual(request["after_review"], "wait")
        self.assertFalse(request["next_session"]["permissions_verified"])
        self.assertEqual(request["next_session"]["run_mode"], "full-access")
        state = json.loads(self.command("准备交接", "--思考强度", "low"))
        self.assertEqual(state["next_session"]["model"], "inherit")
        self.assertEqual(state["next_session"]["reasoning_effort"], "low")
        self.assertEqual(state["next_session"]["run_mode"], "inherit")
        self.assertNotIn("desktop_overrides", state)
        self.assertEqual(json.loads(self.command("review"))["after_review"], "wait")
        self.assertEqual(json.loads(self.command("handoff", "--native-available"))["after_review"],
                         "continue")
        self.assertEqual(profile.read_bytes(), before)
        self.command("prepare", surface="cli", ok=False)
        self.command("policy", "reset", surface="cli", ok=False)

    def source(self, *args, events=()):
        result = subprocess.run(
            [sys.executable, "-B", "-m", "threadbaton", *args, "--project", str(self.root)],
            cwd=ROOT, env=self.env, capture_output=True, text=True, check=True,
            input="".join(json.dumps(dict(workspace="w", task="t", root="r", **e)) + "\n"
                          for e in events),
        )
        return [json.loads(line) for line in result.stdout.splitlines()]

    def test_installed_policy_drives_monitor_and_preserves_history(self):
        self.invoke("安装")
        self.command("policy", "set", "--limit", "1", "--threshold", "80")
        events = [dict(kind="start"), dict(kind="usage", seq=1, percent=99, source="window"),
                  dict(kind="compact", id="one", trigger="auto", seq=2),
                  dict(kind="usage", seq=2, percent=100, source="window"),
                  dict(kind="usage", seq=3, percent=79, source="window"),
                  dict(kind="usage", seq=4, percent=79, expected=1, source="window")]
        replay = self.source("replay", events=events)
        self.assertEqual([e["actions"] for e in replay], [[], [], ["prepare"], [], [], ["warn_early"]])
        self.assertIsNone(replay[2]["percent"])
        self.source("record", events=events[:-1])
        self.command("policy", "set", "--threshold", "79")
        action, = self.source("record", events=[dict(kind="usage", seq=4, percent=79, source="window")])
        self.assertEqual(action["actions"], ["warn"])
        self.command("policy", "reset")
        state, = self.source("status", "w", "t", "r")
        self.assertEqual(state["count"], 1)
        self.assertTrue(state["warned"])
        self.source("policy", "set", "--limit", "4")
        self.assertEqual(self.policy("policy"), (4, 75))
        self.source("policy", "reset")
        self.assertEqual(self.policy("policy"), (2, 75))

    def test_settings_comparison_uses_only_matching_current_turn(self):
        self.invoke("安装")
        thread = "a" * 36
        self.env.update(CODEX_HOME=str(self.home), CODEX_THREAD_ID=thread)
        folder = self.home / "sessions"
        folder.mkdir(parents=True)
        log = folder / ("trial-" + thread + ".jsonl")
        records = [
            ("session_meta", dict(id=thread, cwd=str(self.root), originator="Codex Desktop")),
            ("event_msg", dict(type="task_started", turn_id="first")),
            ("turn_context", dict(turn_id="first", cwd=str(self.root), model="example",
                                  effort="medium", sandbox_policy={"type": "workspace-write"},
                                  approval_policy="on-request"))]

        def flush():
            log.write_text("".join(json.dumps(dict(type=t, payload=p)) + "\n" for t, p in records))

        flush()
        plan = json.loads(self.command("prepare"))
        expected = plan["expected_settings"]
        self.assertEqual(expected["model"], "example")
        self.assertIn("继承", plan["settings_table"])

        def review():
            return json.loads(self.command("review", "--expected", json.dumps(expected)))

        self.assertTrue(review()["settings_verified"])
        changed = json.loads(self.command("handoff", "manual", "--run-mode", "read-only",
                                          "--model", "next", "--effort", "high"))
        self.assertIn("手动设置", changed["settings_table"])
        expected = changed["expected_settings"]
        report = review()
        self.assertEqual(report["after_review"], "wait")
        self.assertEqual(report["settings_issues"], dict(model="mismatch",
                         reasoning_effort="mismatch", sandbox="mismatch"))
        self.assertIn("手动核实", report["settings_table"])
        records.append(("event_msg", dict(type="task_started", turn_id="second")))
        flush()
        self.assertEqual(set(review()["settings_issues"].values()), {"unknown"})
        records.append(("turn_context", dict(records[2][1], turn_id="second", cwd="/")))
        flush()
        self.assertFalse(any(review()["actual_settings"].values()))

    def test_permissions_are_not_native_overrides(self):
        self.invoke("安装")
        for mode, key, desired in (("auto-approve", "approval_policy", "never"),
                                   ("full-access", "sandbox", "danger-full-access")):
            plan = json.loads(self.command("prepare", "--run-mode", mode, "--native-available"))
            self.assertEqual(plan["expected_settings"][key], desired)
            self.assertEqual(plan["desktop_overrides"], {})
        self.assertFalse(json.loads(self.command("review"))["settings_verified"])
        self.command("review", "--expected", '{"model":"a|b"}', ok=False)
        self.command("mode", "automatic", "--expected", "{}", ok=False)
        self.assertFalse((self.root / ".threadbaton.json").exists())
