"""Replay the redacted evidence and the sample, without starting any Desktop chats."""

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parent
FILES = {
    "A": {"entries.py", "test_entries.py"},
    "B": {"weekly.py", "test_weekly.py"},
    "C": {"weeklog.py", "test_weeklog.py", "README.md"},
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def envelope(data):
    body = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return digest(body.encode("utf-8"))


def check_history(record):
    archive = record["archive_check"]
    require(archive["one_project"] and archive["distinct_new_threads"] == 3
            and archive["archived"] == list("ABC") and not archive["active"], "archive")
    times = [event[0] for event in record["events"]]
    require(times == sorted(times), "event times")
    expected = []
    history = []
    prior = {}
    task = dict(revision=1, requirements=dict(record["original_requirements"]),
                next="A", history=history)
    previous_tests = 0
    for role, target in zip("ABC", ("B", "C", "DONE")):
        stage = record["stages"][role]
        desktop = stage["desktop"]
        require(task["next"] == role and envelope(task) == stage["normalized_in"], role + " input")
        require(desktop["delta_in_prompt"] == (role == "B"), role + " revision channel")
        if role == "B":
            task["requirements"]["format"] = record["change_only_to_B"]
            task["revision"] = 2
        entry = stage["entry"]
        require(entry["worker"] == role and entry["previous_sha256"] == prior, role + " parents")
        require(stage["history_match"] and stage["initial_files_match"] and stage["owner_files_match"],
                role + " baseline")
        require(set(stage["authored"]) == FILES[role], role + " file scope")
        prior.update(stage["authored"])
        history.append(entry)
        task["next"] = target
        require(stage["next"] == target and task["revision"] == stage["revision"]
                and envelope(task) == stage["normalized_out"], role + " output")

        require(desktop["identity_cwd_and_git"] and desktop["identity_no_task"]
                and desktop["matching_work_turn"] and desktop["turns"] == 2, role + " identity")
        tests = desktop["test_results"]
        edit = desktop["first_write_item"]
        require(desktop["full_input_readback"] and desktop["read_item"] < edit, role + " read")
        if previous_tests:
            require(tests[0]["item"] < edit and tests[0]["passed"] == previous_tests, role + " retest")
        require(tests[-1]["passed"] == stage["tests"] and tests[-1]["item"] >= edit, role + " tests")
        previous_tests = stage["tests"]

        steps = ["create_requested", "created_bound", "identity_complete",
                 "handoff_input_ready", "work_sent"]
        samples = [(s, group["key"]) for group in desktop["groups"] for s in group["seconds"]]
        seconds = [s for s, _ in samples]
        require(len(samples) == desktop["samples"] and seconds == sorted(seconds), role + " samples")
        gap = max(b - a for a, b in zip(seconds, seconds[1:]))
        require(round(gap, 1) == desktop["max_gap_s"], role + " sampling gap")
        windows = [s for s, event in record["log_clock"]["workers"][role] if event == "compacted"]
        require(desktop["archived_windows"] == ([1] if role != "C" else [])
                and len(windows) == len(desktop["archived_windows"]) == len(desktop["compaction_items"]),
                role + " windows")
        seen = [(s, key) for s, key in samples if key.endswith("/1")]
        require(bool(seen) == bool(windows), role + " observation")
        if windows:
            steps.append("observed_compaction")
            first, state = seen[0]
            require([first, role, "observed_compaction", state.split("/")[1]] in record["events"]
                    and first >= windows[0], role + " detection")
            print(f"{role} 首次读到压缩比日志晚约 {first - windows[0]:.1f} 秒")
        steps.append("work_complete")
        if role == "A":
            steps.append("coordinator_check_corrected")
        steps.extend(["checks_passed", "archive_verified", "snapshot_frozen"])
        expected.extend((role, step) for step in steps)
    expected.append(("C", "finished_no_more_creation"))
    require([(row[1], row[2]) for row in record["events"]] == expected, "handoff order")
    return {**prior, "sample.csv": record["protected_sha256"]["sample.csv"]}


def tests(folder, args, expected):
    p = subprocess.run([sys.executable, "-B", *args], cwd=folder, capture_output=True,
                       text=True, timeout=60)
    log = p.stdout + p.stderr
    ran = re.search(r"^Ran (\d+) tests? in ", log, re.M)
    status = re.search(r"^OK(?: \(skipped=(\d+)\))?$", log, re.M)
    require(p.returncode == 0 and ran and status, log)
    require(int(ran[1]) - int(status[1] or 0) == expected, "test count")


def main():
    record = json.loads((ROOT / "timeline.json").read_bytes())
    files = check_history(record)
    check = ROOT / "accept.py"
    require(digest(check.read_bytes()) == record["oracle_final"], "independent test suite")
    package = ROOT / "Weeklog.zip"
    require(digest(package.read_bytes()) == record["zip"]["sha256"], "ZIP checksum")
    with zipfile.ZipFile(package) as z, tempfile.TemporaryDirectory() as tmp:
        require(sorted(z.namelist()) == sorted("Weeklog/" + name for name in files), "ZIP files")
        for name, value in files.items():
            data = z.read("Weeklog/" + name)
            require(digest(data) == value and data == (ROOT / "weeklog" / name).read_bytes(), name)
        # Add only the files available at each handoff. Never use a worker's full project.
        folder = Path(tmp)
        for role, names in FILES.items():
            for name in names | ({"sample.csv"} if role == "A" else set()):
                (folder / name).write_bytes(z.read("Weeklog/" + name))
            stage = record["stages"][role]
            tests(folder, ["-m", "unittest", "discover", "-v"], stage["tests"])
            tests(folder, [str(check), str(folder), role], stage["blind"])
            print(f"{role} 自测 {stage['tests']} 项，独立检查 {stage['blind']} 项通过")
        require({p.name: digest(p.read_bytes()) for p in folder.iterdir()} == files, "final contents")
    print("两次交接记录、前序文件及压缩包内容核对通过。")


if __name__ == "__main__":
    main()
