"""Synthetic edge cases. No model calls or client configuration."""

import json
import shlex
import subprocess
import tempfile
import unittest
from types import SimpleNamespace
from pathlib import Path

from threadbaton import claude
from threadbaton.claude_relay import ClaudePrintHost
from threadbaton.codex import CodexObserver
from threadbaton.monitor import process


class PlatformTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "lab with spaces.db"
        self.session = "SENSITIVE-SESSION"
        claude.bind(self.db, self.session)
        self.observer = CodexObserver(self.db, "lab", "codex", self.session, fresh=True)

    def notify(self, method, **data):
        return self.observer.notify(
            method, {"threadId": self.session, "turnId": "T", **data}
        )

    def start(self):
        self.notify("turn/started", turn={"id": "T"})

    def compact(self, event_id):
        item = {"type": "contextCompaction", "id": event_id}
        self.notify("item/started", item=item)
        return self.notify("item/completed", item=item)

    def hook(self, name, **extras):
        payload = {
            "session_id": self.session,
            "trigger": "manual",
            "hook_event_name": name,
        }
        return claude.observe(self.db, {**payload, **extras}, "hook")

    def status(self):
        return process(
            self.db,
            {
                "workspace": "lab",
                "task": "claude",
                "root": claude.root_key(self.session),
                "kind": "status",
            },
        )

    def test_codex_same_turn_and_restart(self):
        self.start()
        self.observer.manual = True
        first = self.compact("one")
        self.assertEqual(first["trigger"], "manual")
        self.assertEqual(first["state"]["count"], 1)
        self.assertIsNone(
            self.notify("hook/completed", run={"eventName": "postCompact"})
        )
        self.assertIsNone(self.notify("thread/compacted"))
        self.assertEqual(self.compact("one")["event"], "repeat")
        self.observer.manual = False
        second = self.compact("two")
        self.assertEqual(second["trigger"], "auto")
        self.assertEqual(second["state"]["actions"], ["prepare"])
        self.observer = CodexObserver(
            self.db, "lab", "codex", self.session, fresh=False
        )
        self.start()
        self.assertEqual(self.compact("two")["event"], "repeat")
        self.assertEqual(self.observer.record("status")["count"], 2)

    def test_codex_failed_and_foreign(self):
        self.start()
        self.notify("item/started", item={"type": "contextCompaction", "id": "C1"})
        self.notify("turn/completed", turn={"id": "T", "status": "failed"})
        self.assertIsNone(
            self.notify(
                "item/completed", item={"type": "contextCompaction", "id": "C1"}
            )
        )
        self.start()
        self.assertIsNone(
            self.notify(
                "item/completed",
                threadId="different",
                item={"type": "contextCompaction", "id": "C2"},
            )
        )
        self.assertIsNone(
            self.notify(
                "item/completed",
                turnId="old",
                item={"type": "contextCompaction", "id": "C3"},
            )
        )
        self.assertEqual(self.observer.record("status")["count"], 0)
        gap = self.notify(
            "item/completed", item={"type": "contextCompaction", "id": "no-start"}
        )
        self.assertIsNone(gap["state"]["count"])

    def test_codex_usage_is_diagnostic(self):
        usage = {
            "last": {"inputTokens": 96, "outputTokens": 2, "totalTokens": 98},
            "total": {"totalTokens": 505},
            "modelContextWindow": 100,
        }

        def phase():
            return self.notify("thread/tokenUsage/updated", tokenUsage=usage)["phase"]

        self.assertEqual(phase(), "outside_turn")
        self.start()
        self.compact("one")
        self.notify("item/started", item={"type": "contextCompaction", "id": "two"})
        self.assertEqual(phase(), "compacting")
        self.compact("two")
        self.assertEqual(phase(), "request")
        usage["last"]["inputTokens"] = 0
        self.assertEqual(phase(), "estimate")
        usage["modelContextWindow"] = None
        self.assertEqual(phase(), "incomplete")
        state = self.observer.record("status")
        self.assertFalse(state["warned"])
        self.assertIsNone(state["percent"])

    def test_claude_pairs_and_repeats(self):
        self.assertEqual(self.hook("PostCompact")["mode"], "manual")
        self.hook("PreCompact")
        self.assertEqual(self.hook("PreCompact")["mode"], "manual")
        compacted = self.hook("PostCompact")
        self.assertEqual(compacted["count"], 1)
        self.assertEqual(
            compacted["id"],
            claude.compact_event_id(claude.root_key(self.session), 1, "manual"),
        )
        self.assertEqual(self.hook("PostCompact")["mode"], "manual")
        self.hook("PreCompact", trigger="auto")
        second = self.hook("PostCompact", trigger="auto")
        self.assertEqual(second["actions"], ["prepare"])
        self.assertEqual(
            second["id"],
            claude.compact_event_id(claude.root_key(self.session), 2, "auto"),
        )
        self.assertEqual(self.status()["count"], 2)

    def test_claude_pair_id_survives_callback_restart(self):
        first = claude.observe(
            self.db,
            {
                "session_id": self.session,
                "trigger": "manual",
                "hook_event_name": "PreCompact",
            },
            "hook",
        )
        self.assertEqual(first["seq"], 1)
        # A new callback process only sees the persisted pending record.
        second = claude.observe(
            self.db,
            {
                "session_id": self.session,
                "trigger": "manual",
                "hook_event_name": "PostCompact",
            },
            "hook",
        )
        self.assertEqual(second["id"], first["id"])
        self.assertEqual(second["count"], 1)
        duplicate = claude.observe(
            self.db,
            {
                "session_id": self.session,
                "trigger": "manual",
                "hook_event_name": "PostCompact",
            },
            "hook",
        )
        self.assertEqual(duplicate["event"], "unpaired")
        self.assertEqual(self.status()["count"], 1)

    def test_claude_automatic_mode_requires_all_host_capabilities(self):
        report = claude.automatic_capability_report({"retire_old": True})
        self.assertEqual(report["mode"], "manual")
        self.assertIn("grant_write", report["missing"])
        host = ClaudePrintHost(self.db.parent, self.session)
        self.assertEqual(host.capability_report()["mode"], "manual")
        verified = ClaudePrintHost(self.db.parent, self.session, verified=True)
        self.assertEqual(verified.capability_report()["mode"], "automatic")

    def test_claude_print_host_keeps_review_read_only_until_grant(self):
        calls = []

        def runner(args, **kwargs):
            calls.append(list(args))
            if "--resume" in args:
                value = {
                    "result": json.dumps(
                        {
                            "task": "claude",
                            "number": 0,
                            "version": 1,
                            "request": "req-1",
                            "snapshot": "D2",
                        }
                    )
                }
            else:
                value = {"result": "READY"}
            return SimpleNamespace(stdout=json.dumps(value), returncode=0)

        host = ClaudePrintHost(
            self.db.parent, self.session, verified=True, runner=runner
        )
        receipt = host.create_readonly("req-1")
        expected = type(
            "Expected", (), {
                "task": "claude",
                "number": 0,
                "version": 1,
                "request": "req-1",
                "snapshot": "D2",
            }
        )()
        ack = host.review(receipt.target, expected)
        self.assertEqual(ack.target, receipt.target)
        self.assertNotIn(receipt.target, host.writable)
        self.assertTrue(host.grant_write(receipt.target, ack))
        self.assertIn(receipt.target, host.writable)
        self.assertTrue(any("--tools" in call for call in calls))

    def test_claude_status_never_uses_quota_or_stale_samples(self):
        def sample(pct):
            return claude.observe(
                self.db,
                {
                    "session_id": self.session,
                    "context_window": {
                        "used_percentage": pct,
                        "current_usage": {"input_tokens": 100},
                    },
                    "rate_limits": {"five_hour": {"used_percentage": 99}},
                },
                "status",
            )

        self.hook("PreCompact")
        self.assertEqual(sample(94)["phase"], "compacting")
        self.hook("PostCompact")
        self.hook("PreCompact")
        self.hook("PostCompact")
        for pct in (None, 0, 95, 100):
            result = sample(pct)
            self.assertEqual(result["percent"], pct)
            self.assertFalse(result["actions"])
        self.assertFalse(self.status()["warned"])
        self.assertIsNone(self.status()["percent"])

    def test_claude_cross_session(self):
        self.assertIsNone(self.hook("PreCompact", agent_id="child"))
        self.assertIsNone(self.hook("PreCompact", session_id="other"))
        self.assertEqual(self.hook("PostCompact")["mode"], "manual")
        self.assertEqual(self.status()["count"], 0)

    def test_real_hook_command_and_privacy(self):
        commands = claude.settings(self.db)
        for name in ("PreCompact", "PostCompact"):
            args = shlex.split(commands["hooks"][name][0]["hooks"][0]["command"])
            p = {
                "session_id": self.session,
                "hook_event_name": name,
                "trigger": "manual",
                "compact_summary": "PRIVATE-SUMMARY",
                "transcript_path": "/PRIVATE-PATH",
            }
            result = subprocess.run(
                args, input=json.dumps(p), capture_output=True, text=True, check=True
            )
            self.assertEqual(result.stdout, "")
        self.assertEqual(self.status()["count"], 1)
        self.start()
        self.compact("PRIVATE-ID")
        for file in (self.db, self.db.with_suffix(".jsonl")):
            for marker in (b"PRIVATE", self.session.encode()):
                self.assertNotIn(marker, file.read_bytes())
