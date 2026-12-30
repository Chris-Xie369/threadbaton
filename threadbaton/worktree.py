"""Read-only Git identity for a handoff. Never select a checkout from a message."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess


class _NotGit(Exception):
    pass


def _git(root, *args, allow=(0,)):
    # Ignore inherited Git overrides, especially GIT_DIR and GIT_WORK_TREE.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(LC_ALL="C", GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    p = subprocess.run(["git", "--no-optional-locks", "-c", "core.fsmonitor=false", *args],
                       cwd=root, env=env, capture_output=True, timeout=5)
    if p.returncode not in allow:
        if (args == ("rev-parse", "--show-toplevel") and
                any(line.startswith(b"fatal: not a git repository") for line in p.stderr.splitlines()) and
                not any(os.path.lexists(d / ".git") for d in (root, *root.parents))):
            raise _NotGit
        raise ValueError("git_read_failed")
    return p.stdout.decode("utf-8")


def _path(root, *args):
    raw = _git(root, "rev-parse", *args)
    if not raw.endswith("\n") or not Path(raw[:-1]).is_absolute():
        raise ValueError("invalid_git_path")
    return Path(raw[:-1]).resolve(strict=True)


def _registration(root, top):
    # The first porcelain record is the main worktree (or bare repository).
    raw = _git(root, "worktree", "list", "--porcelain", "-z")
    if not raw.endswith("\0\0"):
        raise ValueError("incomplete_worktree_list")
    primary = current = None
    for index, row in enumerate(raw[:-2].split("\0\0")):
        name, *fields = row.split("\0")
        if not name.startswith("worktree ") or not Path(name[9:]).is_absolute():
            raise ValueError("invalid_worktree_list")
        path = Path(name[9:]).resolve()
        if index == 0:
            primary = path
        if path == top:
            if current is not None or any(f.startswith("prunable") for f in fields):
                raise ValueError("ambiguous_worktree")
            current = fields
    if current is None:
        raise ValueError("unregistered_worktree")
    return primary, current


def _directory_id(path):
    # A new clone at the same path can have the same branch and commit.
    stat = path.stat()
    return hashlib.sha256(os.fsencode(path) + f"\0{stat.st_dev}:{stat.st_ino}".encode()).hexdigest()


def _snapshot(root):
    top = _path(root, "--show-toplevel")
    common = _path(root, "--path-format=absolute", "--git-common-dir")
    private = _path(root, "--absolute-git-dir")
    primary, fields = _registration(root, top)
    linked = private != common
    if linked != (primary != top) or (root != top and top not in root.parents):
        raise ValueError("worktree_inconsistent")

    # Compare the listing with direct reads, including a branch switch at the same SHA.
    ref = _git(root, "symbolic-ref", "--quiet", "HEAD", allow=(0, 1)).rstrip("\n")
    if ref and not ref.startswith("refs/heads/"):
        raise ValueError("unexpected_head_ref")
    branch = ref[len("refs/heads/"):] if ref else None
    head = _git(root, "rev-parse", "--verify", "--quiet", "HEAD^{commit}",
                allow=(0, 1)).rstrip("\n")
    if ("branch " + ref if ref else "detached") not in fields:
        raise ValueError("branch_changed")
    if head:
        if not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", head) or "HEAD " + head not in fields:
            raise ValueError("head_changed")
        state = "branch" if branch else "detached"
    elif branch and any(f == "HEAD " + "0" * n for f in fields for n in (40, 64)):
        state = "unborn"
    else:
        raise ValueError("unresolved_head")
    paths = dict(project_root=root, worktree_root=top, main_root=primary,
                 common_dir=common, git_dir=private)
    return dict(kind="linked" if linked else "main", head_state=state, branch=branch,
                head=head or None, **{key: str(path) for key, path in paths.items()},
                directory_ids={key + "_id": _directory_id(path) for key, path in paths.items()})


def inspect_checkout(root):
    try:
        return _snapshot(Path(root).resolve(strict=True))
    except _NotGit:
        return dict(kind="non_git")
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        return dict(kind="unknown")


def expectation(checkout):
    """Share branch information and path fingerprints, not local absolute paths."""
    if checkout["kind"] not in ("main", "linked"):
        return None
    record = {k: checkout[k] for k in ("kind", "head_state", "branch", "head")}
    record.update(checkout["directory_ids"])
    return record


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate checkout field")
    return result


def review_checkout(checkout, raw):
    """Only a complete source record matching this process's own observations passes."""
    actual = expectation(checkout)
    if actual is None:
        issues = {"checkout": checkout["kind"]}
    elif raw is None:
        issues = {"checkout": "missing"}
    else:
        expected = json.loads(raw, object_pairs_hook=_unique)
        if not isinstance(expected, dict) or expected.keys() != actual.keys():
            issues = {"checkout": "invalid_fields"}
        else:
            issues = {k: "mismatch" for k, value in actual.items() if expected[k] != value}
    return dict(checkout_verified=not issues, checkout_issues=issues)
