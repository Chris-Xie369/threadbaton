"""User-facing mode selector for the ThreadBaton MVP.

This command is the convenient alternative to editing ``.threadbaton.json`` by
hand.  It writes only the project profile and immediately reports the effective
mode after the host capability checks have run.
"""

import argparse
import json
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from threadbaton.mvp import status
from threadbaton.profile import Profile, load, save
from threadbaton.store import DEFAULT_DB, DEFAULT_LIMIT, DEFAULT_THRESHOLD, read_policy


MESSAGES = {
    "desktop_bridge_unavailable": (
        "当前 Codex Desktop 没有可用的公开桥接，已自动回退为手动交接。"
    ),
    "missing_host_capability": (
        "当前 Codex CLI 缺少自动交接所需能力，已自动回退为手动交接。"
    ),
    "automatic_target_not_supported": (
        "当前 Agent 或界面还不支持自动交接，已自动回退为手动交接。"
    ),
    "automatic_mode_not_selected": "当前没有选择自动交接。",
}


def message_for(state):
    reason = state.get("reason")
    if reason in MESSAGES:
        return MESSAGES[reason]
    mode = state.get("effective_mode", "manual")
    return f"已切换为 {mode} 交接。"


def main(argv=None):
    parser = argparse.ArgumentParser(description="选择 ThreadBaton 交接模式")
    parser.add_argument("command", choices=("status", "set"))
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--mode", choices=("manual", "assisted", "automatic"))
    parser.add_argument("--agent", choices=("codex", "claude-code"))
    parser.add_argument("--surface", choices=("desktop", "cli"))
    parser.add_argument("--desktop-bridge", choices=("none", "app-server"))
    args = parser.parse_args(argv)

    if args.command == "status":
        state = status(args.root)
        try:
            policy = {"source": "state_store", **read_policy(args.db)}
        except (OSError, sqlite3.Error, ValueError):
            policy = {
                "source": "default",
                "compaction_round_limit": DEFAULT_LIMIT,
                "context_window_threshold_percent": DEFAULT_THRESHOLD,
            }
        output = {
            **state,
            "handoff_policy": policy,
            "message": message_for(state),
        }
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return 0

    current = load(args.root)
    profile = Profile(
        agent=args.agent or current.agent,
        surface=args.surface or current.surface,
        mode=args.mode or current.mode,
        allow_cross_surface=current.allow_cross_surface,
        desktop_bridge=args.desktop_bridge or current.desktop_bridge,
    )
    save(args.root, profile)
    state = status(args.root)
    output = {
        "saved": True,
        "configured_mode": state["configured_mode"],
        "effective_mode": state["effective_mode"],
        "reason": state.get("reason"),
        "message": message_for(state),
        "profile": str((Path(args.root).expanduser().resolve() / ".threadbaton.json")),
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0 if state["effective_mode"] == state["configured_mode"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
