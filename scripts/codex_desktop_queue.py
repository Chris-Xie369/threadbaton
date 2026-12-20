"""Assisted queue entry for an explicitly identified Codex thread."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from threadbaton.codex_desktop import queue_message


def main(argv=None):
    parser = argparse.ArgumentParser(description="Queue one approved message to a Codex thread")
    parser.add_argument("--thread", required=True, help="explicit Codex thread UUID")
    parser.add_argument("--message", required=True)
    parser.add_argument("--resume", action="store_true", help="also request local resume")
    args = parser.parse_args(argv)
    try:
        report = queue_message(args.thread, args.message, resume=args.resume)
    except ValueError as exc:
        report = {
            "accepted": False,
            "mode": "manual",
            "reason": "invalid_queue_request",
            "output": str(exc),
            "fallback_mode": "manual",
        }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["accepted"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
