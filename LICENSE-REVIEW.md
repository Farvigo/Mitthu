# Release license review

## Completed checks (28 Dec 2026)

- **License file:** MIT license is present in `LICENSE`.
- **Secrets & PII scan:** Full git history and working tree scanned — no API keys, tokens, keystore files, or personal paths found.
- **whisper.cpp:** Local checkout uses an MIT license; Mitthu does **not** bundle its source or binaries. If distributing them later, include applicable notices and review the exact build dependencies.
- **Model weights:** Excluded from the repository. Verify the license and redistribution terms for each model before distributing any weights.
- **External dependencies:** GTK, PyGObject, evdev, PipeWire, and ydotool are external dependencies. Review package licenses if distributing a bundled build later.
- **Cloud providers & privacy:** Cloud providers have separate service terms; documented in `README.md` and `PRIVACY.md`.

## Sign-off before going public

- [x] Confirmed by Chintamani Jaipuri on 28 Dec 2026: original scripts and `assets/icons/` are owned by the author and cleared for MIT release.
