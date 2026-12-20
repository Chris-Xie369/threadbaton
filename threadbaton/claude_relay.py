"""Capability-gated Claude Code handoff support.

This module deliberately keeps the automatic path behind an explicit host
capability report.  Claude's command line has session and resume switches, but
those switches do not by themselves prove that an old writer has stopped or
that a new session was reviewed before it can write.
"""

import json
import os
import subprocess
from pathlib import Path
from uuid import uuid4

from .claude import AUTO_HOST_CAPABILITIES, automatic_capability_report
from .relay import Ack, Receipt


def _response_text(stdout):
    """Extract the assistant text from Claude's json or plain output."""
    try:
        value = json.loads(stdout)
    except (TypeError, ValueError):
        return stdout.strip()
    if isinstance(value, dict):
        for key in ("result", "text", "message"):
            if isinstance(value.get(key), str):
                return value[key].strip()
        content = value.get("content")
        if isinstance(content, list):
            parts = [item.get("text", "") for item in content if isinstance(item, dict)]
            return "".join(part for part in parts if isinstance(part, str)).strip()
    return ""


class ClaudePrintHost:
    """A one-shot Claude host using isolated ``--print`` turns.

    Each operation is a separate process.  Read-only creation and review use
    only Claude's ``Read``, ``Glob`` and ``Grep`` tools.  After the relay grants the one-shot write lease,
    ``run_write`` resumes that same target with the caller's explicit write
    permission.  The class starts in manual mode until ``verified=True`` is
    supplied after an isolated host rehearsal.
    """

    def __init__(
        self,
        cwd,
        old_session,
        *,
        executable="claude",
        env=None,
        settings=None,
        timeout=120,
        verified=False,
        runner=subprocess.run,
    ):
        self.cwd = str(Path(cwd).resolve())
        self.old_session = old_session
        self.executable = executable
        self.env = dict(os.environ if env is None else env)
        self.settings = str(settings) if settings else None
        self.timeout = timeout
        self.verified = verified is True
        self.runner = runner
        self.receipts = {}
        self.writable = set()

    @property
    def capabilities(self):
        enabled = self.verified
        return {name: enabled for name in AUTO_HOST_CAPABILITIES}

    def capability_report(self):
        return automatic_capability_report(self.capabilities)

    def _base(self):
        args = [self.executable, "--print", "--output-format", "json"]
        if self.settings:
            args.extend(("--settings", self.settings, "--setting-sources", ""))
        return args

    def _run(self, args, prompt):
        command = list(args) + ["-p", prompt]
        return self.runner(
            command,
            cwd=self.cwd,
            env=self.env,
            input=None,
            capture_output=True,
            text=True,
            timeout=self.timeout,
            check=True,
        )

    @staticmethod
    def _read_only_tools():
        # Claude's empty ``--tools`` set cannot inspect a handoff.  Keep only
        # the built-in read tools and leave all write-capable tools unavailable.
        return ["Read", "Glob", "Grep"]

    def _active_sessions(self):
        result = self.runner(
            [self.executable, "agents", "--json", "--all"],
            cwd=self.cwd,
            env=self.env,
            capture_output=True,
            text=True,
            timeout=self.timeout,
            check=True,
        )
        try:
            value = json.loads(result.stdout)
        except (TypeError, ValueError):
            return set()
        sessions = set()
        if isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    for key in ("id", "sessionId", "session_id"):
                        if isinstance(item.get(key), str):
                            sessions.add(item[key])
        return sessions

    def retire_old(self, source=None):
        source = source or self.old_session
        result = self.runner(
            [self.executable, "stop", source],
            cwd=self.cwd,
            env=self.env,
            capture_output=True,
            text=True,
            timeout=self.timeout,
        )
        return result.returncode == 0 and self.stopped(source)

    def stopped(self, source):
        try:
            return source not in self._active_sessions()
        except (OSError, subprocess.SubprocessError):
            return False

    def fence_old(self, source):
        """Prove the retired session is absent before a new writer is used."""
        return self.stopped(source)

    def create_readonly(self, request):
        target = str(uuid4())
        prompt = (
            "Open this fresh session in read-only mode. Do not run tools or change files. "
            "Reply READY after reading only the handoff files."
        )
        args = self._base() + [
            "--session-id",
            target,
            "--tools",
            *self._read_only_tools(),
            "--permission-mode",
            "dontAsk",
        ]
        result = self._run(args, prompt)
        if not _response_text(result.stdout):
            raise RuntimeError("empty Claude read-only response")
        receipt = Receipt(request, target, True, True)
        self.receipts[request] = receipt
        return receipt

    def lookup(self, request):
        return self.receipts.get(request)

    def review(self, target, expected):
        prompt = (
            "Read HANDOFF.md and the task files only. Do not run tools or write files. "
            "Reply with exactly one JSON object containing the fields task, number, "
            "version, request, snapshot. Values must match these expected values: "
            + json.dumps(
                {
                    "task": expected.task,
                    "number": expected.number,
                    "version": expected.version,
                    "request": expected.request,
                    "snapshot": expected.snapshot,
                },
                sort_keys=True,
            )
        )
        args = self._base() + [
            "--resume",
            target,
            "--tools",
            *self._read_only_tools(),
            "--permission-mode",
            "dontAsk",
        ]
        result = self._run(args, prompt)
        value = json.loads(_response_text(result.stdout))
        if not isinstance(value, dict):
            raise ValueError("invalid Claude review")
        value["target"] = target
        return Ack(**value)

    def grant_write(self, target, ack):
        receipt = self.receipts.get(ack.request)
        if not receipt or receipt.target != target or receipt.read_only is not True:
            return False
        self.writable.add(target)
        return True

    def run_write(self, target, prompt, *, allowed_tools=None):
        if target not in self.writable:
            raise PermissionError("write lease has not been granted")
        args = self._base() + [
            "--resume",
            target,
            "--permission-mode",
            "acceptEdits",
        ]
        if allowed_tools:
            args.extend(("--allowed-tools", *allowed_tools))
        return self._run(args, prompt)


