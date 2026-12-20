import unittest

from threadbaton.desktop_handoff import DesktopHandoffRequest, automatic_desktop_handoff


class DesktopHandoffTests(unittest.TestCase):
    def setUp(self):
        self.request = DesktopHandoffRequest("project-1", "handoff context", "read only")

    def test_success_transfers_context_then_writer(self):
        calls = []
        result = automatic_desktop_handoff(
            self.request,
            stop_old_session=lambda: {"hard_stopped": True},
            create_session=lambda payload: calls.append(("create", payload)) or {"thread_id": "thread-1"},
            verify_readonly=lambda receipt, prompt: calls.append(("review", receipt, prompt)) or True,
            grant_write=lambda receipt: calls.append(("grant", receipt)) or True,
        )
        self.assertEqual(result["effective_mode"], "automatic")
        self.assertTrue(result["context_transferred"])
        self.assertTrue(result["readonly_verified"])
        self.assertTrue(result["writer_ownership"])
        self.assertEqual([call[0] for call in calls], ["create", "review", "grant"])

    def test_create_failure_falls_back_without_review_or_write(self):
        calls = []
        def create(_):
            calls.append("create")
            raise RuntimeError("bridge offline")
        result = automatic_desktop_handoff(
            self.request, stop_old_session=lambda: {"hard_stopped": True}, create_session=create,
            verify_readonly=lambda *_: calls.append("review"),
            grant_write=lambda *_: calls.append("grant"),
        )
        self.assertEqual(result["reason"], "desktop_session_create_failed")
        self.assertEqual(calls, ["create"])

    def test_readonly_failure_never_grants_write(self):
        calls = []
        result = automatic_desktop_handoff(
            self.request,
            stop_old_session=lambda: {"hard_stopped": True},
            create_session=lambda _: {"thread_id": "thread-1"},
            verify_readonly=lambda *_: calls.append("review") or False,
            grant_write=lambda *_: calls.append("grant") or True,
        )
        self.assertEqual(result["reason"], "readonly_review_rejected")
        self.assertEqual(calls, ["review"])

    def test_stop_fence_failure_never_creates_new_session(self):
        calls = []
        result = automatic_desktop_handoff(
            self.request,
            stop_old_session=lambda: calls.append("stop") or {"hard_stopped": False},
            create_session=lambda _: calls.append("create"),
            verify_readonly=lambda *_: True,
            grant_write=lambda *_: True,
        )
        self.assertEqual(result["reason"], "old_session_stop_unconfirmed")
        self.assertEqual(calls, ["stop"])
