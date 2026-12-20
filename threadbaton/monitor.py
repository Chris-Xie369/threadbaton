"""Apply normalized, offline events. Never create a session or run a checkpoint."""
import re
import sqlite3

from .store import transaction

KEY = "workspace=? AND task=? AND root=?"
TASK = "workspace=? AND task=?"
STOPS = {"pause", "cancel", "finish", "revoke"}
KINDS = STOPS | {"start", "resume", "status", "pre", "failed", "compact", "usage",
                 "checkpoint", "reserve", "release"}


def identifier(value):
    return isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]{0,95}", value)


def sequence(value):
    return type(value) is int and 0 < value < 2**63


def manual(reason):
    return {"mode": "manual", "reason": reason, "count": None, "percent": None,
            "actions": [], "created": 0}


def process(path, event):
    if not isinstance(event, dict):
        return manual("invalid_event")
    key = tuple(event.get(k) for k in ("workspace", "task", "root"))
    if not all(map(identifier, key)) or event.get("role", "root") not in ("root", "child"):
        return manual("unknown_scope")
    kind = event.get("kind")
    if not isinstance(kind, str) or kind not in KINDS:
        return manual("unknown_event")
    if event.get("role") == "child":
        return {"mode": "ignored", "reason": "child", "actions": [], "created": 0}
    try:
        with transaction(path) as db:
            return apply(db, key, kind, event)
    except (OSError, sqlite3.Error):
        return manual("storage_unavailable")


def apply(db, key, kind, event):
    policy = db.execute("SELECT * FROM policy WHERE version=1").fetchone()
    if not policy:
        return manual("invalid_store")
    limit, threshold = policy["limit_count"], policy["threshold"]
    row = db.execute("SELECT * FROM roots WHERE " + KEY, key).fetchone()
    if row is None:
        if kind == "status":
            return manual("missing_history")
        # Only the host's explicit clean start is evidence of a zero count.
        reason = None if kind == "start" else "missing_history"
        db.execute("INSERT OR IGNORE INTO tasks(workspace,task) VALUES(?,?)", key[:2])
        db.execute("INSERT INTO roots(workspace,task,root,unknown) VALUES(?,?,?,?)", (*key, reason))
        row = db.execute("SELECT * FROM roots WHERE " + KEY, key).fetchone()
    state = dict(row)
    if kind in STOPS:
        db.execute("UPDATE tasks SET state=? WHERE " + TASK + " AND state='active'",
                   (kind, *key[:2]))
    if kind == "checkpoint":
        revision, ref = event.get("revision"), event.get("ref")
        if not sequence(revision) or not identifier(ref):
            return manual("invalid_checkpoint")
        db.execute("UPDATE tasks SET revision=?,checkpoint=? WHERE " + TASK + " AND revision<?",
                   (revision, ref, *key[:2], revision))
    task = db.execute("SELECT * FROM tasks WHERE " + TASK, key[:2]).fetchone()
    if task is None:
        return manual("invalid_store")
    count, last = db.execute("SELECT count(*),coalesce(max(seq),0) FROM completions WHERE " + KEY,
                             key).fetchone()
    actions = []
    seq = event.get("seq")
    active = task["state"] == "active"
    note = None
    if kind == "compact":
        note = completion(db, key, event, last)
        if note is None:
            count, last = count + 1, seq
            state.update(percent=None, usage_error=None, usage_seq=seq)
            if active and count == limit and not state["unknown"]:
                state.update(prepared=seq, draft_ref=task["checkpoint"])
                actions.append("prepare")
        elif note != "duplicate":
            state["unknown"] = note
    elif kind == "usage":
        note = sample(state, event, active and count == limit, threshold, actions)
    elif kind == "pre" and active and not state["unknown"] and count >= limit:
        if not sequence(seq):
            note = "unknown_pre_order"
        elif seq <= max(last, state["usage_seq"]):
            note = "stale"
        elif not state["warned"]:
            state["warned"] = 1
            actions.append("request_safe_pause")
    if state["unknown"]:
        state["percent"] = None
    if kind not in ("status", "resume", "start", "failed"):
        db.execute("UPDATE roots SET unknown=?,usage_seq=?,percent=?,usage_error=?,prepared=?,draft_ref=?,warned=? WHERE "
                   + KEY, (state["unknown"], state["usage_seq"], state["percent"], state["usage_error"],
                           state["prepared"], state["draft_ref"], state["warned"], *key))
    eligible = active and not state["unknown"] and not state["usage_error"] and count <= limit
    slot = reservation(db, key, kind, eligible)
    reason = state["unknown"] or state["usage_error"]
    if count > limit:
        reason = reason or "over_limit"
    if slot == "busy":
        reason = reason or "workspace_busy"
    if not active:
        mode = "stopped"
    elif not eligible or note == "unknown_pre_order" or slot == "busy":
        mode = "manual"
    else:
        mode = "observe"
    return {
        "mode": mode, "reason": reason or note, "count": None if state["unknown"] else count,
        "percent": state["percent"], "last_compact": last or None,
        "usage_seq": state["usage_seq"] if state["percent"] is not None else None,
        "overruns": None if state["unknown"] else max(0, count - limit),
        "draft": ({"seq": state["prepared"], "ref": state["draft_ref"]}
                  if state["prepared"] else None), "warned": bool(state["warned"]),
        "task_state": task["state"], "checkpoint": task["checkpoint"], "slot": slot,
        "actions": actions, "created": 0,
    }


