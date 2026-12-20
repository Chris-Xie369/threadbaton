"""Safe user-facing entry for the first Codex CLI MVP.

The automatic command runs the already verified disposable rehearsal. It does
not attach to or modify the user's project. A real-project runner remains a
separate step after the same-surface host has passed its live acceptance.
"""

import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from threadbaton.mvp import can_rehearse, status


def main(argv=None):
    parser = argparse.ArgumentParser(description="ThreadBaton Codex CLI MVP entry")
    parser.add_argument("command", choices=("status", "automatic"))
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--crash", action="store_true")
    parser.add_argument("--natural", action="store_true")
    args = parser.parse_args(argv)
    state = status(args.root)
    if args.command == "status":
        print(json.dumps(state, ensure_ascii=False, indent=2))
        return 0
    allowed, reason = can_rehearse(args.root)
    if not allowed:
        print(json.dumps({"mode": "manual", "reason": reason, **state}, ensure_ascii=False))
        return 2
    command = [sys.executable, str(Path(__file__).with_name("codex_relay.py")), "--live"]
    if args.crash:
        command.append("--crash")
    if args.natural:
        command.append("--natural")
    return subprocess.call(command, cwd=ROOT)


if __name__ == "__main__":
    raise SystemExit(main())
