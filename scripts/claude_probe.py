"""Opt-in interactive Claude Code lab with temporary configuration and a filtered callback."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from threadbaton.claude import bind, callback, root_key, settings
from threadbaton.monitor import process


def run(tmp):
    cwd, home, db = tmp / "work", tmp / "home", tmp / "state.db"
    cwd.mkdir(mode=0o700)
    home.mkdir(mode=0o700)
    session = str(uuid.uuid4())
    bind(db, session)
    config = tmp / "settings.json"
    config.write_text(json.dumps(settings(db)))
    env = dict(
        os.environ,
        CLAUDE_CONFIG_DIR=str(home),
        DISABLE_AUTOUPDATER="1",
        CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1",
    )
    args = [
        "claude",
        "--settings",
        str(config),
        "--setting-sources",
        "",
        "--strict-mcp-config",
        "--tools",
        "",
        "--session-id",
        session,
        "--permission-mode",
        "dontAsk",
    ]
    subprocess.run(args, env=env, cwd=cwd, check=True)
    data = db.with_suffix(".jsonl")
    events = (
        [json.loads(line) for line in data.read_text().splitlines()]
        if data.exists()
        else []
    )
    if events:
        start = events[0]["ms"]
        for e in events:
            e["ms"] -= start
    state = process(
        db,
        {
            "workspace": "lab",
            "task": "claude",
            "root": root_key(session),
            "kind": "status",
        },
    )
    return {
        "version": subprocess.check_output(
            ["claude", "--version"], env=env, cwd=cwd, text=True
        ).strip(),
        "timeline": events,
        "local_count": state["count"],
        "percentage_enabled": False,
    }


def main():
    if len(sys.argv) == 3 and sys.argv[1] in ("status", "hook"):
        callback(Path(sys.argv[2]), sys.argv[1])
        return
    parser = argparse.ArgumentParser(
        description="Start an isolated interactive Claude Code test"
    )
    parser.add_argument("--live", action="store_true", required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if args.report.exists():
        parser.error("choose a new report file")
    with tempfile.TemporaryDirectory(prefix="threadbaton-claude-") as path:
        report = run(Path(path).resolve())
    report["removed"] = not Path(path).exists()
    with args.report.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
