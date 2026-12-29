import importlib.machinery
import importlib.util
import os
import tempfile
import unittest
from unittest.mock import patch


class VadOptInTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        with patch.dict(os.environ, {"HOME": cls.tmp.name, "XDG_RUNTIME_DIR": cls.tmp.name}):
            path = "/home/cmj/projects/mitthu/src/bin/dictate-engine"
            loader = importlib.machinery.SourceFileLoader("te_vad", path)
            spec = importlib.util.spec_from_loader(loader.name, loader)
            cls.engine = importlib.util.module_from_spec(spec)
            loader.exec_module(cls.engine)
        cls.wav = os.path.join(cls.tmp.name, "sample.wav")
        open(cls.wav, "wb").write(b"0" * 16000)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_vad_disabled_by_default(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("DICTATE_VAD_MODEL", None)
            cmd = self.engine.local_transcribe_cmd(self.wav, "prompt", "en")
        self.assertNotIn("--vad", cmd)

    def test_vad_enabled_when_model_exists(self):
        vad = os.path.join(self.tmp.name, "vad.bin")
        open(vad, "wb").write(b"x")
        with patch.dict(os.environ, {"DICTATE_VAD_MODEL": vad}):
            cmd = self.engine.local_transcribe_cmd(self.wav, "prompt", "hi")
        self.assertIn("--vad", cmd)
        self.assertIn("-vm", cmd)
        self.assertIn(vad, cmd)

    def test_vad_ignored_when_model_missing(self):
        with patch.dict(os.environ, {"DICTATE_VAD_MODEL": os.path.join(self.tmp.name, "missing.bin")}):
            cmd = self.engine.local_transcribe_cmd(self.wav, "prompt", "hi")
        self.assertNotIn("--vad", cmd)


if __name__ == "__main__":
    unittest.main()
