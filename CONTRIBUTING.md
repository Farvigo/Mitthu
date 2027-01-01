# Help improve Mitthu

Try a sentence in a blank note. Use invented names and numbers. If the output differs from what you expected, open a [bug report](https://github.com/Farvigo/Mitthu/issues/new/choose). Include the language mode, OS, version and whether it went wrong during recognition, writing or paste.

For a spelling change, start with a short example in the Python tests. Roman Hindi has multiple valid spellings. Explain the region or convention and check that English words still pass through. After changing the mapping, run `python3 -B scripts/sync-hinglish.py` and include the generated Android table.

Before submitting a pull request run `bash scripts/check.sh`. Mention any skipped checks. For Android changes use the [Android build guide](platforms/android/README.md) and report your device test separately. Keep contributions small and use the repository MIT license.

Keep recordings, private messages, logs, keys and customer data out of public reports. For security issues see [SECURITY.md](SECURITY.md).
