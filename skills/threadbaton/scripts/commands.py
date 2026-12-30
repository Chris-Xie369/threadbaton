"""Project-local Skill commands. Session creation stays with the host."""
import argparse
import json
import os
import re
from pathlib import Path
import sqlite3
import sys
import tempfile

# -I excludes the script directory. Load only the bundled module or its source.
HERE = Path(__file__).resolve().parent
modules = HERE
if not (HERE / "store.py").exists() and HERE.parents[2].name != ".agents":
    modules = HERE.parents[2] / "threadbaton"
for filename in ("store.py", "next_session.py", "coordination.py", "desktop_observer.py", "worktree.py"):
    path = modules / filename
    if not path.is_file() or path.resolve() != path:
        sys.exit(f"Missing or linked {filename}. Reinstall ThreadBaton / 请重新安装。")
sys.path.insert(0, str(modules))
from next_session import EFFORTS, RUN_MODES, ManualOptions, clean_settings, compare, preview
from store import project_policy
from coordination import control, public_status
from worktree import inspect_checkout, expectation, review_checkout

MODES = ("manual", "assisted", "automatic")
ALIASES = {
    "帮助": ("help",), "查看模式": ("status",), "自检": ("check",),
    "设置模式": ("mode",), "交接": ("handoff",), "准备交接": ("prepare",),
    "只读接手": ("review",), "查看策略": ("policy",), "设置策略": ("policy", "set"),
    "重置策略": ("policy", "reset"), "恢复默认策略": ("policy", "reset"),
    "协调接棒": ("relay", "start"), "恢复接棒": ("relay", "resume"),
    "协调状态": ("relay", "status"), "暂停接棒": ("relay", "pause"),
    "停止接棒": ("relay", "stop"),
}
HELP = """$threadbaton help | check | status | review
$threadbaton relay start | status | pause | resume | stop  (Desktop foreground / 前台协调)
协调接棒 / 协调状态 / 暂停接棒 / 恢复接棒 / 停止接棒
$threadbaton mode manual (wait) | mode assisted (ask) | mode automatic (continue after checks)
$threadbaton policy
$threadbaton policy set --limit 3        (positive integer / 正整数)
$threadbaton policy set --threshold 80   (0 < percent <= 100)
$threadbaton policy reset                (2, 75%)
$threadbaton handoff                     (effective mode / 实际模式)
$threadbaton handoff manual --model MODEL --effort high --run-mode read-only
$threadbaton prepare                     (manual, same options / 手动，参数可选)
Once only. Omitted settings inherit. Confirm permissions in Codex. Manual waits for authorization.
仅本次，未指定项沿用原值。权限在 Codex 中确认，手动交接仍需授权。
帮助 / 自检 / 查看模式 / 设置模式 manual / 交接 / 准备交接 / 只读接手
查看策略 / 设置策略 --压缩轮次 3 --上下文阈值 80 / 重置策略
准备交接 --模型 MODEL --思考强度 high --运行模式 read-only
--effort """ + "|".join(EFFORTS) + "\n--run-mode " + "|".join(RUN_MODES)


def read(path, surface):
    if path.is_symlink():
        raise ValueError("Refusing linked profile")
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if not isinstance(data, dict):
        raise ValueError("Invalid profile")
    for key, default in (("agent", "codex"), ("surface", surface), ("mode", "manual"),
                         ("allow_cross_surface", False)):
        data.setdefault(key, default)
    if (data["agent"] != "codex" or data["surface"] != surface
            or data["allow_cross_surface"] is not False or data["mode"] not in MODES
            or data.get("desktop_bridge", "none") not in ("none", "app-server")):
        raise ValueError("Invalid profile or different agent/interface")
    return data


def save(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8",
                                     delete=False) as tmp:
        name = Path(tmp.name)
        try:
            json.dump(data, tmp, ensure_ascii=False, indent=2)
            tmp.write("\n")
            tmp.close()
            os.replace(name, path)
        finally:
            name.unlink(missing_ok=True)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        command = getattr(self, "command", None)
        example = {
            "policy": "policy set --limit 3 --threshold 80  (limit >= 1, 0 < threshold <= 100)",
            "mode": "mode manual | mode assisted | mode automatic",
            "relay": "relay status | relay pause --checkpoint ID | relay stop --checkpoint ID",
            "prepare": "prepare --effort high --run-mode read-only",
            "handoff": "handoff manual --effort high --run-mode read-only",
        }.get(command, command if command in ("check", "status", "review") else "help")
        self.exit(2, f"{message}\nTry / 请参考 $threadbaton {example}\n")


