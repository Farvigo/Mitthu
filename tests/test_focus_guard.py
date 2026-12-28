import runpy
from pathlib import Path
import unittest
from unittest.mock import patch, MagicMock

ENGINE = Path(__file__).resolve().parents[1] / "src/bin/dictate-engine"
FOCUS = Path(__file__).resolve().parents[1] / "src/bin/mitthu-focus.py"


class FocusGuardTests(unittest.TestCase):
    def setUp(self):
        self.fn = runpy.run_path(str(ENGINE), run_name="focus_test")["type_text"]
        self.g = self.fn.__globals__

    def test_changed_focus_never_pastes_without_restore(self):
        with patch.dict(self.g, {"copy_to_clipboard": lambda _: True,
                                 "read_clipboard_text": lambda: None,
                                 "active_window_identity": lambda: "other",
                                 "restore_window": lambda _: False,
                                 "log": MagicMock()}), patch("subprocess.run") as run:
            self.assertFalse(self.fn("sample", "original"))
            run.assert_not_called()

    def test_restored_focus_pastes_once(self):
        with patch.dict(self.g, {"copy_to_clipboard": lambda _: True,
                                 "read_clipboard_text": lambda: None,
                                 "active_window_identity": MagicMock(side_effect=["other", "original"]),
                                 "restore_window": lambda _: True,
                                 "log": MagicMock()}), patch("subprocess.run", return_value=MagicMock(returncode=0)) as run:
            self.assertTrue(self.fn("sample", "original"))
            self.assertEqual(run.call_count, 2)
            self.assertEqual(run.call_args_list[-1].args[0], ["ydotool", "key", "47:0", "29:0"])

    def test_successful_paste_restores_previous_clipboard(self):
        restore = MagicMock(return_value=True)
        with patch.dict(self.g, {"copy_to_clipboard": lambda _: True,
                                 "read_clipboard_text": MagicMock(side_effect=["old clipboard", "new dictation"]),
                                 "active_window_identity": lambda: "original",
                                 "restore_clipboard": restore,
                                 "log": MagicMock()}), \
             patch("subprocess.run", return_value=MagicMock(returncode=0)), \
             patch.object(__import__("time"), "sleep"):
            self.assertTrue(self.fn("new dictation", "original"))
            restore.assert_called_once_with("old clipboard")

    def test_failed_paste_keeps_dictation_on_clipboard(self):
        restore = MagicMock()
        with patch.dict(self.g, {"copy_to_clipboard": lambda _: True,
                                 "read_clipboard_text": lambda: "old clipboard",
                                 "active_window_identity": lambda: "original",
                                 "restore_clipboard": restore,
                                 "log": MagicMock()}), \
             patch("subprocess.run", return_value=MagicMock(returncode=1)):
            self.assertFalse(self.fn("new dictation", "original"))
            restore.assert_not_called()

    def test_unknown_focus_never_pastes(self):
        with patch.dict(self.g, {"copy_to_clipboard": lambda _: True, "log": MagicMock()}), patch("subprocess.run") as run:
            self.assertFalse(self.fn("sample", None))
            run.assert_not_called()

    def test_failed_copy_never_pastes(self):
        with patch.dict(self.g, {"copy_to_clipboard": lambda _: False,
                                 "read_clipboard_text": lambda: None,
                                 "log": MagicMock()}), patch("subprocess.run") as run:
            self.assertFalse(self.fn("sample", "original"))
            run.assert_not_called()


class FocusPickTests(unittest.TestCase):
    def setUp(self):
        self.fn = runpy.run_path(str(FOCUS), run_name="focus_pick_test")["pick_active"]

    def test_tracked_window_wins_over_stale_active_flags(self):
        live = [("codex", True), ("brave", True), ("freebuff", True), ("game", False)]
        self.assertEqual(self.fn(live, "freebuff"), "freebuff")

    def test_tracked_window_wins_when_no_active_flag(self):
        live = [("codex", False), ("freebuff", False)]
        self.assertEqual(self.fn(live, "freebuff"), "freebuff")

    def test_single_active_used_without_tracker(self):
        live = [("codex", False), ("freebuff", True)]
        self.assertEqual(self.fn(live, None), "freebuff")

    def test_multiple_active_without_tracker_is_unknown(self):
        live = [("codex", True), ("brave", True)]
        self.assertIsNone(self.fn(live, None))

    def test_closed_tracked_window_falls_back_to_single_active(self):
        live = [("codex", False), ("freebuff", True)]
        self.assertEqual(self.fn(live, "gone"), "freebuff")

    def test_closed_tracked_window_and_multiple_active_is_unknown(self):
        live = [("codex", True), ("brave", True)]
        self.assertIsNone(self.fn(live, "gone"))


