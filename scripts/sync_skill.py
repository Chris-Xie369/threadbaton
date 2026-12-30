"""Check the GitHub skill against the ZIP build, or refresh its generated modules."""
import argparse
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

if __package__:
    from .build_skill import NAME, ROOT, build
else:
    from build_skill import NAME, ROOT, build


def check_skill(archive, directory):
    """A source checkout can hide missing imports. Compare the standalone payload."""
    prefix = NAME + "/threadbaton/"
    with ZipFile(archive) as z:
        expected = {n[len(prefix):]: z.read(n) for n in z.namelist() if n.startswith(prefix)}
    actual = {}
    for path in directory.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Unexpected link: {path}")
        if path.is_file() and "__pycache__" not in path.parts and path.name != ".DS_Store":
            actual[path.relative_to(directory).as_posix()] = path.read_bytes()
    diff = sorted(k for k in expected.keys() | actual.keys() if expected.get(k) != actual.get(k))
    if not expected or diff:
        raise ValueError(f"GitHub skill differs from ZIP: {diff}. Run scripts/sync_skill.py --write")
    return len(expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Refresh only bundled Python modules")
    args = parser.parse_args()
    directory = ROOT / "skills/threadbaton"
    archive = BytesIO()
    build(archive)
    if args.write:
        with ZipFile(archive) as z:
            prefix = NAME + "/threadbaton/scripts/"
            for name in z.namelist():
                if not name.startswith(prefix) or not name.endswith(".py"):
                    continue
                filename = Path(name).name
                if filename == "commands.py":
                    continue
                target = directory / "scripts" / filename
                if target.resolve() != target or target.is_symlink():
                    raise ValueError(f"Unexpected link: {target}")
                data = z.read(name)
                if not target.exists() or target.read_bytes() != data:
                    target.write_bytes(data)
                    print("Updated", filename)
    print(check_skill(archive, directory), "skill files match the ZIP build")


if __name__ == "__main__":
    main()
