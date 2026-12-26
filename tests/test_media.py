import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

PATH = Path(__file__).resolve().parents[1] / "src/bin/dictate_media.py"
spec = importlib.util.spec_from_file_location("test_media_module", PATH)
media = importlib.util.module_from_spec(spec)
spec.loader.exec_module(media)


class MediaTests(unittest.TestCase):
    def test_pause_and_resume_only_playing(self):
        states = {"org.mpris.MediaPlayer2.a": "Playing", "org.mpris.MediaPlayer2.b": "Paused"}
        def bus(*args):
            if args[0] == "list":
                return "\n".join(states)
            player = args[1]
            if args[0] == "get-property":
                return 's "' + states[player] + '"'
            states[player] = "Paused" if args[-1] == "Pause" else "Playing"
            return ""
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(media, "RUNTIME", Path(tmp)), patch.object(media, "STATE", Path(tmp)/"paused"), \
                 patch.object(media, "bus", side_effect=bus), patch.object(media.time, "sleep"):
                media.pause()
                self.assertEqual(media.read_state(), ["org.mpris.MediaPlayer2.a"])
                self.assertTrue(media.resume())
                self.assertEqual(states["org.mpris.MediaPlayer2.a"], "Playing")
                self.assertEqual(states["org.mpris.MediaPlayer2.b"], "Paused")

    def test_failed_resume_keeps_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(media, "RUNTIME", Path(tmp)), patch.object(media, "STATE", Path(tmp)/"paused"), \
                 patch.object(media, "bus", return_value=None), patch.object(media.time, "sleep"):
                media.write_state(["org.mpris.MediaPlayer2.a"])
                self.assertFalse(media.resume())
                self.assertEqual(len(media.read_state()), 1)
