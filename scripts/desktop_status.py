"""Read only the invoking Codex Desktop thread. Never infer live usage from a rollout."""

import json
import os
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from threadbaton.store import project_policy


def manual(reason):
    return dict(
        mode="manual",
        reason=reason,
        recorded_compactions=None,
        percent=None,
        prepare_draft=False,
        created=0,
    )


def inspect(lines, thread, cwd, now):
    previous = first = None
    windows = {}
    meta = False
    last = None
    for line in lines:
        if not line.endswith("\n"):
            return manual("partial_record")
        data = json.loads(line)
        payload = data["payload"]
        kind = data["type"]
        if not meta:
            if (
                kind != "session_meta"
                or payload["id"] != thread
                or payload["originator"] != "Codex Desktop"
                or payload["thread_source"] != "user"
                or Path(payload["cwd"]).resolve() != cwd.resolve()
            ):
                return manual("wrong_scope")
            meta = True
        elif kind == "session_meta":
            return manual("mixed_history")
        last = datetime.fromisoformat(data["timestamp"].replace("Z", "+00:00"))
        if kind != "compacted":
            continue
        number = payload["window_number"]
        root, prior, current, response = (
            payload[k]
            for k in (
                "first_window_id",
                "previous_window_id",
                "window_id",
                "compaction_response_id",
            )
        )
        if type(number) is not int or not all(
            isinstance(v, str) and v for v in (root, prior, current, response)
        ):
            return manual("missing_identity")
        row = (root, prior, current, response)
        if windows.get(number) == row:
            continue
        if first is None:
            first = previous = root
        if (
            number != len(windows) + 1
            or first != root
            or prior != previous
            or current == first
            or any(current == w[2] or response == w[3] for w in windows.values())
        ):
            return manual("broken_chain")
        windows[number] = row
        previous = current
    if last is None:
        return manual("empty_history")
    age = (now - last).total_seconds()
    # This diagnostic never authorizes a switch, even on a recently flushed log.
    report = manual(
        "stale_log"
        if age > 120
        else "clock_skew"
        if age < 0
        else "unverified_desktop_usage"
    )
    try:
        policy = project_policy(cwd)
    except (ValueError, OSError, sqlite3.Error):
        return manual("policy_unavailable")
    report.update(
        handoff_policy=policy,
        recorded_compactions=len(windows),
        prepare_draft=len(windows) >= policy["compaction_round_limit"],
        last_record_age_seconds=int(age),
    )
    return report


def status():
    thread = os.environ.get("CODEX_THREAD_ID", "")
    if not re.fullmatch(
        r"[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}", thread
    ):
        return manual("missing_thread")
    home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    try:
        root = (home / "sessions").resolve()
        matches = list(root.rglob("*-" + thread + ".jsonl"))
        if len(matches) != 1 or matches[0].resolve() != matches[0]:
            return manual("missing_or_ambiguous_log")
        with matches[0].open(encoding="utf-8") as stream:
            return inspect(stream, thread, Path.cwd(), datetime.now(timezone.utc))
    except (
        OSError,
        ValueError,
        TypeError,
        AttributeError,
        KeyError,
        RecursionError,
        OverflowError,
    ):
        return manual("unreadable_history")


if __name__ == "__main__":
    print(json.dumps(status(), indent=2))
