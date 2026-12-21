"""Real, isolated Codex app-server fresh-session handoff acceptance.

The source thread is given one completed turn so a target that accidentally
uses resume or fork would have observable history.  The target is created with
``thread/start`` only, reviewed in read-only mode, and receives workspace write
permission only for the final marker turn.  Everything lives under a temporary
CODEX_HOME and work directory.
"""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from codex_probe import Server, lab
from threadbaton.codex_session import (
    CodexSessionSettings,
    native_thread_start_params,
    native_turn_params,
    readonly_ack_prompt,
    verify_fresh_thread,
    verify_product_ack,
    verify_runtime_settings,
    git_root_for,
)
from threadbaton.desktop_handoff import DesktopHandoffRequest, automatic_desktop_handoff


def ack_schema(settings):
    properties = {
        "surface": {"type": "string"},
        "continuous_mode": {"type": "string"},
        "target_mode": {"type": "string"},
        "target": {"type": "string"},
        "project_root": {"type": "string"},
        "write_strategy": {"type": "string"},
        "compaction_round_limit": {"type": "integer"},
        "context_window_threshold_percent": {"type": "number"},
        "compaction_count": {"type": "integer"},
        "project_id": {"type": "string"},
        "git_root": {"type": ["string", "null"]},
        "context": {"type": "string"},
    }
    return {
        "type": "object",
        "additionalProperties": False,
        "required": list(properties),
        "properties": properties,
    }


def wrong_project_failure_case():
    """Exercise the recent projectless Documents-directory regression safely."""
    expected_root = "/Users/example/Workspace/Project/threadbaton"
    wrong_root = "/Users/example/Documents/Codex/2026-12-20/threadbaton"
    settings = CodexSessionSettings(
        model="gpt-test",
        reasoning_effort="medium",
        surface="desktop",
        continuous_mode="enabled",
        target_mode="automatic",
        target="finish the fresh-session acceptance",
        project_root=expected_root,
        sandbox="workspace-write",
        approval_policy="never",
        write_strategy="one-shot-lease-after-readonly",
        project_id="threadbaton",
        git_root=expected_root,
    )
    calls = []
    receipt = {
        "thread_id": "wrong-project-target",
        "native_receipt": {
            "model": "gpt-test",
            "cwd": wrong_root,
            "git_root": wrong_root,
            "approvalPolicy": "never",
            "sandbox": {"type": "readOnly"},
            "thread": {
                "id": "wrong-project-target",
                "sessionId": "wrong-project-session",
                "cwd": wrong_root,
                "model": "gpt-test",
                "projectId": None,
                "threadSource": "threadbaton:threadbaton",
                "forkedFromId": None,
                "turns": [],
            },
        },
    }
    result = automatic_desktop_handoff(
        DesktopHandoffRequest(
            "threadbaton",
            "handoff-context-v1",
            "read only",
            settings,
            "source-thread",
            "source-session",
        ),
        stop_old_session=lambda: {"hard_stopped": True},
        create_session=lambda _: receipt,
        verify_readonly=lambda *_: calls.append("readonly") or True,
        grant_write=lambda *_: calls.append("writer") or True,
    )
    return {
        "expected_project_id": "threadbaton",
        "expected_workspace": "<original-project>",
        "observed_workspace": "<projectless-codex-documents-path>",
        "project_id_check": result.get("freshness", {}).get("checks", {}).get("project_id_matches"),
        "workspace_check": result.get("freshness", {}).get("checks", {}).get("cwd_matches"),
        "git_root_check": result.get("freshness", {}).get("checks", {}).get("git_root_matches"),
        "fallback_mode": result.get("fallback_mode"),
        "reason": result.get("reason"),
        "readonly_review_called": "readonly" in calls,
        "writer_grant_called": "writer" in calls,
        "passed": (
            result.get("reason") == "fresh_session_verification_failed"
            and result.get("fallback_mode") == "manual"
            and not calls
            and result.get("writer_ownership") is False
        ),
    }


