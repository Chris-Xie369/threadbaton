"""Opt-in Codex stdio lab. All configuration and test threads live in a private temp home."""

import json
import os
import shlex
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from queue import Empty, Queue
from threading import Thread


class Server:
    def __init__(self, home, cwd, notify):
        self.home, self.cwd, self.notify = home, cwd, notify
        self.tool = None
        self.events = Queue()
        self.serial = 0

    def __enter__(self):
        env = dict(os.environ, CODEX_HOME=str(self.home), RUST_LOG="error")
        env.pop("CODEX_THREAD_ID", None)
        self.proc = subprocess.Popen(
            ["codex", "app-server", "--stdio", "--disable", "memories"],
            cwd=self.cwd,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )

        def pump():
            for line in self.proc.stdout:
                self.events.put(line)
            self.events.put(None)

        self.reader = Thread(target=pump, daemon=True)
        self.reader.start()
        try:
            self.rpc(
                "initialize",
                {
                    "clientInfo": {"name": "threadbaton_lab", "version": "0.2.0"},
                    "capabilities": {"experimentalApi": True},
                },
            )
            self.send({"method": "initialized"})
            return self
        except BaseException:
            self.close()
            raise

    def close(self):
        try:
            self.proc.stdin.close()
        except BrokenPipeError:
            pass
        try:
            self.proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        self.reader.join(timeout=2)
        self.proc.stdout.close()

    def __exit__(self, *_):
        self.close()

    def send(self, payload):
        self.proc.stdin.write(json.dumps(payload).encode() + b"\n")
        self.proc.stdin.flush()

    def receive(self, deadline):
        try:
            line = self.events.get(timeout=max(0, deadline - time.monotonic()))
        except Empty:
            raise TimeoutError("Codex response timed out") from None
        if line is None:
            raise RuntimeError("Codex server stopped")
        msg = json.loads(line)
        if "method" in msg:
            if "id" in msg and msg["method"]=="item/tool/call" and self.tool:
                self.send({"id":msg["id"],"result":self.tool(msg["params"])})
            elif "id" in msg:
                self.send(
                    {
                        "id": msg["id"],
                        "error": {"code": -32601, "message": "Unavailable in lab"},
                    }
                )
            else:
                self.notify(msg["method"], msg.get("params", {}))
        return msg

    def rpc(self, method, params):
        self.serial += 1
        self.send({"id": self.serial, "method": method, "params": params})
        deadline = time.monotonic() + 45
        while True:
            msg = self.receive(deadline)
            if "method" not in msg and msg.get("id") == self.serial:
                if "error" in msg:
                    raise RuntimeError(
                        f"{method} rejected ({msg['error'].get('code')})"
                    )
                return msg["result"]

    def turn(self, root, text=None, *, sandbox=None, schema=None):
        args = {"threadId": root}
        if text is not None:
            args["input"] = [{"type": "text", "text": text, "text_elements": []}]
            if sandbox is not None:
                args["sandboxPolicy"] = sandbox
            if schema is not None:
                args["outputSchema"] = schema
            self.rpc("turn/start", args)
        else:
            self.rpc("thread/compact/start", args)
        deadline = time.monotonic() + 150
        while True:
            msg = self.receive(deadline)
            params = msg.get("params", {})
            if msg.get("method") == "turn/completed" and params.get("threadId") == root:
                if params["turn"]["status"] != "completed":
                    raise RuntimeError("Codex turn did not complete")
                return

    def turn_params(self, params, *, timeout=150):
        """Start a turn with already-constructed app-server parameters."""
        thread_id = params.get("threadId")
        if not thread_id:
            raise ValueError("turn params require threadId")
        self.rpc("turn/start", params)
        deadline = time.monotonic() + timeout
        while True:
            msg = self.receive(deadline)
            if msg.get("method") == "turn/completed":
                payload = msg.get("params", {})
                if payload.get("threadId") == thread_id:
                    if payload.get("turn", {}).get("status") != "completed":
                        raise RuntimeError("Codex turn did not complete")
                    return payload


def hooks(server):
    data = server.rpc("hooks/list", {"cwds": [str(server.cwd)]})["data"][0]
    if data["errors"]:
        raise RuntimeError("Codex rejected lab hooks")
    return data["hooks"]


def configure(home, cwd):
    # The temporary hook emits no instructions, and never stores the input payload.
    observer = home / "observer.py"
    observer.write_text("""import json, sys
from pathlib import Path
p = json.load(sys.stdin)
if p.get("hook_event_name") in ("PreCompact", "PostCompact") and p.get("trigger") in ("auto","manual"):
    with Path(__file__).with_name("hooks.jsonl").open("a") as f:
        f.write(json.dumps([p["hook_event_name"], p["trigger"]])+"\\n")
""")
    command = shlex.join([sys.executable, "-I", "-B", str(observer)])
    source = home / "hooks.json"
    source.write_text(
        json.dumps(
            {
                "hooks": {
                    name: [{"hooks": [{"type": "command", "command": command}]}]
                    for name in ("PreCompact", "PostCompact")
                }
            }
        )
    )
    with Server(home, cwd, lambda *_: None) as server:
        records = hooks(server)
    if len(records) != 2 or {h["eventName"] for h in records} != {
        "preCompact",
        "postCompact",
    }:
        raise RuntimeError("Expected only the two temporary hooks")
    with (home / "config.toml").open("a") as config:
        for h in records:
            if (
                h["command"] != command
                or Path(h["sourcePath"]).resolve() != source.resolve()
            ):
                raise RuntimeError("Unexpected hook definition")
            config.write(
                f"\n[hooks.state.{json.dumps(h['key'])}]\ntrusted_hash = {json.dumps(h['currentHash'])}\n"
            )


