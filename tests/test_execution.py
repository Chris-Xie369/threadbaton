import tempfile
import unittest
from pathlib import Path

from scripts.relay_demo import setup
from threadbaton.claude_relay import automatic_transfer
from threadbaton.monitor import process
from threadbaton.relay import Receipt, Relay


class ToolExecutionTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "relay.db"
        self.relay, self.host, _ = setup(self.db)
        self.host.busy = True

    def start_tool(self):
        self.assertTrue(
            self.relay.start_tool(
                "op-1",
                tool="build",
                command="make all",
                write_scope="workspace",
                snapshot="D2",
                started_at="2026-12-20T00:00:00Z",
            )
        )

    def test_records_tool_boundary_and_blocks_second_write(self):
        self.start_tool()
        operation = self.relay.tool_status("op-1")
        self.assertEqual(operation["tool"], "build")
        self.assertEqual(operation["command"], "make all")
        self.assertEqual(operation["write_scope"], "workspace")
        self.assertEqual(operation["status"], "running")
        self.assertFalse(
            self.relay.start_tool(
                "op-1", "build", "make all", "workspace", "D2"
            )
        )
        self.assertEqual(self.relay.status()["phase"], "working")

    def test_threshold_drains_current_tool_then_reaches_safe_point(self):
        self.start_tool()
        self.assertTrue(self.relay.mark_threshold("op-1", "D2"))
        self.assertEqual(self.relay.status()["phase"], "threshold_seen")
        self.assertFalse(
            self.relay.start_tool(
                "op-2", "test", "next", "workspace", "D2"
            )
        )
        self.assertTrue(self.relay.begin_draining("op-1"))
        self.assertEqual(self.relay.status()["phase"], "draining")
        self.assertTrue(
            self.relay.finish_tool(
                "op-1", exit_code=0, output_ref="build.log", receipt="returned",
                snapshot="D2",
            )
        )
        self.assertEqual(self.relay.status()["phase"], "safe_point")
        self.assertEqual(self.relay.tool_status("op-1")["status"], "completed")

    def test_threshold_does_not_kill_or_start_another_tool(self):
        self.start_tool()
        self.assertTrue(self.relay.mark_threshold("op-1", "D2"))
        self.assertFalse(self.relay.can_start_tool())
        self.assertTrue(self.host.busy)

    def test_monitor_warning_fences_active_tool(self):
        self.start_tool()
        key = dict(workspace="work", task="demo", root="A")
        for event in (
            dict(kind="compact", trigger="auto", id="one", seq=1),
            dict(kind="compact", trigger="manual", id="two", seq=2),
            dict(kind="usage", source="window", percent=75, seq=3),
        ):
            result = process(self.relay.db, dict(key, **event))
            for action in result["actions"]:
                self.assertTrue(self.relay.signal("A", 1, action))
        self.assertEqual(self.relay.status()["phase"], "threshold_seen")
        self.assertEqual(self.relay.tool_status("op-1")["status"], "threshold_seen")
        self.assertFalse(self.relay.can_start_tool())

    def test_unknown_result_freezes_without_retry(self):
        self.start_tool()
        self.assertTrue(self.relay.mark_threshold("op-1", "D2"))
        self.assertTrue(self.relay.begin_draining("op-1"))
        self.assertTrue(self.relay.timeout_tool("op-1", "no receipt"))
        self.assertEqual(self.relay.status()["phase"], "uncertain")
        self.assertFalse(
            self.relay.start_tool(
                "op-2", "build", "make all", "workspace", "D2"
            )
        )

    def test_snapshot_change_freezes_before_drain(self):
        self.start_tool()
        self.assertFalse(self.relay.mark_threshold("op-1", "changed"))
        self.assertEqual(self.relay.status()["phase"], "uncertain")
        self.assertEqual(self.relay.tool_status("op-1")["status"], "unknown")
        self.assertFalse(self.relay.begin_draining("op-1"))

    def test_tool_result_is_one_shot(self):
        self.start_tool()
        self.assertTrue(self.relay.mark_threshold("op-1", "D2"))
        self.assertTrue(self.relay.begin_draining("op-1"))
        self.assertTrue(
            self.relay.finish_tool(
                "op-1", exit_code=1, output_ref="build.log", receipt="failed",
                snapshot="D2",
            )
        )
        self.assertEqual(self.relay.tool_status("op-1")["status"], "failed")
        self.assertFalse(
            self.relay.finish_tool(
                "op-1", exit_code=0, output_ref="build.log", receipt="returned",
                snapshot="D2",
            )
        )
        self.assertFalse(
            self.relay.start_tool(
                "op-2", "build", "make all", "workspace", "D2"
            )
        )

    def ready_safe_point(self):
        self.start_tool()
        self.assertTrue(self.relay.mark_threshold("op-1", "D2"))
        self.assertTrue(self.relay.begin_draining("op-1"))
        self.assertTrue(
            self.relay.finish_tool(
                "op-1", exit_code=0, output_ref="build.log", receipt="returned",
                snapshot="D2",
            )
        )
        self.host.busy = False

    def test_auto_transfer_reviews_read_only_and_consumes_once(self):
        self.ready_safe_point()
        ack = self.relay.auto_transfer(
            self.host, "D2", lambda target, expected: expected
        )
        self.assertEqual(ack.target, "B1")
        self.assertEqual(self.relay.status()["phase"], "working_new")
        self.assertTrue(self.relay.claim(ack, "D2"))
        self.assertFalse(self.relay.claim(ack, "D2"))
        self.assertEqual(self.host.creates, 1)

    def test_capability_gated_automatic_transfer_grants_write_once(self):
        self.ready_safe_point()
        self.host.capabilities = {
            name: True
            for name in (
                "retire_old",
                "create_clean_read_only",
                "review_read_only",
                "grant_write",
                "fence_old",
            )
        }
        self.host.retire_old = lambda source: True
        self.host.fence_old = lambda source: True
        self.host.review = lambda target, expected: expected
        granted = []

        def grant_write(target, ack):
            granted.append((target, ack.request))
            return True

        self.host.grant_write = grant_write
        result = automatic_transfer(self.relay, self.host, "D2")
        self.assertEqual(result["mode"], "automatic")
        self.assertEqual(len(granted), 1)
        self.assertTrue(self.relay.status()["claimed"])

    def test_capability_gate_keeps_unverified_claude_host_manual(self):
        self.ready_safe_point()
        result = automatic_transfer(self.relay, self.host, "D2")
        self.assertEqual(result["mode"], "manual")
        self.assertEqual(result["reason"], "missing_host_capability")
        self.assertEqual(self.relay.status()["phase"], "safe_point")

    def test_capability_gate_stops_when_old_writer_cannot_be_fenced(self):
        self.ready_safe_point()
        self.host.capabilities = {
            name: True
            for name in (
                "retire_old",
                "create_clean_read_only",
                "review_read_only",
                "grant_write",
                "fence_old",
            )
        }
        self.host.retire_old = lambda source: False
        self.host.fence_old = lambda source: True
        self.host.review = lambda target, expected: expected
        result = automatic_transfer(self.relay, self.host, "D2")
        self.assertEqual(result["mode"], "manual")
        self.assertEqual(result["reason"], "old_not_retired")
        self.assertEqual(self.relay.status()["phase"], "safe_point")

    def test_auto_transfer_creation_timeout_reuses_request(self):
        self.ready_safe_point()
        self.host.timeout = True
        self.assertIsNone(
            self.relay.auto_transfer(
                self.host, "D2", lambda target, expected: expected
            )
        )
        self.assertEqual(self.relay.status()["phase"], "creating")
        self.host.timeout = False
        ack = self.relay.auto_transfer(
            self.host, "D2", lambda target, expected: expected
        )
        self.assertEqual(ack.target, "B1")
        self.assertEqual(self.host.creates, 1)

    def test_auto_transfer_rejects_bad_read_only_review(self):
        self.ready_safe_point()
        self.assertIsNone(
            self.relay.auto_transfer(
                self.host,
                "D2",
                lambda target, expected: Receipt(
                    expected.request, target, True, True
                ),
            )
        )
        self.assertEqual(self.relay.status()["phase"], "manual_stop")
        self.assertIsNone(self.relay.auto_transfer(self.host, "D2", lambda *_: None))

    def test_auto_transfer_requires_retired_old_writer(self):
        self.ready_safe_point()
        self.host.busy = True
        self.assertIsNone(
            self.relay.auto_transfer(
                self.host, "D2", lambda target, expected: expected
            )
        )
        self.assertEqual(self.relay.status()["phase"], "safe_point")

    def test_controller_restart_resumes_creating_request(self):
        self.ready_safe_point()
        self.host.timeout = True
        self.assertIsNone(
            self.relay.auto_transfer(
                self.host, "D2", lambda target, expected: expected
            )
        )
        restarted = Relay(self.db, "work", "demo")
        self.host.timeout = False
        ack = restarted.auto_transfer(
            self.host, "D2", lambda target, expected: expected
        )
        self.assertEqual(ack.target, "B1")

    def test_controller_restart_resumes_read_only_review(self):
        self.ready_safe_point()

        def timeout_review(target, expected):
            raise TimeoutError

        self.assertIsNone(
            self.relay.auto_transfer(self.host, "D2", timeout_review)
        )
        self.assertEqual(self.relay.status()["phase"], "readonly_review")
        restarted = Relay(self.db, "work", "demo")
        ack = restarted.auto_transfer(
            self.host, "D2", lambda target, expected: expected
        )
        self.assertEqual(ack.target, "B1")

    def test_lost_creation_receipt_enters_uncertain_without_retry(self):
        self.ready_safe_point()
        self.host.unknown = True
        self.assertIsNone(
            self.relay.auto_transfer(
                self.host, "D2", lambda target, expected: expected
            )
        )
        self.assertEqual(self.relay.status()["phase"], "uncertain")
        self.assertEqual(self.host.creates, 1)
        self.assertIsNone(
            self.relay.auto_transfer(
                self.host, "D2", lambda target, expected: expected
            )
        )
        self.assertEqual(self.host.creates, 1)

    def test_unobservable_create_timeout_never_recreates(self):
        self.ready_safe_point()

        def create_without_receipt(request):
            raise TimeoutError

        self.host.create_readonly = create_without_receipt
        self.assertIsNone(
            self.relay.auto_transfer(
                self.host, "D2", lambda target, expected: expected
            )
        )
        self.assertEqual(self.relay.status()["phase"], "creating")
        self.assertIsNone(
            self.relay.auto_transfer(
                self.host, "D2", lambda target, expected: expected
            )
        )
        self.assertEqual(self.relay.status()["phase"], "uncertain")
        self.assertEqual(self.host.creates, 0)

    def test_review_exception_enters_manual_stop(self):
        self.ready_safe_point()

        def broken_review(target, expected):
            raise RuntimeError("review transport failed")

        self.assertIsNone(self.relay.auto_transfer(self.host, "D2", broken_review))
        self.assertEqual(self.relay.status()["phase"], "manual_stop")

    def test_goal_change_fences_running_tool(self):
        self.start_tool()
        self.relay.control("revise")
        self.assertEqual(self.relay.status()["phase"], "manual_stop")
        self.assertEqual(self.relay.tool_status("op-1")["status"], "unknown")
        self.assertFalse(self.relay.can_start_tool())

    def test_revise_after_auto_transfer_stops_new_writer(self):
        self.ready_safe_point()
        ack = self.relay.auto_transfer(
            self.host, "D2", lambda target, expected: expected
        )
        self.assertTrue(self.relay.claim(ack, "D2"))
        self.relay.control("revise")
        self.assertEqual(self.relay.status()["phase"], "manual_stop")
        self.assertFalse(self.relay.can_start_tool())

    def test_pause_during_read_only_review_invalidates_transfer(self):
        self.ready_safe_point()
        self.host.during = lambda: self.relay.control("pause")
        self.assertIsNone(
            self.relay.auto_transfer(
                self.host, "D2", lambda target, expected: expected
            )
        )
        self.assertIn(self.relay.status()["phase"], ("stopped", "manual_stop"))
