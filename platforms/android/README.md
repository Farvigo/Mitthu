# Mitthu for Android — input method prototype

This is a native Android input method using the device's on-device speech recognizer. It requires Android 12 or newer and an installed on-device recognition language pack. Availability and Hinglish accuracy depend on the device. No cloud fallback is enabled.

Build with Android Studio or JDK 17, Gradle 8.9 and Android SDK 35:

```sh
cd platforms/android
gradle :app:assembleDebug
```

Install the resulting debug APK on a test device. Open Mitthu, grant microphone permission, enable the keyboard, then select it in a text field. Password fields disable dictation. Recognition results are committed only to the field that started the session.

This prototype has not been built or tested on Android. Device testing, accessibility review, language-pack setup and release signing remain pending.
