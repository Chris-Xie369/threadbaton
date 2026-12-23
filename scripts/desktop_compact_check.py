"""Redacted observations from this Desktop root's rollout, never a live trigger."""

import json
import os
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import desktop_status


def inspect(lines, thread, cwd, now):
    """Only count allowlisted event fields. Log order is not delivery evidence."""
    version = None
    latest = 0
    after = Counter()
    hooks = Counter()
    usage = Counter()

    def observed():
        nonlocal version, latest
        for line in lines:
            # Let the existing validator reject malformed or out-of-scope records.
            yield line
            row = json.loads(line)
            kind, data = row["type"], row["payload"]
            if kind == "session_meta":
                if data.get("parent_thread_id") or data.get("forked_from_id"):
                    raise ValueError("non-root session")
                value = data.get("cli_version")
                if isinstance(value, str) and re.fullmatch(
                    r"\d{1,4}\.\d{1,4}\.\d{1,6}(?:-(?:alpha|beta|rc)(?:\.\d{1,6})*)?", value
                ):
                    version = value
            elif kind == "compacted" and data["window_number"] > latest:
                latest = data["window_number"]
                after.clear()
            elif kind == "turn_context":
                after["turn_context"] += 1
            elif kind == "event_msg":
                event = data.get("type")
                if event in ("task_started", "task_complete", "turn_aborted",
                             "item_completed", "context_compacted", "token_count"):
                    after[event] += 1
                if event == "token_count":
                    usage["events"] += 1
                    info = data.get("info") or {}
                    last = (info.get("last_token_usage") or {}).get("total_tokens")
                    window = info.get("model_context_window")
                    if type(last) is int and type(window) is int and 0 <= last <= window and window > 0:
                        usage["with_last_and_window"] += 1
                        after["with_last_and_window"] += 1
                if event in ("hook_started", "hook_completed"):
                    run = data.get("run") or {}
                    name = run.get("eventName", run.get("event_name"))
                    if name in ("postCompact", "post_compact", "PostCompact"):
                        hooks[event] += 1
                        after[event] += 1
                        result = run.get("status")
                        if result in ("running", "completed", "failed", "blocked", "stopped"):
                            hooks["status_" + result] += 1

    check = desktop_status.inspect(observed(), thread, cwd, now)
    count = check["recorded_compactions"]
    if count is None:
        return desktop_status.manual(check["reason"])
    return dict(
        desktop_status.manual(check["reason"]),
        cli_version=version,
        recorded_compactions=count,
        chain="consistent" if count else "not_observed",
        after_last_compaction=dict(after) if count else None,
        postcompact_hook_records=dict(hooks) or None,
        token_count_records=dict(usage) or None,
        assistant_notification="unverified",
    )


def status():
    thread = os.environ.get("CODEX_THREAD_ID", "")
    if not re.fullmatch(r"[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}", thread):
        return desktop_status.manual("missing_thread")
    try:
        home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
        matches = list((home / "sessions").resolve().rglob("*-" + thread + ".jsonl"))
        if len(matches) != 1 or matches[0].resolve() != matches[0] or not matches[0].is_file():
            return desktop_status.manual("missing_or_ambiguous_log")
        with matches[0].open(encoding="utf-8") as lines:
            return inspect(lines, thread, Path.cwd(), datetime.now(timezone.utc))
    except (OSError, ValueError, TypeError, AttributeError, KeyError, RecursionError, OverflowError):
        return desktop_status.manual("unreadable_history")


if __name__ == "__main__":
    print(json.dumps(status(), indent=2))