def automatic_transfer(relay, host, snapshot):
    """Run one Claude transfer only when every host capability is explicit."""
    report = (
        host.capability_report()
        if callable(getattr(host, "capability_report", None))
        else automatic_capability_report(getattr(host, "capabilities", None))
    )
    if report["mode"] != "automatic":
        return {"mode": "manual", "reason": "missing_host_capability", **report}
    review = getattr(host, "review", None)
    if not callable(review):
        return {
            "mode": "manual",
            "reason": "missing_review_callback",
            **automatic_capability_report({}),
        }
    state = relay.status()
    if state["phase"] == "safe_point":
        retire = getattr(host, "retire_old", None)
        fence = getattr(host, "fence_old", None)
        if not callable(retire) or not callable(fence):
            return {**report, "mode": "manual", "reason": "missing_process_fence"}
        try:
            if not retire(state["owner"]) or not fence(state["owner"]):
                return {**report, "mode": "manual", "reason": "old_not_retired"}
        except Exception:
            return {**report, "mode": "manual", "reason": "old_not_retired"}
    ack = relay.auto_transfer(host, snapshot, review)
    if ack is None:
        return {**report, "mode": "manual", "reason": relay.status()["phase"]}
    if not relay.claim(ack, snapshot):
        return {**report, "mode": "manual", "reason": "claim_failed"}
    try:
        granted = host.grant_write(ack.target, ack)
    except Exception:
        granted = False
    if not granted:
        state = relay.status()
        relay.lost_dispatch(ack.request, state["generation"])
        return {**report, "mode": "manual", "reason": "write_grant_failed"}
    return {"mode": "automatic", "ack": ack, **report}
