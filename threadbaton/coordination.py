"""Private per-checkout ledger shared by the two foreground coordinators."""
import hashlib
import json
import os
from pathlib import Path
import secrets
import sqlite3
import stat
import time
from contextlib import closing, contextmanager

if __package__:
    from .desktop_observer import Blocked, identifier, observe, require
else:
    from desktop_observer import Blocked, identifier, observe, require

MAX_GAP = 30
PENDING = ("creating", "sending", "archiving", "applying", "executing")
TERMINAL = ("done", "stopped")
FORMAT = 1


def database(root):
    # A fixed private location across foreground calls, including sandboxes with
    # different TMPDIRs. No database or credentials travel with a Git checkout.
    base = Path("/tmp").resolve() / ("threadbaton-" + str(os.getuid()))
    return base / (hashlib.sha256(os.fsencode(root)).hexdigest() + ".sqlite3")


def check_private(path, directory):
    st = path.lstat()
    right_type = stat.S_ISDIR(st.st_mode) if directory else (
        stat.S_ISREG(st.st_mode) and st.st_nlink == 1)
    require(right_type and st.st_uid == os.getuid() and not st.st_mode & 0o077
            and path.resolve() == path, "insecure_state")


def connect(root, create):
    path = database(root)
    if create:
        path.parent.mkdir(mode=0o700, exist_ok=True)
    check_private(path.parent, True)
    if create:
        try:
            os.close(os.open(path, os.O_EXCL | os.O_WRONLY | os.O_CREAT, 0o600))
        except FileExistsError:
            pass
    check_private(path, False)
    return sqlite3.connect(path.as_uri() + ("?mode=rw" if create else "?mode=ro"),
                           isolation_level=None, timeout=5)


def read(db):
    row = db.execute("SELECT data FROM run WHERE slot=1").fetchone()
    if row is None:
        return {}
    state = json.loads(row[0])
    require(state.get("format") == FORMAT, "unknown_state_format")
    return state


@contextmanager
def transaction(root):
    with closing(connect(root, True)) as db:
        db.execute("PRAGMA secure_delete=ON")
        db.execute("CREATE TABLE IF NOT EXISTS run "
                   "(slot INTEGER PRIMARY KEY CHECK(slot=1), data TEXT NOT NULL)")
        db.execute("BEGIN IMMEDIATE")
        state = read(db)
        if state:
            require(state["root"] == str(root), "wrong_checkout")
        yield state
        state["seq"] += 1
        state["updated"] = time.time()
        db.execute("INSERT OR REPLACE INTO run VALUES (1, ?)", (json.dumps(state),))
        db.commit()


def lookup(root):
    try:
        with closing(connect(root, False)) as db:
            state = read(db)
            require(not state or state["root"] == str(root), "wrong_checkout")
            return state
    except FileNotFoundError:
        return {}


def begin(state, root, project, owner, settings, limit):
    require(not state or state["phase"] in TERMINAL, "checkout_busy")
    require(identifier(project) != identifier(owner), "same_project_owner")
    require(type(limit) is int and limit > 0, "invalid_limit")
    state.clear()
    state.update(format=FORMAT, root=str(root), project=project, owner=owner,
                 settings=settings, limit=limit, run=secrets.token_hex(16), seq=0,
                 phase="ready", workers=[], records=[], paused=False, reason=None,
                 updated=time.time())


def guard(state, run, seq, owner):
    require(state and state["run"] == run and state["owner"] == owner
            and type(seq) is int and state["seq"] == seq, "stale_or_foreign_request")
    require(state["phase"] not in TERMINAL, "already_finished")


def finish(state, phase, reason=None):
    """Drop the working brief and transient file proposals after settlement."""
    state.update(phase=phase, reason=reason, paused=False)
    for key in ("plan", "changes", "proposal", "ticket", "receipt_seq", "dispatched"):
        state.pop(key, None)
    for record in state["records"]:
        record.pop("summary", None)


def control(root, action, owner, checkpoint):
    """Out-of-band user controls invalidate an outstanding adapter sequence."""
    prior = lookup(root)
    require(prior and owner == prior["owner"] and checkpoint == prior["run"][:12],
            "wrong_checkpoint")
    with transaction(root) as state:
        require(state["run"] == prior["run"] and owner == state["owner"]
                and state["phase"] not in TERMINAL, "already_finished")
        if action == "close":
            # Explicitly acknowledged manual reconciliation only. This never
            # retries an operation, discards worktree changes or contacts a host.
            require(state.get("revoked") and state["paused"], "stop_before_close")
            finish(state, "stopped", "manually_reconciled")
        elif action == "stop":
            state.update(paused=True, revoked=True, reason="revoked")
            if state["phase"] in ("ready", "retired"):
                finish(state, "stopped", "revoked")
        else:
            require(action == "pause" and not state.get("revoked"), "cannot_pause")
            state.update(paused=True, reason="user_pause")
    return public_status(root)


def register(state, thread, now=None):
    require(state["phase"] == "creating", "unexpected_creation")
    require(identifier(thread) != state["owner"] and all(
        w["id"] != thread and w["archived"] for w in state["workers"]), "not_fresh")
    state["workers"].append(dict(
        id=thread, root=state["root"], settings=state["settings"], limit=state["limit"],
        turns=[None], events=[], archived=False, polls=0, max_gap=0,
        sampled=time.time() if now is None else now))
    state["phase"] = "identifying"


def record_sample(state, sample, now=None):
    require(state["phase"] in ("identifying", "working"), "unexpected_sample")
    w = state["workers"][-1]
    at_rest, gap = observe(w, sample, now)
    if gap > MAX_GAP:
        # Persist observations, but never issue another action on stale evidence.
        state.update(paused=True, reason="sampling_gap")
        w.pop("idle", None)
        return False
    previous = w.get("idle")
    w["idle"] = w["turns"][-1] if at_rest else None
    return bool(at_rest and previous == w["idle"])


def public_status(root, now=None):
    state = lookup(root)
    if not state:
        return dict(phase="off", monitoring=False, count=None, percent=None)
    now = time.time() if now is None else now
    w = state["workers"][-1] if state["workers"] else None
    age = now - w["sampled"] if w and w["polls"] else None
    watching = (not state["paused"] and state["phase"] in ("working", "identifying")
                and age is not None and 0 <= age <= MAX_GAP)
    count = len(w["events"]) if w and w["polls"] else None
    return dict(phase=state["phase"], surface=state.get("surface", "desktop"),
                monitoring=watching, count=count, percent=None,
                checkpoint=state["run"][:12], revoked=state.get("revoked", False),
                paused=state["paused"], reason=state["reason"],
                steps_done=len(state["records"]), workers=len(state["workers"]),
                steps_total=state.get("total"), trigger=state.get("trigger"),
                last_sample_seconds=None if age is None else round(age, 1),
                pending_receipt=state["phase"] in PENDING,
                draft_due=count is not None and count >= state["limit"])
