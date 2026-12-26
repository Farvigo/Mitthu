# Release license review

- The project includes an MIT license. Confirm ownership and permission to license the original scripts and icon before making the repository public.
- The local whisper.cpp checkout contains an MIT license. Mitthu does not bundle its source or binaries. If distributing them later, include applicable notices and review the exact build dependencies.
- Model weights are excluded. Verify the license and redistribution terms for each model before distributing any weights.
- GTK, PyGObject, evdev, PipeWire and ydotool are external dependencies. Review the licenses of the versions and packages used if distributing a bundled build.
- Cloud providers have separate service terms. Review their data handling and usage terms before release.

Public release remains pending review of the above and end-to-end desktop testing.
