#!/usr/bin/env python3
"""Shared paths, settings and service helpers for the mitthu suite."""
import os
import subprocess
import tempfile

HOME = os.path.expanduser("~")
CONF_DIR = os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.join(HOME, ".config")), "mitthu")
SETTINGS_PATH = os.path.join(CONF_DIR, "settings.env")
WORDS_PATH = os.path.join(CONF_DIR, "words.txt")
REPLS_PATH = os.path.join(CONF_DIR, "replacements.txt")
SNIPPETS_PATH = os.path.join(CONF_DIR, "snippets.txt")
LEARNED_PATH = os.path.join(CONF_DIR, "learned.json")
PROVIDERS_PATH = os.path.join(CONF_DIR, "providers.env")
DATA_DIR = os.path.join(os.environ.get("XDG_DATA_HOME", os.path.join(HOME, ".local", "share")), "mitthu")
HISTORY_PATH = os.path.join(DATA_DIR, "history.json")
STATS_PATH = os.path.join(DATA_DIR, "stats.json")
BIN_DIR = os.path.dirname(os.path.abspath(__file__))

DEFAULTS = {
    "DICTATE_LANG": "auto",
    "DICTATE_AUTO_ROMAN": "1",
    "DICTATE_SAVE_STATS": "0",
    "DICTATE_LIVE_PREVIEW": "local",
    "DICTATE_PREVIEW_LANG": "hi",
    "DICTATE_POLISH": "1",
    "DICTATE_PAUSE_MEDIA": "1",
    "DICTATE_ENGINE": "groq",
    "DICTATE_GROQ_MODEL": "whisper-large-v3-turbo",
    "DICTATE_GEMINI_MODEL": "gemini-3.5-flash-lite",
    "DICTATE_POLISH_MODEL": "openai/gpt-oss-20b",
    "DICTATE_MAX_SECS": "300",
    "DICTATE_AUTO_LEARN": "0",
    "DICTATE_LOG_TEXT": "0",
    "DICTATE_STYLE": "default",
    "DICTATE_COMMAND_MODE": "0",
    "DICTATE_SAVE_HISTORY": "0",
    "DICTATE_HISTORY_TEXT": "0",
}


def _read_env(path):
    out = {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                if k:
                    out[k] = v.strip().strip("\"'")
    except OSError:
        pass
    return out


def read_settings():
    d = dict(DEFAULTS)
    raw = _read_env(SETTINGS_PATH)
    for k, v in raw.items():
        if k.startswith("DICTATE_") and v != "":
            d[k] = v
    if "DICTATE_SAVE_STATS" not in raw:
        d["DICTATE_SAVE_STATS"] = d["DICTATE_SAVE_HISTORY"]
        if not is_on(d["DICTATE_SAVE_HISTORY"], False):
            d["DICTATE_HISTORY_TEXT"] = "0"
    return d


def write_settings(d):
    os.makedirs(CONF_DIR, exist_ok=True)
    ordered = []
    for k in DEFAULTS:
        if k in d:
            ordered.append((k, str(d[k])))
    for k in sorted(d):
        if k not in DEFAULTS and k.startswith("DICTATE_"):
            ordered.append((k, str(d[k])))
    fd, tmp = tempfile.mkstemp(prefix="settings.", suffix=".tmp", dir=CONF_DIR)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write("# Written by Mitthu Settings / tray\n")
            for k, v in ordered:
                clean = v.replace("\n", " ").replace("\r", " ").strip()
                f.write(f"{k}={clean}\n")
        os.chmod(tmp, 0o600)
        os.replace(tmp, SETTINGS_PATH)
    finally:
        try:
            if os.path.exists(tmp):
                os.unlink(tmp)
        except OSError:
            pass


def set_settings(**updates):
    d = read_settings()
    for k, v in updates.items():
        d[k] = str(v)
    write_settings(d)
    return d


def is_on(value, default=True):
    if value is None:
        return default
    return str(value).strip().lower() in ("1", "true", "yes", "on")


def svc_active(name):
    r = subprocess.run(["systemctl", "--user", "is-active", name], capture_output=True, text=True)
    return r.stdout.strip() == "active"


def svc_enabled(name):
    r = subprocess.run(["systemctl", "--user", "is-enabled", name], capture_output=True, text=True)
    return r.stdout.strip() in ("enabled", "static", "alias")


def set_service_enabled(name, on):
    verb = "enable" if on else "disable"
    subprocess.run(["systemctl", "--user", verb, name], capture_output=True, text=True)
    action = "start" if on else "stop"
    subprocess.run(["systemctl", "--user", action, name], capture_output=True, text=True)


def restart_services():
    units = ["mitthu-whisper", "mitthu-pill", "mitthu-key"]
    for name in ("mitthu-focusd", "mitthu-tray", "mitthu-rode"):
        if svc_active(name):
            units.append(name)
    subprocess.Popen(
        ["systemctl", "--user", "--no-block", "restart", *units],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
