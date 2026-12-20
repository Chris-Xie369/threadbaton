"""Version-pinned Codex TUI context meter. Never infer sample freshness from arrival alone."""

from math import floor

SUPPORTED = "codex-cli 0.177.4"
BASELINE = 12000


def context_meter(last, window):
    if (
        type(window) is not int
        or type(last) is not int
        or not 0 <= last <= window
        or window <= BASELINE
    ):
        return None
    capacity = window - BASELINE
    used = max(0, last - BASELINE)
    # Match Rust's nearest-integer rounding of the remaining percentage.
    return {
        "used_percent": 100 * used / capacity,
        "display_remaining": floor((capacity - used) / capacity * 100 + 0.5),
    }


class TurnMeter:
    """Use a fresh, normal request from a successfully completed turn."""

    def __init__(self, version):
        self.supported = version == SUPPORTED
        self.total = 0
        self.window = None
        self.active = False
        self.pending = False
        self.candidate = None

    def accept(self, data):
        event = data["event"]
        if event == "turn_start":
            self.active = True
            self.pending = False
            self.candidate = None
        elif event in ("pre", "compact"):
            # A normal model request can follow automatic compaction in this same turn.
            self.candidate = None
            if event == "pre":
                self.pending = True
            else:
                self.active = (
                    self.active and self.pending and data.get("trigger") == "auto"
                )
                self.pending = False
        elif event in ("missing_start", "unidentified"):
            self.active = False
            self.candidate = None
        elif event == "usage":
            self.candidate = None
            total = data["cumulative"]
            if type(total) is not int or total <= self.total:
                return None
            delta = total - self.total
            self.total = total
            if self.window is None and data["phase"] == "request":
                self.window = data["window"]
            if (
                self.supported
                and self.active
                and not self.pending
                and data["phase"] == "request"
                and self.window == data["window"]
                and delta == data["last"]
            ):
                self.candidate = context_meter(data["last"], data["window"])
        elif event == "turn_end":
            result = (
                self.candidate
                if self.active and data["status"] == "completed"
                else None
            )
            self.active = False
            self.candidate = None
            return result
        return None
