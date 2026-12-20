"""User-facing checks for the first vertical Codex MVP."""

import shutil
import subprocess

from .profile import load, resolve_mode
from .window import SUPPORTED
from .codex_desktop import capability_report


CAPABILITY_PROOF = {
    "retire_old": True,
    "create_clean_read_only": True,
    "review_read_only": True,
    "grant_write": True,
    "fence_old": True,
}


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
    capabilities = CAPABILITY_PROOF if version == SUPPORTED else {}
    result = resolve_mode(profile, capabilities, executable)
    desktop_capabilities = capability_report(profile.desktop_bridge, executable)
    available = (
        "isolated_rehearsal"
        if result["mode"] == "automatic" and version == SUPPORTED
        else "manual_or_assisted"
    )
    return {
        "agent": profile.agent,
        "surface": profile.surface,
        "configured_mode": profile.mode,
        "effective_mode": result["mode"],
        "reason": result.get("reason"),
        "codex_version": version,
        "supported_version": SUPPORTED,
        "availability": (
            "app_server_isolated_rehearsal"
            if result["mode"] == "automatic" and profile.surface == "desktop"
            else available
        ),
        "desktop_bridge": profile.desktop_bridge,
        "desktop_capabilities": desktop_capabilities,
    }


def can_rehearse(root, executable="codex"):
    state = status(root, executable)
    if state["effective_mode"] != "automatic":
        return False, state.get("reason") or "automatic_mode_not_selected"
    if state["availability"] != "isolated_rehearsal":
        return False, "unsupported_codex_cli"
    return True, None
