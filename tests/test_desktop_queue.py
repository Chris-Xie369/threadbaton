import json
import unittest
from unittest.mock import patch

from scripts import codex_desktop_queue


class DesktopQueueTests(unittest.TestCase):
    def test_invalid_thread_is_a_manual_fallback(self):
        with patch("sys.argv", ["codex_desktop_queue", "--thread", "bad", "--message", "go"]):
            with patch("builtins.print") as output:
                code = codex_desktop_queue.main()
        self.assertEqual(code, 2)
        report = json.loads(output.call_args.args[0])
        self.assertEqual(report["mode"], "manual")
        self.assertEqual(report["reason"], "invalid_queue_request")
