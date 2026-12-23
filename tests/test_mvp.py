import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from threadbaton.mvp import can_rehearse, status
from threadbaton.profile import Profile, save
from threadbaton.window import SUPPORTED
from threadbaton.codex_desktop import (
    daemon_identity,
    desktop_handshake_capability,
    queue_message,
    parse_codex_version,
    remote_control_capability,
)


class MvpTests(unittest.TestCase):
    def test_manual_profile_reports_manual_without_running_codex(self):
        with tempfile.TemporaryDirectory() as folder:
            state = status(folder, executable="missing-codex")
            self.assertEqual(state["configured_mode"], "manual")
            self.assertEqual(state["effective_mode"], "manual")
            self.assertEqual(state["availability"], "manual_or_assisted")

    def test_automatic_codex_cli_is_available_only_for_supported_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            save(folder, Profile("codex", "cli", "automatic"))
            with patch("threadbaton.mvp.codex_version", return_value=SUPPORTED):
                state = status(folder)
                allowed, reason = can_rehearse(folder)
            self.assertEqual(state["effective_mode"], "manual")
            self.assertFalse(state["unattended"])
            self.assertEqual(state["coordination"]["phase"], "off")
            self.assertEqual(state["availability"], "isolated_rehearsal")
            self.assertTrue(allowed)
            self.assertIsNone(reason)

    def test_desktop_automatic_request_falls_back_to_manual(self):
        with tempfile.TemporaryDirectory() as folder:
            save(folder, Profile("codex", "desktop", "automatic"))
            with patch("threadbaton.mvp.codex_version", return_value=SUPPORTED):
                state = status(folder)
            self.assertEqual(state["effective_mode"], "manual")
            self.assertEqual(state["reason"], "desktop_bridge_unavailable")

    def test_desktop_app_server_bridge_is_available_when_explicitly_enabled(self):
        with tempfile.TemporaryDirectory() as folder:
            save(folder, Profile("codex", "desktop", "automatic", False, "app-server"))
            with patch("threadbaton.codex_desktop.app_server_available", return_value=True), patch(
                "threadbaton.codex_desktop.public_queue_available", return_value=True
            ):
                state = status(folder, executable="missing-codex")
            self.assertEqual(state["effective_mode"], "manual")
            self.assertFalse(state["unattended"])
            self.assertEqual(state["availability"], "app_server_isolated_rehearsal")
            self.assertTrue(state["desktop_capabilities"]["public_queue_available"])
            self.assertFalse(state["desktop_capabilities"]["public_queue_is_desktop_attach"])
            self.assertFalse(state["desktop_capabilities"]["private_desktop_attach"])
            self.assertFalse(state["desktop_capabilities"]["native_turn_interrupt_private_session"])
            self.assertFalse(state["desktop_capabilities"]["handoff_preserves_project_cwd"])

    def test_explicit_queue_is_assisted_and_does_not_claim_attachment(self):
        with patch("threadbaton.codex_desktop.subprocess.run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = "queued\n"
            report = queue_message(
                "00000000-0000-4000-8000-000000000001", "continue", executable="codex"
            )
        self.assertTrue(report["accepted"])
        self.assertEqual(report["mode"], "assisted")
        self.assertFalse(report["desktop_attach"])
        self.assertFalse(report["writer_ownership"])
        self.assertNotIn("--resume", run.call_args.args[0])

    def test_remote_control_version_floor_is_parsed(self):
        self.assertEqual(parse_codex_version("codex-cli 0.177.4"), (0, 177, 4))
        self.assertEqual(parse_codex_version("codex-cli 0.131"), (0, 131, 0))
        self.assertIsNone(parse_codex_version("unknown"))

    def test_remote_control_capability_requires_version_and_command(self):
        with patch("threadbaton.codex_desktop.shutil.which", return_value="/bin/codex"), patch(
            "threadbaton.codex_desktop.subprocess.check_output",
            side_effect=[
                "codex-cli 0.130.0",
                "Start the app server with remote control --json",
                "Error: socket missing",
                '{"checks": {}}',
            ],
        ):
            report = remote_control_capability()
        self.assertFalse(report["version_meets_floor"])
        self.assertTrue(report["remote_control_command"])
        self.assertFalse(report["runtime_capability"])

    def test_daemon_identity_reads_public_machine_json(self):
        payload = '{"status":"running","managedCodexVersion":"0.167.2","appServerVersion":"0.167.2","cliVersion":"0.177.4"}'
        with patch("threadbaton.codex_desktop.shutil.which", return_value="/bin/codex"), patch(
            "threadbaton.codex_desktop.subprocess.check_output", return_value=payload
        ):
            report = daemon_identity()
        self.assertTrue(report["reachable"])
        self.assertEqual(report["app_server_version"], "0.167.2")
        self.assertTrue(report["version_meets_floor"])

    def test_doctor_handshake_summary_does_not_claim_attachment(self):
        payload = '{"checks":{"desktop.app_server.handshake":{"status":"ok","summary":"no desktop app-server handshake was recorded"}}}'
        with patch("threadbaton.codex_desktop.shutil.which", return_value="/bin/codex"), patch(
            "threadbaton.codex_desktop.subprocess.check_output", return_value=payload
        ):
            report = desktop_handshake_capability()
        self.assertEqual(report["status"], "ok")
        self.assertFalse(report["attached"])

