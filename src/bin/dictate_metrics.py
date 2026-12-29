#!/usr/bin/env python3
"""Privacy-safe performance instrumentation for Mitthu.

Records STT latency per provider, AI polishing latency, total stop-to-paste
latency, CPU/RAM consumption, and provider failures/fallbacks.

Privacy guarantees:
- Never records transcripts, prompts, API keys, or raw audio content.
- Only records provider names, model names, latencies (seconds), audio
  durations (seconds), success/failure booleans, fallback counts, CPU time,
  and RSS peak.
- All metrics are written to an owner-only (mode 600) JSON file under the
  XDG runtime directory.
"""
import json
import os
import resource
import threading
import time
from contextlib import contextmanager

HOME = os.path.expanduser("~")
RUNTIME_DIR = os.path.join(
    os.environ.get("XDG_RUNTIME_DIR", f"/tmp/mitthu-runtime-{os.getuid()}"),
    "mitthu",
)
METRICS_PATH = os.path.join(RUNTIME_DIR, "metrics.json")
MAX_METRICS_BYTES = 2 * 1024 * 1024


def _now():
    return time.monotonic()


class MetricsCollector:
    """Thread-safe privacy-safe metrics collector."""

    def __init__(self, path=METRICS_PATH):
        self.path = path
        self._lock = threading.Lock()
        self._data = {
            "schema": 1,
            "created_at": time.time(),
            "sessions": [],
            "providers": {},
            "polish": [],
            "fallbacks": [],
            "cpu_ram_samples": [],
        }
        self._session = None
        self._load()

    def _load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                return
            for key in ("sessions", "polish", "fallbacks", "cpu_ram_samples"):
                if key in data and isinstance(data[key], list):
                    self._data[key] = data[key]
            if "providers" in data and isinstance(data["providers"], dict):
                self._data["providers"] = data["providers"]
        except (OSError, ValueError):
            pass

    def _save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = f"{self.path}.tmp.{os.getpid()}"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2)
            os.chmod(tmp, 0o600)
            os.replace(tmp, self.path)
        except OSError:
            try:
                if os.path.exists(tmp):
                    os.unlink(tmp)
            except OSError:
                pass

    @staticmethod
    def _rusage_sample():
        ru = resource.getrusage(resource.RUSAGE_SELF)
        return {
            "user_cpu_secs": ru.ru_utime,
            "system_cpu_secs": ru.ru_stime,
            "rss_kb": ru.ru_maxrss,
            "ts": time.time(),
        }

    def start_session(self, session_id, engine_pref, lang, max_secs):
        with self._lock:
            self._session = {
                "session_id": session_id,
                "engine_pref": engine_pref,
                "lang": lang,
                "max_secs": max_secs,
                "started_at": time.time(),
                "rusage_start": self._rusage_sample(),
                "stt_events": [],
                "polish_events": [],
                "fallbacks": [],
                "total_stop_to_paste_secs": None,
                "success": None,
            }
            return self._session

    def record_stt(self, provider, model, latency_secs, success, audio_secs=None,
                   fallback_from=None, error_type=None, is_preview=False):
        event = {
            "provider": provider,
            "model": model,
            "latency_secs": round(latency_secs, 4),
            "success": bool(success),
            "audio_secs": round(audio_secs, 3) if audio_secs is not None else None,
            "ts": time.time(),
            "is_preview": bool(is_preview),
        }
        if fallback_from is not None:
            event["fallback_from"] = fallback_from
        if error_type is not None:
            event["error_type"] = error_type

        with self._lock:
            agg = self._data["providers"].setdefault(provider, {
                "calls": 0, "successes": 0, "failures": 0,
                "total_latency_secs": 0.0,
            })
            agg["calls"] += 1
            if success:
                agg["successes"] += 1
            else:
                agg["failures"] += 1
            agg["total_latency_secs"] = round(agg.get("total_latency_secs", 0.0) + latency_secs, 4)
            if self._session is not None:
                self._session["stt_events"].append(event)
                if fallback_from is not None:
                    self._session["fallbacks"].append({
                        "from": fallback_from,
                        "to": provider,
                        "is_preview": bool(is_preview),
                        "ts": time.time(),
                    })
            self._save()

    def record_polish(self, latency_secs, success, model=None, fallback_from=None,
                      error_type=None, is_preview=False):
        event = {
            "latency_secs": round(latency_secs, 4),
            "success": bool(success),
            "model": model,
            "ts": time.time(),
            "is_preview": bool(is_preview),
        }
        if fallback_from is not None:
            event["fallback_from"] = fallback_from
        if error_type is not None:
            event["error_type"] = error_type

        with self._lock:
            self._data["polish"].append(event)
            if self._session is not None:
                self._session["polish_events"].append(event)
            self._save()

    def record_fallback(self, from_provider, to_provider, is_preview=False):
        entry = {
            "from": from_provider,
            "to": to_provider,
            "is_preview": bool(is_preview),
            "ts": time.time(),
        }
        with self._lock:
            self._data["fallbacks"].append(entry)
            if self._session is not None:
                self._session["fallbacks"].append(entry)
            self._save()

    def record_total_stop_to_paste(self, latency_secs, success):
        with self._lock:
            if self._session is not None:
                self._session["total_stop_to_paste_secs"] = round(latency_secs, 4)
                self._session["success"] = bool(success)
                self._session["rusage_end"] = self._rusage_sample()
                self._session["ended_at"] = time.time()
                self._data["sessions"].append(self._session)
                self._session = None
            self._save()

    def record_cpu_ram(self, label="sample"):
        with self._lock:
            sample = self._rusage_sample()
            sample["label"] = label
            self._data["cpu_ram_samples"].append(sample)
            if self._session is not None:
                self._session.setdefault("cpu_ram_samples", []).append(sample)
            self._save()

    def get_summary(self):
        with self._lock:
            providers = {}
            for provider, p in self._data["providers"].items():
                calls = p["calls"]
                providers[provider] = {
                    "calls": calls,
                    "successes": p["successes"],
                    "failures": p["failures"],
                    "success_rate": round(p["successes"] / calls, 4) if calls else 0.0,
                    "avg_latency_secs": round(p["total_latency_secs"] / calls, 4) if calls else 0.0,
                }
            polish_count = len(self._data["polish"])
            polish_success = sum(1 for p in self._data["polish"] if p["success"])
            polish_latencies = [p["latency_secs"] for p in self._data["polish"] if p["success"]]
            total_sessions = len(self._data["sessions"])
            total_latencies = [
                s["total_stop_to_paste_secs"]
                for s in self._data["sessions"]
                if s.get("total_stop_to_paste_secs") is not None
            ]
            return {
                "schema": 1,
                "total_sessions": total_sessions,
                "providers": providers,
                "total_fallbacks": len(self._data["fallbacks"]),
                "polish": {
                    "calls": polish_count,
                    "successes": polish_success,
                    "success_rate": round(polish_success / polish_count, 4) if polish_count else 0.0,
                    "avg_latency_secs": round(sum(polish_latencies) / len(polish_latencies), 4) if polish_latencies else 0.0,
                },
                "stop_to_paste": {
                    "sessions": len(total_latencies),
                    "avg_secs": round(sum(total_latencies) / len(total_latencies), 4) if total_latencies else 0.0,
                    "max_secs": round(max(total_latencies), 4) if total_latencies else 0.0,
                    "min_secs": round(min(total_latencies), 4) if total_latencies else 0.0,
                },
            }

    @contextmanager
    def time_stt(self, provider, model, audio_secs=None, fallback_from=None, is_preview=False):
        start = _now()
        error_type = None
        success = False
        try:
            yield
            success = True
        except Exception as exc:
            error_type = type(exc).__name__
            raise
        finally:
            latency = _now() - start
            self.record_stt(provider, model, latency, success, audio_secs=audio_secs,
                            fallback_from=fallback_from, error_type=error_type,
                            is_preview=is_preview)

    @contextmanager
    def time_polish(self, model=None, fallback_from=None, is_preview=False):
        start = _now()
        error_type = None
        success = False
        try:
            yield
            success = True
        except Exception as exc:
            error_type = type(exc).__name__
            raise
        finally:
            latency = _now() - start
            self.record_polish(latency, success, model=model, fallback_from=fallback_from,
                               error_type=error_type, is_preview=is_preview)


metrics = MetricsCollector()
