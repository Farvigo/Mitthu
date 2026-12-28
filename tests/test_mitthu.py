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
            if not path.is_file():
                continue
            if path.suffix == ".py" or path.read_bytes().startswith(b"#!/usr/bin/env python"):
                with self.subTest(path=path.name):
                    compile(path.read_text(), str(path), "exec")

    def test_focus_json_and_clipboard_helpers(self):
        import json
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {
            "HOME": tmp, "XDG_CONFIG_HOME": tmp, "XDG_RUNTIME_DIR": tmp
        }):
            runtime = Path(tmp) / "mitthu"
            runtime.mkdir()
            (runtime / "focus.json").write_text(json.dumps({"identity": "1:/w", "monitor": [0, 0, 800, 600]}))
            engine = load_script("dictate-engine")
            self.assertEqual(engine.tracked_focus(), ("1:/w", [0, 0, 800, 600]))
            self.assertEqual(engine.tracked_monitor("1:/w"), [0, 0, 800, 600])

    def test_dictate_wrapper_does_not_execute_settings(self):
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            conf = root / "config" / "mitthu"
            runtime = root / "run"
            fakebin = root / "bin"
            conf.mkdir(parents=True); runtime.mkdir(); fakebin.mkdir()
            marker = root / "pwned"
            (conf / "settings.env").write_text(
                f"DICTATE_PAUSE_MEDIA=$(touch {marker})\n"
            )
            for name, body in {
                "wpctl": "#!/bin/sh\necho 'Volume: 0.00 [MUTED]'\n",
                "notify-send": "#!/bin/sh\nexit 0\n",
            }.items():
                path = fakebin / name
                path.write_text(body)
                path.chmod(0o755)
            env = os.environ.copy()
            env.update({
                "HOME": str(root), "XDG_CONFIG_HOME": str(root / "config"),
                "XDG_RUNTIME_DIR": str(runtime),
                "PATH": f"{fakebin}:{env.get('PATH', '/usr/bin:/bin')}",
            })
            result = subprocess.run(["bash", str(BIN / "dictate")], env=env,
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0)
            self.assertFalse(marker.exists())
            self.assertIn("mic muted, not recording", (runtime / "dictate" / "log").read_text())

    def test_icons(self):
        import struct
        for size in (16, 24, 32, 48, 64, 128, 256, 512):
            data = (ROOT / "assets" / "icons" / f"{size}x{size}.png").read_bytes()
            self.assertEqual(struct.unpack(">II", data[16:24]), (size, size))

    def test_install_and_uninstall_preserve_config(self):
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = root / "config"
            data = root / "data"
            user_conf = config / "mitthu"
            user_conf.mkdir(parents=True)
            sentinel = user_conf / "settings.env"
            sentinel.write_text("DICTATE_LANG=auto\n")
            env = os.environ.copy()
            env.update({
                "HOME": str(root),
                "XDG_CONFIG_HOME": str(config),
                "XDG_DATA_HOME": str(data),
            })
            inst = subprocess.run(["bash", str(ROOT / "install.sh")], env=env,
                                  capture_output=True, text=True, timeout=15)
            self.assertEqual(inst.returncode, 0, inst.stderr)
            self.assertTrue((root / ".local" / "lib" / "mitthu" / "bin" / "dictate").is_file())
            self.assertTrue((data / "applications" / "mitthu.desktop").is_file())
            self.assertTrue((config / "systemd" / "user" / "mitthu-key.service").is_file())
            self.assertTrue((data / "icons" / "hicolor" / "256x256" / "apps" / "mitthu.png").is_file())

            uninst = subprocess.run(["bash", str(ROOT / "uninstall.sh"), "--no-stop"], env=env,
                                    capture_output=True, text=True, timeout=15)
            self.assertEqual(uninst.returncode, 0, uninst.stderr)
            self.assertFalse((root / ".local" / "lib" / "mitthu").exists())
            self.assertFalse((data / "applications" / "mitthu.desktop").exists())
            self.assertFalse((config / "systemd" / "user" / "mitthu-key.service").exists())
            self.assertFalse((data / "icons" / "hicolor" / "256x256" / "apps" / "mitthu.png").exists())
            self.assertTrue(sentinel.is_file())
            self.assertEqual(sentinel.read_text(), "DICTATE_LANG=auto\n")


if __name__ == "__main__":
    unittest.main()
