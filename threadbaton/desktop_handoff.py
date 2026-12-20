"""安全编排 Codex Desktop 新会话交接。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class DesktopHandoffRequest:
    project_id: str
    context: str
    readonly_prompt: str


def automatic_desktop_handoff(
    request, *, stop_old_session, create_session, verify_readonly, grant_write
):
    """Fence the old writer, create/review the new session, then grant writing."""
    if not isinstance(request, DesktopHandoffRequest):
        raise TypeError("request must be DesktopHandoffRequest")
    try:
        stopped = stop_old_session()
    except Exception as exc:
        return _fallback("old_session_stop_failed", str(exc))
    if not isinstance(stopped, dict) or not stopped.get("hard_stopped"):
        return _fallback("old_session_stop_unconfirmed")
    try:
        receipt = create_session({
            "project_id": request.project_id,
            "context": request.context,
            "readonly_prompt": request.readonly_prompt,
        })
    except Exception as exc:
        return _fallback("desktop_session_create_failed", str(exc), old_session_stopped=True)
    if not isinstance(receipt, dict) or not receipt.get("thread_id"):
        return _fallback("desktop_session_receipt_missing", old_session_stopped=True)
    try:
        readonly = verify_readonly(receipt, request.readonly_prompt)
    except Exception as exc:
        return _fallback("readonly_review_failed", str(exc), receipt, old_session_stopped=True)
    if not readonly:
        return _fallback("readonly_review_rejected", receipt=receipt, old_session_stopped=True)
    try:
        granted = grant_write(receipt)
    except Exception as exc:
        return _fallback("writer_grant_failed", str(exc), receipt, old_session_stopped=True)
    if not granted:
        return _fallback("writer_grant_rejected", receipt=receipt, old_session_stopped=True)
    return {"mode": "automatic", "effective_mode": "automatic", "thread_id": receipt["thread_id"],
            "old_session_stopped": True, "context_transferred": True, "readonly_verified": True,
            "writer_ownership": True, "fallback_mode": None}


def _fallback(reason, detail=None, receipt=None, old_session_stopped=False):
    result = {"mode": "manual", "effective_mode": "manual", "reason": reason,
              "old_session_stopped": old_session_stopped, "context_transferred": bool(receipt), "readonly_verified": False,
              "writer_ownership": False, "fallback_mode": "manual"}
    if receipt and receipt.get("thread_id"):
        result["thread_id"] = receipt["thread_id"]
    if detail:
        result["detail"] = detail
    return result
