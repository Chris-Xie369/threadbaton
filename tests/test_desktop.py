import json
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from scripts.desktop_status import inspect, status


class DesktopTests(unittest.TestCase):
    def setUp(self):
        # Never let a developer's current project preferences affect these fixtures.
        defaults = patch("scripts.desktop_status.project_policy", return_value={
            "compaction_round_limit": 2, "context_window_threshold_percent": 75})
        defaults.start()
        self.addCleanup(defaults.stop)
        self.meta = dict(
            id="private",
            originator="Codex Desktop",
            thread_source="user",
            cwd=str(Path.cwd()),
        )
        self.one = dict(
            window_number=1,
            first_window_id="a",
            previous_window_id="a",
            window_id="b",
            compaction_response_id="one",
            replacement_history=["PRIVATE_SAMPLE"],
        )
        self.two = dict(
            self.one,
            window_number=2,
            previous_window_id="b",
            window_id="c",
            compaction_response_id="two",
        )

    def sample(self, *windows):
        def line(kind, payload):
            return (
                json.dumps(
                    dict(timestamp="2026-01-01T00:00:00Z", type=kind, payload=payload)
                )
                + "\n"
            )

        lines = [line("session_meta", self.meta)] + [
            line("compacted", w) for w in windows
        ]
        lines.append(line("event_msg", dict(type="token_count", percent=99)))
        return inspect(
            lines, "private", Path.cwd(), datetime(2026, 1, 1, 1, tzinfo=timezone.utc)
        )

    def test_desktop_draft_is_not_permission(self):
        result = self.sample(self.one, self.one, self.two)
        self.assertEqual(result["recorded_compactions"], 2)
        self.assertTrue(result["prepare_draft"])
        self.assertEqual(result["reason"], "stale_log")
        self.assertIsNone(result["percent"])
        self.assertEqual(result["created"], 0)
        self.assertNotIn("PRIVATE", json.dumps(result))
        self.assertFalse(self.sample(self.one)["prepare_draft"])

    def test_gap_or_conflict(self):
        for data in [
            (self.two,),
            (self.one, dict(self.two, window_id="b")),
            (self.one, dict(self.two, previous_window_id="wrong")),
            (self.one, dict(self.two, compaction_response_id="one")),
        ]:
            self.assertIsNone(self.sample(*data)["recorded_compactions"])

    def test_wrong_thread_or_workspace(self):
        for field in ("thread_source", "id", "cwd", "originator"):
            with patch.dict(self.meta, {field: "other"}):
                self.assertEqual(self.sample(self.one)["reason"], "wrong_scope")
        with patch.dict("os.environ", {"CODEX_THREAD_ID": "*"}):
            self.assertEqual(status()["reason"], "missing_thread")

    def test_custom_draft_limit_without_fabricating_percent(self):
        policy = {"compaction_round_limit": 1, "context_window_threshold_percent": 65}
        with patch("scripts.desktop_status.project_policy", return_value=policy):
            report = self.sample(self.one)
        self.assertTrue(report["prepare_draft"])
        self.assertIsNone(report["percent"])
        self.assertEqual(report["created"], 0)
