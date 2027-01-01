# First dictation checklist

Start with a blank note containing no sensitive text. Try “कल meeting है”. Hindi and Hinglish modes control the writing system. Speech recognition and spelling will vary by device.

## Android 12 and newer

1. Use the signed APK from [v0.11.0-beta](https://github.com/Farvigo/Mitthu/releases/tag/v0.11.0-beta). The SHA-256 of the APK is `75d52f460c87606431c5d2ce810d6533aed4668f7087b796d17f96e51d6bdbdf`. Compare it with `sha256sum mitthu-v0.11.0-beta-release.apk` on Linux before transferring.
2. Read [privacy and permissions](../PRIVACY.md). Microphone access is needed to speak. Accessibility lets the bubble check the focused field and request paste. Pasting replaces clipboard contents. Only grant access if you trust the build.
3. Follow the [setup steps](../platforms/android/README.md). Pick Hindi or Hinglish. Tap the parrot beside your note, speak and tap ✓. Cancel with ×.
4. If recognition fails, check your phone's on-device speech support and language packs. Try one language first. Automatic switching needs Android 14+ and recognizer support. The app has no INTERNET permission. Android manages language downloads separately.
5. If insertion fails, try a normal editable field in a notes app. Avoid password fields. To stop using the bubble, disable its service in Android Accessibility settings.

## Linux

Follow [Requirements and Install](../README.md#requirements). The installer does not fetch models or start services. Check the input-device warning before setting up Right Ctrl. A graphical desktop session is required.

- No response to Right Ctrl? Check `systemctl --user status mitthu-key` locally. Avoid sharing logs or window titles.
- No local recognition? Check the model and executable paths and `systemctl --user status mitthu-whisper`. Use a multilingual model for Hindi.
- Wrong script? Check the final language and Roman output settings separately from preview.
- No paste? Try a blank editor, check ydotool and focus tracking. A failed paste can leave text on the clipboard.

[Report an issue](https://github.com/Farvigo/Mitthu/issues/new/choose) with only a short synthetic example.
