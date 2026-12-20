import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

from scripts.relay_demo import alert, finish, setup, simulate
from threadbaton.monitor import process
from threadbaton.relay import Receipt, Relay
from threadbaton.window import TurnMeter


class RelayTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        self.r, self.h, _ = setup(self.base / "relay.db")
        self.h.busy = False

    def test_scenarios(self):
        report = simulate(self.base)
        self.assertEqual(len(report["04-D"]), 12)
        self.assertEqual(report["04-C"][-1]["queries"], 3)
        self.assertEqual(report["04-B"][-1]["writer"], "B1")
        self.assertEqual(report["04-E-idle"]["idle"], 2)

    def test_every_confirmation_field(self):
        alert(self.r)
        self.r.obtain(self.h)
        ack = self.r.review("D2")
        for field, wrong in (
            ("task", "different"),
            ("number", True),
            ("number", 2),
            ("version", 3),
            ("request", "old"),
            ("target", "wrong"),
            ("snapshot", "stale"),
        ):
            self.assertFalse(self.r.confirm(replace(ack, **{field: wrong})))
        self.assertTrue(self.r.confirm(ack))
        self.h.busy = True
        self.assertFalse(self.r.transfer(ack, self.h, "D2"))
        self.h.busy = False
        self.assertFalse(self.r.transfer(ack, self.h, "D3"))
        self.assertEqual(self.r.status()["phase"], "review")
        self.assertIsNone(self.r.status()["writer"])

    def test_concurrent_create_and_claim(self):
        alert(self.r)
        with ThreadPoolExecutor(max_workers=5) as pool:
            list(pool.map(lambda _: self.r.obtain(self.h), range(8)))
            self.assertEqual(self.h.creates, 1)
            ack = self.r.review("D2")
            self.assertTrue(self.r.confirm(ack))
            self.assertTrue(self.r.transfer(ack, self.h, "D2"))
            outcomes = list(pool.map(lambda _: self.r.claim(ack, "D2"), range(8)))
        self.assertEqual(sum(outcomes), 1)
        restored = Relay(self.r.db, "work", "demo")
        self.assertFalse(restored.claim(ack, "D2"))
        self.assertFalse(restored.signal("A", 1, "warn"))

    def test_stop_from_monitor_and_guard_slot(self):
        alert(self.r)
        self.r.obtain(self.h)
        ack = self.r.review("D2")
        self.r.confirm(ack)
        key = dict(workspace="work", task="demo", root="A")
        self.assertEqual(process(self.r.db, dict(key, kind="release"))["slot"], "held")
        process(self.r.db, dict(key, kind="pause"))
        self.assertFalse(self.r.transfer(ack, self.h, "D2"))
        self.assertIsNone(self.r.status()["writer"])

    def test_reject_unverified_or_old_target(self):
        alert(self.r)
        self.h.timeout = True
        self.r.obtain(self.h)
        for changes in (
            dict(request="other"),
            dict(target="A"),
            dict(clean=False),
            dict(read_only=False),
        ):
            self.h.lookup = lambda req: replace(
                Receipt(req, "B", True, True), **changes
            )
            self.assertIsNone(self.r.obtain(self.h))
        self.assertEqual(self.r.status()["phase"], "creating")
        self.assertEqual(self.h.creates, 1)

    def test_evidence_id_is_not_reusable(self):
        alert(self.r)
        self.r.obtain(self.h)
        finish(self.r, self.h)
        self.assertTrue(self.r.progress("B1", 2, "first-result"))
        self.assertEqual(self.r.status()["idle"], 0)
        alert(self.r, "B1", 2)
        self.r.obtain(self.h)
        finish(self.r, self.h)
        self.assertFalse(self.r.progress("B2", 3, "first-result"))
        self.assertEqual(self.r.status()["idle"], 1)

    def test_stop_between_commit_and_dispatch(self):
        alert(self.r)
        self.r.obtain(self.h)
        ack = self.r.review("D2")
        self.assertTrue(self.r.confirm(ack))
        self.assertTrue(self.r.transfer(ack, self.h, "D2"))
        self.r.control("pause")
        self.assertFalse(self.r.claim(ack, "D2"))

    def test_lost_host_after_ack_never_grants(self):
        alert(self.r)
        self.r.obtain(self.h)
        ack = self.r.review("D2")
        self.r.confirm(ack)
        self.h.unknown = True
        restored = Relay(self.r.db, "work", "demo")
        self.assertFalse(restored.transfer(ack, self.h, "D2"))
        self.assertIsNone(restored.status()["writer"])
        self.assertEqual(self.h.creates, 1)
        self.h.unknown = False
        self.assertTrue(restored.transfer(ack, self.h, "D2"))
        self.assertFalse(restored.claim(ack, "changed"))
        self.assertFalse(restored.claim(ack, "D2"))
        self.assertIsNone(restored.status()["writer"])

    def test_history_lost_or_overrun_during_handoff(self):
        key = dict(workspace="work", task="demo", root="A")
        for i, event in enumerate(
            (
                dict(kind="compact"),
                dict(kind="compact", id="third", trigger="auto", seq=4),
                dict(kind="usage", seq=4, source="account", percent=92),
            )
        ):
            r, host, _ = setup(self.base / f"gap{i}.db")
            alert(r)
            host.busy = False
            process(r.db, dict(key, **event))
            self.assertIsNone(r.obtain(host))
            self.assertIsNone(r.status()["writer"])
            self.assertEqual(host.creates, 0)

    def test_pause_request_is_not_a_threshold_warning(self):
        alert(
            self.r,
            before_usage=lambda: self.assertTrue(
                self.r.signal("A", 1, "request_safe_pause")
            ),
        )
        self.assertIsNone(self.r.obtain(self.h))
        self.assertIsNone(self.r.status()["writer"])
        self.assertEqual(self.h.creates, 0)

    def test_unknown_source_and_shared_workspace(self):
        other = Relay(self.r.db, "work", "other")
        self.assertEqual(other.bind("X", enabled=True, capable=True), "manual")
        process(self.r.db, dict(workspace="work", task="other", root="X", kind="start"))
        self.assertEqual(other.bind("X", enabled=True, capable=True), "busy")

    def test_replay_live_samples_through_current_controller(self):
        # Reconstruct turn boundaries from the sanitized lab timeline, with a fake host.
        timeline = (
            Path(__file__).resolve().parents[1] / "docs/evidence/ch04-codex.jsonl"
        )
        entries = [json.loads(line) for line in timeline.read_text().splitlines()]
        meter = TurnMeter(entries[0]["version"])
        key = dict(workspace="work", task="demo", root="A")
        seq = 0
        meter.accept({"event": "turn_start"})
        for row in entries:
            if row["event"] == "usage":
                meter.accept(row)
                continue
            if row["event"] == "compact":
                meter.accept(row)
                event = dict(kind="compact", trigger="manual", id=str(row["count"]))
            elif row["event"] == "sample":
                sample = meter.accept({"event": "turn_end", "status": "completed"})
                self.assertEqual(sample["used_percent"], row["used_percent"])
                event = dict(
                    kind="usage", source="window", percent=sample["used_percent"]
                )
            else:
                continue
            seq += 1
            result = process(self.r.db, dict(key, **event, seq=seq))
            self.assertEqual(result["actions"], row["actions"])
            for action in result["actions"]:
                self.assertTrue(self.r.signal("A", 1, action))
            meter.accept({"event": "turn_start"})
        self.assertIsNone(self.r.status()["writer"])
        self.assertEqual(self.r.obtain(self.h), "B1")
        finish(self.r, self.h)
        self.assertEqual(self.r.status()["writer"], "B1")

    def test_lost_dispatch_fences_only_the_matching_turn(self):
        alert(self.r)
        self.r.obtain(self.h)
        ack=self.r.review("D2")
        self.r.confirm(ack)
        self.r.transfer(ack,self.h,"D2")
        self.assertFalse(self.r.lost_dispatch(ack.request,2))
        self.assertTrue(self.r.claim(ack,"D2"))
        self.assertFalse(self.r.lost_dispatch("stale",2))
        self.assertFalse(self.r.lost_dispatch(ack.request,1))
        self.assertTrue(self.r.lost_dispatch(ack.request,2))
        restored=Relay(self.r.db,"work","demo")
        self.assertEqual(restored.status()["phase"],"uncertain")
        self.assertIsNone(restored.status()["writer"])
        self.assertFalse(restored.claim(ack,"D2"))
        self.assertFalse(restored.signal(ack.target,2,"prepare"))
        self.assertFalse(restored.progress(ack.target,2,"fake"))
        self.assertIsNone(restored.obtain(self.h))
        self.assertEqual(self.h.creates,1)

    def test_uncertain_requires_one_human_review_without_replay(self):
        alert(self.r)
        self.r.obtain(self.h)
        ack = self.r.review("D2")
        self.r.confirm(ack)
        self.r.transfer(ack, self.h, "D2")
        self.assertTrue(self.r.claim(ack, "D2"))
        self.assertTrue(self.r.lost_dispatch(ack.request, 2))
        self.assertTrue(
            self.r.reconcile_uncertain(
                ack.request,
                2,
                outcome="applied",
                evidence="manual-file-check",
                snapshot="D2",
            )
        )
        self.assertEqual(self.r.status()["phase"], "manual_stop")
        self.assertFalse(
            self.r.reconcile_uncertain(
                ack.request,
                2,
                outcome="applied",
                evidence="duplicate-review",
                snapshot="D2",
            )
        )
        self.assertFalse(self.r.claim(ack, "D2"))
        self.assertFalse(self.r.progress("B1", 2, "manual-replay"))
