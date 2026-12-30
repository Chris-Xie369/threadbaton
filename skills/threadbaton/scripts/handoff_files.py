"""Small, explicit additions to a Git checkout. Never overwrite or run shell text."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import unicodedata
from contextlib import contextmanager

if __package__:
    from .desktop_observer import Blocked, require
else:
    from desktop_observer import Blocked, require


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(root, *args):
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    return subprocess.check_output(
        ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", *args],
        cwd=root, timeout=20, env=env, stderr=subprocess.DEVNULL)


def snapshot(root):
    """Include the index, tracked content, and nonignored untracked files."""
    require(git(root, "rev-parse", "--show-toplevel") == os.fsencode(root) + b"\n",
            "not_git_root")
    head = git(root, "rev-parse", "--verify", "HEAD").decode("ascii").strip()
    branch = git(root, "rev-parse", "--abbrev-ref", "HEAD").decode().strip()
    index = sha(git(root, "ls-files", "--stage", "-z"))
    paths = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    names = set(filter(None, paths.split(b"\0")))
    require(len(names) <= 20000, "checkout_too_large")
    files = {}
    size = 0
    for raw in sorted(names):
        name = raw.decode("utf-8")
        path = root / name
        require(path.resolve() == path, "linked_path")
        if not path.exists():
            files[name] = None
            continue
        st = path.lstat()
        require(stat.S_ISREG(st.st_mode), "unsupported_file")
        size += st.st_size
        require(size <= 256 * 1024**2, "checkout_too_large")
        files[name] = [st.st_mode & 0o777, sha(path.read_bytes())]
    return dict(head=head, branch=branch, index=index, files=files)


def fingerprint(value):
    return sha(json.dumps(value, sort_keys=True, separators=(",", ":")).encode())


def name_key(name):
    return unicodedata.normalize("NFC", name).casefold()


def validate_target(root, name):
    require(isinstance(name, str) and len(name) <= 220 and all(
        re.fullmatch(r"[\w][\w .-]*", part) and part[-1] not in " ."
        for part in name.split("/")), "invalid_path")
    path = root / name
    require(path.parent.is_dir() and path.resolve() == path
            and not os.path.lexists(path), "target_exists_or_linked")
    # check-ignore also detects ignored names that do not exist yet.
    try:
        git(root, "check-ignore", "--quiet", "--", name)
    except subprocess.CalledProcessError as error:
        require(error.returncode == 1, "git_check_failed")
    else:
        raise Blocked("ignored_output")


def validate_plan(root, plan, baseline):
    require(isinstance(plan, dict) and set(plan) == {"goal", "steps", "switch", "check"},
            "invalid_plan")
    require(isinstance(plan["goal"], str) and 0 < len(plan["goal"].strip()) <= 3000
            and plan["switch"] in ("milestone", "compaction")
            and plan["check"] in ("syntax", "unittest"), "invalid_plan")
    steps = plan["steps"]
    require(isinstance(steps, list) and 1 <= len(steps) <= 12, "invalid_steps")
    taken = {name_key(n) for n in baseline["files"]}
    for step in steps:
        require(isinstance(step, dict) and set(step) in ({"task", "files"},
                {"task", "files", "change"}), "invalid_step")
        for field in ("task", "change"):
            if field in step:
                require(isinstance(step[field], str) and 0 < len(step[field].strip()) <= 3000,
                        "invalid_instruction")
        names = step["files"]
        require(isinstance(names, list) and 1 <= len(names) <= 8, "missing_outputs")
        for name in names:
            validate_target(root, name)
            require(name_key(name) not in taken, "duplicate_target")
            taken.add(name_key(name))
    return fingerprint(plan)


def strict_json(text):
    def invalid_constant(_):
        raise Blocked("non_json_number")

    def unique(pairs):
        require(len(dict(pairs)) == len(pairs), "duplicate_key")
        return dict(pairs)
    return json.loads(text, object_pairs_hook=unique, parse_constant=invalid_constant)


def proposal(text, ticket, names):
    require(isinstance(text, str) and 0 < len(text.encode()) <= 48000, "bad_response_size")
    text = text.strip()
    if text.startswith("\x60\x60\x60json\n") and text.endswith("\n\x60\x60\x60"):
        text = text[8:-4]
    data = strict_json(text)
    require(isinstance(data, dict) and set(data) == {"ticket", "summary", "files"}
            and data["ticket"] == ticket, "wrong_receipt")
    require(isinstance(data["summary"], str) and 0 < len(data["summary"].strip()) <= 500,
            "missing_summary")
    files = data["files"]
    require(isinstance(files, dict) and set(files) == set(names), "out_of_scope")
    for name, body in files.items():
        require(isinstance(body, str) and body.strip() and "\0" not in body,
                "empty_or_binary_output")
        body.encode("utf-8")
        if name.endswith(".py"):
            compile(body, name, "exec", dont_inherit=True)
        if name.endswith(".json"):
            strict_json(body)
    return data


def previous_files(root, records):
    """Transfer only the verified additions from this task, never a user draft."""
    previous = {}
    for record in records:
        for name, digest in record["outputs"].items():
            path = root / name
            require(path.resolve() == path, "linked_path")
            data = path.read_bytes()
            require(sha(data) == digest, "changed_inherited_output")
            previous[name] = data.decode("utf-8")
    return previous


@contextmanager
def parent_dir(root, name):
    flags = os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(root, flags)
    try:
        for part in Path(name).parts[:-1]:
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


def write_new(root, name, data):
    validate_target(root, name)
    with parent_dir(root, name) as parent:
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
        fd = os.open(Path(name).name, flags, 0o644, dir_fd=parent)
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            mode = os.fstat(f.fileno()).st_mode & 0o777
    return [mode, sha(data)]


def run_tests(root, inherited, new):
    """Only on explicit opt-in. A temporary copy is not a security sandbox."""
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        for name in list(inherited) + list(new):
            target = tmp / name
            target.parent.mkdir(parents=True, exist_ok=True)
            if name in new:
                data = new[name].encode()
            else:
                data = (root / name).read_bytes()
                require(sha(data) == inherited[name], "changed_inherited_output")
            target.write_bytes(data)
        result = subprocess.run(
            [sys.executable, "-IB", "-m", "unittest", "discover", "-v"],
            cwd=folder, env={"HOME": folder, "TMPDIR": folder, "PATH": os.defpath},
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            timeout=45, text=True, errors="replace")
        totals = re.findall(r"^Ran (\d+) tests? in ", result.stderr, re.M)
        require(result.returncode == 0 and len(totals) == 1 and int(totals[0]) > 0
                and result.stderr.rstrip().endswith("\nOK"), "tests_not_passed")
        return int(totals[0])
