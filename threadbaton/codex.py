"""Bound, read-only observer for one ordered Codex App Server stream."""

from hashlib import sha256

from .monitor import KEY, process
from .store import transaction


def alias(*parts):
    return sha256("\0".join(parts).encode()).hexdigest()


def usage_snapshot(payload, phase):
    """Diagnostic only. Last request tokens do not establish usable-window occupancy."""
    last, total = payload.get("last") or {}, payload.get("total") or {}
    fields = {
        "last": last.get("totalTokens"),
        "input": last.get("inputTokens"),
        "output": last.get("outputTokens"),
        "cumulative": total.get("totalTokens"),
        "window": payload.get("modelContextWindow"),
    }
    fields = {k: v if type(v) is int and v >= 0 else None for k, v in fields.items()}
    if phase == "active":
        if not fields["window"] or None in fields.values():
            phase = "incomplete"
        elif (
            not fields["input"] or fields["input"] + fields["output"] != fields["last"]
        ):
            phase = "estimate"
        else:
            phase = "request"
    return dict(phase=phase, **fields)


class CodexObserver:
    """One consumer per root. The caller identifies manual compact requests explicitly."""

    def __init__(self, db, workspace, task, thread_id, *, fresh):
        if not isinstance(thread_id, str) or not thread_id:
            raise ValueError("missing thread id")
        self.db = db
        self.thread_id = thread_id
        self.key = {
            "workspace": workspace,
            "task": task,
            "root": "cx-" + alias(thread_id),
        }
        self.active = None
        self.pending = set()
        self.manual = False
        self.seen = set()
        self.state = self.record("start" if fresh else "resume")
        self.seq = max(
            self.state.get("last_compact") or 0, self.state.get("usage_seq") or 0
        )
        if self.state["count"]:
            with transaction(db) as conn:
                self.seen.update(
                    row[0]
                    for row in conn.execute(
                        "SELECT event_id FROM completions WHERE " + KEY,
                        (workspace, task, self.key["root"]),
                    )
                )

    def record(self, kind, **data):
        self.state = process(self.db, dict(self.key, kind=kind, **data))
        return self.state

    def notify(self, method, params):
        if params.get("threadId") != self.thread_id:
            return None
        if method == "turn/started":
            if self.active == params["turn"]["id"]:
                return None
            self.active = params["turn"]["id"]
            self.pending.clear()
            return {"event": "turn_start"}
        if method == "turn/completed":
            if params["turn"]["id"] != self.active:
                return None
            self.active = None
            self.pending.clear()
            self.manual = False
            return {"event": "turn_end", "status": params["turn"]["status"]}
        turn = params.get("turnId")
        current = self.active and self.active == turn
        if method == "thread/tokenUsage/updated":
            phase = (
                "outside_turn"
                if not current
                else "compacting"
                if self.pending
                else "active"
            )
            return dict(
                event="usage", **usage_snapshot(params.get("tokenUsage") or {}, phase)
            )
        if method not in ("item/started", "item/completed") or not current:
            return None
        item = params.get("item") or {}
        if item.get("type") != "contextCompaction":
            return None
        item_id = item.get("id")
        if not isinstance(item_id, str) or not item_id:
            return {"event": "unidentified", "state": self.record("compact")}
        uid = alias(turn, item_id)
        if uid in self.seen:
            return {"event": "repeat"}
        if method == "item/started":
            if uid in self.pending:
                return {"event": "repeat"}
            self.pending.add(uid)
            self.seq += 1
            return {"event": "pre", "state": self.record("pre", seq=self.seq)}
        if uid not in self.pending:
            # A gap in the live stream cannot establish a reliable count.
            return {"event": "missing_start", "state": self.record("compact")}
        self.pending.remove(uid)
        self.seen.add(uid)
        self.seq += 1
        trigger = "manual" if self.manual else "auto"
        state = self.record("compact", seq=self.seq, id=uid, trigger=trigger)
        return {"event": "compact", "trigger": trigger, "state": state}
