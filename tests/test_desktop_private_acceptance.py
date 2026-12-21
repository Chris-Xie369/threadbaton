import json
import unittest
from pathlib import Path


class DesktopPrivateAcceptanceEvidenceTests(unittest.TestCase):
    def test_private_probe_records_binding_and_blocks_automatic_handoff(self):
        path = Path(__file__).parents[1] / "docs/evidence/codex-desktop-private-session-acceptance.json"
        evidence = json.loads(path.read_text())
        self.assertTrue(evidence["discovery"]["passed"])
        self.assertTrue(evidence["discovery"]["project_id_returned"])
        self.assertTrue(evidence["discovery"]["cwd_matches_project"])
        self.assertTrue(evidence["running_turn_probe"]["passed"])
        self.assertTrue(evidence["manual_stop_control"]["passed"])
        self.assertFalse(evidence["native_handoff_control"]["passed"])
        self.assertFalse(evidence["native_handoff_control"]["writer_ownership_transfer"])
        self.assertEqual(evidence["native_handoff_control"]["fallback_mode"], "manual")
        self.assertTrue(evidence["cleanup"]["probe_thread_archived"])
        self.assertFalse(evidence["cleanup"]["user_project_touched"])
        self.assertFalse(evidence["matched"])
        self.assertTrue(evidence["composer_resolution"]["retry_after_open_passed"])
        self.assertTrue(evidence["host_interrupt_retry"]["passed"])
        self.assertEqual(evidence["host_interrupt_retry"]["follow_up_result"], "HOST_INTERRUPTED_OPENED_PROBE")
        self.assertEqual(evidence["host_interrupt_retry"]["project_binding_gate"], "failed_destination_cwd_is_not_original_project")
        self.assertFalse(evidence["host_interrupt_retry"]["writer_ownership_transfer"])


class DesktopDirectLocalEvidenceTests(unittest.TestCase):
    def test_direct_local_path_preserves_binding_but_requires_old_stop_gate(self):
        path = Path(__file__).parents[1] / "docs/evidence/codex-desktop-direct-local-session.json"
        evidence = json.loads(path.read_text())
        creation = evidence["creation"]
        self.assertEqual(creation["target_type"], "project")
        self.assertEqual(creation["environment"], "local")
        self.assertTrue(creation["project_id_returned"])
        self.assertTrue(creation["cwd_matches_project"])
        self.assertTrue(creation["git_root_matches_project"])
        self.assertFalse(creation["worktree_created"])
        self.assertTrue(evidence["direct_message"]["passed"])
        self.assertEqual(evidence["direct_message"]["readonly_ack"], "DIRECT_LOCAL_READONLY_ACK")
        self.assertTrue(evidence["old_session_stop"]["running_turn_observed"])
        self.assertFalse(evidence["old_session_stop"]["host_forced_stop"])
        self.assertEqual(evidence["old_session_stop"]["automatic_gate_while_running"], "blocked_old_session_stop_unconfirmed")
        self.assertTrue(evidence["write_lease"]["writer_ownership"])
        self.assertTrue(evidence["write_lease"]["temporary_file_removed"])
        self.assertTrue(evidence["failure_recovery"]["writer_grant_before_old_stop"] is False)
        self.assertEqual(evidence["failure_recovery"]["fallback_mode"], "manual")
        self.assertFalse(evidence["matched"])


class DesktopNativeInterruptEvidenceTests(unittest.TestCase):
    def test_turn_interrupt_protocol_cannot_claim_private_desktop_control(self):
        path = Path(__file__).parents[1] / "docs/evidence/codex-desktop-native-turn-interrupt.json"
        evidence = json.loads(path.read_text())
        self.assertTrue(evidence["desktop_thread"]["running_turn_observed"])
        self.assertTrue(evidence["protocol"]["params_shape_verified"])
        self.assertFalse(evidence["protocol"]["private_desktop_thread_visible_to_independent_server"])
        self.assertFalse(evidence["protocol"]["host_forced_stop"])
        self.assertTrue(evidence["cleanup"]["cooperative_stop"])
        self.assertEqual(evidence["acceptance"]["fallback_mode"], "manual")
        self.assertFalse(evidence["acceptance"]["writer_ownership"])


class DesktopHostToolChannelEvidenceTests(unittest.TestCase):
    def test_host_tool_channel_has_no_direct_private_turn_interrupt(self):
        path = Path(__file__).parents[1] / "docs/evidence/codex-desktop-host-tool-channel.json"
        evidence = json.loads(path.read_text())
        tools = evidence["exposed_thread_tools"]
        self.assertTrue(tools["create_thread"])
        self.assertTrue(tools["send_message_to_thread"])
        self.assertTrue(tools["handoff_thread"])
        self.assertFalse(tools["turn_interrupt"])
        self.assertFalse(tools["cancel_turn"])
        self.assertFalse(tools["stop_thread"])
        self.assertTrue(evidence["real_thread_probe"]["running_turn_observed"])
        self.assertFalse(evidence["acceptance"]["host_forced_stop"])
        self.assertFalse(evidence["acceptance"]["writer_ownership"])
        self.assertEqual(evidence["acceptance"]["fallback_mode"], "manual")


class DesktopNativePromptHandoffEvidenceTests(unittest.TestCase):
    def test_real_prompt_handoff_stays_in_original_project(self):
        path = Path(__file__).parents[1] / "docs/evidence/codex-desktop-native-prompt-handoff.json"
        evidence = json.loads(path.read_text())
        creation = evidence["creation"]
        target = evidence["target_metadata"]
        acceptance = evidence["acceptance"]
        self.assertTrue(evidence["prompt_bridge"]["handoff_written_before_creation"])
        self.assertTrue(evidence["prompt_bridge"]["native_new_session_requested"])
        self.assertFalse(evidence["prompt_bridge"]["external_old_thread_interrupt"])
        self.assertEqual(creation["target_type"], "project")
        self.assertEqual(creation["environment"], "local")
        self.assertFalse(creation["worktree_created"])
        self.assertFalse(creation["forked"])
        self.assertTrue(creation["old_history_copied"] is False)
        self.assertEqual(target["project_id"], creation["project_id"])
        self.assertEqual(target["cwd"], creation["project_path"])
        self.assertEqual(target["git_root"], creation["project_path"])
        self.assertTrue(acceptance["native_prompt_handoff"])
        self.assertTrue(acceptance["project_identity_verified"])
        self.assertTrue(acceptance["settings_verified"])
        continuation = evidence["continuation"]
        self.assertTrue(continuation["write_succeeded"])
        self.assertTrue(continuation["readback_succeeded"])
        self.assertTrue(continuation["temporary_file_removed"])
        self.assertTrue(continuation["git_worktree_clean"])
        self.assertTrue(acceptance["end_to_end_continuation"])
        self.assertTrue(acceptance["minimal_write_probe"])
