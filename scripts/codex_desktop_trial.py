"""Run the four Codex Desktop app-server MVP paths in a disposable project."""

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from codex_appserver_lifecycle_probe import run as lifecycle_run
from threadbaton.mvp import status
from threadbaton.profile import Profile, save


def compact_lifecycle(report):
    return {
        "matched": report["matched"],
        "read_only_denied": report["write_control"]["read_only_denied"],
        "workspace_write_allowed": report["write_control"]["workspace_write_allowed"],
        "turn_interrupt_verified": report["turn_interrupt"]["verified"],
        "thread_resume_verified": report["thread_resume"]["verified"],
        "resume_downgraded_to_read_only": report["thread_resume"][
            "sandbox_downgraded_to_read_only"
        ],
        "desktop_bridge_verified": report["desktop_bridge"]["verified"],
        "attached_existing_desktop_app": report["desktop_bridge"][
            "attached_existing_desktop_app"
        ],
    }


def run():
    with tempfile.TemporaryDirectory(prefix="threadbaton-codex-desktop-trial-") as folder:
        root = Path(folder)
        (root / "README.md").write_text("# disposable Codex desktop trial\n", encoding="utf-8")
        (root / "src").mkdir()
        (root / "src" / "app.py").write_text("print('trial')\n", encoding="utf-8")

        enabled = Profile("codex", "desktop", "automatic", False, "app-server")
        save(root, enabled)
        enabled_status = status(root)

        success = compact_lifecycle(lifecycle_run(desktop_bridge=True))

        failed_status = status(root, executable="threadbaton-codex-does-not-exist")

        save(root, Profile("codex", "desktop", "manual", False, "app-server"))
        manual_status = status(root)

        report = {
            "platform": "codex-desktop-app-server-mvp",
            "isolated_project": True,
            "project_shape": ["README.md", "src/app.py", ".threadbaton.json"],
            "paths": {
                "configuration_enabled": {
                    "configured_mode": enabled_status["configured_mode"],
                    "effective_mode": enabled_status["effective_mode"],
                    "desktop_bridge": enabled_status["desktop_bridge"],
                    "availability": enabled_status["availability"],
                    "passed": enabled_status["effective_mode"] == "automatic"
                    and enabled_status["desktop_bridge"] == "app-server",
                },
                "automatic_handoff_success": {
                    **success,
                    "passed": success["matched"]
                    and success["desktop_bridge_verified"]
                    and not success["attached_existing_desktop_app"],
                },
                "automatic_failure_fallback": {
                    "effective_mode": failed_status["effective_mode"],
                    "reason": failed_status["reason"],
                    "missing": failed_status["desktop_capabilities"]["missing"],
                    "passed": failed_status["effective_mode"] == "manual"
                    and failed_status["reason"] == "desktop_bridge_unavailable",
                },
                "user_switched_to_manual": {
                    "configured_mode": manual_status["configured_mode"],
                    "effective_mode": manual_status["effective_mode"],
                    "reason": manual_status["reason"],
                    "passed": manual_status["configured_mode"] == "manual"
                    and manual_status["effective_mode"] == "manual",
                },
            },
            "user_project_touched": False,
        }
        report["matched"] = all(path["passed"] for path in report["paths"].values())
        return report


def main(argv=None):
    parser = argparse.ArgumentParser(description="Trial Codex Desktop app-server MVP paths")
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
