"""User-facing checks for the first vertical Codex MVP."""

from pathlib import Path
import shutil
import subprocess

from .profile import load, resolve_mode
from .window import SUPPORTED
from .codex_desktop import capability_report
from .coordination import public_status


def codex_version(executable="codex"):
    if shutil.which(executable) is None:
        return None
    try:
        return subprocess.check_output(
            [executable, "--version"], text=True, stderr=subprocess.STDOUT, timeout=10
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return None


def status(root, executable="codex"):
    profile = load(root)
    version = codex_version(executable)
    # A matching binary identifies a rehearsal environment, never a live lease.
    result = resolve_mode(profile, {}, executable)
    desktop_capabilities = result.get("capabilities") or capability_report(
        profile.desktop_bridge, executable)
    available = "manual_or_assisted"
    if profile.agent == "codex" and profile.mode == "automatic":
        if profile.surface == "cli" and version == SUPPORTED:
            available = "isolated_rehearsal"
        if profile.surface == "desktop" and desktop_capabilities["isolated_probe_available"]:
            available = "app_server_isolated_rehearsal"
    return {
        "agent": profile.agent,
        "surface": profile.surface,
        "configured_mode": profile.mode,
        "effective_mode": result["mode"],
        "reason": result.get("reason"),
        "codex_version": version,
        "supported_version": SUPPORTED,
        "availability": available,
        "unattended": False,
        "coordination": public_status(Path(root).resolve()) if profile.surface == "desktop" else None,
        "desktop_bridge": profile.desktop_bridge,
        "desktop_capabilities": desktop_capabilities,
    }


def can_rehearse(root, executable="codex"):
    state = status(root, executable)
    if state["configured_mode"] != "automatic":
        return False, state.get("reason") or "automatic_mode_not_selected"
    if state["availability"] != "isolated_rehearsal":
        return False, "unsupported_codex_cli"
    return True, None
