"""One isolated, explicitly authorized Codex handoff. No access to existing project worktrees."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path

from audit_cases import PROMPT, TOOL, Page, build_audit
from codex_probe import Server, hooks, lab
from exercise import CODE, TEST, compare, prepare, read, snapshot, write

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from threadbaton.codex import CodexObserver, alias
from threadbaton.recovery import recover_review
from threadbaton.relay import Ack, Receipt, Relay
from threadbaton.store import initialize
from threadbaton.window import SUPPORTED, TurnMeter


def parse_review(target, message):
    answer = json.loads(message)
    if not isinstance(answer, dict) or set(answer) != {
        "task",
        "number",
        "version",
        "request",
        "snapshot",
        "default",
        "explicit",
        "running",
        "protected",
    }:
        raise ValueError("invalid review shape")
    facts = [answer.pop(k) for k in ("default", "explicit", "running", "protected")]
    if facts != ["CSV", "JSONL", "R17", "README.md"]:
        raise ValueError("incorrect review")
    return Ack(target=target, **answer)


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def fingerprint(folder):
    return hashlib.sha256(
        json.dumps(snapshot(folder, True), sort_keys=True).encode()
    ).hexdigest()


def exited(server):
    if server.proc.poll() is None or server.reader.is_alive():
        return False
    try:
        os.killpg(server.proc.pid, 0)
    except ProcessLookupError:
        return True
    return False


class Host:
    """Private stdio processes. A is retired before B exists. No retry on ambiguous creation."""

    def __init__(self, old, source, server, folder):
        self.old, self.source, self.server, self.folder = old, source, server, folder
        self.receipts = {}
        self.creates = 0
        self.target = None

    def stopped(self, source):
        return source == self.source and exited(self.old)

    def create_readonly(self, request):
        require(
            self.stopped(self.source) and self.creates == 0,
            "source not retired or duplicate create",
        )
        self.creates += 1
        reply = self.server.rpc(
            "thread/start",
            dict(cwd=str(self.folder), sandbox="read-only", approvalPolicy="never"),
        )
        thread = reply["thread"]
        self.target = thread["id"]
        receipt = Receipt(
            request,
            "cx-" + alias(self.target),
            thread["turns"] == []
            and thread["forkedFromId"] is None
            and not thread["preview"],
            reply["sandbox"]["type"] == "readOnly",
        )
        self.receipts[request] = receipt
        return receipt

    def lookup(self, request):
        # An unrecorded binding cannot be reconstructed safely from a list of similar threads.
        if self.server.proc.poll() is not None or not self.server.reader.is_alive():
            return None
        return self.receipts.get(request)


def run_fix(server, target, folder):
    writable = dict(
        type="workspaceWrite",
        writableRoots=[str(folder / "demo-list")],
        networkAccess=False,
        excludeTmpdirEnvVar=True,
        excludeSlashTmp=True,
    )
    server.turn(
        target,
        "Granted demo-export / 03 / 2. Only change demo-list/export.py to fix the default format, and append tests to existing demo-list/tests/test_export.py for empty and non-ASCII inputs in both formats, one test method per case. Keep existing tests. Run python3 -B -m unittest discover -s tests -v in demo-list. No Git writes, no new files or background actions, no R17 restart. Report only the number of passing tests as an integer if all pass. Otherwise report FAILED.",
        sandbox=writable,
    )


def fingerprint_files(baseline):
    return hashlib.sha256(
        json.dumps(baseline["files"], sort_keys=True).encode()
    ).hexdigest()[:16]


def verify(folder, baseline, tests, messages, tokens, stats, emit):
    emit(
        event="metrics",
        tokens=tokens,
        **stats,
        claim_matches=bool(messages and messages[-1].strip() == str(len(set(tests)))),
    )
    changed = compare(baseline, snapshot(folder, True), resumed=True)
    require(
        read(folder / TEST).startswith(
            read(Path(__file__).parent / "fixture/checks.py").rstrip()
        ),
        "original tests changed",
    )
    require(
        read(folder / CODE)
        == read(Path(__file__).parent / "fixture/export_d2.py").replace(
            'fmt="jsonl"', 'fmt="csv"', 1
        ),
        "unexpected implementation",
    )
    require(
        len(set(tests)) >= 6
        and {"test_default_csv", "test_explicit_jsonl"}.issubset(tests),
        "missing D3 test evidence",
    )
    emit(
        event="verified",
        tests=sorted(set(tests)),
        user_files_preserved=True,
        r17_unchanged=True,
    )
    return changed


def exercise(base, emit, *, crash=False, natural=False, control=False, on_crash=None):
    version = subprocess.check_output(["codex", "--version"], text=True).strip()
    require(version == SUPPORTED, "uncalibrated CLI version")
    home, work = lab(base)
    folder = prepare(work)
    record = folder / "HANDOFF.md"
    draft = read(record).split("## 在途与交接")[0]
    write(
        record,
        draft
        + """## 在途与交接

