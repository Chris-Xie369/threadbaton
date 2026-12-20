"""Crash-safe handoff decisions. The host alone controls actual processes and tools."""

from dataclasses import dataclass
from datetime import datetime, timezone
import sqlite3
from uuid import uuid4

from .monitor import identifier, sequence
from .store import transaction


@dataclass(frozen=True)
class Receipt:
    request: str
    target: str
    clean: bool
    read_only: bool


@dataclass(frozen=True)
class Ack:
    task: str
    number: int
    version: int
    request: str
    target: str
    snapshot: str


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _text(value, name, *, limit=4096):
    if not isinstance(value, str) or not value or len(value) > limit:
        raise ValueError(f"invalid {name}")
    return value


class Relay:
    """One fenced writer per workspace. External work never runs in a DB transaction."""

    def __init__(self, db, workspace, task):
        if not all(map(identifier, (workspace, task))):
            raise ValueError("invalid scope")
        self.db, self.workspace, self.task = db, workspace, task

    def bind(self, source, *, enabled=False, capable=False, version=1, number=0):
        if (
            not identifier(source)
            or not sequence(version)
            or type(number) is not int
            or not sequence(number + 1)
        ):
            raise ValueError("invalid handoff identity")
        with transaction(self.db) as con:
            con.execute("""CREATE TABLE IF NOT EXISTS relay(
                workspace TEXT PRIMARY KEY, task TEXT, owner TEXT, generation INTEGER,
                phase TEXT, version INTEGER, number INTEGER, request TEXT UNIQUE,
                target TEXT, snapshot TEXT, idle INTEGER, claimed INTEGER,
                create_attempted INTEGER NOT NULL DEFAULT 0)""")
            con.execute("""CREATE TABLE IF NOT EXISTS tool_operations(
                workspace TEXT, task TEXT, operation_id TEXT,
                source TEXT NOT NULL, generation INTEGER NOT NULL,
                tool TEXT NOT NULL, command TEXT NOT NULL, write_scope TEXT NOT NULL,
                started_at TEXT NOT NULL, snapshot TEXT NOT NULL, result_snapshot TEXT,
                status TEXT NOT NULL, threshold_at TEXT, completed_at TEXT,
                exit_code INTEGER, output_ref TEXT, receipt TEXT, error TEXT,
                PRIMARY KEY(workspace,task,operation_id))""")
            relay_columns = {
                row["name"] for row in con.execute("PRAGMA table_info(relay)")
            }
            if "create_attempted" not in relay_columns:
                con.execute(
                    "ALTER TABLE relay ADD COLUMN create_attempted INTEGER NOT NULL DEFAULT 0"
                )
            columns = {
                row["name"]
                for row in con.execute("PRAGMA table_info(tool_operations)")
            }
            if "result_snapshot" not in columns:
                con.execute(
                    "ALTER TABLE tool_operations ADD COLUMN result_snapshot TEXT"
                )
            con.execute("""CREATE TABLE IF NOT EXISTS relay_progress(
                workspace TEXT, task TEXT, evidence TEXT, PRIMARY KEY(workspace,task,evidence))""")
            con.execute("""CREATE TABLE IF NOT EXISTS uncertain_reviews(
                workspace TEXT, task TEXT, request TEXT, generation INTEGER,
                outcome TEXT NOT NULL, evidence TEXT NOT NULL, snapshot TEXT NOT NULL,
                reviewer TEXT NOT NULL, reviewed_at TEXT NOT NULL,
                PRIMARY KEY(workspace,task,request,generation))""")
            task = con.execute(
                """SELECT t.state FROM tasks t JOIN roots r USING(workspace,task)
                     WHERE workspace=? AND task=? AND root=? AND r.unknown IS NULL""",
                (self.workspace, self.task, source),
            ).fetchone()
            if (
                enabled is not True
                or capable is not True
                or not task
                or task[0] != "active"
            ):
                return "manual"
            if con.execute(
                "SELECT 1 FROM relay WHERE workspace=?", (self.workspace,)
            ).fetchone():
                return "busy"
            con.execute(
                "INSERT OR IGNORE INTO reservations VALUES(?,?,?)",
                (self.workspace, self.task, source),
            )
            if not self._holds(con, source):
                return "busy"
            con.execute(
                "INSERT INTO relay VALUES(?,?,?,1,'working',?,?,NULL,NULL,NULL,0,1,0)",
                (self.workspace, self.task, source, version, number),
            )
            return "working"

    def _holds(self, con, root):
        return (
            con.execute(
                "SELECT 1 FROM reservations WHERE workspace=? AND task=? AND root=?",
                (self.workspace, self.task, root),
            ).fetchone()
            is not None
        )

    def _read(self, con):
        row = con.execute(
            """SELECT r.*, t.state, t.checkpoint FROM relay r
            JOIN tasks t USING(workspace,task) WHERE workspace=? AND task=?""",
            (self.workspace, self.task),
        ).fetchone()
        if not row:
            raise ValueError("unbound relay")
        data = dict(row)
        if (
            row["state"] != "active"
            or not self._holds(con, row["owner"])
        ) and row["phase"] not in ("uncertain", "manual_stop"):
            data["phase"] = "stopped"
        if data["phase"] in (
            "preparing",
            "draining",
            "creating",
            "review",
            "confirmed",
        ):
            # CH-06 keeps a live tool in draining until its single result arrives.
            # The older compact-count guard does not apply to that operation.
            live_tool = self._active_operation(con)
            if data["phase"] == "draining" and live_tool:
                data["writer"] = row["owner"]
                return data
            # CH-06's creating phase carries a fresh worktree snapshot. The
            # legacy compact guard applies only to the older handoff path,
            # where the snapshot is still empty until review.
            if data["phase"] == "creating" and row["snapshot"] is not None:
                data["writer"] = None
                return data
            # A delayed warning must not survive a gap or a third compact.
            source = con.execute(
                """SELECT unknown, usage_error, prepared,
                     (SELECT count(*) FROM completions WHERE workspace=? AND task=? AND root=?) AS count,
                     (SELECT limit_count FROM policy WHERE version=1) AS quota
                     FROM roots WHERE workspace=? AND task=? AND root=?""",
                (self.workspace, self.task, row["owner"]) * 2,
            ).fetchone()
            if (
                not source
                or source["unknown"]
                or source["usage_error"]
                or not source["prepared"]
                or source["count"] != source["quota"]
            ):
                data["phase"] = "stopped"
                self._set(con, phase="stopped")
        data["writer"] = (
            row["owner"]
            if data["phase"] in ("working", "working_new", "preparing", "threshold_seen")
            else None
        )
        return data

    def status(self):
        with transaction(self.db) as con:
            return self._read(con)

    def _operation(self, con, operation_id):
        return con.execute(
            """SELECT * FROM tool_operations
               WHERE workspace=? AND task=? AND operation_id=?""",
            (self.workspace, self.task, operation_id),
        ).fetchone()

    def _active_operation(self, con):
        return con.execute(
            """SELECT * FROM tool_operations
               WHERE workspace=? AND task=? AND status IN ('running','threshold_seen')
               ORDER BY started_at DESC LIMIT 1""",
            (self.workspace, self.task),
        ).fetchone()

    def can_start_tool(self):
        """Return whether the current writer may start a new write tool."""
        with transaction(self.db) as con:
            row = self._read(con)
            return bool(
                row["phase"] in ("working", "working_new")
                and row["claimed"]
                and not self._active_operation(con)
            )

    def start_tool(
        self, operation_id, tool, command, write_scope, snapshot, started_at=None
    ):
        """Persist one write-tool start and reject starts after threshold_seen."""
        if not identifier(operation_id):
            raise ValueError("invalid operation_id")
        tool = _text(tool, "tool")
        command = _text(command, "command")
        write_scope = _text(write_scope, "write_scope")
        snapshot = _text(snapshot, "snapshot")
        started_at = _now() if started_at is None else _text(started_at, "started_at")
        with transaction(self.db) as con:
            row = self._read(con)
            if (
                row["phase"] not in ("working", "working_new")
                or not row["claimed"]
                or self._active_operation(con)
                or row["owner"] is None
            ):
                return False
            try:
                con.execute(
                    """INSERT INTO tool_operations(
                       workspace,task,operation_id,source,generation,tool,command,
                       write_scope,started_at,snapshot,status)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        self.workspace,
                        self.task,
                        operation_id,
                        row["owner"],
                        row["generation"],
                        tool,
                        command,
                        write_scope,
                        started_at,
                        snapshot,
                        "running",
                    ),
                )
            except sqlite3.IntegrityError:
                return False
            return True

    def tool_status(self, operation_id):
        if not identifier(operation_id):
            raise ValueError("invalid operation_id")
        with transaction(self.db) as con:
            row = self._operation(con, operation_id)
            return dict(row) if row else None

    def mark_threshold(self, operation_id, snapshot):
        """Fence the old writer while allowing its current tool to finish."""
        if not identifier(operation_id):
            raise ValueError("invalid operation_id")
        snapshot = _text(snapshot, "snapshot")
        with transaction(self.db) as con:
            row = self._read(con)
            operation = self._operation(con, operation_id)
            if (
                not operation
                or operation["status"] != "running"
                or row["phase"] not in ("working", "preparing")
                or operation["source"] != row["owner"]
                or operation["generation"] != row["generation"]
                or operation["snapshot"] != snapshot
            ):
                if operation and operation["status"] == "running" and operation["snapshot"] != snapshot:
                    con.execute(
                        "UPDATE tool_operations SET status='unknown', error=? WHERE workspace=? AND task=? AND operation_id=?",
                        ("snapshot_changed", self.workspace, self.task, operation_id),
                    )
                    self._set(con, phase="uncertain")
                return False
            con.execute(
                "UPDATE tool_operations SET status='threshold_seen', threshold_at=? WHERE workspace=? AND task=? AND operation_id=?",
                (_now(), self.workspace, self.task, operation_id),
            )
            self._set(
                con,
                phase="threshold_seen",
                number=row["number"] + 1,
                target=None,
                request=None,
                snapshot=None,
                create_attempted=0,
            )
            return True

    def begin_draining(self, operation_id):
        """Enter the wait-for-current-tool state without stopping the process."""
        if not identifier(operation_id):
            raise ValueError("invalid operation_id")
        with transaction(self.db) as con:
            row = self._read(con)
            operation = self._operation(con, operation_id)
            if (
                not operation
                or operation["status"] != "threshold_seen"
                or row["phase"] != "threshold_seen"
                or operation["source"] != row["owner"]
                or operation["generation"] != row["generation"]
            ):
                return False
            self._set(con, phase="draining")
            return True

    def finish_tool(
        self,
        operation_id,
        *,
        exit_code,
        output_ref,
        receipt="returned",
        snapshot,
        result_snapshot=None,
    ):
        """Record one known tool result and advance to a safe point."""
        if not identifier(operation_id):
            raise ValueError("invalid operation_id")
        if type(exit_code) is not int:
            raise ValueError("invalid exit_code")
        output_ref = _text(output_ref, "output_ref")
        receipt = _text(receipt, "receipt")
        snapshot = _text(snapshot, "snapshot")
        if result_snapshot is not None:
            result_snapshot = _text(result_snapshot, "result_snapshot")
        with transaction(self.db) as con:
            row = self._read(con)
            operation = self._operation(con, operation_id)
            if not operation or operation["status"] != "threshold_seen":
                return False
            if (
                row["phase"] != "draining"
                or operation["source"] != row["owner"]
                or operation["generation"] != row["generation"]
                or operation["snapshot"] != snapshot
            ):
                con.execute(
                    "UPDATE tool_operations SET status='unknown', error=? WHERE workspace=? AND task=? AND operation_id=?",
                    ("snapshot_changed", self.workspace, self.task, operation_id),
                )
                self._set(con, phase="uncertain")
                return False
            if receipt not in ("returned", "failed"):
                con.execute(
                    "UPDATE tool_operations SET status='unknown', error=? WHERE workspace=? AND task=? AND operation_id=?",
                    ("unknown_receipt", self.workspace, self.task, operation_id),
                )
                self._set(con, phase="uncertain")
                return False
            con.execute(
                """UPDATE tool_operations SET status=?, completed_at=?, exit_code=?,
                   output_ref=?, receipt=?, result_snapshot=?
                   WHERE workspace=? AND task=? AND operation_id=?""",
                (
                    "completed" if receipt == "returned" and exit_code == 0 else "failed",
                    _now(),
                    exit_code,
                    output_ref,
                    receipt,
                    result_snapshot or snapshot,
                    self.workspace,
                    self.task,
                    operation_id,
                ),
            )
            self._set(con, phase="safe_point")
            return True

    def timeout_tool(self, operation_id, reason="timeout"):
        """Freeze the handoff when the running tool has no trustworthy result."""
        if not identifier(operation_id):
            raise ValueError("invalid operation_id")
        reason = _text(reason, "reason")
        with transaction(self.db) as con:
            row = self._read(con)
            operation = self._operation(con, operation_id)
            if (
                not operation
                or operation["status"] not in ("running", "threshold_seen")
                or row["phase"] not in ("working", "preparing", "threshold_seen", "draining")
                or operation["source"] != row["owner"]
                or operation["generation"] != row["generation"]
            ):
                return False
            con.execute(
                "UPDATE tool_operations SET status='timed_out', completed_at=?, error=? WHERE workspace=? AND task=? AND operation_id=?",
                (_now(), reason, self.workspace, self.task, operation_id),
            )
            self._set(con, phase="uncertain")
            return True

    def auto_transfer(self, host, snapshot, review):
        """Create, review and transfer one target without a temporary user prompt.

        ``host`` owns process and session operations. ``review`` is a read-only
        callback receiving ``(target, expected_ack)`` and returning the target's
        parsed acknowledgement. Any ambiguous external result leaves the relay
        fenced and never creates a second target.
        """
        snapshot = _text(snapshot, "snapshot")
        before = self.status()
        if before["phase"] not in (
            "safe_point",
            "creating",
            "readonly_review",
            "transfer_ready",
        ):
            return None
        if before["phase"] == "safe_point":
            if not host.stopped(before["owner"]):
                return None
            with transaction(self.db) as con:
                row = self._read(con)
                if row != before or row["phase"] != "safe_point":
                    return None
                request = uuid4().hex
                self._set(
                    con,
                    phase="creating",
                    request=request,
                    snapshot=snapshot,
                    create_attempted=0,
                )
            before = self.status()
        request = before["request"]
        if not request:
            return None
        if before["phase"] == "creating":
            with transaction(self.db) as con:
                row = self._read(con)
                if row != before or row["phase"] != "creating":
                    return None
                attempted = bool(row["create_attempted"])
                if not attempted:
                    self._set(con, create_attempted=1)
            before = self.status()
            try:
                receipt = host.lookup(request)
                if receipt is None and not attempted:
                    receipt = host.create_readonly(request)
                elif receipt is None and attempted:
                    with transaction(self.db) as con:
                        self._set(con, phase="uncertain")
                    return None
            except TimeoutError:
                return None
            except Exception:
                with transaction(self.db) as con:
                    self._set(con, phase="uncertain")
                return None
            if (
                not isinstance(receipt, Receipt)
                or receipt.request != request
                or receipt.clean is not True
                or receipt.read_only is not True
                or not identifier(receipt.target)
                or receipt.target == before["owner"]
            ):
                with transaction(self.db) as con:
                    self._set(con, phase="uncertain")
                return None
            with transaction(self.db) as con:
                row = self._read(con)
                if row != before or row["phase"] != "creating":
                    return None
                self._set(con, phase="readonly_review", target=receipt.target)
            before = self.status()
        if before["phase"] == "readonly_review":
            if not before["target"] or before["snapshot"] != snapshot:
                with transaction(self.db) as con:
                    self._set(con, phase="manual_stop")
                return None
            expected = Ack(
                self.task,
                before["number"],
                before["version"],
                before["request"],
                before["target"],
                snapshot,
            )
            try:
                actual = review(before["target"], expected)
            except TimeoutError:
                return None
            except Exception:
                with transaction(self.db) as con:
                    self._set(con, phase="manual_stop")
                return None
            if actual != expected:
                with transaction(self.db) as con:
                    self._set(con, phase="manual_stop")
                return None
            with transaction(self.db) as con:
                row = self._read(con)
                if row != before:
                    return None
                self._set(con, phase="transfer_ready")
            before = self.status()
        if before["phase"] != "transfer_ready":
            return None
        if not host.stopped(before["owner"]):
            return None
        try:
            receipt = host.lookup(before["request"])
        except TimeoutError:
            with transaction(self.db) as con:
                self._set(con, phase="uncertain")
            return None
        except Exception:
            with transaction(self.db) as con:
                self._set(con, phase="uncertain")
            return None
        if (
            not isinstance(receipt, Receipt)
            or receipt.request != before["request"]
            or receipt.target != before["target"]
            or receipt.clean is not True
            or receipt.read_only is not True
        ):
            with transaction(self.db) as con:
                self._set(con, phase="uncertain")
            return None
        with transaction(self.db) as con:
            row = self._read(con)
            if (
                row != before
                or row["phase"] != "transfer_ready"
                or row["snapshot"] != snapshot
            ):
                return None
            con.execute(
                "UPDATE reservations SET root=? WHERE workspace=?",
                (row["target"], self.workspace),
            )
            self._set(
                con,
                phase="working_new",
                owner=row["target"],
                generation=row["generation"] + 1,
                idle=row["idle"] + 1,
                claimed=0,
            )
            return Ack(
                self.task,
                row["number"],
                row["version"],
                row["request"],
                row["target"],
                snapshot,
            )

    def _set(self, con, **values):
        columns = ", ".join(f"{name}=?" for name in values)
        con.execute(
            f"UPDATE relay SET {columns} WHERE workspace=? AND task=?",
            (*values.values(), self.workspace, self.task),
        )

    def signal(self, source, generation, action):
        """Accept a monitor action only for the currently owning epoch."""
        with transaction(self.db) as con:
            row = self._read(con)
            if (
                not row["claimed"]
                or not source
                or (source, generation) != (row["writer"], row["generation"])
            ):
                return False
            if action == "prepare" and row["phase"] in ("working", "working_new"):
                self._set(con, phase="preparing")
            elif action == "request_safe_pause" and row["phase"] == "preparing":
                self._set(con, phase="blocked")
            elif action in ("warn", "warn_early") and row["phase"] == "preparing":
                warning = con.execute(
                    """SELECT 1 FROM roots WHERE workspace=? AND task=? AND root=?
                                  AND warned=1 AND percent IS NOT NULL AND usage_seq>prepared""",
                    (self.workspace, self.task, source),
                ).fetchone()
                if not warning or not row["checkpoint"] or row["idle"] >= 2:
                    self._set(con, phase="blocked")
                    return False
                operation = self._active_operation(con)
                if operation:
                    con.execute(
                        "UPDATE tool_operations SET status='threshold_seen', threshold_at=? WHERE workspace=? AND task=? AND operation_id=?",
                        (_now(), self.workspace, self.task, operation["operation_id"]),
                    )
                    self._set(
                        con,
                        phase="threshold_seen",
                        number=row["number"] + 1,
                        target=None,
                        request=None,
                        snapshot=None,
                        create_attempted=0,
                    )
                else:
                    self._set(
                        con,
                        phase="draining",
                        number=row["number"] + 1,
                        target=None,
                        request=None,
                        snapshot=None,
                        create_attempted=0,
                    )
            else:
                return False
            return True

    def control(self, command):
        """Stop is sticky. A changed goal invalidates a previous review, not a create intent."""
        with transaction(self.db) as con:
            row = self._read(con)
            active_operation = self._active_operation(con)
            if command in ("pause", "cancel", "finish", "revoke"):
                con.execute(
                    "UPDATE tasks SET state=? WHERE workspace=? AND task=? AND state='active'",
                    (command, self.workspace, self.task),
                )
                phase = (
                    "manual_stop"
                    if row["phase"]
                    in ("safe_point", "readonly_review", "transfer_ready", "working_new")
                    or row["phase"] == "creating" and row["snapshot"] is not None
                    or active_operation is not None
                    else "stopped"
                )
                if active_operation:
                    con.execute(
                        """UPDATE tool_operations SET status='unknown', completed_at=?, error=?
                           WHERE workspace=? AND task=? AND operation_id=?""",
                        (
                            _now(),
                            "user_control",
                            self.workspace,
                            self.task,
                            active_operation["operation_id"],
                        ),
                    )
                self._set(con, phase=phase, version=row["version"] + 1)
            elif command == "revise" and row["phase"] != "stopped":
                phase = row["phase"]
                if phase in (
                    "confirmed",
                    "review",
                ):
                    phase = "review"
                elif phase in ("safe_point", "readonly_review", "transfer_ready", "working_new"):
                    phase = "manual_stop"
                elif phase == "creating" and row["snapshot"] is not None:
                    phase = "manual_stop"
                elif phase == "working" and row["claimed"]:
                    if active_operation is not None:
                        con.execute(
                            """UPDATE tool_operations SET status='unknown', completed_at=?, error=?
                               WHERE workspace=? AND task=? AND operation_id=?""",
                            (
                                _now(),
                                "user_goal_changed",
                                self.workspace,
                                self.task,
                                active_operation["operation_id"],
                            ),
                        )
                    phase = "manual_stop"
                elif active_operation is not None:
                    con.execute(
                        """UPDATE tool_operations SET status='unknown', completed_at=?, error=?
                           WHERE workspace=? AND task=? AND operation_id=?""",
                        (
                            _now(),
                            "user_goal_changed",
                            self.workspace,
                            self.task,
                            active_operation["operation_id"],
                        ),
                    )
                    phase = "manual_stop"
                elif phase == "uncertain":
                    phase = "manual_stop"
                elif phase in ("working", "working_new") and not row["claimed"]:
                    phase = "stopped"
                self._set(con, version=row["version"] + 1, phase=phase, snapshot=None)
            else:
                raise ValueError("unsupported control or already stopped")

    def obtain(self, host):
        """One caller wins creation. On restart or ambiguous RPC, only look up that request."""
        before = self.status()
        if before["phase"] not in ("draining", "creating"):
            return None
        if not host.stopped(before["owner"]):
            return None
        with transaction(self.db) as con:
            row = self._read(con)
            if row != before:
                return None
            create = row["phase"] == "draining"
            request = row["request"]
            if create:
                request = uuid4().hex
                self._set(con, phase="creating", request=request)
        try:
            receipt = host.create_readonly(request) if create else host.lookup(request)
        except TimeoutError:
            return None
        if (
            not isinstance(receipt, Receipt)
            or receipt.request != request
            or receipt.clean is not True
            or receipt.read_only is not True
        ):
            return None
        with transaction(self.db) as con:
            row = self._read(con)
            if (
                row["phase"] != "creating"
                or request != row["request"]
                or not identifier(receipt.target)
                or receipt.target == row["owner"]
            ):
                return None
            self._set(con, phase="review", target=receipt.target)
            return receipt.target

    def review(self, snapshot):
        if not identifier(snapshot):
            raise ValueError("missing workspace fingerprint")
        with transaction(self.db) as con:
            row = self._read(con)
            if row["phase"] != "review":
                return None
            self._set(con, snapshot=snapshot)
            return Ack(
                self.task,
                row["number"],
                row["version"],
                row["request"],
                row["target"],
                snapshot,
            )

    @staticmethod
    def _matches(row, ack):
        return (
            isinstance(ack, Ack)
            and sequence(ack.number)
            and sequence(ack.version)
            and row["snapshot"] is not None
            and ack
            == Ack(
                row["task"],
                row["number"],
                row["version"],
                row["request"],
                row["target"],
                row["snapshot"],
            )
        )

    def confirm(self, ack):
        with transaction(self.db) as con:
            row = self._read(con)
            if row["phase"] != "review" or not self._matches(row, ack):
                return False
            self._set(con, phase="confirmed")
            return True

    def transfer(self, ack, host, snapshot):
        before = self.status()
        if (
            before["phase"] != "confirmed"
            or not self._matches(before, ack)
            or not host.stopped(before["owner"])
        ):
            return False
        # A persisted acknowledgement alone cannot prove the host still owns this target.
        try:
            receipt = host.lookup(before["request"])
        except TimeoutError:
            return False
        if (
            not isinstance(receipt, Receipt)
            or receipt.clean is not True
            or receipt.read_only is not True
            or receipt.request != before["request"]
            or receipt.target != before["target"]
        ):
            return False
        with transaction(self.db) as con:
            row = self._read(con)
            if row != before or not self._matches(row, ack):
                return False
            if row["snapshot"] != snapshot:
                self._set(con, phase="review", snapshot=None)
                return False
            con.execute(
                "UPDATE reservations SET root=? WHERE workspace=?",
                (row["target"], self.workspace),
            )
            self._set(
                con,
                phase="working",
                owner=row["target"],
                generation=row["generation"] + 1,
                idle=row["idle"] + 1,
                claimed=0,
            )
            return True

    def claim(self, ack, snapshot):
        """Durably consume the one-shot permission before starting the first write turn."""
        with transaction(self.db) as con:
            row = self._read(con)
            if (
                row["phase"] not in ("working", "working_new")
                or row["claimed"]
                or not self._matches(row, ack)
                or row["writer"] != ack.target
            ):
                return False
            if snapshot != row["snapshot"]:
                self._set(con, phase="stopped", snapshot=None)
                return False
            self._set(con, claimed=1)
            return True

    def lost_dispatch(self, request, generation):
        """Fence a lost write turn. No automatic retry, even if files appear unchanged."""
        with transaction(self.db) as con:
            row = self._read(con)
            if (not identifier(request) or not sequence(generation)
                    or (row["request"],row["generation"])!=(request,generation)
                    or row["phase"] not in ("working", "working_new") or not row["claimed"]
                    or row["owner"]!=row["target"]):
                return False
            self._set(con, phase="uncertain")
            return True

    def reconcile_uncertain(
        self, request, generation, *, outcome, evidence, snapshot, reviewer="human"
    ):
        """Persist a human result review without replaying or granting writes."""
        if not identifier(request) or not sequence(generation):
            raise ValueError("invalid uncertain operation")
        if outcome not in ("applied", "not_applied", "unknown"):
            raise ValueError("invalid uncertain outcome")
        evidence = _text(evidence, "evidence")
        snapshot = _text(snapshot, "snapshot")
        reviewer = _text(reviewer, "reviewer")
        with transaction(self.db) as con:
            row = self._read(con)
            if (
                row["phase"] != "uncertain"
                or row["request"] != request
                or row["generation"] != generation
            ):
                return False
            try:
                con.execute(
                    """INSERT INTO uncertain_reviews(
                       workspace,task,request,generation,outcome,evidence,snapshot,
                       reviewer,reviewed_at) VALUES(?,?,?,?,?,?,?,?,?)""",
                    (
                        self.workspace,
                        self.task,
                        request,
                        generation,
                        outcome,
                        evidence,
                        snapshot,
                        reviewer,
                        _now(),
                    ),
                )
            except sqlite3.IntegrityError:
                return False
            self._set(con, phase="manual_stop", snapshot=None)
            return True

    def progress(self, source, generation, evidence):
        """The verifier supplies an immutable result ID, never a timestamp or new session ID."""
        if not identifier(evidence):
            raise ValueError("invalid evidence")
        with transaction(self.db) as con:
            row = self._read(con)
            if (
                not source
                or (source, generation) != (row["writer"], row["generation"])
                or not row["claimed"]
            ):
                return False
            cursor = con.execute(
                "INSERT OR IGNORE INTO relay_progress VALUES(?,?,?)",
                (self.workspace, self.task, evidence),
            )
            if cursor.rowcount:
                self._set(con, idle=0)
            return bool(cursor.rowcount)
