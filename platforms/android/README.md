# Mitthu for Android — input method prototype

This is a native Android input method using the device's on-device speech recognizer. It requires Android 12 or newer and an installed on-device recognition language pack. Availability and Hinglish accuracy depend on the device. No cloud fallback is enabled.

Build with Android Studio or JDK 17, Gradle 8.9 and Android SDK 35:

```sh
cd platforms/android
gradle :app:assembleDebug
```

Install the resulting debug APK on a test device. Open Mitthu, grant microphone permission, enable the keyboard, then select it in a text field. Password fields disable dictation. Session tokens discard late recognition callbacks after the editor changes. An optional experimental Roman Hindi setting uses Android ICU transliteration and may need manual spelling corrections.

This prototype has not been built or tested on Android. Device testing, accessibility review, language-pack setup and release signing remain pending.
