import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "src" / "bin"


def load_vocab():
    loader = importlib.machinery.SourceFileLoader("mitthu_test_vocab", str(BIN / "dictate-vocab"))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class LearningTests(unittest.TestCase):
    def setUp(self):
        self.vocab = load_vocab()
        self.tmp = tempfile.TemporaryDirectory()
        self.conf = self.tmp.name
        self.addCleanup(self.tmp.cleanup)

    def test_learns_tail_correction_as_vocabulary(self):
        entry = self.vocab.detect_and_learn(
            "meeting at the farvgo", 6, "Farvigo", conf_dir=self.conf, notify=False)
        self.assertIsNotNone(entry)
        self.assertEqual(entry["right"], "Farvigo")
        self.assertEqual(entry["wrong"], "farvgo")
        self.assertFalse(entry["added_rule"])
        words = Path(self.conf, "words.txt").read_text().split()
        self.assertEqual(words, ["Farvigo"])
        self.assertFalse(Path(self.conf, "replacements.txt").exists())
        history = json.loads(Path(self.conf, "learned.json").read_text())
        self.assertEqual(len(history), 1)

    def test_learns_capitals_only_retype(self):
        entry = self.vocab.detect_and_learn(
            "send it to farvigo", 7, "Farvigo", conf_dir=self.conf, notify=False)
        self.assertIsNotNone(entry)
        self.assertEqual(entry["right"], "Farvigo")
        self.assertEqual(Path(self.conf, "words.txt").read_text().split(), ["Farvigo"])

    def test_capitals_only_to_lowercase_is_ignored(self):
        entry = self.vocab.detect_and_learn(
            "send it to Farvigo", 7, "farvigo", conf_dir=self.conf, notify=False)
        self.assertIsNone(entry)

    def test_bulk_word_delete_accepts_long_word(self):
        long_word = "Chintamani"
        session = f"hello from {long_word}"
        self.assertIsNone(self.vocab.detect_and_learn(
            session, 1, "Chintamanl", conf_dir=self.conf, notify=False))
        entry = self.vocab.detect_and_learn(
            session, 1, "Chintamanl", conf_dir=self.conf, notify=False, bulk=True)
        self.assertIsNotNone(entry)
        self.assertEqual(Path(self.conf, "words.txt").read_text().split(), ["Chintamanl"])

    def test_rejects_unsafe_corrections(self):
        cases = [
            ("this is the word", 4, "other"),      # not similar
            ("hello wor", 3, "world"),             # prefix, not full word
            ("say hai now", 3, "nahi"),            # stopword
            ("no change here", 4, "here"),         # already correct
            ("tiny", 4, "tx"),                     # too short
        ]
        for text, bs, typed in cases:
            with self.subTest(typed=typed):
                self.assertIsNone(self.vocab.detect_and_learn(
                    text, bs, typed, conf_dir=self.conf, notify=False))

    def test_cli_learn_event_and_undo(self):
        with patch.dict(os.environ, {"DICTATE_CONF_DIR": self.conf}):
            code = self.vocab.main(["learn-event", "check the farvgo", "6", "Farvigo", "", "0"])
            self.assertEqual(code, 0)
            self.assertEqual(Path(self.conf, "words.txt").read_text().strip(), "Farvigo")
            self.assertEqual(self.vocab.main(["undo"]), 0)
            self.assertEqual(Path(self.conf, "words.txt").read_text().strip(), "")


if __name__ == "__main__":
    unittest.main()
