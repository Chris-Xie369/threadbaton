"""Deterministic fault injection for CH-04. No Codex process or API calls."""

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from threadbaton.monitor import process
from threadbaton.relay import Receipt, Relay
from threadbaton.store import initialize


class Host:
    def __init__(self):
        self.busy = True
        self.targets = {}
        self.creates = self.queries = 0
        self.timeout = False
        self.unknown = False
        self.during = None

    def stopped(self, source):
        return not self.busy

    def create_readonly(self, request):
        if self.busy:
            raise AssertionError("old writer running")
        self.creates += 1
        receipt = Receipt(request, f"B{self.creates}", True, True)
        self.targets[request] = receipt
        if self.during:
            self.during()
        if self.timeout:
            raise TimeoutError
        return receipt

    def lookup(self, request):
        self.queries += 1
        return None if self.unknown else self.targets.get(request)


def setup(db, enabled=True, capable=True):
    initialize(db)
    key = dict(workspace="work", task="demo", root="A")
    process(db, dict(key, kind="start"))
    process(db, dict(key, kind="checkpoint", revision=1, ref="D2"))
    relay = Relay(db, "work", "demo")
    mode = relay.bind("A", enabled=enabled, capable=capable)
    return relay, Host(), mode


def alert(relay, source="A", generation=1, before_usage=None):
    key = dict(workspace="work", task="demo", root=source)
    process(relay.db, dict(key, kind="start"))
    for event in [
        dict(kind="compact", trigger="auto", id="one", seq=1),
        dict(kind="compact", trigger="manual", id="two", seq=2),
        dict(kind="usage", source="window", percent=75, seq=3),
    ]:
        if event["kind"] == "usage" and before_usage:
            before_usage()
        result = process(relay.db, dict(key, **event))
        for action in result["actions"]:
            relay.signal(source, generation, action)
    return result


def check(ok):
    if not ok:
        raise AssertionError("relay safety invariant failed")


def finish(relay, host):
    ack = relay.review("D2")
    check(relay.confirm(ack))
    check(relay.transfer(ack, host, "D2"))
    check(relay.claim(ack, "D2"))
    check(not relay.claim(ack, "D2"))
    return ack


def trace(relay, host):
    state = relay.status()
    return {
        k: state[k]
        for k in ("phase", "writer", "generation", "number", "version", "idle")
    } | dict(creates=host.creates, queries=host.queries)


def simulate(base):
    report = {}
    for flag in ("enabled", "capable"):
        r, h, mode = setup(base / flag, **{flag: False})
        process(
            r.db,
            dict(
                workspace="work",
                task="demo",
                root="A",
                kind="compact",
                seq=1,
                id="1",
                trigger="auto",
            ),
        )
        process(
            r.db,
            dict(
                workspace="work",
                task="demo",
                root="A",
                kind="compact",
                seq=2,
                id="2",
                trigger="auto",
            ),
        )
        notice = process(
            r.db,
            dict(
                workspace="work",
                task="demo",
                root="A",
                kind="usage",
                source="window",
                percent=75,
                seq=3,
            ),
        )
        check(mode == "manual" and notice["actions"] == ["warn"] and h.creates == 0)
        report["04-A-no-" + flag] = dict(
            mode=mode, checkpoint=notice["checkpoint"], creates=h.creates
        )
    r, h, _ = setup(base / "B")
    trail = [trace(r, h)]
    alert(r)
    check(not r.signal("A", 1, "warn") and not r.obtain(h) and h.creates == 0)
    trail.append(trace(r, h))
    h.busy = False
    check(r.obtain(h) == "B1")
    trail.append(trace(r, h))
    finish(r, h)
    check(not r.signal("A", 1, "prepare") and not r.obtain(h) and h.creates == 1)
    trail.append(trace(r, h))
    report["04-B"] = trail
    r, h, _ = setup(base / "C")
    alert(r)
    h.busy = False
    h.timeout = h.unknown = True
    check(not r.obtain(h))
    r = Relay(r.db, "work", "demo")
    check(not r.obtain(h) and r.status()["writer"] is None)
    lost = trace(r, h)
    h.unknown = False
    check(r.obtain(h) == "B1")
    ack = r.review("D2")
    r = Relay(r.db, "work", "demo")
    check(not r.obtain(h) and not r.transfer(ack, h, "D2"))
    finish(r, h)
    check(h.creates == 1)
    report["04-C"] = [lost, trace(r, h)]
    variants = {}
    for phase in ("preparing", "creating", "confirmed"):
        for command in ("pause", "cancel", "revise", "revoke"):
            name = phase + "-" + command
            r, h, _ = setup(base / name)
            h.busy = False
            if phase == "preparing":
                alert(r, before_usage=lambda: r.control(command))
            else:
                alert(r)
                if phase == "creating":
                    h.during = lambda: r.control(command)
                r.obtain(h)
                if phase == "confirmed":
                    old = r.review("D2")
                    check(r.confirm(old))
                    r.control(command)
                    check(not r.transfer(old, h, "D2"))
            if command == "revise":
                r.obtain(h)
                check(r.status()["version"] == 2 and r.status()["writer"] is None)
                check(finish(r, h).version == 2)
            else:
                check(
                    not r.obtain(h)
                    and r.status()["writer"] is None
                    and r.status()["phase"] == "stopped"
                )
            variants[name] = trace(r, h)
    report["04-D"] = variants
    r, h, _ = setup(base / "done")
    r.control("finish")
    check(not r.signal("A", 1, "prepare") and not r.obtain(h))
    report["04-E-done"] = trace(r, h)
    r, h, _ = setup(base / "idle")
    h.busy = False
    for i in range(3):
        state = r.status()
        alert(r, state["owner"], state["generation"])
        if r.obtain(h):
            finish(r, h)
    check(h.creates == 2 and r.status()["phase"] == "blocked")
    report["04-E-idle"] = trace(r, h)
    return report


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        print(json.dumps(simulate(Path(tmp)), indent=2))