class FocusRestoreTests(unittest.TestCase):
    def setUp(self):
        self.fn = runpy.run_path(str(FOCUS), run_name="focus_restore_test")["focus_window"]
        self.g = self.fn.__globals__

    def test_alt_tab_fallback_focuses_start_window(self):
        with patch.dict(self.g, {
            "windows": lambda: [("original", None, False)],
            "read_tracked": lambda: "other",
            "_send_alt_tab": MagicMock(return_value=True),
            "_wait_tracked": MagicMock(side_effect=[False, True]),
        }):
            self.assertTrue(self.fn("original"))
            self.assertEqual(self.g["_send_alt_tab"].call_count, 2)

    def test_closed_window_never_cycles_desktop(self):
        alt_tab = MagicMock()
        with patch.dict(self.g, {
            "windows": lambda: [("other", None, False)],
            "read_tracked": lambda: "other",
            "_send_alt_tab": alt_tab,
            "_wait_tracked": lambda identity, timeout: False,
        }):
            self.assertFalse(self.fn("closed-window"))
            alt_tab.assert_not_called()

    def test_alt_tab_attempts_are_capped(self):
        alt_tab = MagicMock(return_value=True)
        with patch.dict(self.g, {
            "windows": lambda: [("original", None, False)],
            "read_tracked": lambda: "other",
            "_send_alt_tab": alt_tab,
            "_wait_tracked": lambda identity, timeout: False,
        }):
            self.assertFalse(self.fn("original"))
            self.assertEqual(alt_tab.call_count, self.g["MAX_ALT_TAB_ATTEMPTS"])

    def test_grab_focus_skipped_when_already_focused(self):
        with patch.dict(self.g, {
            "read_tracked": lambda: "original",
            "_send_alt_tab": MagicMock(),
        }):
            self.assertTrue(self.fn("original"))
            self.g["_send_alt_tab"].assert_not_called()

    def test_missing_window_has_no_monitor(self):
        with patch.dict(self.g, {"windows": lambda: []}):
            self.assertIsNone(self.g["monitor_for"]("gone"))


class TrackerJsonTests(unittest.TestCase):
    def test_tracked_focus_and_monitor_read_without_subprocess(self):
        import json, os, tempfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"XDG_RUNTIME_DIR": tmp}):
            runtime = Path(tmp) / "mitthu"
            runtime.mkdir()
            (runtime / "focus.json").write_text(json.dumps({
                "identity": "123:/window", "monitor": [0, 0, 1920, 1080],
            }))
            engine = runpy.run_path(str(ENGINE), run_name="focus_json_test")
            with patch("subprocess.run") as run:
                self.assertEqual(engine["tracked_focus"](), ("123:/window", [0, 0, 1920, 1080]))
                self.assertEqual(engine["tracked_monitor"]("123:/window"), [0, 0, 1920, 1080])
                self.assertIsNone(engine["tracked_monitor"]("other"))
                self.assertEqual(engine["active_window_identity"](), "123:/window")
                run.assert_not_called()

    def test_read_fd_ready_reports_timeout_and_data(self):
        import os
        engine = runpy.run_path(str(ENGINE), run_name="fd_test")
        r, w = os.pipe()
        try:
            self.assertIsNone(engine["read_fd_ready"](r, 16, 0.01))
            os.write(w, b"abc")
            self.assertEqual(engine["read_fd_ready"](r, 16, 0.5), b"abc")
            os.close(w); w = None
            self.assertEqual(engine["read_fd_ready"](r, 16, 0.5), b"")
        finally:
            os.close(r)
            if w is not None:
                os.close(w)

    def test_safe_error_redacts_tokens(self):
        engine = runpy.run_path(str(ENGINE), run_name="err_test")
        msg = engine["safe_error"](RuntimeError("request failed api_key=secret123 token=abc\nline2"))
        self.assertNotIn("secret123", msg)
        self.assertNotIn("abc", msg)
        self.assertIn("RuntimeError", msg)
