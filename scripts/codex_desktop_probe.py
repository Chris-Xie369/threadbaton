"""Record the Codex Desktop automatic-handoff boundary without touching a project."""

import argparse
import json
import shutil
import subprocess
from datetime import date
from pathlib import Path


def codex_version():
    if shutil.which("codex") is None:
        return None
    try:
        return subprocess.check_output(
            ["codex", "--version"], text=True, stderr=subprocess.STDOUT, timeout=10
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return None


def probe():
    return {
        "date": str(date.today()),
        "platform": "codex-desktop",
        "codex_cli_version": codex_version(),
        "event_observation": "diagnostic_only",
        "old_session_stop": False,
        "clean_desktop_session_creation": False,
        "readonly_review_control": False,
        "write_lease_control": False,
        "automatic_handoff": "blocked",
        "fallback_mode": "manual",
        "reason": "desktop_host_control_unverified",
        "project_touched": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Probe Codex Desktop handoff capability")
    parser.add_argument("--live", action="store_true", required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.report.exists():
        parser.error("choose a new report file")
    report = probe()
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
