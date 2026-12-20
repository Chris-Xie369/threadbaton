import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from scripts import threadbaton_mode


class ModeCliTests(unittest.TestCase):
    def invoke(self, args):
        output = StringIO()
        with redirect_stdout(output):
            code = threadbaton_mode.main(args)
        return code, json.loads(output.getvalue())

    def test_set_mode_writes_profile_without_manual_editing(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch("scripts.threadbaton_mode.status", return_value={
                "configured_mode": "assisted",
                "effective_mode": "assisted",
                "reason": None,
            }):
                code, result = self.invoke([
                    "set", "--root", folder, "--mode", "assisted",
                    "--surface", "cli",
                ])
            self.assertEqual(code, 0)
            self.assertEqual(result["effective_mode"], "assisted")
            profile = json.loads((Path(folder) / ".threadbaton.json").read_text())
            self.assertEqual(profile["mode"], "assisted")
            self.assertEqual(profile["surface"], "cli")

    def test_automatic_failure_explains_manual_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch("scripts.threadbaton_mode.status", return_value={
                "configured_mode": "automatic",
                "effective_mode": "manual",
                "reason": "desktop_bridge_unavailable",
            }):
                code, result = self.invoke([
                    "set", "--root", folder, "--mode", "automatic",
                    "--surface", "desktop", "--desktop-bridge", "app-server",
                ])
            self.assertEqual(code, 2)
            self.assertEqual(result["effective_mode"], "manual")
            self.assertIn("回退为手动交接", result["message"])

    def test_status_reports_persisted_policy_when_database_exists(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "state.sqlite3"
            from threadbaton.store import initialize
            initialize(db, limit=3, threshold=80)
            with patch("scripts.threadbaton_mode.status", return_value={
                "configured_mode": "manual",
                "effective_mode": "manual",
                "reason": None,
            }):
                code, result = self.invoke(["status", "--root", folder, "--db", str(db)])
            self.assertEqual(code, 0)
            self.assertEqual(result["handoff_policy"]["compaction_round_limit"], 3)
