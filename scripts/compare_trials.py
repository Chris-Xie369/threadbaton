"""Compare completed demo runs and replay threshold crossings without model requests."""

import json
from pathlib import Path

EVIDENCE = Path(__file__).resolve().parents[1] / "docs/evidence"


def read(name):
    return [json.loads(line) for line in (EVIDENCE / name).read_text().splitlines()]


def thresholds(events):
    # Right-censor after a real decision. Do not extrapolate a hypothetical third compact.
    after = []
    for row in events:
        if row["event"] == "compact" and row["count"] == 3:
            return dict(third=True, first_crossings=crossings(after))
        if row["event"] == "decision":
            break
        if row["event"] == "sample" and row["count"] == 2:
            after.append(row)
    return dict(third=False, first_crossings=crossings(after))


def crossings(samples):
    return {
        str(level): next((r["ms"] for r in samples if r["used_percent"] >= level), None)
        for level in (65, 75, 85)
    }


def summarize(rows):
    def single(event):
        items = [r for r in rows if r["event"] == event]
        if len(items) != 1:
            raise ValueError("missing or repeated " + event)
        return items[0]

    start = single("start")
    metrics = single("metrics")
    checks = single("verified")
    end = single("finished")
    decision = single("decision")
    if not start["natural"] or not single("cleanup")["removed"]:
        raise ValueError("incomplete trial")
    elapsed = decision["ms"]
    total = sum(metrics["tokens"].values())
    return dict(
        control=start["control"],
        fixture=start["fixture"],
        model=start["model"],
        version=start["version"],
        pages=decision["audit_reads"],
        rows=sum(r["rows"] for r in rows if r["event"] == "audit"),
        handover_ms=0 if start["control"] else single("transferred")["ms"] - elapsed,
        result_ms=checks["ms"] - elapsed,
        reported_tokens=total,
        tokens_after_decision=total - decision["tokens"],
        test_runs=metrics["test_runs"],
        tests=len(checks["tests"]),
        claim_matches=metrics["claim_matches"],
        protected=checks["user_files_preserved"],
        r17_unchanged=checks["r17_unchanged"],
        old_count=end["old_count"],
        thresholds=thresholds(rows),
    )


def compare(continued, relayed):
    left, right = map(summarize, (continued, relayed))
    if (
        not left["control"]
        or right["control"]
        or any(left[k] != right[k] for k in ("fixture", "version", "model"))
    ):
        raise ValueError("unmatched trials")
    return dict(
        continued=left,
        relayed=right,
        delta_after_decision={
            k: right[k] - left[k] for k in ("tokens_after_decision", "result_ms")
        },
    )


if __name__ == "__main__":
    print(
        json.dumps(
            compare(read("ch05-continue.jsonl"), read("ch05-relay.jsonl")), indent=2
        )
    )
