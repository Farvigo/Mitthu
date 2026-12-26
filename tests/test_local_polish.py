import importlib.machinery
import importlib.util
from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch

class LocalPolishTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        with patch.dict(os.environ, {"HOME": cls.tmp.name, "XDG_RUNTIME_DIR": cls.tmp.name}):
            path = Path(__file__).resolve().parents[1] / "src/bin/dictate-engine"
            loader = importlib.machinery.SourceFileLoader("test_engine_polish", str(path))
            spec = importlib.util.spec_from_loader(loader.name, loader)
            cls.engine = importlib.util.module_from_spec(spec)
            loader.exec_module(cls.engine)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_fillers_and_pause(self):
        self.assertEqual(self.engine.polish_local("Um, I want to. go now, mmm."), "I want to go now.")

    def test_preserves_words_and_hinglish(self):
        text = "The summer plan hai, aur kal meeting hai."
        self.assertEqual(self.engine.polish_local(text), text)

    def test_only_filler(self):
        self.assertEqual(self.engine.polish_local("mmm, uh."), "")
