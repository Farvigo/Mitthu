# Mitthu Voice Bubble for Android

Android 12+ accessibility bubble (v0.10.0 debug build, target SDK 36). Tap the parrot beside a focused text field, speak, then tap ✓. Tap × to cancel. Drag the bubble vertically to reposition it; the position is remembered. No keyboard switching is required.

## Setup

1. Open Mitthu and allow microphone access.
2. Tap **Enable voice bubble**, then enable **Mitthu Voice Bubble** in Android Accessibility settings. Sideloaded apps may require Android's restricted-settings approval first (App info → ⋮ → Allow restricted settings).
3. Open a text field in another app and tap the parrot. In Mitthu settings choose **Auto** (default; English + Hindi + mixed Hinglish, each language in its own script), **English**, **Hindi** (Devanagari), or **Hinglish** (Hindi + English switching written in Roman script).
4. On Android 13+, use **Download speech languages for this mode** in Mitthu to request every needed offline recognition pack (Auto and Hinglish need both Hindi and English India).

Accessibility access lets Mitthu inspect focused fields and request paste. The service checks field focus and password flags without reading or saving field text, except for the short learning window below. Dictation uses Android's on-device recognizer when available. Recognition availability depends on the phone and installed language packs. On Android 14+, Auto and Hinglish use the recognizer's automatic language detection and switching between Hindi and English; older Android versions fall back to one language. Inserting uses the system clipboard, replacing its current contents. Some apps do not expose editable fields or support paste. If the focused field changes or paste fails, the draft remains in memory for up to 90 seconds from recognition. Return to the original field and tap Retry, tap Copy to use the clipboard, or tap × to discard. Copying or pasting replaces clipboard contents. Clipboard lifetime is controlled separately by Android.

## Vocabulary and learning

Mitthu self-learns from your own edits. After it inserts text, it watches only that same field for up to 60 seconds. If you fix a word (for example retype a name with the right spelling or capitals), Mitthu saves the corrected word in a private vocabulary. Rules: 1–3 words, 3–40 characters, similar spelling or a capitals-only fix, no stopwords or partial words. It never saves full field text and never adds global replacement rules on its own.

Saved words do two things. They restore exact spelling and capitals in later dictations, and on Android 13+ they are sent to the on-device recognizer as hint words. Learning is on by default; turn it off with **Learn corrections automatically (vocabulary only)**. Use **Add a word**, **Undo last learned word**, or **Clear vocabulary** to manage the list. The vocabulary lives in app-private storage, is excluded from backups, and is never sent over the network (the app has no INTERNET permission).

## Script and privacy

Auto defaults to the original script on Android. Turn on **Write Hindi in Roman letters in Auto** for Roman output. Hinglish always uses Roman letters. Hindi always keeps Devanagari. Use **Try a sample without the mic** to check formatting and recovery without adding a history entry.

Counts and saved texts are separate and both default off. History keeps the most recent 50 inserted texts in app-private storage excluded from backups. Disabling saving leaves earlier entries available. Use **Clear history and counts** to erase those entries after confirmation. No audio or text from other fields is stored.

After changing the desktop Roman Hindi tables, run `python3 -B scripts/sync-hinglish.py` at the repository root before building.

The previous keyboard/IME experiment was removed; the supported input path is the accessibility bubble. The app declares only the microphone permission and has no INTERNET permission.

## Build and test

Use JDK 17, Android SDK 36 (platform 36, build-tools 36.0.0) and the included Gradle wrapper (Gradle 8.9).

```sh
cd platforms/android
./gradlew :app:testDebugUnitTest :app:lintDebug :app:assembleDebug
```

The APK is under `app/build/outputs/apk/debug/app-debug.apk`. Debug builds use the local Android debug keystore; release signing remains pending.
