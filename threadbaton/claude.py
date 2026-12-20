"""Claude Code lab adapter. One private DB per explicitly bound fresh root."""

import json
import shlex
import sys
import time
from hashlib import sha256
from pathlib import Path

from .monitor import apply
from .store import initialize, transaction


AUTO_HOST_CAPABILITIES = (
    "retire_old",
    "create_clean_read_only",
    "review_read_only",
    "grant_write",
    "fence_old",
)


def root_key(session):
    if not isinstance(session, str) or not session:
        raise ValueError("missing session")
    return "cc-" + sha256(session.encode()).hexdigest()


def compact_event_id(root, seq, trigger):
    """Return a stable local ID for one persisted PreCompact/PostCompact pair.

    Claude does not currently provide a unique occurrence ID in the hook
    payload.  The controller therefore allocates the sequence at PreCompact,
    persists it before returning, and reuses the same derived ID at
    PostCompact.  The ID survives a callback process restart and is scoped to
    the bound root session.
    """
    if not isinstance(root, str) or not root:
        raise ValueError("missing root")
    if type(seq) is not int or seq <= 0:
        raise ValueError("invalid compaction sequence")
    if trigger not in ("manual", "auto"):
        raise ValueError("invalid compaction trigger")
    digest = sha256(f"{root}\0{seq}\0{trigger}".encode()).hexdigest()[:32]
    return "compact-" + digest


def _pending_record(root, seq, value):
    if not value:
        return None
    try:
        record = json.loads(value)
    except (TypeError, ValueError):
        # Databases made by preview.1 stored only the trigger.  Treat that
        # shape as a recoverable pending pair using the already persisted seq.
        if value in ("manual", "auto"):
            return {
                "seq": seq,
                "trigger": value,
                "id": compact_event_id(root, seq, value),
            }
        return None
    if not isinstance(record, dict):
        return None
    trigger = record.get("trigger")
    pending_seq = record.get("seq")
    event_id = record.get("id")
    if (
        trigger not in ("manual", "auto")
        or type(pending_seq) is not int
        or pending_seq <= 0
        or not isinstance(event_id, str)
        or not event_id
    ):
        return None
    return {"seq": pending_seq, "trigger": trigger, "id": event_id}


def automatic_capability_report(capabilities):
    """Explain whether a Claude host may be allowed into automatic mode.

    CLI flags alone are not enough.  The host must prove that it can retire
    the old writer, create a clean read-only session, validate its response,
    grant write permission only after the relay transfer, and fence the old
    session from returning.  Missing proof keeps the caller in manual mode.
    """
    if not isinstance(capabilities, dict):
        capabilities = {}
    missing = [name for name in AUTO_HOST_CAPABILITIES if capabilities.get(name) is not True]
    return {
        "mode": "automatic" if not missing else "manual",
        "missing": missing,
        "capabilities": {name: capabilities.get(name) is True for name in AUTO_HOST_CAPABILITIES},
    }


def bind(path, session):
    """Only call before launching a clean session, never when attaching to unknown history."""
    initialize(path)
    with transaction(path) as db:
        db.execute(
            "CREATE TABLE binding(root TEXT PRIMARY KEY, seq INTEGER, pending TEXT)"
        )
        key = ("lab", "claude", root_key(session))
        db.execute("INSERT INTO binding VALUES(?,0,NULL)", key[2:])
        apply(db, key, "start", {})


def observe(path, payload, channel):
    """Drop the summary and all non-window data at ingress. No actions on raw percentages."""
    if (
        not isinstance(payload, dict)
        or not payload.get("session_id")
        or payload.get("agent_id")
    ):
        return None
    root = root_key(payload["session_id"])
    with transaction(path) as db:
        binding = db.execute("SELECT * FROM binding WHERE root=?", (root,)).fetchone()
        if not binding:
            return None
        seq, pending = binding["seq"], binding["pending"]
        pending_record = _pending_record(root, seq, pending)
        key = ("lab", "claude", root)
        if channel == "status":
            window = payload.get("context_window") or {}
            pct = window.get("used_percentage")
            size = window.get("context_window_size")
            current = isinstance(window.get("current_usage"), dict)
            if type(pct) not in (int, float) or not 0 <= pct <= 100:
                pct = None
            if type(size) is not int or size <= 0:
                size = None
            phase = (
                "compacting"
                if pending
                else "observed"
                if current and pct is not None
                else "empty"
            )
            return {
                "event": "status",
                "phase": phase,
                "percent": pct,
                "size": size,
                "current": current,
                "actions": [],
            }
        event, trigger = payload.get("hook_event_name"), payload.get("trigger")
        if channel != "hook" or trigger not in ("auto", "manual"):
            return None
        event_id = None
        if event == "PreCompact" and pending is None:
            seq += 1
            event_id = compact_event_id(root, seq, trigger)
            pending = json.dumps(
                {"seq": seq, "trigger": trigger, "id": event_id},
                separators=(",", ":"),
                sort_keys=True,
            )
            result = apply(db, key, "pre", {"seq": seq})
        elif (
            event == "PostCompact"
            and pending_record is not None
            and pending_record["trigger"] == trigger
        ):
            seq = pending_record["seq"]
            event_id = pending_record["id"]
            pending = None
            result = apply(
                db,
                key,
                "compact",
                {"id": event_id, "seq": seq, "trigger": trigger},
            )
        else:
            # PostCompact has no guaranteed unique occurrence ID. Never count an orphan.
            return {"event": "unpaired", "actions": [], "mode": "manual"}
        db.execute(
            "UPDATE binding SET seq=?,pending=? WHERE root=?", (seq, pending, root)
        )
        response = {
            "event": event,
            "trigger": trigger,
            "count": result["count"],
            "actions": result["actions"],
        }
        if event_id is not None:
            response.update(id=event_id, seq=seq)
        return response


def settings(path):
    runner = Path(__file__).resolve().parents[1] / "scripts" / "claude_probe.py"

    def command(channel):
        return {
            "type": "command",
            "command": shlex.join(
                [sys.executable, "-I", "-B", str(runner), channel, str(path.resolve())]
            ),
        }

    return {
        "hooks": {
            name: [{"hooks": [dict(command("hook"), timeout=5)]}]
            for name in ("PreCompact", "PostCompact")
        },
        "statusLine": command("status"),
    }


def callback(path, channel):
    event = observe(path, json.load(sys.stdin), channel)
    if event:
        with path.with_suffix(".jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(dict(ms=time.time_ns() // 1000000, **event)) + "\n")
    if channel == "status":
        print("ThreadBaton lab")
