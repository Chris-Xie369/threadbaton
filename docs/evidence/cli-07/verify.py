"""Verify the published CLI samples offline. Does not invoke Codex or create chats."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

BASE = Path(__file__).resolve().parent


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def run_tests(folder, args):
    proc = subprocess.run([sys.executable, "-IB", *args], cwd=folder, capture_output=True,
                          text=True, timeout=60, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    check(proc.returncode == 0 and proc.stderr.rstrip().endswith("\nOK"), proc.stderr)
    return int(re.search(r"^Ran (\d+) tests? in ", proc.stderr, re.M).group(1))


def verify():
    data = json.loads((BASE / "results.json").read_text())
    package = BASE.parents[2] / "dist" / ("ThreadBaton-" + data["version"] + "-macOS.zip")
    check(digest(package.read_bytes()) == data["zip_sha256"], "candidate package changed")
    check(data["distinct_workers"] == 9, "worker count")
    check(set(data["trials"]) == {"books", "names", "rides"}, "scope")
    for name, result in data["trials"].items():
        folder = BASE / name
        plan = json.loads((folder / "plan.json").read_text())
        normalized = json.dumps(plan, sort_keys=True, separators=(",", ":")).encode()
        check(digest(normalized) == result["plan_hash"], "plan changed")
        check(plan["switch"] == "milestone" and plan["check"] == "syntax", name)
        check([bool(s.get("change")) for s in plan["steps"]] == [False, True, False], name)
        check([s["revision"] for s in result["steps"]] == [1, 2, 2], "revision")
        check(all(result[k] for k in ("tracked_edit_preserved", "untracked_preserved",
                                      "index_unchanged")), "local files")
        seen = set()
        for i, step in enumerate(result["steps"]):
            check(step["step"] == i + 1 and step["exited"] and step["seconds"] > 0, name)
            check(set(step["outputs"]) == set(plan["steps"][i]["files"]), "wrong files")
            for filename, expected in step["outputs"].items():
                path = folder / filename
                check(path.resolve().parent == folder and filename not in seen, filename)
                check(digest(path.read_bytes()) == expected, filename)
                seen.add(filename)
        check(seen == {p.name for p in folder.glob("*.py")}, "extra files")
        n = run_tests(folder, ["-m", "unittest", "discover"])
        check(n == result["tests"], "test count")
        print(name, n)
    check(run_tests(BASE, ["accept.py"]) == 12, "acceptance")
    print("12 independent checks passed")


if __name__ == "__main__":
    verify()
