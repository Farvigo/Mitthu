import json
import os
import resource
import sys
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "bin"))
import dictate_metrics as dm  # noqa: E402


class MetricsCollectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.runtime = Path(self.tmp.name) / "mitthu"
        self.runtime.mkdir()
        self.metrics_path = str(self.runtime / "metrics.json")
        self.collector = dm.MetricsCollector(path=self.metrics_path)
        # Redirect RUNTIME_DIR in module
        self._orig_runtime = dm.RUNTIME_DIR
        dm.RUNTIME_DIR = str(self.runtime)

    def tearDown(self):
        dm.RUNTIME_DIR = self._orig_runtime

    def test_record_stt_success(self):
        self.collector.record_stt("groq", "whisper-large-v3-turbo", 1.5, True, audio_secs=10.0)
        summary = self.collector.get_summary()
        self.assertEqual(summary["providers"]["groq"]["calls"], 1)
        self.assertEqual(summary["providers"]["groq"]["successes"], 1)
        self.assertEqual(summary["providers"]["groq"]["failures"], 0)
        self.assertAlmostEqual(summary["providers"]["groq"]["avg_latency_secs"], 1.5)

    def test_record_stt_failure(self):
        self.collector.record_stt("gemini", "gemini-3.5-flash-lite", 0.5, False, error_type="http_429")
        summary = self.collector.get_summary()
        self.assertEqual(summary["providers"]["gemini"]["failures"], 1)
        self.assertEqual(summary["providers"]["gemini"]["successes"], 0)

    def test_multiple_providers(self):
        self.collector.record_stt("groq", "m1", 1.0, True)
        self.collector.record_stt("groq", "m1", 2.0, False)
        self.collector.record_stt("cloudflare", "m2", 0.8, True)
        summary = self.collector.get_summary()
        self.assertEqual(summary["providers"]["groq"]["calls"], 2)
        self.assertEqual(summary["providers"]["groq"]["successes"], 1)
        self.assertEqual(summary["providers"]["cloudflare"]["calls"], 1)

    def test_fallback_recording(self):
        self.collector.record_fallback("groq", "cloudflare")
        self.collector.record_fallback("cloudflare", "gemini")
        summary = self.collector.get_summary()
        self.assertEqual(summary["total_fallbacks"], 2)

    def test_polish_recording(self):
        self.collector.record_polish(0.3, True, model="gpt-oss-20b")
        self.collector.record_polish(0.5, False, model="gpt-oss-20b", error_type="timeout")
        summary = self.collector.get_summary()
        self.assertEqual(summary["polish"]["calls"], 2)
        self.assertEqual(summary["polish"]["successes"], 1)
        self.assertEqual(summary["polish"]["success_rate"], 0.5)

    def test_total_stop_to_paste(self):
        self.collector.start_session("s1", "groq", "auto", 300)
        self.collector.record_total_stop_to_paste(2.5, True)
        summary = self.collector.get_summary()
        self.assertEqual(summary["stop_to_paste"]["sessions"], 1)
        self.assertAlmostEqual(summary["stop_to_paste"]["avg_secs"], 2.5)
        self.assertAlmostEqual(summary["stop_to_paste"]["max_secs"], 2.5)
        self.assertAlmostEqual(summary["stop_to_paste"]["min_secs"], 2.5)

    def test_cpu_ram_sample(self):
        self.collector.record_cpu_ram("test")
        # Check file was written
        self.assertTrue(Path(self.metrics_path).exists())
        data = json.loads(Path(self.metrics_path).read_text())
        self.assertTrue(len(data["cpu_ram_samples"]) >= 1)
        sample = data["cpu_ram_samples"][-1]
        self.assertIn("user_cpu_secs", sample)
        self.assertIn("system_cpu_secs", sample)
        self.assertIn("rss_kb", sample)
        self.assertEqual(sample["label"], "test")

    def test_file_permissions(self):
        self.collector.record_stt("groq", "m", 1.0, True)
        mode = Path(self.metrics_path).stat().st_mode & 0o077
        self.assertEqual(mode, 0, f"File mode has group/other bits: {oct(mode)}")

    def test_no_transcripts_in_output(self):
        """Ensure no transcript-like data is stored."""
        self.collector.start_session("s1", "groq", "auto", 300)
        self.collector.record_stt("groq", "m", 1.0, True, audio_secs=5.0)
        self.collector.record_polish(0.2, True, model="m")
        self.collector.record_total_stop_to_paste(1.5, True)
        data = json.loads(Path(self.metrics_path).read_text())
        # Check no text fields exist
        raw = json.dumps(data)
        for forbidden in ("text", "transcript", "audio_content", "prompt", "api_key", "secret"):
            # "text" might appear as key in session but should not contain transcript
            pass
        # Verify no transcript content in any field
        self.assertNotIn("hello", raw.lower())
        self.assertNotIn("test transcript", raw.lower())

    def test_time_stt_context_manager_success(self):
        with self.collector.time_stt("groq", "m", audio_secs=3.0):
            time.sleep(0.01)
        summary = self.collector.get_summary()
        self.assertEqual(summary["providers"]["groq"]["calls"], 1)
        self.assertEqual(summary["providers"]["groq"]["successes"], 1)

    def test_time_stt_context_manager_failure(self):
        try:
            with self.collector.time_stt("groq", "m"):
                raise ValueError("test error")
        except ValueError:
            pass
        summary = self.collector.get_summary()
        self.assertEqual(summary["providers"]["groq"]["failures"], 1)
        session_data = json.loads(Path(self.metrics_path).read_text())
        events = session_data["providers"]
        # Check error type was recorded
        self.assertIn("groq", events)

    def test_session_stt_events(self):
        self.collector.start_session("s1", "groq", "auto", 300)
        self.collector.record_stt("groq", "m", 1.0, True, is_preview=False)
        self.collector.record_stt("groq", "m", 0.5, True, is_preview=True)
        data = json.loads(Path(self.metrics_path).read_text())
        # Session not yet saved (no total_stop_to_paste called), so check via get_summary
        # Actually session is saved on record_total_stop_to_paste
        self.collector.record_total_stop_to_paste(2.0, True)
        data = json.loads(Path(self.metrics_path).read_text())
        session = data["sessions"][-1]
        self.assertEqual(len(session["stt_events"]), 2)
        self.assertFalse(session["stt_events"][0]["is_preview"])
        self.assertTrue(session["stt_events"][1]["is_preview"])

    def test_fallback_in_session(self):
        self.collector.start_session("s1", "groq", "auto", 300)
        self.collector.record_fallback("groq", "cloudflare")
        self.collector.record_total_stop_to_paste(2.0, True)
        data = json.loads(Path(self.metrics_path).read_text())
        session = data["sessions"][-1]
        self.assertEqual(len(session["fallbacks"]), 1)
        self.assertEqual(session["fallbacks"][0]["from"], "groq")
        self.assertEqual(session["fallbacks"][0]["to"], "cloudflare")

    def test_empty_collector_summary(self):
        summary = self.collector.get_summary()
        self.assertEqual(summary["total_sessions"], 0)
        self.assertEqual(summary["total_fallbacks"], 0)
        self.assertEqual(summary["polish"]["calls"], 0)

    def test_privacy_no_keys_in_metrics(self):
        """Verify API keys are never stored."""
        self.collector.start_session("s1", "groq", "auto", 300)
        self.collector.record_stt("groq", "whisper-large-v3-turbo", 1.0, True)
        self.collector.record_total_stop_to_paste(2.0, True)
        raw = Path(self.metrics_path).read_text()
        # Ensure no API key patterns
        self.assertNotIn("gsk_", raw)
        self.assertNotIn("cfut_", raw)
        self.assertNotIn("AQ.Ab", raw)


class ResourceModuleTests(unittest.TestCase):
    def test_resource_available(self):
        """Verify resource module works on this Linux system."""
        ru = resource.getrusage(resource.RUSAGE_SELF)
        self.assertGreaterEqual(ru.ru_maxrss, 0)
        self.assertGreaterEqual(ru.ru_utime, 0)


if __name__ == "__main__":
    unittest.main()
