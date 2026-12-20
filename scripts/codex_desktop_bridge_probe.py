"""Evaluate public Codex Desktop bridge surfaces without reading private state."""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.codex_probe import Server, lab
from threadbaton.codex_desktop import remote_control_capability


def command_text(args, timeout=8):
    try:
        completed = subprocess.run(
            args,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return {"returncode": None, "text": str(exc)}
    return {"returncode": completed.returncode, "text": completed.stdout}


def classify_remote_control():
    result = command_text(["codex", "remote-control", "--json"], timeout=12)
    text = result["text"]
    if "already online" in text:
        state = "desktop_remote_control_online_but_client_connection_failed"
    elif result["returncode"] == 0:
        state = "remote_control_command_succeeded"
    elif "connection" in text.lower() or "websocket" in text.lower():
        state = "remote_control_connection_failed"
    else:
        state = "remote_control_unverified"
    return {"state": state, "returncode": result["returncode"]}


def classify_daemon():
    result = command_text(["codex", "app-server", "daemon", "version"])
    text = result["text"]
    if result["returncode"] == 0:
        state = "daemon_reachable"
    elif "No such file" in text or "app-server-control.sock" in text:
        state = "daemon_socket_unavailable"
    else:
        state = "daemon_unverified"
    details = {"state": state, "returncode": result["returncode"]}
    if result["returncode"] == 0:
        try:
            identity = json.loads(text)
            details["identity"] = {
                key: identity.get(key)
                for key in (
                    "status",
                    "backend",
                    "managedCodexVersion",
                    "cliVersion",
                    "appServerVersion",
                )
            }
        except ValueError:
            details["identity"] = None
    return details


def isolated_protocol_probe():
    with tempfile.TemporaryDirectory(prefix="threadbaton-codex-bridge-") as folder:
        tmp = Path(folder)
        home, cwd = lab(tmp)
        with Server(home, cwd, lambda *_: None) as server:
            started = server.rpc(
                "thread/start",
                {
                    "cwd": str(cwd),
                    "sandbox": "read-only",
                    "approvalPolicy": "never",
                    "ephemeral": False,
                },
            )
            thread_id = started["thread"]["id"]
            loaded = server.rpc("thread/loaded/list", {})
            queued = server.rpc(
                "thread/queue/add",
                {
                    "threadId": thread_id,
                    "input": [{"type": "text", "text": "hello", "text_elements": []}],
                    "clientUserMessageId": "threadbaton-bridge-probe",
                    "responsesapiClientMetadata": None,
                },
            )
            queue_after = server.rpc("thread/queue/list", {"threadId": thread_id})
        return {
            "thread_start": True,
            "loaded_list": thread_id in loaded["data"],
            "queue_add": bool(queued.get("queuedSubmission", {}).get("id")),
            "queue_list_response": "data" in queue_after,
        }


def run():
    cli_help = command_text(["codex", "queue", "--help"])
    app_help = command_text(["codex", "app-server", "--help"])
    isolated = isolated_protocol_probe()
    report = {
        "platform": "codex-desktop-public-bridge",
        "codex_version": command_text(["codex", "--version"])["text"].strip(),
        "public_surfaces": {
            "codex_queue_command": cli_help["returncode"] == 0
            and "--thread" in cli_help["text"]
            and "--message" in cli_help["text"],
            "app_server_stdio": app_help["returncode"] == 0
            and "--stdio" in app_help["text"],
            "remote_control": classify_remote_control(),
            "managed_daemon": classify_daemon(),
            "version_gate": remote_control_capability(),
        },
        "isolated_protocol": isolated,
        "existing_desktop_session": {
            "target_discovery": False,
            "attach_control": False,
            "writer_ownership_transfer": False,
            "automatic_handoff": "blocked",
            "fallback_mode": "manual",
            "reason": "public_queue_and_loaded_list_do_not_prove_attachment_to_existing_desktop_owner",
        },
        "private_state_read": False,
        "user_project_touched": False,
    }
    report["matched"] = all(isolated.values()) and report["public_surfaces"][
        "codex_queue_command"
    ]
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description="Probe public Codex Desktop bridge surfaces")
    parser.add_argument("--live", action="store_true", required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args(argv)
    report = run()
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["matched"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
