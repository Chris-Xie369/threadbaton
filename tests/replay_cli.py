#!/usr/bin/env python3
"""Offline only. Supply previously reviewed file contents to the installed CLI adapter."""
import json
from pathlib import Path
import sys
from uuid import uuid4


def check(ok):
    if not ok:
        raise ValueError("Unexpected request to the offline CLI fixture")


def main():
    args = sys.argv[1:]
    check(args[0] == "exec" and args[-1] == "-" and "--ephemeral" in args)
    check(args[args.index("--sandbox") + 1] == "read-only" and "--ignore-user-config" in args)
    for feature in ("apps", "plugins", "hooks", "shell_tool", "unified_exec", "memories"):
        check(args[args.index(feature) - 1] == "--disable")
    check(Path(".git").is_dir() and not Path("owner.txt").exists())
    source = Path(__file__).resolve().parent / "fixture"
    plan = json.loads((source / "plan.json").read_text())
    data = json.loads(sys.stdin.read().splitlines()[-1])
    brief = data["brief"]
    step = brief["step"] - 1
    check(0 <= step < len(plan["steps"]) and brief["goal"] == plan["goal"])
    check(brief["task"] == plan["steps"][step]["task"])
    check(brief["files"] == plan["steps"][step]["files"])
    changes = [s["change"] for s in plan["steps"][:step + 1] if "change" in s]
    check(brief["revision"] == 1 + len(changes) and brief["changes"] == changes)
    previous = {name: (source / name).read_text() for s in plan["steps"][:step]
                for name in s["files"]}
    check(data["previous"] == previous and len(data["history"]) == step)
    check(all(row["tests"] > 0 for row in data["history"]))
    shape = json.loads(Path(args[args.index("--output-schema") + 1]).read_text())
    check(shape["properties"]["files"]["required"] == brief["files"])
    answer = dict(ticket=data["ticket"], summary="Offline fixture",
                  files={name: (source / name).read_text() for name in brief["files"]})
    print(json.dumps(dict(type="thread.started", thread_id=str(uuid4()))))
    print(json.dumps(dict(type="turn.started")))
    print(json.dumps(dict(type="item.completed", item=dict(
        type="agent_message", text=json.dumps(answer), phase="final_answer"))))
    print(json.dumps(dict(type="turn.completed")))


if __name__ == "__main__":
    main()
