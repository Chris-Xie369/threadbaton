"""Small project-level profile for the vertical MVP.

The profile names the current Agent and surface so a handoff cannot silently
move from a desktop session to a terminal session or to another Agent.
"""

from dataclasses import dataclass
import json
from pathlib import Path

from .claude import automatic_capability_report
from .codex_desktop import BRIDGES


PROFILE_NAME = ".threadbaton.json"
MODES = ("manual", "assisted", "automatic")
AGENTS = ("codex", "claude-code")
SURFACES = ("desktop", "cli")


@dataclass(frozen=True)
class Profile:
    agent: str = "codex"
    surface: str = "desktop"
    mode: str = "manual"
    allow_cross_surface: bool = False
    desktop_bridge: str = "none"


def default_profile():
    return Profile()


def profile_path(root):
    return Path(root).expanduser().resolve() / PROFILE_NAME


def _valid_text(value, choices, name):
    if not isinstance(value, str) or value not in choices:
        raise ValueError(f"invalid {name}")
    return value


def validate(profile):
    if not isinstance(profile, Profile):
        raise ValueError("invalid profile")
    _valid_text(profile.agent, AGENTS, "agent")
    _valid_text(profile.surface, SURFACES, "surface")
    _valid_text(profile.mode, MODES, "mode")
    if type(profile.allow_cross_surface) is not bool:
        raise ValueError("invalid allow_cross_surface")
    _valid_text(profile.desktop_bridge, BRIDGES, "desktop_bridge")
    if profile.allow_cross_surface:
        raise ValueError("cross-surface handoff is not supported")
    return profile


def load(root):
    path = profile_path(root)
    if not path.exists():
        return default_profile()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError("invalid ThreadBaton profile") from exc
    if not isinstance(data, dict):
        raise ValueError("invalid ThreadBaton profile")
    return validate(
        Profile(
            agent=data.get("agent", "codex"),
            surface=data.get("surface", "desktop"),
            mode=data.get("mode", "manual"),
            allow_cross_surface=data.get("allow_cross_surface", False),
            desktop_bridge=data.get("desktop_bridge", "none"),
        )
    )


def save(root, profile):
    profile = validate(profile)
    path = profile_path(root)
    path.write_text(
        json.dumps(
            {
                "agent": profile.agent,
                "surface": profile.surface,
                "mode": profile.mode,
                "allow_cross_surface": profile.allow_cross_surface,
                "desktop_bridge": profile.desktop_bridge,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return path


def resolve_mode(profile, capabilities=None, executable="codex"):
    """Return the effective mode and a reason suitable for a status message."""
    profile = validate(profile)
    if profile.mode != "automatic":
        return {"mode": profile.mode, "reason": None, "profile": profile}
    if (profile.agent, profile.surface) == ("codex", "desktop"):
        from .codex_desktop import capability_report

        report = capability_report(profile.desktop_bridge, executable)
        if not report["automatic_supported"]:
            return {
                "mode": "manual",
                "reason": "desktop_bridge_unavailable",
                "missing": report["missing"],
                "capabilities": report,
                "profile": profile,
            }
        return {"mode": "automatic", "reason": None, "capabilities": report, "profile": profile}
    if (profile.agent, profile.surface) != ("codex", "cli"):
        return {
            "mode": "manual",
            "reason": "automatic_target_not_supported",
            "profile": profile,
        }
    report = automatic_capability_report(capabilities)
    if report["mode"] != "automatic":
        return {
            "mode": "manual",
            "reason": "missing_host_capability",
            "missing": report["missing"],
            "profile": profile,
        }
    return {"mode": "automatic", "reason": None, "profile": profile}
