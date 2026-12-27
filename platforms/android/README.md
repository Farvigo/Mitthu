# Mitthu Voice Bubble for Android

Android 12+ accessibility bubble (v0.9 debug build). Tap the parrot beside a focused text field, speak, then tap ✓. Tap × to cancel. Drag the bubble vertically to reposition it; the position is remembered. No keyboard switching is required.

## Setup

1. Open Mitthu and allow microphone access.
2. Tap **Enable voice bubble**, then enable **Mitthu Voice Bubble** in Android Accessibility settings. Sideloaded apps may require Android's restricted-settings approval first (App info → ⋮ → Allow restricted settings).
3. Open a text field in another app and tap the parrot. Choose Hindi/Hinglish or English in Mitthu settings. Roman Hindi is optional and experimental.
4. On Android 13+, use **Download selected speech language** in Mitthu to request the offline recognition pack for the selected language.

Accessibility access lets Mitthu inspect focused fields and request paste. The service checks field focus and password flags without reading or saving field text. Dictation uses Android's on-device recognizer when available. Recognition availability depends on the phone and installed language packs. Inserting uses the system clipboard, replacing its current contents. Some apps do not expose editable fields or support paste. If the focused field changes, Mitthu discards the result.

The previous keyboard/IME experiment was removed; the supported input path is the accessibility bubble. The app declares only the microphone permission and has no INTERNET permission.

## Build and test

Use JDK 17, Android SDK 35 and the included Gradle wrapper (Gradle 8.9).

```sh
cd platforms/android
./gradlew :app:testDebugUnitTest :app:lintDebug :app:assembleDebug
```

The APK is under `app/build/outputs/apk/debug/app-debug.apk`. Debug builds use the local Android debug keystore; release signing, an API 36 compile/target bump and live device verification remain pending.
