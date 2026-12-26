"""Pause and resume MPRIS players without logging media metadata."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

RUNTIME = Path(os.environ.get("XDG_RUNTIME_DIR", f"/tmp/mitthu-runtime-{os.getuid()}")) / "mitthu"
STATE = RUNTIME / "paused"
OBJECT = "/org/mpris/MediaPlayer2"
INTERFACE = "org.mpris.MediaPlayer2.Player"
PREFIX = "org.mpris.MediaPlayer2."


def bus(*args):
    try:
        result = subprocess.run(["busctl", "--user", *args], capture_output=True,
                                text=True, timeout=2)
        return result.stdout.strip() if result.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def status(player):
    value = bus("get-property", player, OBJECT, INTERFACE, "PlaybackStatus")
    return {"s \"Playing\"": "playing", "s \"Paused\"": "paused",
            "s \"Stopped\"": "stopped"}.get(value)


def read_state():
    try:
        return [p for p in STATE.read_text().splitlines() if p.startswith(PREFIX)]
    except FileNotFoundError:
        return []


def write_state(players):
    RUNTIME.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=RUNTIME)
    with os.fdopen(fd, "w") as f:
        f.write("".join(p + "\n" for p in players))
    os.replace(name, STATE)


def pause():
    listing = bus("list", "--no-legend") or ""
    saved = read_state()
    for line in listing.splitlines():
        player = line.split()[0] if line.split() else ""
        if not player.startswith(PREFIX) or player in saved or status(player) != "playing":
            continue
        # Save before the call so a crash can still be recovered.
        write_state([*saved, player])
        if bus("call", player, OBJECT, INTERFACE, "Pause") is not None:
            saved.append(player)
        else:
            write_state(saved)


def resume():
    pending = read_state()
    if not pending:
        return True
    for _ in range(2):
        remaining = []
        for player in pending:
            state = status(player)
            if state in ("playing", "stopped"):
                continue
            if state == "paused":
                bus("call", player, OBJECT, INTERFACE, "Play")
                time.sleep(0.2)
                if status(player) == "paused":
                    bus("call", player, OBJECT, INTERFACE, "PlayPause")
                    time.sleep(0.2)
                state = status(player)
                if state in ("playing", "stopped"):
                    continue
            remaining.append(player)
        pending = remaining
        write_state(pending)
        if not pending:
            return True
        time.sleep(0.3)
    return False


if __name__ == "__main__":
    if sys.argv[1:] == ["pause"]:
        pause()
    elif sys.argv[1:] == ["resume"]:
        sys.exit(0 if resume() else 1)
    else:
        sys.exit(2)
