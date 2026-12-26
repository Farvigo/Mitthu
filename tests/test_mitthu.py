import importlib.machinery
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "src" / "bin"


def load_script(name):
    loader = importlib.machinery.SourceFileLoader("mitthu_test_" + name.replace("-", "_"), str(BIN / name))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class MitthuTests(unittest.TestCase):
    def test_defaults_and_gemini_header(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {
            "HOME": tmp, "XDG_CONFIG_HOME": tmp, "XDG_RUNTIME_DIR": tmp
        }):
            common = load_script("dictate_common.py")
            self.assertEqual(common.read_settings()["DICTATE_AUTO_LEARN"], "0")
            engine = load_script("dictate-engine")
            response = MagicMock()
            response.__enter__.return_value.read.return_value = b'{"candidates":[{"content":{"parts":[{"text":"synthetic result"}]}}]}'
            with patch.object(engine.urllib.request, "urlopen", return_value=response) as request:
                result = engine.gemini_transcribe(b"synthetic audio", "test-only", [])
            req = request.call_args.args[0]
            self.assertNotIn("test-only", req.full_url)
            self.assertEqual(req.get_header("X-goog-api-key"), "test-only")
            self.assertEqual(result, "synthetic result")

    def test_source_compiles(self):
        for path in BIN.iterdir():
            if path.suffix == ".py" or path.read_bytes().startswith(b"#!/usr/bin/env python"):
                with self.subTest(path=path.name):
                    compile(path.read_text(), str(path), "exec")

    def test_icons(self):
        import struct
        for size in (16, 24, 32, 48, 64, 128, 256, 512):
            data = (ROOT / "assets" / "icons" / f"{size}x{size}.png").read_bytes()
            self.assertEqual(struct.unpack(">II", data[16:24]), (size, size))


if __name__ == "__main__":
    unittest.main()
