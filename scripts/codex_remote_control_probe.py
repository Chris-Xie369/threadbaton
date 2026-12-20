"""Probe the public Codex Remote Control lifecycle without retaining pairing secrets."""

import argparse
import json
import subprocess
from pathlib import Path


def command(args, timeout=30):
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
        return None, str(exc)
    return completed.returncode, completed.stdout


def parse_pair(output):
    try:
        data = json.loads(output)
    except (TypeError, ValueError):
        return {"available": False, "reason": "pair_response_not_json"}
    return {
        "available": bool(data.get("pairingCode") and data.get("environmentId")),
        "environment_id_present": bool(data.get("environmentId")),
        "expires_at_present": bool(data.get("expiresAt")),
    }


def safe_identity(output, returncode):
    if returncode != 0:
        return None
    try:
        data = json.loads(output)
    except (TypeError, ValueError):
        return None
    return {
        key: data.get(key)
        for key in ("status", "backend", "managedCodexVersion", "cliVersion", "appServerVersion")
    }


def run():
    start_rc, start_output = command(["codex", "remote-control", "start", "--json"])
    try:
        daemon_rc, daemon_output = command(["codex", "app-server", "daemon", "version"])
        pair_rc, pair_output = command(["codex", "remote-control", "pair", "--json"])
        pair = parse_pair(pair_output)
        return {
            "platform": "codex-remote-control",
            "start": {
                "returncode": start_rc,
                "connection_error": "connection is errored" in (start_output or ""),
            },
            "daemon": {
                "returncode": daemon_rc,
                "identity": safe_identity(daemon_output, daemon_rc),
            },
            "pair": {"returncode": pair_rc, **pair},
            "existing_desktop_session": {
                "target_discovery": False,
                "attach_control": False,
                "writer_ownership_transfer": False,
                "automatic_handoff": "blocked",
                "fallback_mode": "manual",
            },
            "pairing_secret_retained": False,
            "user_project_touched": False,
        }
    finally:
        command(["codex", "remote-control", "stop", "--json"])


def main(argv=None):
    parser = argparse.ArgumentParser(description="Probe Codex Remote Control public lifecycle")
    parser.add_argument("--live", action="store_true", required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args(argv)
    report = run()
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["pair"]["available"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