def reservation(db, key, kind, eligible):
    """Bookkeeping only. An occupied slot does not grant write permission."""
    if kind == "release":
        # A relay holds the slot through drain, review and transfer.
        managed = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='relay'").fetchone()
        if not managed or not db.execute("SELECT 1 FROM relay WHERE workspace=?", key[:1]).fetchone():
            db.execute("DELETE FROM reservations WHERE " + KEY, key)
    elif kind == "reserve" and eligible:
        db.execute("INSERT OR IGNORE INTO reservations VALUES(?,?,?)", key)
    owner = db.execute("SELECT task,root FROM reservations WHERE workspace=?", key[:1]).fetchone()
    if not owner:
        return "free"
    return "held" if tuple(owner) == key[1:] else "busy"


def completion(db, key, event, last):
    """Return None only after inserting a new, ordered and identifiable completion."""
    event_id, trigger, seq = event.get("id"), event.get("trigger"), event.get("seq")
    if not identifier(event_id) or not sequence(seq) or trigger not in ("manual", "auto"):
        return "unverifiable_completion"
    old = db.execute("SELECT seq,trigger FROM completions WHERE " + KEY + " AND event_id=?",
                     (*key, event_id)).fetchone()
    if old and tuple(old) == (seq, trigger):
        return "duplicate"
    if old or seq <= last:
        return "conflicting_completion"
    db.execute("INSERT INTO completions VALUES(?,?,?,?,?,?)", (*key, event_id, seq, trigger))
    return None


def sample(state, event, ready, threshold, actions):
    seq, percent = event.get("seq"), event.get("percent")
    expected = event.get("expected", 0)
    if not sequence(seq):
        state.update(percent=None, usage_error="unknown_usage_order")
    elif seq <= state["usage_seq"]:
        return "stale"
    elif (type(percent) not in (int, float) or not 0 <= percent <= 100
          or type(expected) not in (int, float) or not 0 <= expected <= 100
          or event.get("source") != "window"):
        state.update(percent=None, usage_seq=seq, usage_error="invalid_window")
    else:
        state.update(percent=percent, usage_seq=seq, usage_error=None)
        if ready and not state["unknown"] and not state["warned"] and percent + expected >= threshold:
            state["warned"] = 1
            actions.append("warn" if percent >= threshold else "warn_early")
    return None
