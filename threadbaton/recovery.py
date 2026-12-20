"""Recover a confirmed, still read-only Codex target inside one exclusive lab."""

from pathlib import Path

from .codex import alias
from .relay import Ack, Receipt


def recover_review(server, folder, state, snapshot, parse):
    """Use only the stored target hash. Never adopt a similar or newest thread."""
    if (
        state["phase"] != "confirmed"
        or state["writer"] is not None
        or state["snapshot"] != snapshot
        or not snapshot
    ):
        raise ValueError("no confirmed unchanged handoff")
    folder = Path(folder).resolve()
    page = server.rpc(
        "thread/list",
        dict(
            cwd=str(folder),
            limit=50,
            sourceKinds=["appServer", "cli", "exec", "vscode", "unknown"],
        ),
    )
    matches = [
        t["id"] for t in page["data"] if "cx-" + alias(t["id"]) == state["target"]
    ]
    if len(matches) != 1 or page.get("nextCursor"):
        raise ValueError("ambiguous or missing target")
    thread_id = matches[0]
    result = server.rpc(
        "thread/resume",
        dict(
            threadId=thread_id,
            cwd=str(folder),
            sandbox="read-only",
            approvalPolicy="never",
        ),
    )
    thread = result["thread"]
    if (
        thread["id"] != thread_id
        or Path(thread["cwd"]).resolve() != folder
        or thread["forkedFromId"] is not None
        or thread["parentThreadId"] is not None
        or result["sandbox"]["type"] != "readOnly"
        or result["approvalPolicy"] != "never"
        or len(thread["turns"]) != 1
    ):
        raise ValueError("unexpected target or sandbox")
    # Resume cursors may point to the first loaded item even with no older history.
    history = server.rpc("thread/read", dict(threadId=thread_id, includeTurns=True))[
        "thread"
    ]
    if history["id"] != thread_id or len(history["turns"]) != 1:
        raise ValueError("history changed")
    turn = history["turns"][0]
    if turn["id"] != thread["turns"][0]["id"] or turn["itemsView"] != "full":
        raise ValueError("partial or changed review")
    messages = [
        item["text"] for item in turn["items"] if item["type"] == "agentMessage"
    ]
    if turn["status"] != "completed" or not messages:
        raise ValueError("incomplete first turn")
    ack = parse(state["target"], messages[-1])
    expected = Ack(**{name: state[name] for name in Ack.__dataclass_fields__})
    if type(ack.number) is not int or type(ack.version) is not int or ack != expected:
        raise ValueError("stored acknowledgement mismatch")
    return thread_id, Receipt(ack.request, ack.target, True, True), ack
