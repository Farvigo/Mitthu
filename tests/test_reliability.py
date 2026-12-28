"""Deterministic tests without a microphone, a cloud account or a real editor."""
import os
import threading
import time
import unittest
from unittest.mock import MagicMock, patch
from tempfile import TemporaryDirectory

from test_engine_features import load_engine


class ReliabilityTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.engine = load_engine(tmp.name)

    def test_immediate_cloud_skips_local(self):
        local = MagicMock()
        self.assertEqual(self.engine.first_transcript(lambda _: "fast", local, 2), ("fast", "cloud"))
        local.assert_not_called()

    def test_offline_uses_only_local(self):
        self.assertEqual(self.engine.first_transcript(None, lambda _: "offline", None), ("offline", "local"))

    def test_empty_cloud_falls_back_without_delay(self):
        start = time.monotonic()
        result = self.engine.first_transcript(lambda _: " ", lambda _: "fallback", 2)
        self.assertEqual(result, ("fallback", "local"))
        self.assertLess(time.monotonic() - start, 1)

    def test_noise_marker_cannot_win(self):
        self.assertEqual(self.engine.first_transcript(lambda _: "[BLANK_AUDIO]", lambda _: "words", 2),
                         ("words", "local"))

    def test_late_cloud_is_retired(self):
        stopped = threading.Event()
        def slow(done):
            if done.wait(1):
                stopped.set()
            return "late"
        show = MagicMock()
        result = self.engine.first_transcript(slow, lambda _: "local", 0.01, show)
        self.assertEqual(result, ("local", "local"))
        self.assertTrue(stopped.wait(1))
        show.assert_called_once()

    def test_empty_local_does_not_cancel_cloud(self):
        ready = threading.Event()
        def local(_):
            ready.set()
            return ""
        def cloud(_):
            return "valid" if ready.wait(1) else ""
        self.assertEqual(self.engine.first_transcript(cloud, local, 0), ("valid", "cloud"))

    def test_manual_local_starts_even_on_long_recordings(self):
        self.engine.local_requested.set()
        def cloud(done):
            done.wait(1)
            return "late"
        self.assertEqual(self.engine.first_transcript(cloud, lambda _: "now", None), ("now", "local"))

    def test_new_clipboard_content_is_preserved(self):
        e = self.engine
        with patch.object(e, "copy_to_clipboard", return_value=True), patch.object(e, "restore_clipboard") as restore, \
                patch.object(e, "read_clipboard_text", side_effect=["prior", "new"]), \
                patch.object(e, "active_window_identity", return_value="editor"), \
                patch.object(e.subprocess, "run", return_value=MagicMock(returncode=0)):
            self.assertTrue(e.type_text("draft", "editor"))
            restore.assert_not_called()

    def test_cancel_while_waiting(self):
        def slow(done):
            self.engine.cancel_event.set()
            done.wait(1)
            return "late"
        self.assertEqual(self.engine.first_transcript(slow, None, None), ("", "cancelled"))

    def test_polish_timeout_uses_original(self):
        wait = threading.Event()
        with patch.object(self.engine, "smart_polish", side_effect=lambda *a, **k: wait.wait(2)):
            try:
                self.assertEqual(self.engine.bounded_polish("draft", "", [], 0.26), "draft")
            finally:
                wait.set()

    def test_cancel_during_polish_blocks_clipboard_and_keys(self):
        e = self.engine
        def cancel(*args, **kwargs):
            e.cancel_event.set()
            return "late"
        with patch.object(e, "smart_polish", cancel), patch.object(e, "copy_to_clipboard") as copy, \
                patch.object(e.subprocess, "run") as keys:
            value = e.bounded_polish("draft", "", [], 1)
            self.assertFalse(e.type_text(value, "editor"))
            copy.assert_not_called()
            keys.assert_not_called()

    def test_cancel_after_copy_restores_clipboard(self):
        e = self.engine
        def copy(_):
            e.cancel_event.set()
            return True
        with patch.object(e, "copy_to_clipboard", copy), patch.object(e, "restore_clipboard") as restore, \
                patch.object(e, "read_clipboard_text", side_effect=["prior", "draft"]), \
                patch.object(e.subprocess, "run") as keys:
            self.assertFalse(e.type_text("draft", "editor"))
            restore.assert_called_once_with("prior")
            keys.assert_not_called()

    def test_review_requires_copy_and_never_types(self):
        e = self.engine
        with patch.object(e.subprocess, "Popen") as popup, patch.object(e, "copy_to_clipboard") as copy, \
                patch.object(e.subprocess, "run") as keys:
            dialog = popup.return_value.__enter__.return_value
            for original in ("one 👩🏽‍💻", "नमस्ते", "edited draft"):
                plan = e.resolve_voice_command("formal", "", {"text": original})
                self.assertEqual(plan["action"], "review")
                dialog.returncode = 1
                self.assertFalse(e.review_rewrite(plan["text"]))
                copy.assert_not_called()
            dialog.returncode = 0
            self.assertTrue(e.review_rewrite("approved"))
            copy.assert_called_once_with("approved")
            keys.assert_not_called()

    def test_no_persistent_history_by_default(self):
        e = self.engine
        with patch.dict(os.environ, {}, clear=True):
            e.record_dictation_history("draft", 1, "auto", "default", None)
            self.assertFalse(os.path.exists(e.HISTORY_PATH))
