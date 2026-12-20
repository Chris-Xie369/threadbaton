import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import codex_desktop_probe


class DesktopProbeTests(unittest.TestCase):
    def test_probe_keeps_unverified_desktop_automatic_mode_blocked(self):
        with patch.object(codex_desktop_probe, "codex_version", return_value="codex-cli 0.177.4"):
            report = codex_desktop_probe.probe()
        self.assertEqual(report["platform"], "codex-desktop")
        self.assertEqual(report["automatic_handoff"], "blocked")
        self.assertEqual(report["fallback_mode"], "manual")
        self.assertFalse(report["project_touched"])

    def test_probe_writes_only_report(self):
        with tempfile.TemporaryDirectory() as folder:
            report_path = Path(folder) / "desktop.json"
            with patch.object(codex_desktop_probe, "codex_version", return_value=None):
                self.assertEqual(
                    codex_desktop_probe.main(
                        ["--live", "--report", str(report_path)]
                    ),
                    0,
                )
            data = json.loads(report_path.read_text())
            self.assertEqual(data["fallback_mode"], "manual")

