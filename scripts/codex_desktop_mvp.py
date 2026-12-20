"""User-facing Codex Desktop MVP entry backed by an explicit app-server bridge."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from threadbaton.mvp import status


def main(argv=None):
    parser = argparse.ArgumentParser(description="ThreadBaton Codex Desktop MVP entry")
    parser.add_argument("command", choices=("status", "automatic"))
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    state = status(args.root)
    if args.command == "status":
        print(json.dumps(state, ensure_ascii=False, indent=2))
        return 0
    if state["effective_mode"] != "automatic":
        print(json.dumps({"mode": "manual", "reason": state.get("reason"), **state}, ensure_ascii=False))
        return 2
    report = ROOT / "docs" / "evidence" / "codex-appserver-lifecycle.json"
    command = [
        sys.executable,
        str(ROOT / "scripts" / "codex_appserver_lifecycle_probe.py"),
        "--live",
        "--desktop-bridge",
        "--report",
        str(report),
    ]
    return subprocess.call(command, cwd=ROOT)


if __name__ == "__main__":
    raise SystemExit(main())
