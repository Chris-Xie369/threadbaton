import unittest
from pathlib import Path
from unittest.mock import Mock

from threadbaton.codex import alias
from threadbaton.recovery import recover_review
from threadbaton.relay import Ack


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.server = Mock()
        self.folder = Path.cwd()
        self.ack = Ack("task", 3, 2, "req", "cx-" + alias("original"), "D2")
        self.state = dict(vars(self.ack), phase="confirmed", writer=None)
        self.page = dict(data=[dict(id="newer"), dict(id="original")])
        self.turn = dict(
            id="turn",
            itemsView="full",
            status="completed",
            items=[dict(type="agentMessage", text="ack")],
        )
        self.thread = dict(
            id="original",
            cwd=str(self.folder),
            forkedFromId=None,
            parentThreadId=None,
            turns=[self.turn],
        )
        self.reply = dict(
            turnsBackwardsCursor="opaque",
            itemsBackwardsCursor="opaque",
            sandbox=dict(type="readOnly"),
            approvalPolicy="never",
            thread=self.thread,
        )
        self.server.rpc.side_effect = [self.page, self.reply, dict(thread=self.thread)]

    def recover(self):
        return recover_review(
            self.server, self.folder, self.state, "D2", lambda t, m: self.ack
        )

    def test_original_only(self):
        original, receipt, ack = self.recover()
        self.assertEqual(original, "original")
        self.assertEqual(receipt.target, self.ack.target)
        self.assertEqual(ack, self.ack)
        self.assertEqual(
            [args[0][0] for args in self.server.rpc.call_args_list],
            ["thread/list", "thread/resume", "thread/read"],
        )
        self.assertEqual(
            self.server.rpc.call_args_list[1][0][1]["sandbox"], "read-only"
        )

    def test_unknown_or_uncertain(self):
        for mutation in [
            dict(data=[]),
            dict(nextCursor="more"),
            dict(data=[dict(id="original")] * 2),
        ]:
            self.setUp()
            self.page.update(mutation)
            with self.assertRaises(ValueError):
                self.recover()
            self.assertEqual(self.server.rpc.call_count, 1)

    def test_refuse_drift(self):
        for field, value in [
            ("snapshot", "changed"),
            ("phase", "stopped"),
            ("writer", "A"),
        ]:
            self.setUp()
            self.state[field] = value
            with self.assertRaises(ValueError):
                self.recover()
            self.server.rpc.assert_not_called()

    def test_bad_history_or_sandbox(self):
        for obj, field, value in [
            ("thread", "turns", [self.turn] * 2),
            ("thread", "id", "unknown"),
            ("thread", "parentThreadId", "A"),
            ("turn", "status", "failed"),
            ("turn", "items", []),
            ("reply", "sandbox", {"type": "workspaceWrite"}),
            ("state", "version", 3),
            ("turn", "itemsView", "summary"),
            ("state", "request", "old"),
        ]:
            self.setUp()
            getattr(self, obj)[field] = value
            with self.assertRaises(ValueError):
                self.recover()
