import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from threadbaton.store import initialize, read_policy, update_policy


class PolicyCliTests(unittest.TestCase):
    def test_read_policy_returns_persisted_rounds_and_threshold(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "state.sqlite3"
            initialize(db, limit=3, threshold=82.5)
            self.assertEqual(read_policy(db), {
                "compaction_round_limit": 3,
                "context_window_threshold_percent": 82.5,
            })

    def test_policy_command_prints_json(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "state.sqlite3"
            initialize(db, limit=4, threshold=80)
            result = subprocess.run(
                [sys.executable, "-m", "threadbaton", "policy", "--db", str(db)],
                text=True,
                capture_output=True,
                check=True,
            )
            self.assertEqual(json.loads(result.stdout)["compaction_round_limit"], 4)

    def test_update_policy_keeps_existing_history_store(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "state.sqlite3"
            initialize(db)
            self.assertEqual(update_policy(db, limit=3, threshold=80), {
                "compaction_round_limit": 3,
                "context_window_threshold_percent": 80,
            })
            self.assertEqual(read_policy(db)["compaction_round_limit"], 3)
