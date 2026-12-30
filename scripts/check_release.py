"""Offline macOS ZIP checks. Uses reviewed fixtures, never an installed Codex CLI."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from build_skill import NAME, ROOT, build
from sync_skill import check_skill

sys.path.insert(0, str(ROOT))
from threadbaton import coordination  # noqa: E402

SAMPLES = ROOT / "docs/evidence/cli-07"
OLDER = "ThreadBaton-0.5.0-macOS"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def unpack(base, name):
    archive = ROOT / "dist" / (name + ".zip")
    with ZipFile(archive) as z:
        names = z.namelist()
        check(len(names) == len(set(names)) and z.testzip() is None, "bad ZIP")
        check(all(n.startswith(name + "/") and ".." not in Path(n).parts for n in names),
              "archive path")
        if name == NAME:
            check(len(names) == 16 and name + "/threadbaton/scripts/worktree.py" in names,
                  "release manifest")
            check(check_skill(archive, ROOT / 'skills/threadbaton') == 12, 'online skill')
            build(base / "rebuilt.zip")
            check(archive.read_bytes() == (base / "rebuilt.zip").read_bytes(), "rebuild mismatch")
            print(name, sha(archive), len(names), "entries, identical rebuild")
    subprocess.run(["/usr/bin/ditto", "-x", "-k", str(archive), str(base)], check=True)
    location = base / name
    check(all(os.access(location / f, os.X_OK) for f in ("安装.command", "卸载.command")),
          "installer permission")
    return location


def commands(base, project, binary):
    home = base / "isolated-home"
    home.mkdir(exist_ok=True)
    env = {"PATH": str(binary) + ":/usr/bin:/bin:/usr/sbin", "HOME": str(home),
           "CODEX_HOME": str(home / ".codex"), "LANG": "en_US.UTF-8",
           "PYTHONDONTWRITEBYTECODE": "1"}

    def run(*args, ok=True):
        p = subprocess.run(args, cwd=project, capture_output=True, text=True, env=env, timeout=100)
        check((p.returncode == 0) == ok, "unexpected result " + p.stdout[-400:] + p.stderr[-400:])
        return p.stdout
    return run


def upgrade(base, old, package):
    root = base / "升级 检查"
    root.mkdir()
    scripts = root / ".agents/skills/threadbaton/scripts"
    untouched = root / ".agents/skills/other/note"
    untouched.parent.mkdir(parents=True)
    untouched.write_text("preserve")
    run = commands(base, root, base)
    run(old / "安装.command", root)
    config = root / ".threadbaton.json"
    cmd = [sys.executable, "-IB", scripts / "commands.py"]
    check(json.loads(run(*cmd, "check", "--surface", "desktop"))["effective_mode"] == "manual"
          and not config.exists(), "fresh default")
    run(*cmd, "mode", "assisted", "--surface", "desktop")
    run(*cmd, "policy", "set", "--limit", "3", "--threshold", "81", "--surface", "desktop")
    original = config.read_bytes()
    run(package / "安装.command", root, ok=False)
    run(old / "卸载.command", root)
    run(package / "安装.command", root)
    skill = scripts.parent
    files = [p for p in skill.rglob("*") if p.is_file()]
    check(len(files) == 12 and all(
        sha(f) == sha(package / "threadbaton" / f.relative_to(skill)) for f in files),
        "installed payload")
    state = json.loads(run(*cmd, "check", "--surface", "desktop"))
    policy = state["handoff_policy"]
    check(state["effective_mode"] == "assisted" and policy["compaction_round_limit"] == 3
          and policy["context_window_threshold_percent"] == 81, "preferences lost")
    run(package / "卸载.command", root)
    check(config.read_bytes() == original and untouched.read_text() == "preserve" and
          not skill.exists(), "removal changed user data")
    print(OLDER, "upgrade, profile, policy, unrelated Skill and removal passed")


def verify_checkout(base, package):
    root = base / "主 工作树"
    linked = base / "关联 工作树"
    root.mkdir()
    run = commands(base, root, base)
    run("git", "init", "-q", "-b", "main")
    run("git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
        "commit", "--allow-empty", "-qm", "initial")
    run("git", "worktree", "add", "-q", "-b", "topic", linked, "HEAD")
    worker = commands(base, linked, base)
    worker(package / "安装.command", linked)
    cmd = [sys.executable, "-IB", linked / ".agents/skills/threadbaton/scripts/commands.py"]
    plan = json.loads(worker(*cmd, "prepare", "--surface", "desktop"))
    original = plan["expected_checkout"]
    check(original["kind"] == "linked" and original["branch"] == "topic", "linked identity")
    review = [*cmd, "review", "--surface", "desktop", "--expected-checkout", json.dumps(original)]
    result = json.loads(worker(*review))
    check(result["checkout_verified"] and not result["review_verified"], "missing settings")
    check(not json.loads(run(*review))["checkout_verified"], "wrong worktree accepted")
    worker("git", "switch", "-qc", "other")
    check(json.loads(worker(*review))["checkout_issues"] == {"branch": "mismatch"},
          "same commit on different branch accepted")
    worker(package / "卸载.command", linked)
    print("installed ZIP verified linked checkout, blocked main and same-commit branch change")


def replay(base, package, name, trial):
    root = base / ("工作 " + name)
    root.mkdir()
    check(not coordination.database(root).exists(), "unexpected existing state")
    binary = base / ("offline-" + name)
    binary.mkdir()
    stub = binary / "codex"
    shutil.copyfile(ROOT / "tests/replay_cli.py", stub)
    stub.chmod(0o700)
    source = SAMPLES / name
    fixture = binary / "fixture"
    fixture.mkdir()
    shutil.copyfile(source / "plan.json", fixture / "plan.json")
    for step in trial["steps"]:
        for filename, expected in step["outputs"].items():
            check(Path(filename).name == filename and sha(source / filename) == expected,
                  "unreviewed fixture")
            shutil.copyfile(source / filename, fixture / filename)
    run = commands(base, root, binary)
    run("git", "init", "-q")
    original = root / "owner.txt"
    original.write_text("original")
    run("git", "add", "owner.txt")
    run("git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
        "commit", "-qm", "initial")
    original.write_text("modified")
    (root / "draft").write_text("untracked")
    run(package / "安装.command", root)
    scripts = root / ".agents/skills/threadbaton/scripts"
    cmd = [sys.executable, "-IB", scripts / "commands.py"]
    state = json.loads(run(*cmd, "check", "--surface", "cli"))
    config = root / ".threadbaton.json"
    check(state["effective_mode"] == "manual" and not config.exists(), "not manual on install")
    run(*cmd, "mode", "automatic", "--surface", "cli")
    saved = config.read_bytes()
    relay = [sys.executable, "-IB", scripts / "cli_relay.py"]
    plan = json.loads((source / "plan.json").read_text())
    plan["check"] = "unittest"
    (root / "plan.json").write_text(json.dumps(plan))
    req = json.loads(run(*relay, "preview", "plan.json"))
    check(not req["started"] and req["root"] == str(root) and req["plan"] == plan, "preview")
    args = [*relay, "run", "plan.json", "--confirm", req["confirm"]]
    check("tests_not_authorized" in run(*args, ok=False), "test permission")
    try:
        rows = [json.loads(line) for line in run(*args, "--allow-tests").splitlines()]
        check(rows[-1]["phase"] == "done" and rows[-1]["workers"] == 3, "not complete")
        completed = [r for r in rows if r.get("outputs")]
        check([r["outputs"] for r in completed] == [s["outputs"] for s in trial["steps"]],
              "wrong result")
        totals = [r["tests"] for r in completed]
        check(0 < totals[0] < totals[1] < totals[2] == trial["tests"], "test counts")
        check(original.read_text() == "modified" and (root / "draft").read_text() == "untracked"
              and not run("git", "diff", "--cached", "--name-only"), "local work changed")
        run(package / "卸载.command", root)
        check(config.read_bytes() == saved and not scripts.parent.exists(), "uninstall")
        print("offline", name, totals)
    finally:
        db = coordination.database(root)
        if db.exists() and coordination.lookup(root).get("root") == str(root):
            db.unlink()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="threadbaton-package-") as temp:
        directory = Path(temp).resolve()
        release = unpack(directory, NAME)
        upgrade(directory, unpack(directory, OLDER), release)
        verify_checkout(directory, release)
        for sample, result in json.loads((SAMPLES / "results.json").read_text())["trials"].items():
            replay(directory, release, sample, result)
