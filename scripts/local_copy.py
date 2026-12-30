"""Make an offline local trial copy from a fixed manifest, never traversing user data."""

import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "LICENSE",
    "skills/threadbaton/SKILL.md",
    "skills/threadbaton/scripts/commands.py",
    "skills/threadbaton/agents/openai.yaml",
    "templates/HANDOFF.template.md",
    "templates/RESUME.md",
    "templates/RULES.md",
    "examples/ch02.jsonl",
    "threadbaton/__init__.py",
    "threadbaton/__main__.py",
    "threadbaton/monitor.py",
    "threadbaton/store.py",
    "threadbaton/next_session.py",
    "threadbaton/worktree.py",
    "threadbaton/desktop_observer.py",
    "threadbaton/coordination.py",
    "threadbaton/cli_relay.py",
    "threadbaton/coordinator.py",
    "threadbaton/handoff_files.py",
    "skills/threadbaton/scripts/desktop.js",
    "threadbaton/relay.py",
    "scripts/drill.py",
    "scripts/exercise.py",
    "scripts/simulation.py",
    "scripts/relay_demo.py",
    "scripts/fixture/HANDOFF.md",
    "scripts/fixture/checks.py",
    "scripts/fixture/edges.py.txt",
    "scripts/fixture/export_d1.py",
    "scripts/fixture/export_d2.py",
    "scripts/fixture/requirements.md",
)


def install(target, root=ROOT):
    sources = {name: name for name in FILES}
    sources["README.md"] = "docs/LOCAL.md"
    for name in sources.values():
        source = root / name
        if source.resolve() != source or not source.is_file():
            raise ValueError("Missing or indirect source in local manifest")
    target.mkdir(mode=0o700)
    try:
        for name, src in sources.items():
            dest = target / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            if name == "README.md":
                dest.write_text(
                    (root / src).read_text(encoding="utf-8").replace("](../", "]("),
                    encoding="utf-8",
                )
            else:
                shutil.copyfile(root / src, dest)
    except BaseException:
        shutil.rmtree(target)
        raise
    return len(sources)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create a new offline lab copy")
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    print("已复制文件数", install(args.destination))
