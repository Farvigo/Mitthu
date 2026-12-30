# Mitthu Privacy Policy

Mitthu is designed to keep your voice and text on your own device by default. It does not include analytics, advertising, telemetry, or developer-operated cloud servers.

## Android (`app.farvigo.mitthu`)

- **No network permission:** The Android app does **not** declare `android.permission.INTERNET`. It cannot send audio, text, or diagnostics over the network.
- **Permissions declared:**
  - `RECORD_AUDIO` — used only while you actively tap the Mitthu bubble to dictate.
  - `BIND_ACCESSIBILITY_SERVICE` — used to locate the focused text field, check whether it is a password field, and paste your recognized text via the clipboard. Mitthu does **not** read or save text from other fields or apps.
- **Vocabulary and learning:** On by default. After a successful insertion, Mitthu watches only that same non-password field for up to 60 seconds. If you correct a word, the corrected word (and the wrong form) is saved in app-private storage; full field text is not saved. Saved words restore spelling and capitals in later dictations and, on Android 13+, are passed to the on-device recognizer as hint words. The new word is shown in a short toast. Turn learning off, add a word, undo the last learned word, or clear the vocabulary in Mitthu settings. The vocabulary is never sent over the network.
- **Speech recognition:** Uses Android's on-device `SpeechRecognizer` when available. Offline language packs are downloaded directly by Android itself when you request them.
- **Backups:** Android cloud backup is disabled (`android:allowBackup="false"`).
- **Clipboard:** Inserting dictated text uses the system clipboard and replaces its current contents. On Android 13+, Mitthu marks clipboard items with the `IS_SENSITIVE` flag when copying/pasting. If insertion fails or the field changes, the draft stays in memory only for up to 90 seconds from recognition.
- **History & counts:** Both default **off**. When enabled, counts and up to 50 recent inserted texts are stored in app-private storage (not encrypted beyond Android's app sandbox). Turning saving off leaves previously saved entries until you clear them from **Clear history and counts**.
- **No audio retention:** Audio is not recorded to files or stored after recognition.

## Linux Desktop

- **Local-first by default:** Offline mode uses a local `whisper.cpp` server/CLI running on your machine. No audio leaves the computer in offline mode.
- **Optional cloud providers (BYOK):** If you choose cloud mode and supply your own API keys (Groq, Cloudflare, or Gemini), keys are stored locally in `~/.config/mitthu/providers.env` (mode `600`). When cloud mode is active:
  - Audio and optional prompt hints are sent to the configured provider(s) in order (Groq, Cloudflare, Gemini).
  - Groq live preview (if enabled) may send audio during recording.
  - Optional Smart Polish sends recognized text and vocabulary hints to Groq.
  - Review each provider's own privacy and data retention terms before using cloud mode for sensitive material.
- **Logging, history & learning defaults:**
  - `DICTATE_LOG_TEXT`, persistent dictation history, usage counts, voice commands, and auto-learning all default **off**. Auto-learning (when enabled) watches your keystrokes for 60 seconds after a dictation, adds corrected words and capitals to the local vocabulary, and never creates replacement rules on its own. Use `dictate-vocab undo` to remove the last learned word.
  - When persistent history is enabled, up to 50 recent entries are stored owner-only (not encrypted at rest) under the XDG data directory.
  - Temporary audio files are removed on normal exit.
  - Runtime logs live under `$XDG_RUNTIME_DIR/mitthu`. `focus.log` is mode `600`, rotated, and stores window titles for focus-restore debugging; clear runtime logs, focus titles, and recent text from **Settings → Status → Clear logs & recent text**.
- **Clipboard:** Mitthu snapshots plain-text clipboard contents before pasting and restores them after a successful paste. If paste fails, the transcript remains on the clipboard so you can paste manually.
- **Input group & hotkey access:** Right Ctrl detection requires read access to Linux keyboard input devices (commonly via the `input` group), which can grant access to **all** keystrokes. Review your distribution's permission model carefully. Optional auto-learning (off by default) reads keystrokes after dictation to infer corrections and cannot reliably detect password fields — leave it off for sensitive work.

## Contact

Questions or security reports can be opened as an issue in this repository.
