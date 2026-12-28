import datetime
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "bin"))
import mitthu_features as f  # noqa: E402


class RomanizationTests(unittest.TestCase):
    def test_common_hindi_sentence_becomes_natural_roman_hinglish(self):
        source = "नमस्ते, मैं ठीक हूँ। आज मीटिंग है।"
        self.assertEqual(
            f.romanize_devanagari(source),
            "namaste, main theek hoon. aaj meeting hai.",
        )

    def test_mixed_devanagari_and_latin_keeps_latin_words(self):
        self.assertEqual(
            f.romanize_devanagari("मैं office जा रहा हूँ।"),
            "main office ja raha hoon.",
        )

    def test_latin_text_is_unchanged_and_empty_is_safe(self):
        self.assertEqual(f.romanize_devanagari("Hello, kaise ho?"), "Hello, kaise ho?")
        self.assertEqual(f.romanize_devanagari(""), "")
        self.assertIsNone(f.romanize_devanagari(None))

    def test_unknown_devanagari_still_uses_latin_only(self):
        result = f.romanize_devanagari("किताब मेज़ पर है")
        self.assertEqual(result, "kitaab mez par hai")
        self.assertFalse(any("\u0900" <= c <= "\u097f" for c in result))

    def test_auto_and_hinglish_and_english_use_roman_but_hindi_does_not(self):
        source = "कल मिलते हैं।"
        self.assertEqual(f.process_dictation(source, mode="auto"), "kal milte hain.")
        self.assertEqual(f.process_dictation(source, mode="hinglish"), "kal milte hain.")
        self.assertEqual(f.process_dictation(source, mode="english"), "kal milte hain.")
        self.assertEqual(f.process_dictation(source, mode="hi"), source)

    def test_whisper_language_mapping(self):
        self.assertEqual(f.language_for_whisper("auto"), "auto")
        self.assertEqual(f.language_for_whisper("en-IN"), "en")
        self.assertEqual(f.language_for_whisper("hi"), "hi")
        self.assertEqual(f.language_for_whisper("hinglish"), "auto")


class StyleTests(unittest.TestCase):
    def test_styles(self):
        source = "hello bhai. how are you?"
        self.assertEqual(f.apply_style(source, "default"), source)
        self.assertEqual(f.apply_style("hello bhai. how are you", "formal"),
                         "Hello bhai. How are you.")
        self.assertEqual(f.apply_style("hello bhai. how are you", "casual"),
                         "Hello bhai. How are you")
        self.assertEqual(f.apply_style("Hello Bhai! How are you?", "very_casual"),
                         "hello bhai! how are you")
        self.assertEqual(f.apply_style("hello bhai. how are you?", "excited"),
                         "Hello bhai! How are you?")
        self.assertEqual(f.apply_style("hello bhai. how are you", "excited"),
                         "Hello bhai! How are you!")
        self.assertEqual(f.apply_style("hello. how are you", "bullets"),
                         "- Hello\n- How are you")
        self.assertEqual(f.apply_style("i am ready", "email"), "I am ready.")

    def test_unknown_style_falls_back_to_default(self):
        self.assertEqual(f.apply_style("  hello  ", "unknown"), "hello")


