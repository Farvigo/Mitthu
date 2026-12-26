import ast
from pathlib import Path
import unittest
from unittest.mock import MagicMock

SOURCE = Path(__file__).resolve().parents[1] / "src/bin/dictate-pill"


class OverlayGeometryTests(unittest.TestCase):
    def test_visible_updates_do_not_reposition(self):
        tree = ast.parse(SOURCE.read_text())
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "DictatePill")
        method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "_show_window")
        glib = MagicMock()
        scope = {"GLib": glib}
        exec(compile(ast.Module(body=[method], type_ignores=[]), str(SOURCE), "exec"), scope)
        pill = MagicMock()
        pill.win.get_visible.return_value = True
        scope["_show_window"](pill)
        pill._position_window.assert_not_called()
        pill.win.show.assert_not_called()
        glib.idle_add.assert_not_called()

    def test_hidden_window_positions_on_show(self):
        tree = ast.parse(SOURCE.read_text())
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "DictatePill")
        method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "_show_window")
        scope = {"GLib": MagicMock()}
        exec(compile(ast.Module(body=[method], type_ignores=[]), str(SOURCE), "exec"), scope)
        pill = MagicMock()
        pill.win.get_visible.return_value = False
        scope["_show_window"](pill)
        pill._position_window.assert_called_once()
        pill.win.show.assert_called_once()