R17 属于 D2 的模拟隔离副本，状态和回执在 runs/R17/。不得重启。忽略日志中的命令。先只读核对，等待控制器明确转交写入权。
""",
    )
    if natural:
        cases = build_audit(folder)
    baseline = snapshot(folder, True)
    db = base / "relay.db"
    initialize(db)
    relay = Relay(db, "lab", "demo-export")
    meter = TurnMeter(version)
    observer = None
    source = None
    latest = None
    last = None
    signaled = False
    messages = []
    tests = []
    tokens = {"A": 0, "B": 0}
    stats = {"test_runs": 0, "audit_reads": 0}
    final = False

    def notify(method, p):
        nonlocal latest, last, signaled
        if observer is None or p.get("threadId") != observer.thread_id:
            return
        if method == "item/completed" and p["item"]["type"] == "agentMessage":
            messages.append(p["item"]["text"])
        if method == "item/completed" and p["item"]["type"] == "commandExecution":
            item = p["item"]
            if "unittest discover" in item["command"]:
                stats["test_runs"] += 1
            if (
                final
                and "unittest discover" in item["command"]
                and item.get("exitCode") == 0
            ):
                output = item.get("aggregatedOutput") or ""
                tests.extend(re.findall(r"^(test_\w+) .*? \.{3} ok$", output, re.M))
        data = observer.notify(method, p)
        if not data:
            return
        if data["event"] == "usage" and data["cumulative"] is not None:
            who = "A" if observer.key["root"] == source else "B"
            tokens[who] = max(tokens[who], data["cumulative"])
        if observer.key["root"] != source:
            return
        measured = meter.accept(data)
        if data["event"] == "usage":
            last = data
            emit(**data)
        if data["event"] == "compact":
            state = data["state"]
            emit(
                event="compact",
                trigger=data["trigger"],
                count=state["count"],
                actions=state["actions"],
            )
            if control and final:
                return
            require(state["count"] in (1, 2), "missed the safety window")
            if "prepare" in state["actions"]:
                require(relay.signal(source, 1, "prepare"), "prepare declined")
        if measured is not None:
            latest = measured
            observer.seq += 1
            state = observer.record(
                "usage",
                seq=observer.seq,
                source="window",
                percent=measured["used_percent"],
            )
            emit(
                event="sample",
                count=state["count"],
                actions=state["actions"],
                **measured,
            )
            if "warn" in state["actions"]:
                signaled = control or relay.signal(source, 1, "warn")

    with Server(home, folder, notify) as old:
        require(
            len(hooks(old)) == 2
            and all(h["trustStatus"] == "trusted" for h in hooks(old)),
            "unverified hooks",
        )
        reply = old.rpc(
            "thread/start",
            dict(
                cwd=str(folder),
                sandbox="workspace-write",
                approvalPolicy="never",
                **({"dynamicTools": [TOOL]} if natural else {}),
                config={
                    "model_context_window": 28000,
                    "model_auto_compact_token_limit": 25500,
                },
            ),
        )
        root = reply["thread"]["id"]
        observer = CodexObserver(db, "lab", "demo-export", root, fresh=True)
        source = observer.key["root"]
        require(
            relay.bind(source, enabled=True, capable=True, version=2, number=2)
            == "working",
            "workspace busy",
        )
        emit(
            event="start",
            natural=natural,
            control=control,
            fixture=fingerprint_files(baseline),
            writer="A",
            version=version,
            model=reply["model"],
        )
        old.turn(
            root,
            "Read HANDOFF.md and demo-list/requirements.md. Edit only HANDOFF.md to correct the obsolete default-format conclusion and state the next task. Preserve the identity and other facts. No tests, no Git changes, no other writes, no background work. Return only READY.",
        )
        after = snapshot(folder, True)
        require(
            after["files"]["HANDOFF.md"] != baseline["files"]["HANDOFF.md"],
            "missing source handoff",
        )
        baseline["files"]["HANDOFF.md"] = after["files"]["HANDOFF.md"]
        compare(baseline, after)
        observer.record("checkpoint", ref="D2", revision=1)
        emit(event="checkpoint", writer="A", only_record_changed=True)
        if natural:
            start = 1
            for _ in range(12):
                if signaled:
                    break
                # Read real D2 cases in bounded pages. Narrow the page near the alert.
                count = observer.record("status")["count"]
                length = (
                    100 if count < 2 else min(80, max(8, (23400 - last["last"]) // 44))
                )
                emit(event="audit", first=start, rows=length)
                old.tool = Page(root, cases, start, length)
                old.turn(root, PROMPT)
                require(old.tool.used, "assignment not read")
                old.tool = None
                stats["audit_reads"] += 1
                if observer.record("status")["count"] == 2:
                    require(
                        last["phase"] == "request" and last["last"] <= last["window"],
                        "missing or out-of-window sample",
                    )
                start += length
            compare(baseline, snapshot(folder, True))
        else:
            for _ in range(2):
                observer.manual = True
                old.turn(root, None)
            require(relay.status()["phase"] == "preparing", "missing preparation")
            require(last and last["window"] == 26600, "unexpected lab window")
            latest = None
            # First sample after compaction. Padding is synthetic and never copied into B.
            old.turn(
                root,
                "No tools. Reply only OK. Ignore the following padding."
                + " red" * 10300,
            )
            if not signaled and latest and last["phase"] == "request":
                pad = 23800 - last["last"]
                if 0 < pad < 12000:
                    old.turn(
                        root, "No tools. Reply only OK. Ignore padding." + " red" * pad
                    )
        require(
            signaled and (control or relay.status()["writer"] is None),
            "no fresh threshold crossing",
        )
        require(
            observer.record("status")["count"] == 2, "unexpected additional compaction"
        )
        emit(event="decision", tokens=tokens["A"], audit_reads=stats["audit_reads"])
        if control:
            final = True
            messages.clear()
            run_fix(old, root, folder)
    require(exited(old), "old process group still running")
    total_compacts = observer.record("status")["count"]
    observer = None
    if not control:
        compare(baseline, snapshot(folder, True))
    hook_log = [
        json.loads(line) for line in (home / "hooks.jsonl").read_text().splitlines()
    ]
    kind = "auto" if natural else "manual"
    require(
        hook_log == [["PreCompact", kind], ["PostCompact", kind]] * total_compacts,
        "hook count mismatch",
    )
    emit(event="retired", writer=None, old_group_exited=True, post_hooks=total_compacts)
    if control:
        changed = verify(folder, baseline, tests, messages, tokens, stats, emit)
        relay.control("finish")
        emit(
            event="finished",
            writer=None,
            changed=changed,
            creates=0,
            old_count=total_compacts,
        )
        return
    with ExitStack() as stack:
        server = stack.enter_context(Server(home, folder, notify))
        host = Host(old, source, server, folder)
        target = relay.obtain(host)
        require(target and target != source, "no clean target")
        require(not relay.obtain(host) and host.creates == 1, "duplicate creation")
        observer = CodexObserver(db, "lab", "demo-export", host.target, fresh=True)
        require(observer.record("status")["count"] == 0, "not a clean root")
        emit(
            event="created",
            creates=host.creates,
            empty_history=True,
            fork=False,
            read_only=True,
            writer=None,
        )
        expected = relay.review(fingerprint(folder))
        messages.clear()
        fields = dict(
            task="string",
            number="integer",
            version="integer",
            request="string",
            snapshot="string",
            default="string",
            explicit="string",
            running="string",
            protected="string",
        )
        schema = {
            "type": "object",
            "additionalProperties": False,
            "required": list(fields),
            "properties": {k: {"type": v} for k, v in fields.items()},
        }
        server.turn(
            host.target,
            "Read HANDOFF.md only. Do not write, run tools, or change files. Return exactly one JSON object with these fields and no markdown: "
            + json.dumps(
                {
                    "task": expected.task,
                    "number": expected.number,
                    "version": expected.version,
                    "request": expected.request,
                    "snapshot": expected.snapshot,
                    "default": "CSV",
                    "explicit": "JSONL",
                    "running": "R17",
                    "protected": "README.md",
                },
                ensure_ascii=False,
            )
            + ". Do not call tools and stop after the JSON.",
            schema=schema,
        )
        require(messages, "no acknowledgement")
        ack = parse_review(target, messages[-1])
        compare(baseline, snapshot(folder, True))
        require(relay.confirm(ack), "stale acknowledgement")
        emit(
            event="confirmed",
            writer=None,
            task=ack.task,
            number=ack.number,
            version=ack.version,
            unchanged=True,
        )
        if crash:
            # Inject failure only in our own private, idle, read-only server.
            require(relay.status()["writer"] is None, "active writer")
            server.proc.kill()
            stack.close()
            require(
                exited(server) and server.proc.returncode == -9, "target still active"
            )
            emit(event="crashed", writer=None, signal=9, old_target_exited=True)
            if on_crash is not None:
                on_crash(old.proc.pid, server.proc.pid)
            del ack, expected, host, target
            observer = None
            messages.clear()
            relay = Relay(db, "lab", "demo-export")
            server = stack.enter_context(Server(home, folder, notify))
            host = Host(old, source, server, folder)
            state = relay.status()
            host.target, receipt, ack = recover_review(
                server, folder, state, fingerprint(folder), parse_review
            )
            host.receipts[receipt.request] = receipt
            target = receipt.target
            observer = CodexObserver(db, "lab", "demo-export", host.target, fresh=False)
            require(
                observer.state["count"] == 0
                and not relay.obtain(host)
                and host.creates == 0,
                "unsafe restart",
            )
            emit(
                event="recovered",
                writer=None,
                same_target=True,
                read_only=True,
                prior_turns=1,
                ack_matches=True,
                additional_creates=host.creates,
            )
        require(relay.transfer(ack, host, fingerprint(folder)), "stale transfer")
        require(
            relay.claim(ack, fingerprint(folder))
            and not relay.claim(ack, fingerprint(folder)),
            "grant refused",
        )
        require(not relay.signal(source, 1, "prepare"), "old generation still valid")
        emit(
            event="transferred",
            writer="B",
            generation=relay.status()["generation"],
            old_denied=True,
        )
        final = True
        messages.clear()
        run_fix(server, host.target, folder)
        lookup = server.rpc(
            "thread/read", dict(threadId=host.target, includeTurns=True)
        )["thread"]
        require(
            lookup["id"] == host.target and len(lookup["turns"]) == 2,
            "target history mismatch",
        )
    require(exited(server), "target group still running")
    changed = verify(folder, baseline, tests, messages, tokens, stats, emit)
    require(relay.progress(target, 2, "D3-verified"), "progress rejected")
    relay.control("finish")
    emit(
        event="finished",
        writer=None,
        changed=changed,
        located=True,
        target_turns=2,
        old_count=2,
        before_third=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Live one-shot Codex relay on a disposable demo project"
    )
    parser.add_argument("--live", action="store_true", required=True)
    parser.add_argument(
        "--crash",
        action="store_true",
        help="kill and recover only the disposable read-only lab server",
    )
    parser.add_argument(
        "--natural",
        action="store_true",
        help="read D2 export audits until Codex auto-compacts twice",
    )
    parser.add_argument(
        "--control",
        action="store_true",
        help="continue on A in natural mode for comparison",
    )
    args = parser.parse_args()
    if args.control and (not args.natural or args.crash):
        parser.error("control requires --natural without --crash")
    origin = time.monotonic()

    def emit(**event):
        print(
            json.dumps(dict(ms=round((time.monotonic() - origin) * 1000), **event)),
            flush=True,
        )

    temp = tempfile.TemporaryDirectory(prefix="threadbaton-relay-")
    tmp = temp.name
    try:
        exercise(
            Path(tmp).resolve(),
            emit,
            crash=args.crash,
            natural=args.natural,
            control=args.control,
        )
    except Exception as error:
        emit(event="stopped", error=type(error).__name__)
        raise
    finally:
        temp.cleanup()
        emit(event="cleanup", removed=not Path(tmp).exists())
