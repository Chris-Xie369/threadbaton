import concurrent.futures
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from threadbaton.monitor import process
from threadbaton.store import initialize

PROJECT = Path(__file__).resolve().parents[1]
EXAMPLE = PROJECT / "examples/ch02.jsonl"
BASE = dict(workspace="demo", task="export", root="A")


class MonitorTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "state.db"
        initialize(self.db)

    def event(self, kind, **fields):
        return process(self.db, {**BASE, "kind": kind, **fields})

    def compact(self, number, **fields):
        return self.event("compact", **{"id": f"E{number}", "seq": number * 10,
                                        "trigger": "auto", **fields})

    def ready(self):
        self.event("start")
        self.compact(1)
        self.compact(2)

    def usage(self, seq, percent, **fields):
        return self.event("usage", seq=seq, percent=percent, **{"source": "window", **fields})

    def cli(self, *args, data="", code=0):
        cmd = [sys.executable, "-B", "-m", "threadbaton", *args]
        result = subprocess.run(cmd, input=data, cwd=PROJECT, capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return [json.loads(line) for line in result.stdout.splitlines()]

    def test_ch02_replay(self):
        outputs = self.cli("replay", EXAMPLE)
        inputs = [json.loads(line) for line in EXAMPLE.read_text().splitlines()]
        self.assertEqual(len(inputs), len(outputs))
        self.assertTrue(all(r["created"] == 0 for r in outputs))
        cases = {}
        for event, result in zip(inputs, outputs):
            cases.setdefault(event["case"], []).append(result)
        self.assertEqual(set(cases), set("ABCDEFGHIJ"))
        for r in cases["A"]:
            self.assertEqual((r["count"], r["actions"]), (0, []))
        self.assertEqual([r["count"] for r in cases["B"]], [1, 1, 1])
        self.assertEqual(cases["C"][0]["mode"], "ignored")
        self.assertEqual(cases["C"][1]["count"], 1)
        self.assertEqual(cases["C"][1]["actions"], [])
        self.assertEqual(cases["D"][0]["draft"], {"seq": 20, "ref": "D2"})
        self.assertEqual(cases["D"][0]["actions"], ["prepare"])
        self.assertIsNone(cases["D"][1]["percent"])
        self.assertEqual([r["actions"] for r in cases["E"]], [[], ["warn"], [], []])
        self.assertEqual([r["count"] for r in cases["F"]], [0, 2])
        self.assertEqual(cases["F"][0]["checkpoint"], "D2")
        self.assertEqual([r["reason"] for r in cases["G"] if r["mode"] == "manual"],
                         ["missing_history", "unverifiable_completion", "unknown_usage_order"])
        self.assertEqual(cases["H"][-1]["actions"], ["warn_early"])
        self.assertEqual(cases["I"][-3]["actions"], ["request_safe_pause"])
        self.assertEqual(cases["I"][-3]["checkpoint"], "D3")
        self.assertEqual(cases["I"][-1]["overruns"], 1)
        self.assertEqual(cases["I"][-1]["count"], 3)
        self.assertEqual(cases["I"][-1]["reason"], "over_limit")
        self.assertEqual([r["slot"] for r in cases["J"]], ["held","busy","busy","free","held","held"])
        self.assertEqual([r["count"] for r in cases["J"]], [2,0,0,0,0,2])

    def test_process_restart_and_no_reset_on_duplicate_start(self):
        args = ["record", "--db", self.db]
        lines = EXAMPLE.read_text().splitlines()
        first = self.cli(*args, data="\n".join(lines[:5]))
        self.assertEqual(first[-1]["count"], 1)
        resumed = self.cli(*args, data="\n".join([*lines[5:7], lines[0]]))
        self.assertEqual([r["count"] for r in resumed], [1, 1, 1])
        self.assertEqual(resumed[0]["reason"], "duplicate")
        self.cli(*args, data="\n".join(lines[7:15]))
        state = self.cli("status", "--db", self.db, "demo", "export", "A")[0]
        self.assertEqual(state["count"], 2)
        self.assertTrue(state["warned"])
        self.assertEqual(state["draft"], {"seq":20, "ref":"D2"})
        self.assertFalse(any(r["actions"] for r in self.cli(*args, data="\n".join(lines[:15]))))

    def test_corrupt_missing_and_exclusive_creation(self):
        self.db.unlink()
        for content in (None, b"not a database", b""):
            with self.subTest(content=content):
                if content is not None:
                    self.db.write_bytes(content)
                result = self.event("start")
                self.assertEqual(result["reason"], "storage_unavailable")
                self.assertIsNone(result["count"])
                self.assertEqual(result["actions"], [])
                if content is None:
                    self.assertFalse(self.db.exists())
                else:
                    with self.assertRaises(FileExistsError):
                        initialize(self.db)
                    self.assertEqual(self.db.read_bytes(), content)

    def test_ambiguous_and_conflicting_completions_stay_unknown(self):
        self.ready()
        self.assertIsNone(self.compact(2, seq=21)["count"])
        self.assertIsNone(self.event("resume")["count"])
        self.assertIsNone(self.event("start")["count"])
        self.assertFalse(self.usage(30, 98)["actions"])
        for i, spec in enumerate([dict(seq=10), dict(seq=5), dict(id=None), dict(seq=True),
                                  dict(trigger="pre"), dict(seq=2**80)]):
            root = "session" + str(i)
            self.event("start", root=root)
            self.compact(1, root=root)
            self.assertIsNone(self.compact(2, root=root, **spec)["count"])
        self.assertIsNone(self.event("resume", root="fork")["count"])
        self.assertIsNone(self.event("start", root="fork")["count"])

    def test_only_fresh_window_usage(self):
        self.ready()
        for seq, percent, source in [(19, 99, "window"), (20, 99, "window"), (None, 90, "window"),
                                     (21, 99, "billing"), (22, 101, "window"), (23, None, "window"),
                                     (24, True, "window"), (25, float("nan"), "window")]:
            r = self.usage(seq, percent, source=source)
            self.assertIsNone(r["percent"])
            self.assertFalse(r["actions"])
        self.assertEqual(self.usage(26, 74)["percent"], 74)
        self.assertEqual(self.usage(25, 98)["percent"], 74)
        self.assertEqual(self.usage(27, 75)["actions"], ["warn"])
        self.assertFalse(self.usage(28, 90)["actions"])
        self.assertEqual(self.compact(3)["overruns"], 1)
        self.assertFalse(self.usage(31, 98)["actions"])

    def test_pre_no_duplicate_or_blocking(self):
        self.ready()
        self.assertEqual(self.event("pre", seq=15)["actions"], [])
        self.assertEqual(self.event("pre", seq=29)["actions"], ["request_safe_pause"])
        self.assertEqual(self.event("pre", seq=29)["actions"], [])
        self.assertEqual(self.event("failed")["count"], 2)
        self.assertEqual(self.compact(3)["count"], 3)
        self.assertEqual(self.compact(3)["overruns"], 1)

    def test_task_stops_override_alerts_without_falsifying_count(self):
        for kind in ("pause", "cancel", "finish", "revoke"):
            self.event("start", task=kind)
            self.compact(1, task=kind)
            self.event(kind, task=kind)
            self.assertFalse(self.compact(2, task=kind)["actions"])
            self.assertFalse(self.usage(21, 95, task=kind)["actions"])
            self.assertEqual(self.event("resume", task=kind)["count"], 2)
            self.assertEqual(self.event("start", root="B", task=kind)["mode"], "stopped")
            self.assertEqual(self.event("reserve", task=kind)["slot"], "free")

    def test_concurrent_duplicate_and_reservations(self):
        self.event("start")
        self.compact(1)
        self.event("start", task="other")
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            repeated = list(pool.map(self.compact, [2]*8))
            warnings = list(pool.map(lambda i: self.usage(i, 85), range(21, 29)))
            claims = list(pool.map(lambda t: self.event("reserve", task=t), ["export", "other"]))
        self.assertEqual(sum(r["actions"] == ["prepare"] for r in repeated), 1)
        self.assertTrue(all(r["count"] == 2 for r in repeated))
        self.assertEqual(sum(r["actions"] == ["warn"] for r in warnings), 1)
        self.assertEqual(sorted(r["slot"] for r in claims), ["busy", "held"])
        owner, other = ("export","other") if claims[0]["slot"] == "held" else ("other","export")
        self.assertEqual(self.event("release", task=other)["slot"], "busy")
        self.assertEqual(self.event("release", task=owner)["slot"], "free")
        self.assertEqual(self.event("reserve", task=other)["slot"], "held")

    def test_custom_policy(self):
        self.db = self.db.parent / "custom.sqlite"
        self.cli("init", "--db", self.db, "--limit", "1", "--threshold", "60")
        self.event("start")
        self.assertEqual(self.compact(1)["actions"], ["prepare"])
        self.assertFalse(self.usage(11, 59)["actions"])
        self.assertEqual(self.usage(12, 60)["actions"], ["warn"])
        self.assertEqual(self.cli("init", "--db", self.db, code=2)[0]["reason"], "already_initialized")
        self.assertEqual(self.event("status")["count"], 1)
        for limit, threshold in ((0,75),(2,0),(1,101),(True,20),(2,float("nan"))):
            with self.assertRaises(ValueError):
                initialize(self.db, limit, threshold)

    def test_filtered_payload_and_checkpoint_order(self):
        secret = "FAKE_PRIVATE_SENTINEL"
        self.event("start")
        self.event("checkpoint", ref="D3", revision=3)
        self.event("checkpoint", ref="D1", revision=1)
        self.compact(1, compact_summary=secret)
        result = self.compact(2, transcript=secret)
        self.assertEqual(result["draft"]["ref"], "D3")
        self.assertNotIn(secret.encode(), self.db.read_bytes())
        self.assertNotIn(secret, json.dumps(result))
        self.assertEqual(self.db.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.event("checkpoint", revision=4, ref="../path")["mode"], "manual")

    def test_invalid_input_stops_stream(self):
        r = self.cli("record", "--db", self.db, data="bad json\n"+EXAMPLE.read_text(), code=2)
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["reason"], "invalid_event")
        self.assertIsNone(self.event("status")["count"])
