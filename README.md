# Mitthu

![Mitthu icon](assets/icons/256x256.png)

Open-source, local-first voice dictation for **Linux** and **Android** with first-class **English, Hindi (Devanagari), and Hinglish (Romanized)** support.

- **Linux desktop:** Tap Right Ctrl to start or stop recording. Shows a floating preview, transcribes locally with `whisper.cpp` (or optional BYOK cloud providers), and pastes back into the focused window (`mitthu-focusd` tracks focus via AT-SPI). Optional RODE Wireless GO II trigger.
- **Android (beta):** Floating Accessibility voice bubble for Android 12+ with zero `INTERNET` permission. Download the signed APK from [Releases](https://github.com/Farvigo/Mitthu/releases) and see [platforms/android/README.md](platforms/android/README.md) for setup.
- **Windows:** Early prototype in [platforms/windows/](platforms/windows/README.md) (in progress separately).

## Requirements

- Linux with systemd user services, PipeWire, WirePlumber and a graphical session.
- Python 3 with PyGObject, GTK 3 and evdev bindings.
- PipeWire utilities (`pw-record`, `pw-link`, `wpctl`), Bash, flock, D-Bus, and ydotool with its daemon.
- Optional desktop tools include notify-send, wl-clipboard, Zenity and xdg-open.
- For local STT, build whisper.cpp separately and provide its model and binaries. Models are excluded here.

The scripts target Linux. Tested on a PipeWire + Wayland setup, not yet across every distro. Package names and permissions vary by distribution. GTK tray support requires a StatusNotifierItem host. Wayland compositors may restrict overlay positioning and text injection.

## Install

1. Install the dependencies using your distribution's package manager. Ensure the system Python can import `gi` and `evdev`.
2. Run `./install.sh` from this directory. It copies scripts to `~/.local/lib/mitthu/bin`, user units to the XDG config directory, and the desktop entry and icons to the XDG data directory. It refuses to overwrite existing Mitthu targets and does not start services. To update an existing install without touching `~/.config/mitthu` settings, run `./install.sh --update`, then restart the services (for example from Settings → Status).
3. Configure a working ydotool daemon and its socket for your user. The engine expects `$XDG_RUNTIME_DIR/.ydotool_socket`.
4. For local STT, put whisper.cpp under `~/.local/share/mitthu/whisper.cpp` with `build/bin/whisper-cli`, `build/bin/whisper-server` and a model. The shipped default is `models/ggml-small-q5_1.bin`; the CLI also accepts `models/ggml-base.en.bin` as a fallback. For another location, set `MITTHU_WHISPER_DIR` in a systemd user service drop-in for both `mitthu-whisper` and `mitthu-key`. The Whisper service also accepts `MITTHU_WHISPER_SERVER`, `MITTHU_WHISPER_MODEL` and `MITTHU_WHISPER_THREADS`. Keep paths local and use absolute paths in drop-ins. The key service passes the directory to the engine for CLI fallback. Direct launches can inherit the same environment. Mitthu does not download binaries or models.
5. Open Mitthu from the app grid. Configure the engine and preview. Live preview has a separate language setting: explicit Hindi/Hinglish or English is much faster than auto-detect; choose Off if local preview competes with final transcription on slower machines. For cloud mode, enter your own provider credentials in Settings or set the provider environment variables in the service environment. The settings UI stores credentials locally in `~/.config/mitthu/providers.env`. Restrict access to your user.
6. Reload and start the desired services.

To remove Mitthu later without deleting `~/.config/mitthu` or local models/history, run `./uninstall.sh` (pass `--no-stop` if systemd is not active).

```bash
systemctl --user daemon-reload
systemctl --user enable --now mitthu-pill mitthu-key mitthu-tray mitthu-focusd
# Optional, after installing the local server and model
systemctl --user enable --now mitthu-whisper
# Optional, for the RODE hardware trigger
systemctl --user enable --now mitthu-rode
```

Right Ctrl requires read access to keyboard input devices. Membership in the input group can grant access to **all** keystrokes. Review your distribution's device permissions before granting access. The hotkey listener reads events to detect the trigger. Optional learning also reads mapped keystrokes after a dictation session to infer corrections. Learning is off by default. The listener cannot reliably identify password fields. Leave learning off for sensitive work.

## Waiting, cancellation and voice edits

- Tap Right Ctrl to start, then again to stop. While waiting for recognition, tap it again to start local Whisper immediately. A cloud request already in progress can still finish first.
- Press Esc during recording or processing to cancel. This requires the updated keyboard service. Esc also reaches the focused app. Once a paste shortcut has been sent, cancellation cannot undo it.
- Voice commands are optional in Settings. A command with its own text can insert a new result. A rewrite of the last dictation opens a review window with Copy and Cancel (requires Zenity). Select the original yourself before pasting. Use the editor’s Undo command for reversals.
- Persistent dictation history and transcript storage are off by default. Enabling them stores data in the Mitthu folder under the XDG data directory. Temporary recovery text is separate.

## Script and private history

Choose Hinglish for Roman output on both devices. In Auto, **Write Hindi in Roman letters in Auto** changes only the writing system. The laptop starts with it on and the phone starts with it off to preserve existing behavior. The shared conversion rules apply to Hindi text before optional custom styles, vocabulary and cloud editing. An explicit MITTHU_DEVA2ROMAN override can change laptop output.

Counting and saving are independent. Both default off. **History & stats** shows up to 50 recent saved texts. Existing entries remain when you switch saving off. Clear them separately with the confirmation button. Files are owner-only, not encrypted. Failed laptop insertions can leave temporary recovery text and a clipboard copy. Voice editing and auto-learning use temporary session text. Use Settings → Status to clear recent text separately.

## Cloud and local data

See [PRIVACY.md](PRIVACY.md) for the full privacy summary for both Linux and Android (zero `INTERNET` permission).

Cloud mode tries configured providers in order (Groq, Cloudflare, Gemini). For clips up to 10 seconds, local Whisper starts alongside pending cloud recognition after about 0.8 seconds. The first usable response wins. This can use extra CPU and skip optional polish. Longer recordings fall back locally after cloud failures unless you request local recognition earlier. Audio and prompt hints can go to the selected cloud provider. Groq preview can send audio during recording if enabled. Optional polish sends text and vocabulary hints to Groq. Choose offline mode and local preview to keep recognition and polish local. Check your provider's data terms before using sensitive material.

Settings, vocabulary and credentials live under `$XDG_CONFIG_HOME/mitthu` (normally `~/.config/mitthu`). Runtime audio, logs, sockets and recent text are stored under `$XDG_RUNTIME_DIR/mitthu`. Temporary audio is cleaned up on normal exit. Logs may contain operational details; `focus.log` records window titles for debugging and is mode 600. Text logging is off by default. Learning history can contain transcript tails when enabled. Clear runtime logs, focus titles and recent text from Settings → Status → Clear logs & recent text. No user data or models are included in this repository.

Dictation pastes through the system clipboard. Mitthu snapshots plain-text clipboard contents before pasting and restores them after a successful paste; if insertion fails, the transcript stays on the clipboard so you can paste it manually.

Internal command names and `DICTATE_*` settings retain their original names. Run `~/.local/lib/mitthu/bin/dictate` to toggle recording. Use `MITTHU_DEVA2ROMAN` only if you separately provide a trusted transliteration executable. The original compiled helper is excluded.

## Checks

```bash
python3 -B -m unittest discover -s tests
./scripts/check.sh   # Python + optional Android unit tests, lint and debug build
```

These checks use synthetic data and do not call cloud providers or capture audio. A real desktop session is needed to verify hotkeys, text insertion, tray and overlay behavior. Android checks need `ANDROID_HOME` and JDK 17; `GRADLE_BIN` can point at a local Gradle 8.9 binary instead of downloading the wrapper distribution.