class Once(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            parser.error(f"Repeated option / 请勿重复参数 {option_string}")
        setattr(namespace, self.dest, values)


def parse(argv):
    parser = Parser(allow_abbrev=False, add_help=False)
    parser.add_argument("command", choices=("help", "check", "status", "mode", "policy",
                                            "handoff", "prepare", "review", "relay"))
    parser.add_argument("value", nargs="?")
    parser.add_argument("--expected", action=Once)
    parser.add_argument("--expected-checkout", action=Once)
    parser.add_argument("--surface", choices=("desktop", "cli"), action=Once)
    parser.add_argument("--native-available", action="store_true")
    parser.add_argument("--checkpoint", action=Once)
    parser.add_argument("--reconciled", action="store_true")
    parser.add_argument("--limit", "--压缩轮次", type=int, action=Once)
    parser.add_argument("--threshold", "--上下文阈值", type=float, action=Once)
    parser.add_argument("--model", "--模型", action=Once)
    parser.add_argument("--effort", "--reasoning-effort", "--思考强度", "--推理强度",
                        choices=EFFORTS, action=Once)
    parser.add_argument("--run-mode", "--运行模式", choices=RUN_MODES, action=Once)
    if argv and argv[0] in ("-h", "--help"):
        argv = ["help", *argv[1:]]
    if argv and argv[0] in ALIASES:
        argv = [*ALIASES[argv[0]], *argv[1:]]
    parser.command = argv[0] if argv else None
    args = parser.parse_args(argv)
    values = {"mode": MODES, "policy": (None, "show", "set", "reset"),
              "handoff": (None, "manual"),
              "relay": ("start", "status", "pause", "resume", "stop", "close")}
    if args.value not in values.get(args.command, (None,)):
        parser.error(f"Invalid {args.command} argument / 请检查参数")
    if args.expected is not None and args.command != "review":
        parser.error("--expected requires review")
    if args.expected_checkout is not None and args.command != "review":
        parser.error("--expected-checkout requires review")
    change = args.command == "relay" and args.value not in ("start", "status")
    if (args.checkpoint is not None) != change or args.reconciled != (args.value == "close"):
        parser.error("Check relay arguments")
    if args.command == "relay" and args.surface != "desktop":
        parser.error("Relay requires Desktop")
    if args.command != "policy" and (args.limit is not None or args.threshold is not None):
        parser.error("Use policy set / 请使用设置策略")
    if args.command not in ("handoff", "prepare") and any(
            value is not None for value in (args.model, args.effort, args.run_mode)):
        parser.error("Use handoff manual / 请使用准备交接")
    if args.command != "help" and not args.surface:
        parser.error("Host must supply --surface desktop or --surface cli / 需核实当前界面")
    return parser, args


def current_settings(surface):
    """Read only the active Desktop turn. Missing or ambiguous evidence stays unknown."""
    thread = os.environ.get("CODEX_THREAD_ID", "")
    if surface != "desktop" or not re.fullmatch(r"[0-9a-fA-F-]{36}", thread):
        return {}
    try:
        sessions = (Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "sessions").resolve()
        matches = list(sessions.rglob("*-" + thread + ".jsonl"))
        if len(matches) != 1 or matches[0].resolve() != matches[0]:
            return {}
        with matches[0].open(encoding="utf-8") as stream:
            meta = json.loads(next(stream))
            identity = meta["payload"]
            if (meta["type"] != "session_meta" or identity["id"] != thread or
                    identity["originator"] != "Codex Desktop" or
                    Path(identity["cwd"]).resolve() != Path.cwd()):
                return {}
            turn, current = None, {}
            for line in stream:
                if not line.endswith("\n"):
                    return {}
                if not any(tag in line for tag in ('"task_started"', '"task_complete"',
                                                    '"turn_context"', '"session_meta"', '"turn_aborted"')):
                    continue
                event = json.loads(line)
                payload = event["payload"]
                if event["type"] == "session_meta":
                    return {}
                if event["type"] == "event_msg":
                    if payload.get("type") == "task_started":
                        turn, current = payload["turn_id"], {}
                    elif payload.get("type") in ("task_complete", "turn_aborted"):
                        turn, current = None, {}
                elif event["type"] == "turn_context":
                    if not turn or payload["turn_id"] != turn or Path(payload["cwd"]).resolve() != Path.cwd():
                        current = {}
                        continue
                    current = dict(model=payload.get("model"), reasoning_effort=payload.get("effort"),
                                   sandbox=(payload.get("sandbox_policy") or {}).get("type"),
                                   approval_policy=payload.get("approval_policy"))
            return clean_settings(current)
    except (StopIteration, OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        return {}


def handoff(args, effective):
    manual = args.command == "prepare" or args.value == "manual"
    mode = "manual" if manual else effective
    result = {"handoff_mode": mode, "after_review": {
        "manual": "wait", "assisted": "confirm", "automatic": "continue"}[mode]}
    options = ManualOptions(args.model, args.effort, args.run_mode)
    result.update(preview(current_settings(args.surface), options))
    if mode != "manual":
        if args.model is not None or args.effort or args.run_mode:
            raise ValueError("Use handoff manual for overrides / 临时设置仅适用于手动交接")
        return result
    result["next_session"] = options.requested()
    if args.surface == "desktop" and args.native_available:
        result["desktop_overrides"] = options.desktop_overrides()
    return result


def main():
    parser, args = parse(sys.argv[1:])
    if args.command == "help":
        print(HELP)
        return
    root = Path.cwd()
    path = root / ".threadbaton.json"
    try:
        if args.command == "relay":
            if args.value in ("start", "resume"):
                status = public_status(root)
                if read(path, args.surface)["mode"] != "automatic":
                    raise ValueError("Select mode automatic / 请先设置自动模式")
                ready = status["phase"] in ("done", "stopped", "off")
                if args.value == "start" and not ready:
                    raise ValueError("Review the current relay / 请先核对现有任务")
                if args.value == "resume" and (ready or args.checkpoint != status["checkpoint"]
                        or status["revoked"] or status["pending_receipt"]):
                    raise ValueError("Cannot resume / 任务不符或结果不明")
                status.update(request=args.value, started=False, needs_native_coordinator=True,
                              native_approval="unverified", experimental=True)
            else:
                # Stop remains available after a profile change or policy error.
                status = (public_status(root) if args.value == "status" else control(
                    root, args.value, os.environ.get("CODEX_THREAD_ID"), args.checkpoint))
            print(json.dumps(status))
            return
        data = read(path, args.surface)
        action = args.value if args.command == "policy" else None
        policy = project_policy(root, action or "show", args.limit, args.threshold)
        if args.command == "mode":
            data["mode"] = args.value
            save(path, data)
            data = read(path, args.surface)
        mode = data["mode"]
        single = args.command == "handoff" and args.native_available
        fallback = mode == "automatic" and not single
        effective = "manual" if fallback else mode
        result = dict(agent=data["agent"], surface=args.surface, configured_mode=mode,
                      effective_mode=effective, reason="native_unverified" if fallback else None,
                      handoff_policy=policy, unattended=False,
                      scope="one_handoff" if single else "preference",
                      monitoring={"count": None, "percent": None, "reason": "no_verified_readings"})
        run = public_status(root)
        result["coordination"] = run
        if args.surface == "desktop" and run["monitoring"]:
            result["monitoring"].update(count=run["count"], reason="window_usage_unknown")
        if args.command in ("handoff", "prepare", "review"):
            result["checkout"] = inspect_checkout(root)
        if args.command in ("handoff", "prepare"):
            result.update(handoff(args, effective))
            result["expected_checkout"] = expectation(result["checkout"])
            if result["checkout"]["kind"] == "unknown":
                result["after_review"] = "wait"
        if args.command == "review":
            expected = json.loads(args.expected) if args.expected is not None else {}
            result.update(compare(expected, current_settings(args.surface)))
            result.update(review_checkout(result["checkout"], args.expected_checkout))
            result["review_verified"] = result["settings_verified"] and result["checkout_verified"]
            result["after_review"] = "wait"
    except (OSError, sqlite3.Error) as exc:
        parser.exit(2, f"Cannot access project settings / 无法访问项目配置或策略库，请检查文件与权限。{exc}\n")
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
