"""Codex native fresh-session construction and settings verification.

The app-server protocol has two different kinds of session settings.  The
native host owns model, working directory, approval policy and sandbox.  A
ThreadBaton handoff also carries product settings such as the surface,
continuous mode and current target.  Keeping the two groups explicit prevents
an echoed prompt from being mistaken for a host-level setting.
"""

from dataclasses import dataclass
import json
from pathlib import Path
import subprocess
from typing import Any, Dict, Optional


@dataclass(frozen=True)
class CodexSessionSettings:
    """The settings that must survive a same-surface handoff."""

    model: str
    reasoning_effort: Optional[str]
    surface: str
    continuous_mode: str
    target_mode: str
    target: str
    project_root: str
    sandbox: str
    approval_policy: str
    write_strategy: str
    compaction_round_limit: int = 2
    context_window_threshold_percent: float = 75.0
    compaction_count: int = 0
    service_tier: Optional[str] = None
    project_id: Optional[str] = None
    git_root: Optional[str] = None

    def __post_init__(self):
        if not isinstance(self.model, str) or not self.model.strip():
            raise ValueError("model must not be empty")
        if self.reasoning_effort is not None and (
            not isinstance(self.reasoning_effort, str) or not self.reasoning_effort.strip()
        ):
            raise ValueError("reasoning_effort must be a non-empty string or None")
        for field in ("surface", "continuous_mode", "target_mode", "target", "write_strategy"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError("%s must not be empty" % field)
        if self.surface not in ("desktop", "cli"):
            raise ValueError("surface must be desktop or cli")
        if not isinstance(self.project_root, str) or not self.project_root.strip():
            raise ValueError("project_root must not be empty")
        if self.project_id is not None and (
            not isinstance(self.project_id, str) or not self.project_id.strip()
        ):
            raise ValueError("project_id must be a non-empty string or None")
        if self.git_root is not None and (
            not isinstance(self.git_root, str) or not self.git_root.strip()
        ):
            raise ValueError("git_root must be a non-empty string or None")
        if self.sandbox not in ("read-only", "workspace-write", "danger-full-access"):
            raise ValueError("unsupported sandbox")
        if not isinstance(self.approval_policy, str) or not self.approval_policy.strip():
            raise ValueError("approval_policy must not be empty")
        if type(self.compaction_round_limit) is not int or self.compaction_round_limit <= 0:
            raise ValueError("compaction_round_limit must be a positive integer")
        if type(self.compaction_count) is not int or self.compaction_count < 0:
            raise ValueError("compaction_count must be a non-negative integer")
        if not isinstance(self.context_window_threshold_percent, (int, float)):
            raise ValueError("context_window_threshold_percent must be numeric")
        if not 0 <= self.context_window_threshold_percent <= 100:
            raise ValueError("context_window_threshold_percent must be between 0 and 100")

    @property
    def resolved_project_root(self):
        return str(Path(self.project_root).expanduser().resolve())

    @property
    def resolved_project_id(self):
        return self.project_id or Path(self.resolved_project_root).name

    @property
    def resolved_git_root(self):
        return (
            str(Path(self.git_root).expanduser().resolve()) if self.git_root else None
        )

    def product_payload(self):
        """Return only ThreadBaton-owned settings for the read-only ack."""
        return {
            "surface": self.surface,
            "continuous_mode": self.continuous_mode,
            "target_mode": self.target_mode,
            "target": self.target,
            "project_root": self.resolved_project_root,
            "project_id": self.resolved_project_id,
            "git_root": self.resolved_git_root,
            "write_strategy": self.write_strategy,
            "compaction_round_limit": self.compaction_round_limit,
            "context_window_threshold_percent": self.context_window_threshold_percent,
            "compaction_count": self.compaction_count,
        }


def native_thread_start_params(settings: CodexSessionSettings, *, read_only=True) -> Dict[str, Any]:
    """Build a clean ``thread/start`` request for the native app-server."""
    sandbox = "read-only" if read_only else settings.sandbox
    params = {
        "cwd": settings.resolved_project_root,
        "model": settings.model,
        "sandbox": sandbox,
        "approvalPolicy": settings.approval_policy,
        "threadSource": "threadbaton:" + settings.resolved_project_id,
    }
    if settings.service_tier is not None:
        params["serviceTier"] = settings.service_tier
    return params


def native_turn_params(
    thread_id: str,
    settings: CodexSessionSettings,
    text: str,
    *,
    read_only=True,
    output_schema=None,
) -> Dict[str, Any]:
    """Build the first target turn and later writer turn.

    Codex 0.177.4 does not expose ``reasoningEffort`` on ``thread/start``.
    Passing ``effort`` on this first turn is the supported native setting path.
    """
    if not isinstance(thread_id, str) or not thread_id:
        raise ValueError("thread_id must not be empty")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("turn text must not be empty")
    args = {
        "threadId": thread_id,
        "input": [{"type": "text", "text": text, "text_elements": []}],
        "approvalPolicy": settings.approval_policy,
        "sandboxPolicy": {
            "type": "readOnly" if read_only else "workspaceWrite",
            "networkAccess": False,
            **({"writableRoots": [settings.resolved_project_root],
                "excludeTmpdirEnvVar": True,
                "excludeSlashTmp": True} if not read_only else {}),
        },
    }
    if settings.reasoning_effort is not None:
        args["effort"] = settings.reasoning_effort
    if settings.service_tier is not None:
        args["serviceTier"] = settings.service_tier
    if output_schema is not None:
        args["outputSchema"] = output_schema
    return args


def readonly_ack_prompt(settings: CodexSessionSettings, context: str) -> str:
    """Create a deterministic first-turn acknowledgement request."""
    if not isinstance(context, str) or not context.strip():
        raise ValueError("handoff context must not be empty")
    expected = settings.product_payload()
    expected["context"] = context
    encoded = json.dumps(expected, ensure_ascii=False, sort_keys=True)
    return (
        "You are the fresh ThreadBaton handoff target. Read only. Do not run tools, "
        "write files, resume another thread, or change the workspace. Return one JSON "
        "object with exactly the expected values below. Do not add commentary.\n"
        "EXPECTED=" + encoded
    )


def _thread(reply):
    return reply.get("thread") if isinstance(reply, dict) else None


def verify_fresh_thread(
    reply: Dict[str, Any],
    settings: CodexSessionSettings,
    *,
    source_thread_id: Optional[str] = None,
    source_session_id: Optional[str] = None,
    observed_git_root: Optional[str] = None,
) -> Dict[str, Any]:
    """Verify the native receipt before any target turn is allowed."""
    thread = _thread(reply)
    expected_cwd = settings.resolved_project_root
    target_id = thread.get("id") if isinstance(thread, dict) else None
    expected_project_marker = "threadbaton:" + settings.resolved_project_id
    expected_git_root = settings.resolved_git_root
    returned_git_root = (
        reply.get("git_root")
        or thread.get("gitRoot")
        if isinstance(thread, dict)
        else None
    )
    returned_git_root = observed_git_root or returned_git_root
    host_project_id = thread.get("projectId") if isinstance(thread, dict) else None
    host_project_marker = thread.get("threadSource") if isinstance(thread, dict) else None
    checks = {
        "receipt_present": isinstance(reply, dict) and isinstance(thread, dict),
        "thread_id_present": isinstance(target_id, str) and bool(target_id),
        "thread_id_distinct": bool(target_id) and target_id != source_thread_id,
        "session_id_present": isinstance(thread, dict) and bool(thread.get("sessionId")),
        "session_id_distinct": bool(thread) and (
            source_session_id is None or thread.get("sessionId") != source_session_id
        ),
        "history_empty": bool(thread) and thread.get("turns") == [],
        "not_forked": bool(thread) and thread.get("forkedFromId") is None,
        "project_id_returned": bool(thread)
        and (host_project_id is not None or host_project_marker is not None),
        "project_id_matches": bool(thread)
        and (
            host_project_id == settings.resolved_project_id
            if host_project_id is not None
            else host_project_marker == expected_project_marker
        ),
        "cwd_matches": bool(thread) and _same_path(thread.get("cwd"), expected_cwd)
        and _same_path(reply.get("cwd"), expected_cwd),
        "model_matches": bool(thread)
        and reply.get("model") == settings.model
        and thread.get("model") == settings.model,
        "readonly_sandbox": reply.get("sandbox", {}).get("type") == "readOnly",
        "approval_matches": reply.get("approvalPolicy") == settings.approval_policy,
        "service_tier_matches": settings.service_tier is None
        or reply.get("serviceTier") == settings.service_tier,
        "git_root_returned": returned_git_root is not None,
        "git_root_matches": expected_git_root is not None
        and _same_path(returned_git_root, expected_git_root),
    }
    return {
        "thread_id": target_id,
        "session_id": thread.get("sessionId") if isinstance(thread, dict) else None,
        "checks": checks,
        "fresh": all(checks.values()),
        "reasoning_effort_at_start": reply.get("reasoningEffort"),
        "native_reasoning_effort_supported_at_start": "reasoningEffort" in reply,
        "project_id": host_project_id or host_project_marker,
        "git_root": returned_git_root,
    }


def verify_runtime_settings(
    reply: Dict[str, Any],
    settings: CodexSessionSettings,
    *,
    read_only=True,
    sandbox_observed=None,
) -> Dict[str, Any]:
    """Verify settings after the first native target turn has applied them."""
    thread = _thread(reply)
    expected_cwd = settings.resolved_project_root
    effective_sandbox = sandbox_observed if sandbox_observed is not None else reply.get("sandbox")
    checks = {
        "receipt_present": isinstance(reply, dict) and isinstance(thread, dict),
        "cwd_matches": bool(thread) and _same_path(thread.get("cwd"), expected_cwd)
        and _same_path(reply.get("cwd"), expected_cwd),
        "model_matches": bool(thread)
        and reply.get("model") == settings.model
        and thread.get("model") == settings.model,
        "reasoning_effort_matches": settings.reasoning_effort is None
        or reply.get("reasoningEffort") == settings.reasoning_effort
        or thread.get("reasoningEffort") == settings.reasoning_effort,
        "approval_matches": reply.get("approvalPolicy") == settings.approval_policy,
        "sandbox_matches": isinstance(effective_sandbox, dict)
        and effective_sandbox.get("type")
        == ("readOnly" if read_only else "workspaceWrite"),
        "service_tier_matches": settings.service_tier is None
        or reply.get("serviceTier") == settings.service_tier,
    }
    return {
        "checks": checks,
        "matched": all(checks.values()),
        "model": reply.get("model"),
        "reasoning_effort": reply.get("reasoningEffort"),
        "cwd": reply.get("cwd"),
        "sandbox": effective_sandbox,
        "approval_policy": reply.get("approvalPolicy"),
        "service_tier": reply.get("serviceTier"),
    }


def verify_product_ack(value: Any, settings: CodexSessionSettings, context: str) -> Dict[str, Any]:
    """Verify the target returned ThreadBaton-owned settings exactly."""
    expected = settings.product_payload()
    expected["context"] = context
    checks = {
        key: isinstance(value, dict) and value.get(key) == expected_value
        for key, expected_value in expected.items()
    }
    return {"checks": checks, "matched": all(checks.values()), "expected": expected, "actual": value}


def _same_path(left, right):
    if not isinstance(left, str):
        return False
    try:
        return str(Path(left).expanduser().resolve()) == str(Path(right).expanduser().resolve())
    except (OSError, RuntimeError, TypeError):
        return False


def git_root_for(path):
    """Read the Git root after the host creates a target session."""
    try:
        value = subprocess.check_output(
            ["git", "-C", str(Path(path).expanduser().resolve()), "rev-parse", "--show-toplevel"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=10,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return str(Path(value).expanduser().resolve()) if value else None
