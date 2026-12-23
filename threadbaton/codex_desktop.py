"""Capability-gated Codex Desktop MVP adapter.

The adapter uses Codex's supported local app-server protocol. It deliberately
does not inspect or drive the existing Desktop application's private state.
"""

import shutil
import subprocess
import uuid
import re


REMOTE_CONTROL_MIN_VERSION = (0, 131, 0)


BRIDGES = ("none", "app-server")


def app_server_available(executable="codex"):
    """Check that the installed Codex exposes the supported app-server entry."""
    if shutil.which(executable) is None:
        return False
    try:
        output = subprocess.check_output(
            [executable, "app-server", "--help"],
            text=True,
            stderr=subprocess.STDOUT,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return "app-server" in output and "--stdio" in output


def public_queue_available(executable="codex"):
    """Detect the public queue command without treating it as Desktop attachment."""
    if shutil.which(executable) is None:
        return False
    try:
        output = subprocess.check_output(
            [executable, "queue", "--help"],
            text=True,
            stderr=subprocess.STDOUT,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return "--thread" in output and "--message" in output


def parse_codex_version(text):
    match = re.search(r"(?:codex-cli|Codex CLI)\s+([0-9]+(?:\.[0-9]+){0,2})", text or "")
    if not match:
        match = re.search(r"(?<![0-9])([0-9]+(?:\.[0-9]+){0,2})(?![0-9])", text or "")
    if not match:
        return None
    parts = tuple(int(part) for part in match.group(1).split("."))
    return parts + (0,) * (3 - len(parts))


def remote_control_capability(executable="codex"):
    version_text = ""
    version = None
    if shutil.which(executable) is not None:
        try:
            version_text = subprocess.check_output(
                [executable, "--version"],
                text=True,
                stderr=subprocess.STDOUT,
                timeout=10,
            ).strip()
            version = parse_codex_version(version_text)
        except (OSError, subprocess.SubprocessError):
            pass
    version_ok = version is not None and version >= REMOTE_CONTROL_MIN_VERSION
    command_ok = False
    if shutil.which(executable) is not None:
        try:
            output = subprocess.check_output(
                [executable, "remote-control", "start", "--help"],
                text=True,
                stderr=subprocess.STDOUT,
                timeout=10,
            )
            command_ok = "--json" in output and "remote control" in output.lower()
        except (OSError, subprocess.SubprocessError):
            pass
    daemon = daemon_identity(executable)
    desktop_handshake = desktop_handshake_capability(executable)
    return {
        "version_text": version_text or None,
        "parsed_version": ".".join(str(part) for part in version) if version else None,
        "minimum_version": ".".join(str(part) for part in REMOTE_CONTROL_MIN_VERSION),
        "version_meets_floor": version_ok,
        "remote_control_command": command_ok,
        "runtime_capability": version_ok and command_ok,
        "daemon": daemon,
        "desktop_handshake": desktop_handshake,
        "existing_desktop_attach": False,
    }


def daemon_identity(executable="codex"):
    """Read managed daemon identity when its public status endpoint is reachable."""
    if shutil.which(executable) is None:
        return {"reachable": False, "reason": "codex_missing"}
    try:
        output = subprocess.check_output(
            [executable, "app-server", "daemon", "version"],
            text=True,
            stderr=subprocess.STDOUT,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return {"reachable": False, "reason": "daemon_unreachable"}
    import json

    try:
        data = json.loads(output)
    except (TypeError, ValueError):
        return {"reachable": False, "reason": "daemon_response_not_json"}
    return {
        "reachable": data.get("status") == "running",
        "status": data.get("status"),
        "cli_version": data.get("cliVersion"),
        "managed_codex_version": data.get("managedCodexVersion"),
        "app_server_version": data.get("appServerVersion"),
        "version_meets_floor": bool(
            parse_codex_version(str(data.get("appServerVersion", "")))
            and parse_codex_version(str(data.get("appServerVersion", "")))
            >= REMOTE_CONTROL_MIN_VERSION
        ),
    }


def desktop_handshake_capability(executable="codex"):
    """Read the redacted public doctor result for Desktop handshake state."""
    if shutil.which(executable) is None:
        return {"status": "unknown", "reason": "codex_missing", "attached": False}
    try:
        output = subprocess.check_output(
            [executable, "doctor", "--json"],
            text=True,
            stderr=subprocess.STDOUT,
            timeout=30,
        )
        import json

        report = json.loads(output)
    except (OSError, subprocess.SubprocessError, TypeError, ValueError):
        return {"status": "unknown", "reason": "doctor_unavailable", "attached": False}
    check = report.get("checks", {}).get("desktop.app_server.handshake", {})
    status = check.get("status", "unknown")
    summary = check.get("summary")
    return {
        "status": status,
        "summary": summary,
        "attached": status == "ok"
        and summary != "no desktop app-server handshake was recorded",
    }


def capability_report(bridge, executable="codex"):
    available = app_server_available(executable)
    queue_available = public_queue_available(executable)
    remote_control = remote_control_capability(executable)
    desktop_handshake = desktop_handshake_capability(executable)
    enabled = bridge == "app-server" and available
    missing = []
    if bridge != "app-server":
        missing.append("explicit_app_server_bridge")
    if not available:
        missing.append("codex_app_server")
    return {
        "bridge": bridge,
        "protocol": "codex-app-server",
        "available": available,
        "public_queue_available": queue_available,
        "public_queue_is_desktop_attach": False,
        # The Desktop handoff control moves a chat between Local and a managed
        # Git worktree. It is not an attach operation that preserves the
        # original checkout path, so it cannot grant a private-session writer
        # lease under ThreadBaton's project binding gate.
        "private_desktop_attach": False,
        "native_turn_interrupt_private_session": False,
        "handoff_preserves_project_cwd": False,
        "handoff_reason": "handoff_moves_between_local_and_managed_worktree",
        "turn_interrupt_reason": "independent_app_server_cannot_see_desktop_owned_private_thread",
        "remote_control": remote_control,
        "desktop_handshake": desktop_handshake,
        "automatic_supported": False,
        "isolated_probe_available": enabled,
        "missing": missing + ["live_session_control"],
        "safety": "isolated_lifecycle_probe_required",
    }


def queue_message(thread_id, message, executable="codex", resume=False):
    """Queue one user-approved message to an explicitly named thread.

    This is an assisted path. It never implies Desktop attachment or writer
    ownership, and it does not resume a thread unless the caller opts in.
    """
    try:
        uuid.UUID(thread_id)
    except (ValueError, AttributeError, TypeError) as exc:
        raise ValueError("thread_id must be a UUID") from exc
    if not isinstance(message, str) or not message.strip():
        raise ValueError("message must not be empty")
    command = [executable, "queue", "--thread", thread_id, "--message", message]
    if resume:
        command.append("--resume")
    try:
        completed = subprocess.run(
            command,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return {
            "accepted": False,
            "mode": "assisted",
            "reason": "queue_command_failed",
            "output": str(exc),
            "resumed": resume,
        }
    return {
        "accepted": completed.returncode == 0,
        "mode": "assisted",
        "reason": None if completed.returncode == 0 else "queue_command_failed",
        "output": completed.stdout,
        "resumed": resume,
        "desktop_attach": False,
        "writer_ownership": False,
    }
