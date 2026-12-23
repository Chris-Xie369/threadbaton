import copy
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from threadbaton import coordination as c
from threadbaton.desktop_observer import Blocked, follow_turn, identity, inspect_log, observe


def uid():
    return str(uuid4())


SETTINGS = dict(model="model", reasoning_effort="medium", sandbox="workspace-write",
                approval_policy="on-request")
HEAD = "a" * 40


class CoordinationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.path = self.root / "private" / "ledger"
        stub = patch.object(c, "database", return_value=self.path)
        stub.start()
        self.addCleanup(stub.stop)
        self.project, self.owner, self.thread, self.turn = (uid() for _ in range(4))
        self.state = {}
        c.begin(self.state, self.root, self.project, self.owner, SETTINGS, 2)
        self.state["phase"] = "creating"
        c.register(self.state, self.thread, now=1)
        self.w = self.state["workers"][0]
        self.sample = dict(id=self.thread, cwd=str(self.root), hostId="local", complete=True,
                           model="model", reasoningEffort="medium", status="idle",
                           turns=[dict(id=self.turn, status="completed", compactions=[])])
        self.cmd = dict(status="completed", cwd=str(self.root), exitCode=0,
                        command="pwd -P && git rev-parse --show-toplevel && git rev-parse HEAD",
                        output=dict(truncated=False, text=f"{self.root}\n{self.root}\n{HEAD}\n"))

    def test_identity_requires_actual_untruncated_output(self):
        identity([self.cmd], str(self.root), HEAD)
        for change in (dict(status="inProgress"), dict(cwd="/"), dict(exitCode=1),
                       dict(command="echo fake"), dict(output=None),
                       dict(output=dict(self.cmd["output"], truncated=True)),
                       dict(output={"text": self.cmd["output"]["text"]}),
                       dict(output={}, aggregatedOutput=self.cmd["output"]["text"])):
            with self.subTest(change=change), self.assertRaises(Blocked):
                identity([dict(self.cmd, **change)], str(self.root), HEAD)
        for i in range(3):
            lines = self.cmd["output"]["text"].splitlines()
            lines[i] += "wrong"
            with self.assertRaises(Blocked):
                identity([dict(self.cmd, output=dict(text="\n".join(lines), truncated=False))],
                         str(self.root), HEAD)

    def test_bound_worker_and_completion(self):
        for change in (dict(hostId="remote"), dict(complete=False), dict(cwd="/"),
                       dict(id=uid()), dict(model="wrong"), dict(reasoningEffort="high"),
                       dict(turns=[])):
            with self.assertRaises(Blocked):
                observe(copy.deepcopy(self.w), dict(self.sample, **change), 2)
        self.assertFalse(c.record_sample(self.state, self.sample, 2))
        self.assertTrue(c.record_sample(self.state, self.sample, 3))
        self.assertEqual(self.w["turns"], [self.turn])
        self.sample["turns"][0]["id"] = uid()
        with self.assertRaises(Blocked):
            c.record_sample(self.state, self.sample, 4)

    def test_history_cannot_shrink_reorder_or_overrun(self):
        turn = self.sample["turns"][0]
        turn["compactions"] = ["a", "a", "b"]
        for now in (2, 3):
            observe(self.w, self.sample, now)
        self.assertEqual(len(self.w["events"]), 2)
        for events in (["a"], ["b", "a"], ["a", "b", "c"], [""]):
            turn["compactions"] = events
            with self.assertRaises(Blocked):
                observe(self.w, self.sample, 4)

    def test_sampling_gap_pauses_before_action(self):
        c.record_sample(self.state, self.sample, 2)
        self.assertFalse(c.record_sample(self.state, self.sample, 106))
        self.assertTrue(self.state["paused"])
        self.assertEqual(self.state["reason"], "sampling_gap")

    def test_ledger_reopen_status_and_exclusion(self):
        self.assertEqual(c.public_status(self.root)["phase"], "off")
        self.assertFalse(self.path.exists())
        with c.transaction(self.root) as s:
            s.update(self.state)
            c.record_sample(s, self.sample, 2)
        self.assertTrue(c.public_status(self.root, 3)["monitoring"])
        self.assertFalse(c.public_status(self.root, 33)["monitoring"])
        self.assertIsNone(c.public_status(self.root, 3)["percent"])
        self.assertNotIn(self.thread, json.dumps(c.public_status(self.root)))
        reopened = c.lookup(self.root)
        c.guard(reopened, reopened["run"], 1, self.owner)
        for args in ((uid(), 1, self.owner), (reopened["run"], 0, self.owner),
                     (reopened["run"], 1, uid())):
            with self.assertRaises(Blocked):
                c.guard(reopened, *args)
        with self.assertRaises(Blocked), c.transaction(self.root) as s:
            c.begin(s, self.root, self.project, self.owner, SETTINGS, 2)
        self.assertEqual(c.lookup(self.root), reopened)

    def test_store_cannot_follow_link_or_reset_corruption(self):
        self.path.parent.mkdir(mode=0o700)
        other = self.root / "other"
        other.write_bytes(b"keep")
        self.path.symlink_to(other)
        with self.assertRaises(Blocked), c.transaction(self.root):
            pass
        self.assertEqual(other.read_bytes(), b"keep")
        self.path.unlink()
        self.path.write_bytes(b"not a database")
        self.path.chmod(0o600)
        with self.assertRaises(sqlite3.Error), c.transaction(self.root):
            pass
        self.assertEqual(self.path.read_bytes(), b"not a database")

    def test_fresh_creation_only(self):
        for thread in (self.thread, self.owner, "invalid"):
            with self.assertRaises(Blocked):
                c.register(dict(self.state, phase="creating"), thread)
        with self.assertRaises(Blocked):
            c.register(dict(self.state, phase="creating"), uid())
        self.w["archived"] = True
        self.state["phase"] = "creating"
        c.register(self.state, uid())
        self.assertEqual(len(self.state["workers"]), 2)
        self.assertEqual(self.state["workers"][1]["events"], [])

    def test_scoped_log_requires_agreement_and_settings(self):
        self.w.update(turns=[self.turn], events=[[self.turn, "one"]])
        meta = dict(id=self.thread, thread_source="agent_created_thread",
                    cwd=str(self.root), originator="Codex Desktop")
        context = dict(cwd=str(self.root), turn_id=self.turn, model="model", effort="medium",
                       approval_policy="on-request", sandbox_policy={"type": "workspace-write"})
        compact = dict(window_number=1, first_window_id="a", previous_window_id="a",
                       window_id="b", compaction_response_id="one")
        rows = [("session_meta", meta), ("event_msg", dict(type="task_started", turn_id=self.turn)),
                ("turn_context", context), ("compacted", compact),
                ("event_msg", dict(type="task_complete", turn_id=self.turn))]

        def check(data):
            return inspect_log([json.dumps(dict(type=k, payload=p)) + "\n" for k, p in data], self.w)

        self.assertEqual(check(rows), 1)
        self.assertEqual(check(rows[:4] + rows[3:]), 1)
        for fields in (dict(id=uid()), dict(thread_source="user"),
                       dict(parent_thread_id="parent"), dict(forked_from_id="old")):
            with self.assertRaises(Blocked):
                check([("session_meta", dict(meta, **fields))] + rows[1:])
        for bad in (rows[:3] + rows[4:], rows[:-1],
                    rows[:2] + [("turn_context", dict(context, model="wrong"))] + rows[3:],
                    rows[:3] + [("compacted", dict(compact, window_number=2))] + rows[4:]):
            with self.assertRaises(Blocked):
                check(bad)

    def test_reader_handles_incomplete_tail_and_exits_on_bound_turn(self):
        log = self.root / "worker.jsonl"
        self.w["turns"] = [self.turn]
        records = [
            ("session_meta", dict(id=self.thread, cwd=str(self.root))),
            ("event_msg", dict(type="task_started", turn_id=self.turn)),
            ("compacted", dict(window_number=1)),
            ("event_msg", dict(type="task_complete", turn_id=self.turn)),
        ]
        data = "".join(json.dumps(dict(type=t, payload=p)) + "\n" for t, p in records)
        log.write_text(data[:-6])

        def finish(_):
            with log.open("a") as f:
                f.write(data[-6:])

        with patch("threadbaton.desktop_observer.log_path", return_value=log), patch(
                "threadbaton.desktop_observer.time.sleep", side_effect=finish):
            result = follow_turn(self.w, lambda: True)
            self.assertEqual((result["polls"], result["count"]), (2, 1))
            with self.assertRaisesRegex(Blocked, "watch_finished"):
                follow_turn(self.w, lambda: False)
            with self.assertRaisesRegex(Blocked, "watch_timeout"):
                follow_turn(self.w, lambda: True, timeout=0)
            self.w["turns"] = [uid()]
            with self.assertRaisesRegex(Blocked, "turn_mismatch"):
                follow_turn(self.w, lambda: True)