class TextFeatureTests(unittest.TestCase):
    def test_snippets_are_single_pass_longest_first_and_case_insensitive(self):
        snips = [
            {"trigger": "my email", "expansion": "hello@example.com"},
            {"trigger": "hello@example.com", "expansion": "DO_NOT_RECURSE"},
            {"trigger": "my", "expansion": "WRONG"},
        ]
        self.assertEqual(
            f.expand_snippets("Send My Email now, my email.", snips),
            "Send hello@example.com now, hello@example.com.",
        )

    def test_snippet_file_round_trip_and_invalid_lines_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "snippets.txt")
            f.write_snippets(path, [
                {"trigger": "addr", "expansion": "12 Main Road"},
                {"trigger": "addr", "expansion": "duplicate ignored"},
                {"trigger": "", "expansion": "bad"},
                {"trigger": "x" * 61, "expansion": "too long trigger"},
            ])
            self.assertEqual(f.read_snippets(path), [
                {"trigger": "addr", "expansion": "12 Main Road"}
            ])
            self.assertEqual(os.stat(path).st_mode & 0o077, 0)

    def test_replacements_are_whole_word_and_dictionary_restores_case(self):
        self.assertEqual(
            f.apply_replacements("gonna go gonna!", [("gonna", "going to")]),
            "going to go going to!",
        )
        self.assertEqual(
            f.apply_dictionary("farvigo and FARVIGO work", ["Farvigo", "mitthu"]),
            "Farvigo and Farvigo work",
        )

    def test_full_pipeline_order(self):
        out = f.process_dictation(
            "मैं my email पर हूँ",
            mode="auto",
            style="formal",
            snippets=[{"trigger": "my email", "expansion": "farvigo email"}],
            replacements=[("farvigo", "Farvigo")],
            words=["Farvigo"],
        )
        self.assertEqual(out, "Main Farvigo email par hoon.")

    def test_history_and_stats(self):
        with tempfile.TemporaryDirectory() as tmp:
            history = os.path.join(tmp, "history.json")
            stats = os.path.join(tmp, "stats.json")
            day = datetime.datetime(2026, 12, 27, 10, 0, 0)
            f.append_history(history, "hello world", duration_secs=2, now=day,
                             app="editor", save_text=True)
            f.append_history(history, "secret words", duration_secs=1, now=day,
                             app="editor", save_text=False)
            rows = json.loads(Path(history).read_text())
            self.assertEqual(rows[0]["words"], 2)
            self.assertEqual(rows[0]["wpm"], 60)
            self.assertEqual(rows[0]["text"], "hello world")
            self.assertNotIn("text", rows[1])
            self.assertEqual(os.stat(history).st_mode & 0o077, 0)

            f.update_stats(stats, 10, 2, now=day, app="editor")
            f.update_stats(stats, 20, 4, now=day + datetime.timedelta(days=1), app="editor")
            loaded = json.loads(Path(stats).read_text())
            self.assertEqual(loaded["total_words"], 30)
            self.assertEqual(loaded["sessions"], 2)
            self.assertEqual(f.streak_days(loaded, now=day + datetime.timedelta(days=1)), 2)
            self.assertIn("Words dictated: 30", f.summarize_stats(loaded))
            self.assertIn("hello world", f.format_history(rows))
            f.clear_history(history)
            self.assertEqual(json.loads(Path(history).read_text()), [])


class CommandTests(unittest.TestCase):
    def test_english_and_hinglish_commands(self):
        cases = {
            "Make it formal, hello world": ("formal", "hello world"),
            "formal karo yaar": ("formal", "yaar"),
            "make it very casual: hi there": ("very_casual", "hi there"),
            "turn this into a list": ("bullets", ""),
            "grammar fix karo": ("fix_grammar", ""),
            "make it shorter: this is very long": ("shorten", "this is very long"),
            "translate this to hindi": ("translate_hindi", ""),
            "hindi mein badlo": ("translate_hindi", ""),
            "command make it excited: we won": ("excited", "we won"),
            "undo that": ("undo", ""),
            "last dictation hatao": ("undo", ""),
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(f.parse_command(raw), expected)

    def test_normal_dictation_is_not_a_command(self):
        self.assertEqual(
            f.parse_command("hello everyone this is normal dictation"),
            (None, "hello everyone this is normal dictation"),
        )
        self.assertEqual(
            f.parse_command("make sure to call tomorrow"),
            (None, "make sure to call tomorrow"),
        )

    def test_offline_rewrites_and_ai_only_commands(self):
        self.assertEqual(f.rewrite_text("hello there", "formal"), "Hello there.")
        self.assertEqual(f.rewrite_text("um i dont know, this is fine", "fix_grammar"),
                         "I don't know, this is fine.")
        self.assertEqual(f.rewrite_text("this is very very good", "shorten"),
                         "this is good.")
        self.assertIsNone(f.rewrite_text("hello", "translate_hindi"))
        self.assertTrue(f.command_requires_ai("translate_hindi"))
        self.assertIn("Hindi", f.command_instruction("translate_hindi"))


if __name__ == "__main__":
    unittest.main()
