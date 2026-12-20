"""ThreadBaton · CH-01 隔离演练"""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from exercise import compare, prepare, prompt, read, snapshot
from simulation import simulate


def review(folder, *, seal=False, resumed=False):
    if folder.name != "round" or folder.is_symlink():
        raise ValueError("请使用 prepare 生成的 round 目录")
    before = json.loads(read(folder.parent / "before.json"))
    current = snapshot(folder, "head" in before)
    record = folder / "HANDOFF.md"
    sealed = folder.parent / "sealed.json"
    if seal:
        if not read(record).strip():
            raise ValueError("交接记录为空")
        before["files"][record.name] = current["files"][record.name]
        compare(before, current)
        # Never replace the starting snapshot or reseal after B has begun.
        with sealed.open("x", encoding="utf-8") as output:
            json.dump(current, output, indent=2)
        print("已固定 A 的交接记录，原始清单保留")
        return
    if sealed.exists():
        before["files"][record.name] = json.loads(read(sealed))["files"][record.name]
    changed = compare(before, current, resumed)
    print("快照核对通过，变化文件", changed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("prepare", help="创建新的临时演练目录")
    create.add_argument("--no-git", action="store_true")
    check = sub.add_parser("verify", help="对照准备时的快照，不执行项目代码")
    check.add_argument("folder", type=Path, help="prepare 打印的 round 目录")
    check.add_argument("--resumed", action="store_true", help="预期仅导出和测试两个文件有修改")
    seal = sub.add_parser("seal", help="仅在独立 A 整理完毕、B 尚未开始时固定交接记录")
    seal.add_argument("folder", type=Path, help="prepare 打印的 round 目录")
    sub.add_parser("simulate", help="独立临时目录内回放 01-A 至 F")
    args = parser.parse_args()
    if args.command == "prepare":
        folder = prepare(Path(tempfile.mkdtemp(prefix="threadbaton-")), not args.no_git)
        print(prompt(folder))
    elif args.command == "seal":
        review(args.folder, seal=True)
    elif args.command == "verify":
        review(args.folder, resumed=args.resumed)
    else:
        print(json.dumps(simulate(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"演练停止，{error}") from error
