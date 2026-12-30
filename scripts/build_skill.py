"""Build a reproducible macOS Skill package from explicitly named resources."""

from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
NAME = "ThreadBaton-" + VERSION + "-macOS"


def build(dest):
    with ZipFile(dest, "w") as z:
        for name in (
            "LICENSE",
            "安装.command",
            "卸载.command",
            "先读我.txt",
            "threadbaton/SKILL.md",
            "threadbaton/scripts/commands.py",
            "threadbaton/scripts/store.py",
            "threadbaton/scripts/desktop_observer.py",
            "threadbaton/scripts/coordination.py",
            "threadbaton/scripts/cli_relay.py",
            "threadbaton/scripts/coordinator.py",
            "threadbaton/scripts/handoff_files.py",
            "threadbaton/scripts/desktop.js",
            "threadbaton/scripts/next_session.py",
            "threadbaton/scripts/worktree.py",
            "threadbaton/agents/openai.yaml",
        ):
            folder = "skills" if name.startswith("threadbaton/") else "packaging/macos"
            src = ROOT / name if name == "LICENSE" else ROOT / folder / name
            if name.startswith("threadbaton/scripts/") and Path(name).name not in ("commands.py", "desktop.js"):
                src = ROOT / "threadbaton" / Path(name).name
            if src.resolve() != src:
                raise ValueError("unexpected link")
            info = ZipInfo(NAME + "/" + name)
            info.create_system = 3
            info.external_attr = (
                0o100755 if name.endswith(".command") else 0o100644
            ) << 16
            z.writestr(info, src.read_bytes(), compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    dest = ROOT / "dist" / (NAME + ".zip")
    dest.parent.mkdir(exist_ok=True)
    build(dest)
    print(dest.name)
