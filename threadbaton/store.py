"""Local SQLite storage. Opening a missing or invalid store must never reset history."""
import hashlib
import os
from contextlib import closing, contextmanager
from pathlib import Path
import sqlite3

DEFAULT_DB = Path.home() / ".local" / "state" / "threadbaton" / "monitor.sqlite3"
DEFAULT_LIMIT = 2
DEFAULT_THRESHOLD = 75
SCHEMA = """
CREATE TABLE policy (
  version INTEGER PRIMARY KEY CHECK(version=1),
  limit_count INTEGER NOT NULL CHECK(limit_count > 0),
  threshold REAL NOT NULL CHECK(threshold > 0 AND threshold <= 100)
);
CREATE TABLE tasks (
  workspace TEXT, task TEXT, state TEXT NOT NULL DEFAULT 'active',
  checkpoint TEXT, revision INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY(workspace,task)
);
CREATE TABLE roots (
  workspace TEXT, task TEXT, root TEXT, unknown TEXT,
  usage_seq INTEGER NOT NULL DEFAULT 0, percent REAL, usage_error TEXT,
  prepared INTEGER NOT NULL DEFAULT 0, draft_ref TEXT, warned INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY(workspace,task,root)
);
CREATE TABLE completions (
  workspace TEXT, task TEXT, root TEXT, event_id TEXT, seq INTEGER, trigger TEXT,
  PRIMARY KEY(workspace,task,root,event_id), UNIQUE(workspace,task,root,seq)
);
CREATE TABLE reservations (workspace TEXT PRIMARY KEY, task TEXT, root TEXT);
CREATE TABLE uncertain_reviews (
  workspace TEXT, task TEXT, request TEXT, generation INTEGER,
  outcome TEXT NOT NULL, evidence TEXT NOT NULL, snapshot TEXT NOT NULL,
  reviewer TEXT NOT NULL, reviewed_at TEXT NOT NULL,
  PRIMARY KEY(workspace,task,request,generation)
);
CREATE TABLE tool_operations (
  workspace TEXT, task TEXT, operation_id TEXT,
  source TEXT NOT NULL, generation INTEGER NOT NULL,
  tool TEXT NOT NULL, command TEXT NOT NULL, write_scope TEXT NOT NULL,
  started_at TEXT NOT NULL, snapshot TEXT NOT NULL, result_snapshot TEXT,
  status TEXT NOT NULL, threshold_at TEXT, completed_at TEXT,
  exit_code INTEGER, output_ref TEXT, receipt TEXT, error TEXT,
  PRIMARY KEY(workspace,task,operation_id)
);
"""


def project_db(root):
    """Use the same private store for the installed Skill and source adapters."""
    root = Path(root).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Expected project directory")
    key = hashlib.sha256(os.fsencode(root)).hexdigest()
    path = DEFAULT_DB.parent / "projects" / (key + ".sqlite3")
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError("Refusing linked project store")
    return path


def validate_policy(limit, threshold):
    if type(limit) is not int or not 1 <= limit <= 2**63 - 1:
        raise ValueError("压缩次数须为正整数")
    if type(threshold) not in (int, float) or not 0 < threshold <= 100:
        raise ValueError("预警百分比须大于 0 且不超过 100")


def initialize(path, limit=DEFAULT_LIMIT, threshold=DEFAULT_THRESHOLD):
    validate_policy(limit, threshold)
    path = Path(path).expanduser()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    # A second init must fail even when the old database cannot be opened.
    os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    with transaction(path, setup=True) as db:
        db.executescript("BEGIN IMMEDIATE;\n" + SCHEMA)
        db.execute("INSERT INTO policy VALUES(1,?,?)", (limit, threshold))


def read_policy(path):
    """Read the persisted handoff policy without changing the state store."""
    uri = Path(path).expanduser().absolute().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.row_factory = sqlite3.Row
        row = db.execute("SELECT limit_count, threshold FROM policy WHERE version=1").fetchone()
        if row is None:
            raise ValueError("invalid policy")
        validate_policy(row["limit_count"], row["threshold"])
        return {
            "compaction_round_limit": row["limit_count"],
            "context_window_threshold_percent": row["threshold"],
        }


def update_policy(path, limit=None, threshold=None):
    """Update the persisted policy without resetting event history."""
    if limit is None and threshold is None:
        raise ValueError("至少提供 --limit 或 --threshold")
    with transaction(path) as db:
        row = db.execute("SELECT limit_count, threshold FROM policy WHERE version=1").fetchone()
        if row is None:
            raise ValueError("invalid policy")
        validate_policy(row["limit_count"], row["threshold"])
        new_limit = row["limit_count"] if limit is None else limit
        new_threshold = row["threshold"] if threshold is None else threshold
        validate_policy(new_limit, new_threshold)
        db.execute(
            "UPDATE policy SET limit_count=?, threshold=? WHERE version=1",
            (new_limit, new_threshold),
        )
        return {
            "compaction_round_limit": new_limit,
            "context_window_threshold_percent": new_threshold,
        }


def project_policy(root, action="show", limit=None, threshold=None):
    """Read without provisioning. Only explicit changes can create a project DB."""
    path = project_db(root)
    if action != "set" and (limit is not None or threshold is not None):
        raise ValueError("Use policy set --limit 3 or policy set --threshold 80")
    if action == "reset":
        limit, threshold = DEFAULT_LIMIT, DEFAULT_THRESHOLD
    elif action == "set":
        if limit is None and threshold is None:
            raise ValueError("Use policy set --limit 3 or policy set --threshold 80")
    elif action != "show":
        raise ValueError("Use policy, policy set or policy reset")
    if not path.exists():
        initial = (DEFAULT_LIMIT if limit is None else limit,
                   DEFAULT_THRESHOLD if threshold is None else threshold)
        if action == "show":
            return {"source": "default", "compaction_round_limit": initial[0],
                    "context_window_threshold_percent": initial[1]}
        initialize(path, *initial)
    elif action != "show":
        update_policy(path, limit, threshold)
    return {"source": "project", **read_policy(path)}


@contextmanager
def transaction(path, setup=False):
    path = Path(path).expanduser().absolute()
    db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=5)
    db.row_factory = sqlite3.Row
    try:
        if not setup:
            db.execute("BEGIN IMMEDIATE")
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()
