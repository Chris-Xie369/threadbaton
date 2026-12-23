import json
import tempfile
import unittest
from pathlib import Path

from threadbaton.profile import Profile, default_profile, load, resolve_mode, save
from unittest.mock import patch


class ProfileTests(unittest.TestCase):
    def test_default_is_manual_codex_desktop(self):
        profile = default_profile()
        self.assertEqual((profile.agent, profile.surface, profile.mode),
                         ("codex", "desktop", "manual"))

    def test_save_and_load_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            profile = Profile("codex", "cli", "assisted")
            path = save(folder, profile)
            self.assertEqual(path.name, ".threadbaton.json")
            self.assertEqual(load(folder), profile)

    def test_automatic_codex_cli_requires_host_capabilities(self):
        profile = Profile("codex", "cli", "automatic")
        result = resolve_mode(profile, {})
        self.assertEqual(result["mode"], "manual")
        self.assertEqual(result["reason"], "missing_host_capability")

    def test_automatic_desktop_stays_manual(self):
        profile = Profile("codex", "desktop", "automatic")
        result = resolve_mode(profile, {name: True for name in (
            "retire_old", "create_clean_read_only", "review_read_only",
            "grant_write", "fence_old",
        )})
        self.assertEqual(result["mode"], "manual")
        self.assertEqual(result["reason"], "desktop_bridge_unavailable")

    def test_app_server_alone_does_not_enable_automatic_desktop(self):
        profile = Profile("codex", "desktop", "automatic", False, "app-server")
        with patch("threadbaton.codex_desktop.app_server_available", return_value=True):
            result = resolve_mode(profile)
        self.assertEqual(result["mode"], "manual")
        self.assertIn("live_session_control", result["missing"])

    def test_invalid_cross_surface_profile_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / ".threadbaton.json"
            path.write_text(json.dumps({
                "agent": "codex",
                "surface": "cli",
                "mode": "automatic",
                "allow_cross_surface": True,
            }))
            with self.assertRaises(ValueError):
                load(folder)

