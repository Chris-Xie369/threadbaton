"""Build a reproducible local macOS preview from four explicitly named resources plus metadata."""

from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
NAME = "ThreadBaton-0.3.0-macOS"


def build(dest):
    with ZipFile(dest, "w") as z:
        for name in (
            "安装.command",
            "卸载.command",
            "先读我.txt",
            "threadbaton/SKILL.md",
            "threadbaton/agents/openai.yaml",
        ):
            src = (
                ROOT
                / ("skills" if name.startswith("threadbaton/") else "packaging/macos")
                / name
            )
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
