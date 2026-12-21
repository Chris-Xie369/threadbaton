import tempfile
import unittest
from pathlib import Path

from threadbaton.codex_session import (
    CodexSessionSettings,
    native_thread_start_params,
    native_turn_params,
    readonly_ack_prompt,
    verify_fresh_thread,
    verify_product_ack,
    verify_runtime_settings,
)


class CodexSessionSettingsTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.settings = CodexSessionSettings(
            model="gpt-test",
            reasoning_effort="medium",
            surface="desktop",
            continuous_mode="enabled",
            target_mode="automatic",
            target="finish the acceptance",
            project_root=self.folder.name,
            sandbox="workspace-write",
            approval_policy="never",
            write_strategy="lease-after-readonly",
            compaction_round_limit=2,
            context_window_threshold_percent=75,
            compaction_count=1,
            git_root=self.folder.name,
        )

    def tearDown(self):
        self.folder.cleanup()

    def test_start_is_native_and_read_only(self):
        params = native_thread_start_params(self.settings)
        self.assertEqual(params["cwd"], str(Path(self.folder.name).resolve()))
        self.assertEqual(params["model"], "gpt-test")
        self.assertEqual(params["sandbox"], "read-only")
        self.assertEqual(params["threadSource"], "threadbaton:" + Path(self.folder.name).name)
        self.assertNotIn("threadId", params)

    def test_first_turn_carries_reasoning_and_product_settings_in_prompt(self):
        params = native_turn_params("target", self.settings, "ack", read_only=True)
        self.assertEqual(params["effort"], "medium")
        self.assertEqual(params["sandboxPolicy"]["type"], "readOnly")
        prompt = readonly_ack_prompt(self.settings, "handoff context")
        self.assertIn('"continuous_mode": "enabled"', prompt)
        self.assertIn('"target_mode": "automatic"', prompt)
        self.assertIn("handoff context", prompt)

    def test_fresh_receipt_rejects_history_fork_and_wrong_settings(self):
        reply = {
            "model": "gpt-test",
            "cwd": self.folder.name,
            "approvalPolicy": "never",
            "sandbox": {"type": "readOnly"},
            "serviceTier": None,
            "git_root": self.folder.name,
            "reasoningEffort": None,
            "thread": {
                "id": "target",
                "sessionId": "target-session",
                "cwd": self.folder.name,
                "model": "gpt-test",
                "forkedFromId": None,
                "threadSource": "threadbaton:" + Path(self.folder.name).name,
                "turns": [],
            },
        }
        report = verify_fresh_thread(
            reply,
            self.settings,
            source_thread_id="source",
            source_session_id="source-session",
        )
        self.assertTrue(report["fresh"])
        reply["thread"]["forkedFromId"] = "source"
        self.assertFalse(verify_fresh_thread(reply, self.settings)["fresh"])
        reply["thread"]["forkedFromId"] = None
        reply["thread"]["turns"] = [{"id": "old"}]
        self.assertFalse(verify_fresh_thread(reply, self.settings)["fresh"])

    def test_runtime_and_product_ack_require_exact_values(self):
        reply = {
            "model": "gpt-test",
            "cwd": self.folder.name,
            "approvalPolicy": "never",
            "sandbox": {"type": "readOnly"},
            "serviceTier": None,
            "reasoningEffort": "medium",
            "thread": {"cwd": self.folder.name, "model": "gpt-test", "reasoningEffort": "medium"},
        }
        self.assertTrue(verify_runtime_settings(reply, self.settings)["matched"])
        ack = dict(self.settings.product_payload(), context="handoff context")
        self.assertTrue(verify_product_ack(ack, self.settings, "handoff context")["matched"])
        ack["target_mode"] = "manual"
        self.assertFalse(verify_product_ack(ack, self.settings, "handoff context")["matched"])

    def test_project_binding_rejects_documents_codex_path_before_review(self):
        expected_root = "/Users/example/Workspace/Project/threadbaton"
        settings = CodexSessionSettings(
            model="gpt-test",
            reasoning_effort="medium",
            surface="desktop",
            continuous_mode="enabled",
            target_mode="automatic",
            target="goal",
            project_root=expected_root,
            sandbox="workspace-write",
            approval_policy="never",
            write_strategy="lease-after-readonly",
            project_id="threadbaton",
            git_root=expected_root,
        )
        wrong = "/Users/example/Documents/Codex/2026-12-20/threadbaton"
        reply = {
            "model": "gpt-test",
            "cwd": wrong,
            "approvalPolicy": "never",
            "sandbox": {"type": "readOnly"},
            "thread": {
                "id": "wrong-target",
                "sessionId": "wrong-session",
                "cwd": wrong,
                "model": "gpt-test",
                "forkedFromId": None,
                "threadSource": "threadbaton:threadbaton",
                "turns": [],
            },
        }
        report = verify_fresh_thread(
            reply,
            settings,
            source_thread_id="source",
            source_session_id="source-session",
            observed_git_root=wrong,
        )
        self.assertFalse(report["fresh"])
        self.assertFalse(report["checks"]["cwd_matches"])
        self.assertFalse(report["checks"]["git_root_matches"])
