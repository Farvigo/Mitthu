#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
echo "== Python checks =="
python3 -B -m unittest discover -s tests

echo "== Shell syntax =="
bash -n src/bin/dictate install.sh uninstall.sh scripts/check.sh

echo "== Android checks =="
android="$root/platforms/android"
if [[ -n "${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}" && -x "$android/gradlew" ]]; then
  (
    cd "$android"
    # Use local Gradle when provided to avoid a wrapper download.
    if [[ -n "${GRADLE_BIN:-}" ]]; then
      "$GRADLE_BIN" --no-daemon testDebugUnitTest lintDebug assembleDebug
    else
      ./gradlew --no-daemon testDebugUnitTest lintDebug assembleDebug
    fi
  )
else
  echo "Skipping Android build: set ANDROID_HOME and use platforms/android/gradlew (JDK 17)."
fi
