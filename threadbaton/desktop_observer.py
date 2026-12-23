"""Checks on a *bound* Desktop worker. No writes, permissions or inferred usage."""
import json
import os
from pathlib import Path
import re
import time
from datetime import datetime


class Blocked(ValueError):
    """A stable, non-sensitive reason to stop the relay."""


def require(value, reason):
    if not value:
        raise Blocked(reason)


def identifier(value):
    require(isinstance(value, str) and re.fullmatch(
        r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", value), "invalid_id")
    return value


def identity(commands, root, head):
    """Desktop exposes output.text, not aggregatedOutput. No fallback to an echo."""
    require(len(commands) == 1, "identity_command_count")
    item = commands[0]
    output = item.get("output")
    require(item.get("status") == "completed" and type(item.get("exitCode")) is int
            and item["exitCode"] == 0 and item.get("cwd") == root
            and isinstance(output, dict) and output.get("truncated") is False
            and isinstance(output.get("text"), str), "identity_output_missing")
    require(output["text"].splitlines() == [root, root, head], "identity_mismatch")
    command = "pwd -P && git rev-parse --show-toplevel && git rev-parse HEAD"
    require(item.get("command") in (command, "/bin/zsh -lc '" + command + "'",
                                    "/bin/bash -lc '" + command + "'"), "identity_command")


def observe(worker, sample, now=None):
    """Check newest-first host history, advancing only a monotone, bounded prefix."""
    now = time.time() if now is None else now
    require(sample.get("complete") is True, "incomplete_history")
    require(sample.get("id") == worker["id"] and sample.get("cwd") == worker["root"]
            and sample.get("hostId") == "local", "wrong_worker")
    turns = sample["turns"]
    expected = worker["turns"]
    require(len(turns) == len(expected) in (1, 2), "unexpected_turn")
    events = []
    for index, turn in enumerate(reversed(turns)):
        tid = identifier(turn["id"])
        require(expected[index] in (None, tid) and (index == 0 or tid != expected[0]),
                "turn_mismatch")
        expected[index] = tid
        require(turn["status"] in ("inProgress", "completed") and not turn.get("error")
                and (turn is turns[0] or turn["status"] == "completed"), "worker_failed")
        for event in turn["compactions"]:
            require(isinstance(event, str) and 0 < len(event) <= 128, "missing_event_id")
            key = [tid, event]
            if key not in events:
                events.append(key)
    old = worker["events"]
    require(events[:len(old)] == old, "lost_compaction")
    require(len(events) <= worker["limit"], "compaction_overrun")
    require(now >= worker["sampled"], "clock_regressed")
    gap = now - worker["sampled"]
    worker["max_gap"] = max(worker["max_gap"], gap)
    worker.update(events=events, sampled=now, polls=worker["polls"] + 1)
    at_rest = turns[0]["status"] == "completed" and sample.get("status") == "idle"
    if at_rest:
        require(sample.get("model") == worker["settings"]["model"]
                and sample.get("reasoningEffort") == worker["settings"]["reasoning_effort"],
                "model_mismatch")
    return at_rest, gap


def log_path(tid, archived=False):
    identifier(tid)
    home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")).resolve()
    folder = home / ("archived_sessions" if archived else "sessions")
    matches = list(folder.rglob("*-" + tid + ".jsonl"))
    require(len(matches) == 1 and matches[0].resolve() == matches[0]
            and matches[0].is_file(), "worker_history_unavailable")
    return matches[0]


def read_log(worker, archived=False):
    """Require matching native creation, turn IDs, settings and window lineage.

    Called at a safe point. Never copy a prompt, tool output or transcript to state.
    """
    path = log_path(worker["id"], archived)
    with path.open(encoding="utf-8") as stream:
        return inspect_log(stream, worker)


def follow_turn(worker, is_current, timeout=900):
    """Independent bounded read of the bound worker's local event stream.

    Passive diagnostics only. The native item IDs and the complete window chain
    still have to agree at settlement, including on recovery.
    """
    deadline = time.monotonic() + timeout
    path = log_path(worker["id"])
    active = None
    turns = []
    delays = {}
    polls = 0
    last, gap = time.monotonic(), 0
    with path.open("rb") as stream:
        original = os.fstat(stream.fileno())
        while time.monotonic() < deadline:
            require(is_current(), "watch_finished")
            now = time.monotonic()
            gap, last = max(gap, now - last), now
            st = path.stat()
            require(os.path.samestat(original, st) and st.st_size >= stream.tell(), "log_rotated")
            polls += 1
            while True:
                start = stream.tell()
                line = stream.readline()
                if not line.endswith(b"\n"):
                    stream.seek(start)
                    break
                row = json.loads(line)
                kind, p = row["type"], row["payload"]
                if start == 0:
                    require(kind == "session_meta" and p["id"] == worker["id"]
                            and p["cwd"] == worker["root"], "wrong_worker")
                elif kind == "event_msg":
                    event = p["type"]
                    if event == "task_started":
                        active = p["turn_id"]
                        turns.append(active)
                        require(turns == worker["turns"][:len(turns)], "turn_mismatch")
                    if event == "turn_aborted":
                        raise Blocked("worker_aborted")
                    if event == "task_complete":
                        require(active and p["turn_id"] == active, "bad_completion")
                        if turns == worker["turns"]:
                            return dict(polls=polls, max_gap=round(gap, 2),
                                        count=len(delays), lag_seconds=list(delays.values()))
                        active = None
                elif kind == "compacted":
                    stamp = row.get("timestamp")
                    lag = None
                    if stamp:
                        at = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
                        if at.tzinfo is not None:
                            lag = round(time.time() - at.timestamp(), 2)
                    delays.setdefault(p["window_number"], lag)
            time.sleep(0.75)
    raise Blocked("watch_timeout")


def inspect_log(lines, worker):
    turns, windows, responses = [], [], set()
    active = first = previous = None
    settings = set()
    for index, line in enumerate(lines):
        require(line.endswith("\n"), "partial_log")
        row = json.loads(line)
        kind, p = row["type"], row["payload"]
        if index == 0:
            require(kind == "session_meta" and p.get("originator") == "Codex Desktop"
                    and p.get("thread_source") == "agent_created_thread"
                    and p.get("id") == worker["id"] and p.get("cwd") == worker["root"]
                    and not p.get("forked_from_id") and not p.get("parent_thread_id"),
                    "unbound_session")
        elif kind == "session_meta":
            raise Blocked("mixed_history")
        elif kind == "event_msg":
            event = p.get("type")
            if event == "task_started":
                require(not active, "overlapping_turns")
                active = identifier(p["turn_id"])
                turns.append(active)
            elif event == "task_complete":
                require(active and p.get("turn_id") == active, "bad_completion")
                active = None
            elif event == "turn_aborted":
                raise Blocked("worker_aborted")
        elif kind == "turn_context":
            require(active and p.get("turn_id") == active and p.get("cwd") == worker["root"],
                    "context_mismatch")
            actual = dict(model=p.get("model"), reasoning_effort=p.get("effort"),
                          sandbox=(p.get("sandbox_policy") or {}).get("type"),
                          approval_policy=p.get("approval_policy"))
            require(actual == worker["settings"], "settings_mismatch")
            settings.add(active)
        elif kind == "compacted":
            number = p["window_number"]
            root, prior, current, response = (p[k] for k in (
                "first_window_id", "previous_window_id", "window_id", "compaction_response_id"))
            require(type(number) is int and all(isinstance(v, str) and v for v in
                    (root, prior, current, response)), "missing_window")
            record = (root, prior, current, response, active)
            if 1 <= number <= len(windows) and windows[number - 1] == record:
                continue
            if not windows:
                first = previous = root
            require(active and number == len(windows) + 1 and first == root
                    and previous == prior and current != first and response not in responses
                    and all(current != w[2] for w in windows), "broken_window_chain")
            windows.append(record)
            responses.add(response)
            previous = current
    require(turns and turns == worker["turns"] and settings == set(turns) and active is None,
            "incomplete_turns")
    require([w[-1] for w in windows] == [item[0] for item in worker["events"]],
            "history_disagreement")
    return len(windows)
