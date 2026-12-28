import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]


def load_engine(tmp):
    with patch.dict(os.environ, {
        "HOME": tmp, "XDG_CONFIG_HOME": tmp, "XDG_RUNTIME_DIR": tmp,
        "XDG_DATA_HOME": tmp,
    }):
        path = ROOT / "src" / "bin" / "dictate-engine"
        loader = importlib.machinery.SourceFileLoader("engine_features_test", str(path))
        spec = importlib.util.spec_from_loader(loader.name, loader)
        module = importlib.util.module_from_spec(spec)
        loader.exec_module(module)
        return module


class EngineFeatureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.engine = load_engine(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_auto_romanizes_but_hindi_mode_preserves_devanagari(self):
        source = "नमस्ते, मैं ठीक हूँ।"
        with patch.dict(self.engine.__dict__, {"DEVA2ROMAN": "/nonexistent"}):
            with patch.dict(os.environ, {"DICTATE_LANG": "auto"}):
                self.assertEqual(self.engine.postprocess_basic(source, []),
                                 "namaste, main theek hoon.")
            with patch.dict(os.environ, {"DICTATE_LANG": "hi"}):
                self.assertEqual(self.engine.postprocess_basic(source, []), source)

    def test_smart_polish_prompt_obeys_script_mode(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({
            "choices": [{"message": {"content": "namaste dost kaise ho aaj"}}]
        }).encode("utf-8")
        with patch.object(self.engine.urllib.request, "urlopen", return_value=response) as request, \
             patch.dict(os.environ, {"DICTATE_LANG": "auto", "DICTATE_POLISH": "1"}):
            out = self.engine.smart_polish("नमस्ते दोस्त कैसे हो आज", "test-key", [])
            self.assertEqual(out, "namaste dost kaise ho aaj")
            payload = json.loads(request.call_args.args[0].data)
            self.assertIn("Latin script only", payload["messages"][0]["content"])

        with patch.object(self.engine.urllib.request, "urlopen", return_value=response) as request, \
             patch.dict(os.environ, {"DICTATE_LANG": "hi", "DICTATE_POLISH": "1"}):
            self.engine.smart_polish("नमस्ते दोस्त कैसे हो आज", "test-key", [])
            payload = json.loads(request.call_args.args[0].data)
            self.assertIn("Devanagari", payload["messages"][0]["content"])
            self.assertNotIn("Latin script only", payload["messages"][0]["content"])

    def test_voice_command_planning(self):
        rewrite = self.engine.resolve_voice_command
        self.assertEqual(
            rewrite("formal", "hello world"),
            {"action": "insert", "text": "Hello world."},
        )
        self.assertEqual(
            rewrite("shorten", "", {"text": "this is very very good"}),
            {"action": "review", "text": "this is good."},
        )
        self.assertEqual(rewrite("undo", "", {"text": "hello"})["action"], "error")
        self.assertEqual(rewrite("undo", "", None)["action"], "error")
        self.assertEqual(rewrite("shorten", "", None)["action"], "error")
        missing = rewrite("translate_hindi", "hello", None)
        self.assertEqual(missing["action"], "error")
        called = {}

        def ai(base, cmd):
            called["args"] = (base, cmd)
            return "नमस्ते"

        result = rewrite("translate_hindi", "hello", None, ai_rewriter=ai)
        self.assertEqual(result, {"action": "insert", "text": "नमस्ते"})
        self.assertEqual(called["args"], ("hello", "translate_hindi"))

    def test_last_session_edit_guards(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "last_session.json")
            with patch.dict(self.engine.__dict__, {"LAST_SESSION_PATH": path}):
                self.engine.write_last_session("hello", [0, 0, 800, 600], "win-1", True)
                data = self.engine.editable_last_session("win-1")
                self.assertEqual(data["text"], "hello")
                self.assertTrue(data["inserted"])
                self.assertIsNone(self.engine.editable_last_session("win-2"))
                self.engine.write_last_session("hello", None, "win-1", False)
                self.assertIsNone(self.engine.editable_last_session("win-1"))

    def test_history_respects_privacy_toggles(self):
        with tempfile.TemporaryDirectory() as tmp:
            history = os.path.join(tmp, "history.json")
            stats = os.path.join(tmp, "stats.json")
            focus = os.path.join(tmp, "focus.json")
            Path(focus).write_text(json.dumps({"identity": "win-1", "app": "Editor"}))
            with patch.dict(self.engine.__dict__, {
                "HISTORY_PATH": history,
                "STATS_PATH": stats,
                "FOCUS_JSON_PATH": focus,
            }):
                with patch.dict(os.environ, {
                    "DICTATE_SAVE_HISTORY": "1",
                    "DICTATE_HISTORY_TEXT": "0",
                }):
                    self.engine.record_dictation_history(
                        "hello world", 2.0, "auto", "default", "win-1"
                    )
                self.assertFalse(Path(history).exists())
                self.assertNotIn("Editor", Path(stats).read_text())
                self.assertNotIn("hello world", Path(stats).read_text())
                self.assertEqual(os.stat(stats).st_mode & 0o077, 0)
                stats_data = json.loads(Path(stats).read_text())
                self.assertEqual(stats_data["total_words"], 2)

                with patch.dict(os.environ, {
                    "DICTATE_SAVE_HISTORY": "0",
                    "DICTATE_HISTORY_TEXT": "1",
                }):
                    self.engine.record_dictation_history(
                        "not saved", 1.0, "auto", "default", "win-1"
                    )
                self.assertFalse(Path(history).exists())

                with patch.dict(os.environ, {
                    "DICTATE_SAVE_HISTORY": "1",
                    "DICTATE_HISTORY_TEXT": "1",
                }):
                    self.engine.record_dictation_history(
                        "saved text", 1.0, "auto", "formal", "win-1"
                    )
                rows = json.loads(Path(history).read_text())
                self.assertEqual(rows[-1]["text"], "saved text")
                self.assertEqual(rows[-1]["style"], "formal")


if __name__ == "__main__":
    unittest.main()
