"""Offline sensitivity tests with known outcomes. These are not client observations."""

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from threadbaton.monitor import process
from threadbaton.store import initialize

CASES = {
    "short_finish": ([45, 67, 71], "finish"),
    "steady_overrun": ([59, 69, 76, 87], "compact"),
    "sudden_overrun": ([55, 71, 79], "compact"),
    "jump_overrun": ([42, 60], "compact"),
}


def replay():
    report = {}
    for line in (65, 75, 85):
        outcomes = {}
        for name, (samples, end) in CASES.items():
            with TemporaryDirectory() as tmp:
                db = Path(tmp) / "trial.db"
                initialize(db, threshold=line)

                def send(kind, **kw):
                    return process(
                        db,
                        dict(
                            workspace="trial", task="export", root="A", kind=kind, **kw
                        ),
                    )

                send("start")
                for i in (1, 2):
                    send("compact", id=str(i), trigger="auto", seq=i)
                first = None
                for seq, pct in enumerate(samples, 3):
                    if (
                        "warn"
                        in send("usage", seq=seq, source="window", percent=pct)[
                            "actions"
                        ]
                    ):
                        first = pct
                state = send(end, seq=len(samples) + 3, id="3", trigger="auto")
                outcomes[name] = dict(
                    first=first,
                    early=first is not None and end == "finish",
                    third=state["count"] == 3,
                    missed=first is None and state["count"] == 3,
                )
        report[str(line)] = outcomes
    return report


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
