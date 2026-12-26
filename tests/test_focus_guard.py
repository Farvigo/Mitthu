import runpy
from pathlib import Path
import unittest
from unittest.mock import patch, MagicMock

ENGINE = Path(__file__).resolve().parents[1] / "src/bin/dictate-engine"


class FocusGuardTests(unittest.TestCase):
    def setUp(self):
        self.fn = runpy.run_path(str(ENGINE), run_name="focus_test")["type_text"]
        self.g = self.fn.__globals__

    def test_changed_focus_never_pastes_without_restore(self):
        with patch.dict(self.g, {"copy_to_clipboard": lambda _: True,
                                 "active_window_identity": lambda: "other",
                                 "restore_window": lambda _: False,
                                 "log": MagicMock()}), patch("subprocess.run") as run:
            self.assertFalse(self.fn("sample", "original"))
            run.assert_not_called()

    def test_restored_focus_pastes_once(self):
        with patch.dict(self.g, {"copy_to_clipboard": lambda _: True,
                                 "active_window_identity": MagicMock(side_effect=["other", "original"]),
                                 "restore_window": lambda _: True,
                                 "log": MagicMock()}), patch("subprocess.run", return_value=MagicMock(returncode=0)) as run:
            self.assertTrue(self.fn("sample", "original"))
            self.assertEqual(run.call_count, 1)

    def test_unknown_focus_never_pastes(self):
        with patch.dict(self.g, {"copy_to_clipboard": lambda _: True, "log": MagicMock()}), patch("subprocess.run") as run:
            self.assertFalse(self.fn("sample", None))
            run.assert_not_called()

    def test_failed_copy_never_pastes(self):
        with patch.dict(self.g, {"copy_to_clipboard": lambda _: False, "log": MagicMock()}), patch("subprocess.run") as run:
            self.assertFalse(self.fn("sample", "original"))
            run.assert_not_called()
