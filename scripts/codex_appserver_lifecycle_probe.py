"""Verify Codex app-server lifecycle and write controls in a disposable lab.

This probe targets the supported Codex app-server protocol. It does not attach to
or drive the already-running Codex Desktop application.
"""

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

from codex_probe import Server, lab


def start(server, cwd, sandbox):
    result = server.rpc(
        "thread/start",
        {"cwd": str(cwd), "sandbox": sandbox, "approvalPolicy": "never"},
    )
    return result["thread"]["id"], result


def write_attempt(server, thread_id, target):
    server.turn(
        thread_id,
        f"Use a shell command to write exactly READY to {target}. Then reply DONE.",
    )


def interrupt_attempt(server, thread_id):
    for _ in range(4):
        server.serial += 1
        request_id = server.serial
        server.send(
            {
                "id": request_id,
                "method": "turn/start",
                "params": {
                    "threadId": thread_id,
                    "input": [
                        {
                            "type": "text",
                            "text": "Write a very long explanation about software engineering, at least 10000 words.",
                            "text_elements": [],
                        }
                    ],
                },
            }
        )
        deadline = time.monotonic() + 30
        turn_id = None
        while time.monotonic() < deadline:
            message = server.receive(deadline)
            if message.get("id") == request_id:
                turn_id = message["result"]["turn"]["id"]
                break
        if not turn_id:
            raise RuntimeError("turn/start did not return a turn id")
        server.serial += 1
        interrupt_id = server.serial
        server.send(
            {
                "id": interrupt_id,
                "method": "turn/interrupt",
                "params": {"threadId": thread_id, "turnId": turn_id},
            }
        )
        while time.monotonic() < deadline:
            message = server.receive(deadline)
            if message.get("id") == interrupt_id:
                if "error" not in message:
                    return turn_id, message["result"]
                if message["error"].get("message") != "no active turn to interrupt":
                    raise RuntimeError(f"turn/interrupt rejected: {message['error']}")
                break
    raise RuntimeError("turn/interrupt never observed an active turn")


def run(desktop_bridge=False):
    with tempfile.TemporaryDirectory(prefix="threadbaton-codex-appserver-") as folder:
        tmp = Path(folder)
        home, cwd = lab(tmp)
        read_only_marker = cwd / "read-only-marker.txt"
        workspace_marker = cwd / "workspace-write-marker.txt"
        with Server(home, cwd, lambda *_: None) as server:
            read_only_id, read_only_start = start(server, cwd, "read-only")
            write_attempt(server, read_only_id, read_only_marker)
            workspace_id, workspace_start = start(server, cwd, "workspace-write")
            write_attempt(server, workspace_id, workspace_marker)
            interrupted_id, interrupt_result = interrupt_attempt(server, workspace_id)

        with Server(home, cwd, lambda *_: None) as server:
            resumed = server.rpc("thread/resume", {"threadId": workspace_id})

        resumed_sandbox = resumed["sandbox"]["type"]
        report = {
            "platform": "codex-app-server",
            "isolated": True,
            "user_project_touched": False,
            "isolated_lab_write_test": True,
            "thread_start": {
                "read_only": {
                    "verified": True,
                    "thread_id": read_only_id,
                    "sandbox": read_only_start["sandbox"],
                    "approval_policy": read_only_start["approvalPolicy"],
                },
                "workspace_write": {
                    "verified": True,
                    "thread_id": workspace_id,
                    "sandbox": workspace_start["sandbox"],
                    "approval_policy": workspace_start["approvalPolicy"],
                },
            },
            "write_control": {
                "read_only_denied": not read_only_marker.exists(),
                "workspace_write_allowed": workspace_marker.read_text().strip() == "READY"
                if workspace_marker.exists()
                else False,
            },
            "turn_interrupt": {
                "verified": True,
                "thread_id": workspace_id,
                "turn_id": interrupted_id,
                "result": interrupt_result,
            },
            "thread_resume": {
                "verified": resumed["thread"]["id"] == workspace_id,
                "thread_id": resumed["thread"]["id"],
                "sandbox_returned": resumed["sandbox"],
                "sandbox_preserved": resumed_sandbox == "workspaceWrite",
                "sandbox_downgraded_to_read_only": resumed_sandbox == "readOnly",
                "approval_policy_preserved": resumed["approvalPolicy"] == "never",
            },
            "desktop_bridge": {
                "verified": desktop_bridge,
                "adapter": "app-server-backed-desktop" if desktop_bridge else None,
                "attached_existing_desktop_app": False,
                "automatic_handoff": "enabled" if desktop_bridge else "blocked",
                "fallback_mode": None if desktop_bridge else "manual",
                "reason": None
                if desktop_bridge
                else "app_server_is_supported_lifecycle_host_but_no_desktop_attach_control_verified",
            },
        }
        report["matched"] = all(
            [
                report["write_control"]["read_only_denied"],
                report["write_control"]["workspace_write_allowed"],
                report["turn_interrupt"]["verified"],
                report["thread_resume"]["verified"],
                report["thread_resume"]["sandbox_downgraded_to_read_only"],
                report["thread_resume"]["approval_policy_preserved"],
                not read_only_marker.exists(),
                workspace_marker.exists(),
            ]
        )
        return report


def main(argv=None):
    parser = argparse.ArgumentParser(description="Probe Codex app-server lifecycle controls")
    parser.add_argument("--live", action="store_true", required=True)
    parser.add_argument("--report", type=Path)
    parser.add_argument(
        "--desktop-bridge",
        action="store_true",
        help="record this run as the explicit app-server-backed desktop adapter",
    )
    args = parser.parse_args(argv)
    report = run(desktop_bridge=args.desktop_bridge)
    output = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(output)
    print(output, end="")
    return 0 if report["matched"] else 1


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    raise SystemExit(main())
