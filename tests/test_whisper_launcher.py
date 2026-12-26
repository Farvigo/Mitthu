import os
from pathlib import Path
import subprocess
import tempfile
import unittest

LAUNCHER = Path(__file__).resolve().parents[1] / "src/bin/mitthu-whisper"


class WhisperLauncherTests(unittest.TestCase):
    def test_missing_paths_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, MITTHU_WHISPER_DIR=tmp)
            env.pop("MITTHU_WHISPER_SERVER", None)
            env.pop("MITTHU_WHISPER_MODEL", None)
            result = subprocess.run([str(LAUNCHER)], env=env, capture_output=True)
            self.assertNotEqual(result.returncode, 0)

    def test_custom_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            server = root / "server"
            model = root / "model"
            server.write_text("#!/bin/sh\nexit 0\n")
            server.chmod(0o700)
            model.touch()
            env = dict(os.environ, MITTHU_WHISPER_SERVER=str(server),
                       MITTHU_WHISPER_MODEL=str(model))
            subprocess.run([str(LAUNCHER)], env=env, check=True, capture_output=True)
