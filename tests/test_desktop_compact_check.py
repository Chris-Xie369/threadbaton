import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.desktop_compact_check import status


def record(kind, **payload):
    return json.dumps(dict(type=kind, timestamp="2026-01-01T00:00:00Z", payload=payload)) + "\n"


class DesktopCompactTests(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        thread = "12345678-1234-1234-1234-123456789abc"
        env = patch.dict("os.environ", CODEX_THREAD_ID=thread, CODEX_HOME=home.name)
        env.start()
        self.addCleanup(env.stop)
        policy = patch("scripts.desktop_status.project_policy", return_value={"compaction_round_limit": 2})
        policy.start()
        self.addCleanup(policy.stop)
        self.path = Path(home.name) / "sessions" / ("rollout-" + thread + ".jsonl")
        self.path.parent.mkdir()
        self.meta = dict(id=thread, originator="Codex Desktop", thread_source="user",
                         cwd=str(Path.cwd()), cli_version="0.179.0")
        self.compact = record("compacted", first_window_id="PRIVATE", previous_window_id="PRIVATE",
                              window_id="next", compaction_response_id="response", window_number=1)

    def sample(self, *records):
        text = record("session_meta", **self.meta) + "".join(records)
        self.path.write_text(text)
        result = status()
        self.assertEqual(self.path.read_text(), text)
        for secret in ("PRIVATE", self.meta["id"], self.meta["cwd"], "15248"):
            self.assertNotIn(secret, json.dumps(result))
        self.assertIsNone(result["percent"])
        self.assertEqual(result["mode"], "manual")
        self.assertEqual(result["created"], 0)
        return result

    def test_rollout_observations_are_not_delivery_or_percent(self):
        report = self.sample(
            record("event_msg", type="token_count", info=None),
            self.compact,
            record("event_msg", type="hook_completed", run={
                "eventName": "postCompact", "status": "failed", "statusMessage": "PRIVATE"}),
            self.compact,
            record("event_msg", type="task_started"),
            record("event_msg", type="token_count", info={
                "last_token_usage": {"total_tokens": 15248}, "model_context_window": 16000}),
        )
        self.assertEqual(report["cli_version"], "0.179.0")
        self.assertEqual(report["recorded_compactions"], 1)
        self.assertEqual(report["after_last_compaction"], {
            "hook_completed": 1, "task_started": 1, "token_count": 1, "with_last_and_window": 1})
        self.assertEqual(report["postcompact_hook_records"], {"hook_completed": 1, "status_failed": 1})
        self.assertEqual(report["token_count_records"], {"events": 2, "with_last_and_window": 1})
        self.assertEqual(report["assistant_notification"], "unverified")

    def test_no_positive_from_text_or_other_hook(self):
        self.meta["cli_version"] = "PRIVATE"
        report = self.sample(
            record("event_msg", type="PRIVATE", text="PostCompact"),
            record("event_msg", type="user_message", message="hook_completed PostCompact"),
            record("event_msg", type="hook_started", run={"eventName": "preCompact"}),
        )
        self.assertEqual(report["chain"], "not_observed")
        for field in ("cli_version", "postcompact_hook_records", "after_last_compaction", "token_count_records"):
            self.assertIsNone(report[field])

    def test_untrusted_log_does_not_publish_partial_counters(self):
        for key, value in (("thread_source", "agent"), ("parent_thread_id", "PRIVATE")):
            with patch.dict(self.meta, {key: value}):
                self.assertIsNone(self.sample(self.compact)["recorded_compactions"])
        for tail in ("partial", record("compacted", window_number=3),
                     self.compact.replace('"window_number": 1', '"window_number": 3')):
            self.assertIsNone(self.sample(self.compact, tail)["recorded_compactions"])
        self.path.with_name("other-" + self.path.name).write_text("PRIVATE")
        self.assertEqual(status()["reason"], "missing_or_ambiguous_log")

    def test_agent_created_desktop_chat_is_not_a_verified_user_root(self):
        # 0.179.0 labels new local project chats this way. A source label
        # alone cannot establish which handoff and project they belong to.
        self.meta["thread_source"] = "agent_created_thread"
        report = self.sample(self.compact)
        self.assertEqual(report["reason"], "wrong_scope")
        self.assertIsNone(report["recorded_compactions"])