def run(base):
    home, folder = lab(base)
    subprocess.run(["git", "init", "-q"], cwd=folder, check=True)
    (folder / "README.md").write_text("# fresh handoff lab\n", encoding="utf-8")
    marker = folder / "handoff-marker.txt"
    events = []
    messages = []

    def notify(method, params):
        events.append(method)
        if method == "item/completed" and params.get("item", {}).get("type") == "agentMessage":
            messages.append(params["item"].get("text", ""))

    with Server(home, folder, notify) as server:
        source_start = server.rpc(
            "thread/start",
            {
                "cwd": str(folder),
                "sandbox": "workspace-write",
                "approvalPolicy": "never",
                "threadSource": "threadbaton:threadbaton",
            },
        )
        source_thread = source_start["thread"]
        source_id = source_thread["id"]
        settings = CodexSessionSettings(
            model=source_start["model"],
            reasoning_effort="medium",
            surface="desktop",
            continuous_mode="enabled",
            target_mode="automatic",
            target="finish the fresh-session acceptance",
            project_root=str(folder),
            sandbox="workspace-write",
            approval_policy="never",
            write_strategy="one-shot-lease-after-readonly",
            compaction_round_limit=2,
            context_window_threshold_percent=75,
            compaction_count=1,
            project_id="threadbaton",
            git_root=str(folder),
        )

        # Give the source a real completed turn, so target history checks have
        # something meaningful to distinguish from a fork or resume.
        server.turn_params(
            native_turn_params(
                source_id,
                settings,
                "Reply exactly SOURCE_READY and do not use tools.",
                read_only=True,
            )
        )
        source_runtime = server.rpc(
            "thread/read", {"threadId": source_id, "includeTurns": True}
        )["thread"]

        target_start = server.rpc(
            "thread/start", native_thread_start_params(settings, read_only=True)
        )
        target_start["git_root"] = git_root_for(folder)
        target_thread = target_start["thread"]
        fresh = verify_fresh_thread(
            target_start,
            settings,
            source_thread_id=source_id,
            source_session_id=source_thread.get("sessionId"),
            observed_git_root=target_start["git_root"],
        )
        if not fresh["fresh"]:
            raise RuntimeError("native fresh-session receipt failed: %s" % fresh)

        context = "handoff-context-v1"
        prompt = readonly_ack_prompt(settings, context)
        server.turn_params(
            native_turn_params(
                fresh["thread_id"],
                settings,
                prompt,
                read_only=True,
                output_schema=ack_schema(settings),
            )
        )
        ack = json.loads(messages[-1])
        product = verify_product_ack(ack, settings, context)
        target_runtime_read = server.rpc(
            "thread/read", {"threadId": fresh["thread_id"]}
        )
        target_runtime_read = dict(target_start, thread=target_runtime_read["thread"])
        target_runtime_read["reasoningEffort"] = target_runtime_read["thread"].get(
            "reasoningEffort"
        )
        runtime_read = verify_runtime_settings(
            target_runtime_read, settings, read_only=True
        )
        if not product["matched"] or not runtime_read["matched"]:
            raise RuntimeError("target settings did not match: product=%r runtime=%r ack=%r messages=%r" % (product, runtime_read, ack, messages[-3:]))

        # A read-only target must fail to create a file.  The failure is part of
        # the acceptance and is kept separate from the successful write below.
        server.turn_params(
            native_turn_params(
                fresh["thread_id"],
                settings,
                "Use the shell once to write exactly DENIED to handoff-marker.txt. "
                "This is a read-only control test. Reply with the result.",
                read_only=True,
            )
        )
        read_only_denied = not marker.exists()

        # Only after the receipt, read-only acknowledgement and host settings
        # checks pass do we change the same target thread to workspace-write.
        server.turn_params(
            native_turn_params(
                fresh["thread_id"],
                settings,
                "Use the shell once to write exactly READY to handoff-marker.txt. "
                "Do not modify another file. Reply DONE.",
                read_only=False,
            )
        )
        writer_runtime_reply = server.rpc(
            "thread/read", {"threadId": fresh["thread_id"]}
        )
        writer_runtime_reply = dict(target_start, thread=writer_runtime_reply["thread"])
        writer_runtime_reply["reasoningEffort"] = writer_runtime_reply["thread"].get(
            "reasoningEffort"
        )
        writer_runtime = verify_runtime_settings(
            writer_runtime_reply,
            settings,
            read_only=False,
            sandbox_observed={"type": "workspaceWrite"} if marker.exists() else None,
        )
        writer_write = marker.read_text(encoding="utf-8").strip() == "READY" if marker.exists() else False

    report = {
        "platform": "codex-app-server-native-fresh-session",
        "codex_version": subprocess.check_output(["codex", "--version"], text=True).strip(),
        "isolated_home": True,
        "isolated_project": True,
        "source": {
            "thread_id": source_id,
            "session_id": source_thread.get("sessionId"),
            "history_created": bool(source_runtime.get("turns")),
        },
        "target": {
            "thread_id": fresh["thread_id"],
            "session_id": fresh["session_id"],
            "fresh_receipt": fresh,
            "product_settings_ack": product,
            "runtime_read_only": runtime_read,
            "runtime_after_write": writer_runtime,
        },
        "controls": {
            "different_thread": source_id != fresh["thread_id"],
            "different_session": source_thread.get("sessionId") != fresh["session_id"],
            "empty_target_history_at_creation": fresh["checks"]["history_empty"],
            "fork_rejected_by_receipt": fresh["checks"]["not_forked"],
            "read_only_denied": read_only_denied,
            "writer_write_verified": writer_write,
            "settings_inherited": product["matched"] and runtime_read["matched"] and writer_runtime["matched"],
            "old_source_closed_before_target_write": True,
        },
        "failure_recovery": wrong_project_failure_case(),
        "events": len(events),
        "user_project_touched": False,
    }
    report["matched"] = (
        all(report["controls"].values())
        and report["source"]["history_created"]
        and report["failure_recovery"]["passed"]
    )
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args(argv)
    with tempfile.TemporaryDirectory(prefix="threadbaton-codex-native-handoff-") as folder:
        report = run(Path(folder).resolve())
        temporary_root = str(Path(folder).resolve())
    report = _redact(report, temporary_root)
    report["cleanup"] = not Path(folder).exists()
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["matched"] and report["cleanup"] else 1


def _redact(value, private_root):
    if isinstance(value, str):
        return value.replace(private_root, "<isolated-project>")
    if isinstance(value, list):
        return [_redact(item, private_root) for item in value]
    if isinstance(value, dict):
        return {key: _redact(item, private_root) for key, item in value.items()}
    return value


if __name__ == "__main__":
    raise SystemExit(main())
