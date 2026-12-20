"""Repeatable offline CH-05 privacy, setup and removal drill."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from local_copy import ROOT, install

sys.path.insert(0, str(ROOT))
from threadbaton import claude
from threadbaton.codex import CodexObserver


def check_local(root):
    marker = "FAKE-PRIVATE-ONLY-90537"
    home = root / marker
    home.mkdir()
    config = home / "config.toml"
    config.write_text(marker)
    env = dict(
        PATH=os.environ["PATH"],
        HOME=str(home),
        TMPDIR=str(root),
        PYTHONDONTWRITEBYTECODE="1",
    )
    dest = root / "trial"
    results = {"files": install(dest)}

    def run(*args, data=None):
        proc = subprocess.run(
            [sys.executable, "-B", *args],
            input=data,
            text=True,
            capture_output=True,
            cwd=dest,
            env=env,
            check=True,
        )
        if (
            marker in proc.stderr + proc.stdout
            or str(root) in proc.stderr + proc.stdout
        ):
            raise ValueError("private marker or path in console output")
        return proc.stdout

    run("scripts/drill.py", "simulate")
    timeline = run("-m", "threadbaton", "replay", "examples/ch02.jsonl")
    sim = run("scripts/relay_demo.py")
    for name, output in [("ch02.jsonl", timeline), ("ch04-sim.json", sim)]:
        if output != (ROOT / "docs/evidence" / name).read_text():
            raise ValueError("replay mismatch")
    results["replay_rows"] = len(timeline.splitlines())
    db = root / "monitor.db"
    run("-m", "threadbaton", "init", "--db", str(db))
    payload = dict(
        workspace="demo",
        root="root",
        task="task",
        kind="start",
        raw=marker,
        cwd=str(home),
    )
    run("-m", "threadbaton", "record", "--db", str(db), data=json.dumps(payload))
    observer = CodexObserver(db, "demo", "codex", marker, fresh=True)
    events = [
        observer.notify("turn/started", dict(threadId=marker, turn={"id": marker}))
    ]
    for action in ("started", "completed"):
        events.append(
            observer.notify(
                "item/" + action,
                dict(
                    threadId=marker,
                    turnId=marker,
                    item=dict(type="contextCompaction", id=marker, summary=marker),
                ),
            )
        )
    cc = root / "claude.db"
    claude.bind(cc, marker)
    for action in ("PreCompact", "PostCompact"):
        events.append(
            claude.observe(
                cc,
                dict(
                    session_id=marker,
                    hook_event_name=action,
                    summary=marker,
                    trigger="manual",
                ),
                "hook",
            )
        )
    contents = [json.dumps(events).encode(), db.read_bytes(), cc.read_bytes()]
    contents.extend(p.read_bytes() for p in dest.rglob("*") if p.is_file())
    if any(
        needle.encode() in item
        for item in contents
        for needle in (marker, str(root), "/Users/", "/private/var/folders/")
    ):
        raise ValueError("private content in state or trial copy")
    results["marker_absent"] = True
    shutil.rmtree(dest)
    if (
        dest.exists()
        or list(home.iterdir()) != [config]
        or config.read_text() != marker
    ):
        raise ValueError("unexpected changes outside installation")
    results.update(removed=True, home_unchanged=True)
    return results


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(check_local(Path(tmp).resolve()), indent=2))
