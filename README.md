# Mitthu

![Mitthu icon](assets/icons/256x256.png)

Mitthu is a Linux desktop dictation toolkit. Tap Right Ctrl to start or stop recording. It shows a floating preview, transcribes the recording, optionally polishes the text, and pastes into the window that was focused when dictation started. A RODE Wireless GO II trigger is optional. The `mitthu-focusd` service tracks the focused window through AT-SPI, because some apps keep a stale active flag.

## Requirements

- Linux with systemd user services, PipeWire, WirePlumber and a graphical session.
- Python 3 with PyGObject, GTK 3 and evdev bindings.
- PipeWire utilities (`pw-record`, `pw-link`, `wpctl`), Bash, flock, D-Bus, and ydotool with its daemon.
- Optional desktop tools include notify-send, wl-clipboard, Zenity and xdg-open.
- For local STT, build whisper.cpp separately and provide its model and binaries. Models are excluded here.

The scripts target Linux. No distro has been tested end to end in this project. Package names and permissions vary by distribution. GTK tray support requires a StatusNotifierItem host. Wayland compositors may restrict overlay positioning and text injection.

## Install

1. Install the dependencies using your distribution's package manager. Ensure the system Python can import `gi` and `evdev`.
2. Run `./install.sh` from this directory. It copies scripts to `~/.local/lib/mitthu/bin`, user units to the XDG config directory, and the desktop entry and icons to the XDG data directory. It refuses to overwrite existing Mitthu targets and does not start services. To update an existing install without touching `~/.config/mitthu` settings, run `./install.sh --update`, then restart the services (for example from Settings → Status).
3. Configure a working ydotool daemon and its socket for your user. The engine expects `$XDG_RUNTIME_DIR/.ydotool_socket`.
4. For local STT, put whisper.cpp under `~/.local/share/mitthu/whisper.cpp` with `build/bin/whisper-cli`, `build/bin/whisper-server` and a model. The shipped default is `models/ggml-small-q5_1.bin`; the CLI also accepts `models/ggml-base.en.bin` as a fallback. For another location, set `MITTHU_WHISPER_DIR` in a systemd user service drop-in for both `mitthu-whisper` and `mitthu-key`. The Whisper service also accepts `MITTHU_WHISPER_SERVER`, `MITTHU_WHISPER_MODEL` and `MITTHU_WHISPER_THREADS`. Keep paths local and use absolute paths in drop-ins. The key service passes the directory to the engine for CLI fallback. Direct launches can inherit the same environment. Mitthu does not download binaries or models.
5. Open Mitthu from the app grid. Configure the engine and preview. Live preview has a separate language setting: explicit Hindi/Hinglish or English is much faster than auto-detect; choose Off if local preview competes with final transcription on slower machines. For cloud mode, enter your own provider credentials in Settings or set the provider environment variables in the service environment. The settings UI stores credentials locally in `~/.config/mitthu/providers.env`. Restrict access to your user.
6. Reload and start the desired services.

```bash
systemctl --user daemon-reload
systemctl --user enable --now mitthu-pill mitthu-key mitthu-tray mitthu-focusd
# Optional, after installing the local server and model
systemctl --user enable --now mitthu-whisper
# Optional, for the RODE hardware trigger
systemctl --user enable --now mitthu-rode
```

Right Ctrl requires read access to keyboard input devices. Membership in the input group can grant access to **all** keystrokes. Review your distribution's device permissions before granting access. The hotkey listener reads events to detect the trigger. Optional learning also reads mapped keystrokes after a dictation session to infer corrections. Learning is off by default. The listener cannot reliably identify password fields. Leave learning off for sensitive work.

## Cloud and local data

Cloud mode tries Groq, Cloudflare, Gemini, then local Whisper when configured. Audio and prompt hints can go to the selected cloud provider. Groq preview can send audio during recording if enabled. Optional polish sends text and vocabulary hints to Groq. Choose offline mode and local preview to keep recognition and polish local. Check your provider's data terms before using sensitive material.

Settings, vocabulary and credentials live under `$XDG_CONFIG_HOME/mitthu` (normally `~/.config/mitthu`). Runtime audio, logs, sockets and recent text are stored under `$XDG_RUNTIME_DIR/mitthu`. Temporary audio is cleaned up on normal exit. Logs may contain operational details; `focus.log` records window titles for debugging and is mode 600. Text logging is off by default. Learning history can contain transcript tails when enabled. Clear runtime logs, focus titles and recent text from Settings → Status → Clear logs & recent text. No user data or models are included in this repository.

Dictation pastes through the system clipboard. Mitthu snapshots plain-text clipboard contents before pasting and restores them after a successful paste; if insertion fails, the transcript stays on the clipboard so you can paste it manually.

Internal command names and `DICTATE_*` settings retain their original names. Run `~/.local/lib/mitthu/bin/dictate` to toggle recording. Use `MITTHU_DEVA2ROMAN` only if you separately provide a trusted transliteration executable. The original compiled helper is excluded.

## Checks

```bash
python3 -B -m unittest discover -s tests
./scripts/check.sh   # Python + optional Android unit tests, lint and debug build
```

These checks use synthetic data and do not call cloud providers or capture audio. A real desktop session is needed to verify hotkeys, text insertion, tray and overlay behavior. Android checks need `ANDROID_HOME` and JDK 17; `GRADLE_BIN` can point at a local Gradle 8.9 binary instead of downloading the wrapper distribution.
