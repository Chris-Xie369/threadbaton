"""Local-only CLI for normalized JSON Lines events."""
import argparse
from contextlib import nullcontext
import json
import os
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory

from .monitor import manual, process
from .store import DEFAULT_DB, initialize, read_policy, update_policy


def emit(result):
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")), flush=True)


def feed(path, stream):
    for line_no, line in enumerate(stream, 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except (ValueError, RecursionError):
            event = None
        result = process(path, event)
        emit({"line": line_no, **result})
        if result["reason"] in ("storage_unavailable", "invalid_store", "invalid_event",
                                "unknown_scope", "unknown_event", "invalid_checkpoint"):
            return 2
    return 0


def main():
    parser = argparse.ArgumentParser(description="ThreadBaton · 本地计数与提醒，不创建会话")
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init", help="创建私有状态库，不覆盖现有文件")
    replay = sub.add_parser("replay", help="用临时库回放 JSONL")
    record = sub.add_parser("record", help="向已有状态库逐条提交 JSONL")
    status = sub.add_parser("status", help="查询已知主会话")
    policy = sub.add_parser("policy", help="查看或修改压缩轮次和上下文窗口阈值")
    policy.add_argument("action", nargs="?", choices=("show", "set"), default="show")
    policy.add_argument("--limit", type=int, help="压缩完成次数上限")
    policy.add_argument("--threshold", type=float, help="上下文窗口预警百分比")
    for option in (init, replay):
        option.add_argument("--limit", type=int, default=2)
        option.add_argument("--threshold", type=float, default=75)
    for option in (init, record, status, policy):
        option.add_argument("--db", type=Path, default=DEFAULT_DB)
    for option in (record, replay):
        option.add_argument("input", nargs="?", type=Path, help="省略时从标准输入读取")
    for field in ("workspace", "task", "root"):
        status.add_argument(field)
    args = parser.parse_args()
    try:
        if args.command == "init":
            initialize(args.db, args.limit, args.threshold)
            emit({"initialized": True, "limit": args.limit, "threshold": args.threshold})
        elif args.command == "policy":
            if args.action == "set":
                emit(update_policy(args.db, args.limit, args.threshold))
            else:
                emit(read_policy(args.db))
        elif args.command == "status":
            result = process(args.db, dict(kind="status", workspace=args.workspace,
                                           task=args.task, root=args.root))
            emit(result)
            return 2 if result["reason"] in ("storage_unavailable", "invalid_store", "unknown_scope") else 0
        else:
            with (args.input.open(encoding="utf-8") if args.input else nullcontext(sys.stdin)) as stream:
                if args.command == "record":
                    return feed(args.db, stream)
                with TemporaryDirectory(prefix="threadbaton-replay-") as tmp:
                    path = Path(tmp) / "state.sqlite3"
                    initialize(path, args.limit, args.threshold)
                    return feed(path, stream)
    except BrokenPipeError:
        # The consumer closed stdout early. Don't retry a committed event.
        with open(os.devnull, "w") as sink:
            os.dup2(sink.fileno(), sys.stdout.fileno())
        return 1
    except FileExistsError:
        emit(manual("already_initialized"))
    except ValueError:
        emit(manual("invalid_input"))
    except (OSError, sqlite3.Error):
        emit(manual("storage_unavailable"))
    else:
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
