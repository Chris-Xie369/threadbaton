import unittest

from threadbaton.window import SUPPORTED, TurnMeter, context_meter


class WindowTests(unittest.TestCase):
    def test_real_tui_and_unrounded_warning_boundary(self):
        measured = context_meter(20937, 258400)
        self.assertEqual(measured["display_remaining"], 96)
        self.assertAlmostEqual(measured["used_percent"], 3.62702922, places=5)
        self.assertEqual(context_meter(22950, 26600)["used_percent"], 75)
        self.assertLess(context_meter(22949, 26600)["used_percent"], 75)
        self.assertEqual(context_meter(22949, 26600)["display_remaining"], 25)
        self.assertEqual(context_meter(100, 26600)["used_percent"], 0)
        self.assertEqual(context_meter(26600, 26600)["used_percent"], 100)
        for pair in (
            (None, 20000),
            (1, 12000),
            (27000, 26600),
            (True, 26600),
            (-1, 30000),
        ):
            self.assertIsNone(context_meter(*pair))

    def reading(self, meter, total, phase="request", window=26600):
        meter.accept(
            {
                "event": "usage",
                "phase": phase,
                "last": 23000,
                "cumulative": total,
                "window": window,
            }
        )

    def test_replayed_or_estimated_input_never_triggers(self):
        start = {"event": "turn_start"}
        done = {"event": "turn_end", "status": "completed"}
        m = TurnMeter(SUPPORTED)
        m.accept(start)
        self.reading(m, 23000)
        self.assertGreater(m.accept(done)["used_percent"], 75)
        for total, phase, window in (
            (23000, "outside_turn", 26600),
            (23000, "request", 26600),
            (46000, "estimate", 26600),
            (69000, "compacting", 26600),
            (92000, "request", 30000),
            (92001, "request", 26600),
        ):
            m.accept(start)
            self.reading(m, total, phase, window)
            self.assertIsNone(m.accept(done))

    def test_compaction_failure_and_version_gate(self):
        for version, interruption, status in (
            (SUPPORTED, "pre", "completed"),
            (SUPPORTED, "compact", "completed"),
            (SUPPORTED, "other", "failed"),
            ("unknown", "other", "completed"),
        ):
            meter = TurnMeter(version)
            meter.accept({"event": "turn_start"})
            self.reading(meter, 23000)
            meter.accept({"event": interruption})
            self.assertIsNone(meter.accept({"event": "turn_end", "status": status}))

    def test_first_request_inside_auto_compaction_turn(self):
        meter = TurnMeter(SUPPORTED)
        meter.accept({"event": "turn_start"})
        self.reading(meter, 23000)
        meter.accept({"event": "pre"})
        self.reading(meter, 23000, "compacting")
        meter.accept({"event": "compact", "trigger": "auto"})
        self.reading(meter, 46000)
        self.assertGreater(
            meter.accept({"event": "turn_end", "status": "completed"})["used_percent"],
            75,
        )

    def test_unpaired_or_manual_compact_cannot_rearm_same_turn(self):
        for events in (
            ({"event": "pre"},),
            ({"event": "compact", "trigger": "auto"},),
            ({"event": "pre"}, {"event": "compact", "trigger": "manual"}),
        ):
            m = TurnMeter(SUPPORTED)
            m.accept({"event": "turn_start"})
            for event in events:
                m.accept(event)
            self.reading(m, 23000)
            self.assertIsNone(m.accept({"event": "turn_end", "status": "completed"}))
