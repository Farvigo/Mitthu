import importlib.machinery
import importlib.util
import os
import tempfile
import unittest
from unittest.mock import patch


class TextProcessingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        with patch.dict(os.environ, {"HOME": cls.tmp.name, "XDG_RUNTIME_DIR": cls.tmp.name}):
            path = "/home/cmj/projects/mitthu/src/bin/dictate-engine"
            loader = importlib.machinery.SourceFileLoader("te", path)
            spec = importlib.util.spec_from_loader(loader.name, loader)
            cls.engine = importlib.util.module_from_spec(spec)
            loader.exec_module(cls.engine)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_preserves_code_parentheses(self):
        text = "function calculateTotal(items) { return items.reduce(...) }"
        self.assertEqual(self.engine.postprocess_basic(text, {}), text)

    def test_strips_whisper_artifacts(self):
        self.assertEqual(self.engine.postprocess_basic("[music] Hello (inaudible) world", {}), "Hello world")

    def test_offline_filler_removal(self):
        self.assertEqual(self.engine.postprocess_basic("Um, I want to go now, mmm.", {}), "I want to go now.")

    def test_hinglish_preserved(self):
        text = "The summer plan hai, aur kal meeting hai."
        self.assertEqual(self.engine.postprocess_basic(text, {}), text)

    def test_numbers_preserved(self):
        text = "Amount is $1,234.56 on 2024-12-25"
        self.assertEqual(self.engine.postprocess_basic(text, {}), text)


if __name__ == "__main__":
    unittest.main()