def lab(tmp):
    home, cwd = tmp / "home", tmp / "work"
    home.mkdir(mode=0o700)
    cwd.mkdir(mode=0o700)
    login = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "auth.json"
    if login.is_file():
        (home / "auth.json").symlink_to(login.resolve())
    configure(home, cwd)
    return home, cwd


def run(tmp):
    from threadbaton.codex import CodexObserver
    from threadbaton.store import initialize

    home, cwd = lab(tmp)
    db = tmp / "lab.db"
    initialize(db)
    started = time.monotonic()
    timeline = []
    observer = None

    def emit(**data):
        timeline.append(dict(ms=round(1000 * (time.monotonic() - started)), **data))

    def notify(method, params):
        if observer is None or params.get("threadId") != observer.thread_id:
            return
        if method == "hook/completed":
            run = params["run"]
            if run["eventName"] in ("preCompact", "postCompact"):
                emit(event=run["eventName"], status=run["status"])
        data = observer.notify(method, params)
        if data:
            state = data.pop("state", None)
            if state:
                data.update(
                    count=state["count"],
                    actions=state["actions"],
                    reason=state["reason"],
                )
            emit(**data)

    def checked(server):
        registered = hooks(server)
        if len(registered) != 2 or any(
            h["trustStatus"] != "trusted" for h in registered
        ):
            raise RuntimeError("Expected two trusted temporary hooks")

    limit = 17000
    args = {
        "cwd": str(cwd),
        "sandbox": "read-only",
        "approvalPolicy": "never",
        "config": {"model_auto_compact_token_limit": limit},
    }
    prompt = "Ignore this throwaway padding. No tools. Reply only OK."
    with Server(home, cwd, notify) as s:
        checked(s)
        initial = s.rpc("thread/start", args)
        root = initial["thread"]["id"]
        observer = CodexObserver(db, "lab", "codex", root, fresh=True)
        emit(event="start", count=observer.state["count"])
        s.turn(root, prompt + " red" * 3700)
        observer.manual = True
        s.turn(root, None)
        s.turn(root, prompt)
        previous = observer.record("status")["count"]
    observer = CodexObserver(db, "lab", "codex", root, fresh=False)
    with Server(home, cwd, notify) as s:
        checked(s)
        resumed = s.rpc("thread/resume", dict(args, threadId=root))["thread"]
        if resumed["id"] != root:
            raise RuntimeError("Wrong thread")
        history = sum(
            item["type"] == "contextCompaction"
            for t in resumed["turns"]
            for item in t["items"]
        )
        restored = observer.state["count"]
        emit(event="resume", host=history, local=restored, before=previous)
        if history != previous or previous != restored:
            raise RuntimeError("History mismatch. Stop and hand off manually.")
        s.turn(root, prompt)
        if not any(e.get("trigger") == "auto" for e in timeline):
            s.turn(root, prompt + " red" * 8600)
            s.turn(root, prompt)
    calls = [
        json.loads(line)[:2] for line in (home / "hooks.jsonl").read_text().splitlines()
    ]
    compacts = [e["trigger"] for e in timeline if e["event"] == "compact"]
    expected = [[phase, t] for t in compacts for phase in ("PreCompact", "PostCompact")]
    count = observer.record("status")["count"]
    messages = [e for e in timeline if e.get("phase") == "request"]
    valid = (
        history > 0
        and count == len(compacts)
        and len(messages) >= 2
        and sum("prepare" in e.get("actions", []) for e in timeline) == 1
        and calls == expected
        and set(compacts) == {"manual", "auto"}
        and all(e.get("status", "completed") == "completed" for e in timeline)
    )
    return {
        "version": subprocess.check_output(["codex", "--version"], text=True).strip(),
        "model": initial["model"],
        "auto_limit": limit,
        "timeline": timeline,
        "hooks": calls,
        "local_count": count,
        "matched": valid,
        "percentage_enabled": False,
    }


if __name__ == "__main__":
    import argparse

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    parser = argparse.ArgumentParser(
        description="Live, isolated Codex manual + auto compaction trial"
    )
    parser.add_argument(
        "--live", action="store_true", required=True, help="allow real model requests"
    )
    parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="threadbaton-codex-") as folder:
        report = run(Path(folder).resolve())
    report["removed"] = not Path(folder).exists()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    sys.exit(0 if report["matched"] and report["removed"] else 1)
