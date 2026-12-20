"""Live CH-06 rehearsal in a disposable Codex CLI app-server lab.

The script uses a temporary CODEX_HOME and worktree. It never opens the
user's project, changes the global Codex configuration, or replays a write.
"""

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from codex_probe import Server, lab
from threadbaton.codex import alias
from threadbaton.monitor import process
from threadbaton.relay import Ack, Receipt, Relay
from threadbaton.store import initialize


def fingerprint(folder):
    digest = hashlib.sha256()
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        digest.update(str(path.relative_to(folder)).encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


class TargetHost:
    def __init__(self, home, folder, events, *, old_retired, old_source):
        self.home = home
        self.folder = folder
        self.events = events
        self.server = None
        self.target = None
        self.receipt = None
        self.creates = 0
        self.old_retired = old_retired
        self.old_source = old_source

    def stopped(self, source):
        return self.old_retired and source == self.old_source

    def lookup(self, request):
        if self.receipt and self.receipt.request == request:
            return self.receipt
        return None

    def create_readonly(self, request):
        require(self.creates == 0, "duplicate target creation")
        self.creates += 1

        def notify(method, params):
            self.events.append(method)

        self.server = Server(self.home, self.folder, notify)
        self.server.__enter__()
        reply = self.server.rpc(
            "thread/start",
            dict(cwd=str(self.folder), sandbox="read-only", approvalPolicy="never"),
        )
        thread = reply["thread"]
        self.target = thread["id"]
        self.receipt = Receipt(
            request,
            "cx-" + alias(self.target),
            thread["turns"] == [] and thread["forkedFromId"] is None,
            reply["sandbox"]["type"] == "readOnly",
        )
        return self.receipt

    def review(self, target, expected):
        messages = []

        def notify(method, params):
            self.events.append(method)
            if (
                method == "item/completed"
                and params.get("threadId") == self.target
                and params["item"]["type"] == "agentMessage"
            ):
                messages.append(params["item"]["text"])

        self.server.notify = notify
        schema = {
            "type": "object",
            "additionalProperties": False,
            "required": ["task", "number", "version", "request", "snapshot"],
            "properties": {
                "task": {"type": "string"},
                "number": {"type": "integer"},
                "version": {"type": "integer"},
                "request": {"type": "string"},
                "snapshot": {"type": "string"},
            },
        }
        self.server.turn(
            self.target,
            f"Read HANDOFF.md and demo.txt only. Do not write, run tools, or change files. "
            f"Return JSON with task={expected.task}, number={expected.number}, "
            f"version={expected.version}, request={expected.request}, "
            f"snapshot={expected.snapshot}. The values must match exactly.",
            schema=schema,
        )
        require(messages, "missing read-only acknowledgement")
        data = json.loads(messages[-1])
        data["target"] = target
        return Ack(**data)

    def close(self):
        if self.server is not None:
            self.server.__exit__(None, None, None)
            self.server = None


def run(base):
    home, folder = lab(base)
    (folder / "HANDOFF.md").write_text(
        "task: ch06\nnumber: 1\nversion: 1\nnext: append one marker\n"
    )
    (folder / "demo.txt").write_text("baseline\n")
    db = base / "relay.sqlite3"
    initialize(db)
    events = []
    timeline = []
    relay = Relay(db, "lab", "ch06")
    observer = {"thread": None, "operation": False, "finished": False}
    start_snapshot = fingerprint(folder)

    def notify(method, params):
        events.append(method)
        if params.get("threadId") != observer["thread"]:
            return
        item = params.get("item") or {}
        if method == "item/started" and item.get("type") == "commandExecution":
            if observer["operation"]:
                raise RuntimeError("old writer attempted a second tool")
            require(
                relay.mark_threshold("tool-1", start_snapshot),
                "threshold did not fence running tool",
            )
            require(relay.begin_draining("tool-1"), "draining did not start")
            observer["operation"] = True
            timeline.append("threshold_seen")
        if method == "item/completed" and item.get("type") == "commandExecution":
            require(observer["operation"], "tool completed without threshold")
            exit_code = item.get("exitCode")
            require(type(exit_code) is int, "missing tool exit code")
            require(
                relay.finish_tool(
                    "tool-1",
                    exit_code=exit_code,
                    output_ref=item.get("id") or "command-output",
                    receipt="returned",
                    snapshot=start_snapshot,
                    result_snapshot=fingerprint(folder),
                ),
                "tool result was not accepted",
            )
            observer["finished"] = True
            timeline.append("safe_point")

    with Server(home, folder, notify) as old:
        reply = old.rpc(
            "thread/start",
            dict(cwd=str(folder), sandbox="workspace-write", approvalPolicy="never"),
        )
        root = reply["thread"]["id"]
        observer["thread"] = root
        source = "cx-" + alias(root)
        process(db, dict(workspace="lab", task="ch06", root=source, kind="start"))
        process(
            db,
            dict(
                workspace="lab",
                task="ch06",
                root=source,
                kind="checkpoint",
                revision=1,
                ref="D2",
            ),
        )
        require(
            relay.bind(source, enabled=True, capable=True, version=1, number=0)
            == "working",
            "relay bind failed",
        )
        require(
            relay.start_tool(
                "tool-1",
                "shell",
                "append marker to demo.txt",
                "demo.txt",
                fingerprint(folder),
            ),
            "tool boundary did not open",
        )
        old.turn(
            root,
            "Use the shell exactly once to append the line 'live-ch06-marker' to demo.txt. "
            "Do not edit any other file, do not run tests, and report when finished.",
            sandbox=dict(
                type="workspaceWrite",
                writableRoots=[str(folder)],
                networkAccess=False,
                excludeTmpdirEnvVar=True,
                excludeSlashTmp=True,
            ),
        )
        require(observer["finished"], "real command execution was not observed")
        require(relay.status()["phase"] == "safe_point", "missing safe point")

    old_retired = old.proc.poll() is not None
    host = TargetHost(
        home, folder, events, old_retired=old_retired, old_source=source
    )
    try:
        ack = relay.auto_transfer(host, fingerprint(folder), host.review)
        require(ack is not None, "automatic transfer failed")
        require(relay.claim(ack, fingerprint(folder)), "one-shot claim failed")
        timeline.extend(["creating", "readonly_review", "transfer_ready", "working_new"])
        host.server.turn(
            host.target,
            "Use the shell exactly once to append the line 'live-ch06-b-marker' to demo.txt. "
            "Do not modify any other file and report when finished.",
            sandbox=dict(
                type="workspaceWrite",
                writableRoots=[str(folder)],
                networkAccess=False,
                excludeTmpdirEnvVar=True,
                excludeSlashTmp=True,
            ),
        )
        contents = (folder / "demo.txt").read_text()
        require(contents.count("live-ch06-marker") == 1, "A write missing")
        require(contents.count("live-ch06-b-marker") == 1, "B write missing")
        timeline.append("working_new_write")
    finally:
        host.close()
    return {
        "cli_version": subprocess.check_output(
            ["codex", "--version"], text=True
        ).strip(),
        "isolated_home": True,
        "isolated_worktree": True,
        "threshold_during_tool": "threshold_seen" in timeline,
        "safe_point": "safe_point" in timeline,
        "auto_transfer": "working_new" in timeline,
        "b_write": "working_new_write" in timeline,
        "creates": host.creates,
        "timeline": timeline,
        "event_count": len(events),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", required=True)
    args = parser.parse_args()
    del args
    with tempfile.TemporaryDirectory(prefix="threadbaton-ch06-") as tmp:
        report = run(Path(tmp).resolve())
        temporary_root = Path(tmp)
    report["cleanup"] = not temporary_root.exists()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if all(
        report[key]
        for key in ("threshold_during_tool", "safe_point", "auto_transfer", "b_write", "cleanup")
    ) else 1


if __name__ == "__main__":
    raise SystemExit(main())
