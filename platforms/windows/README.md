# Mitthu for Windows — prototype

Requires Windows, Python 3 with Tk, FFmpeg with DirectShow, and a local whisper.cpp CLI and multilingual model. This prototype has not been run on Windows.

Set these environment variables in your terminal before running:

- `MITTHU_AUDIO_DEVICE` — DirectShow microphone device name
- `MITTHU_WHISPER_CLI` — absolute path to whisper-cli.exe
- `MITTHU_WHISPER_MODEL` — absolute path to a compatible model

Run `python platforms/windows/mitthu.py`. Tap and release Right Ctrl to toggle recording. Keep the original target window focused until insertion. The prototype uses local transcription, does not send audio to cloud providers, and removes temporary audio after processing.

The global hook ignores injected events and does not store keyboard input. Windows may block insertion into elevated applications. A tray menu, installer and signed build remain to be implemented and tested on Windows.
