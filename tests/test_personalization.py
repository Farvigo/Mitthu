import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_engine_features import load_engine


class PersonalizationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.e = load_engine(temp.name)

    def record(self, counts, text):
        with patch.dict(os.environ, {"DICTATE_SAVE_STATS": str(counts),
                                     "DICTATE_HISTORY_TEXT": str(text)}, clear=True):
            self.e.record_dictation_history("synthetic test", 2, "auto", "default", "editor")

    def test_counts_only(self):
        self.record(1, 0)
        self.assertFalse(Path(self.e.HISTORY_PATH).exists())
        stats = Path(self.e.STATS_PATH).read_text()
        self.assertNotIn("synthetic", stats)
        self.assertEqual(json.loads(stats)["total_words"], 2)

    def test_text_only_is_limited_and_private(self):
        for _ in range(55):
            self.record(0, 1)
        path = Path(self.e.HISTORY_PATH)
        self.assertFalse(Path(self.e.STATS_PATH).exists())
        self.assertEqual(path.stat().st_mode & 0o077, 0)
        self.assertEqual(len(json.loads(path.read_text())), 50)
        self.assertEqual(json.loads(path.read_text())[-1]["text"], "synthetic test")
        previous = path.read_bytes()
        self.record(0, 0)
        self.assertEqual(path.read_bytes(), previous)

    def test_output_preference_does_not_change_recognition(self):
        src = "कल meeting ५ बजे है।"
        for mode, auto, roman in [("auto", "0", False), ("auto", "1", True),
                                  ("hi", "1", False), ("hinglish", "0", True)]:
            with self.subTest(mode=mode, auto=auto), patch.dict(os.environ, {
                    "DICTATE_LANG": mode, "DICTATE_AUTO_ROMAN": auto}):
                result = self.e.postprocess_basic(src, [])
                final = self.e.features.process_dictation(result, mode=self.e.output_mode())
                self.assertEqual(final, "kal meeting 5 baje hai." if roman else src)
                if mode == "auto":
                    self.assertEqual(self.e.features.language_for_whisper(mode), "auto")
