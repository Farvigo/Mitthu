"""Windows dictation prototype. Requires Python, ffmpeg and whisper.cpp."""
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import queue
import re
import subprocess
import tempfile
import threading
import tkinter as tk


def polish(text):
    text = re.sub(r"(?<!\w)(?:um+|uh+|erm+|mmm+|hmm+)(?!\w)[,.!?…]*", " ", text, flags=re.I)
    text = re.sub(r"\s+([,.;!?])", r"\1", text)
    text = re.sub(r"([,;])\s*[,;]+", r"\1", text)
    text = re.sub(r"^[,.;:!?…\s]+", "", text)
    text = re.sub(r"\b(and|but|or|because|so|to)[.,]\s+(?=[a-z])", r"\1 ", text, flags=re.I)
    return re.sub(r"\s+", " ", re.sub(r"[,;]\s*$", ".", text)).strip()


def windows_api():
    user = ctypes.WinDLL("user32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    user.GetForegroundWindow.restype = wintypes.HWND
    return user, kernel


def type_unicode(user, text):
    ulong_ptr = ctypes.c_size_t
    class Keyboard(ctypes.Structure):
        _fields_ = [("vk", wintypes.WORD), ("scan", wintypes.WORD),
                    ("flags", wintypes.DWORD), ("time", wintypes.DWORD), ("extra", ulong_ptr)]
    class Mouse(ctypes.Structure):
        _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("data", wintypes.DWORD),
                    ("flags", wintypes.DWORD), ("time", wintypes.DWORD), ("extra", ulong_ptr)]
    class Hardware(ctypes.Structure):
        _fields_ = [("msg", wintypes.DWORD), ("low", wintypes.WORD), ("high", wintypes.WORD)]
    class Union(ctypes.Union):
        _fields_ = [("ki", Keyboard), ("mi", Mouse), ("hi", Hardware)]
    class Input(ctypes.Structure):
        _fields_ = [("type", wintypes.DWORD), ("u", Union)]
    data = text.encode("utf-16-le")
    events = []
    for i in range(0, len(data), 2):
        unit = int.from_bytes(data[i:i+2], "little")
        for flag in (4, 6):
            events.append(Input(1, Union(ki=Keyboard(0, unit, flag, 0, 0))))
    if events:
        arr = (Input * len(events))(*events)
        user.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(Input), ctypes.c_int]
        if user.SendInput(len(events), arr, ctypes.sizeof(Input)) != len(events):
            raise OSError("Text insertion blocked")


def hook_right_ctrl(user, kernel, events, ready):
    class Key(ctypes.Structure):
        _fields_ = [("vk", wintypes.DWORD), ("scan", wintypes.DWORD), ("flags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("extra", ctypes.c_size_t)]
    result_type = ctypes.c_ssize_t
    callback_type = ctypes.WINFUNCTYPE(result_type, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
    user.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
    user.CallNextHookEx.restype = result_type
    down = False
    chord = False
    @callback_type
    def callback(code, msg, ptr):
        nonlocal down, chord
        if code >= 0:
            k = ctypes.cast(ptr, ctypes.POINTER(Key)).contents
            if not k.flags & 0x10:  # Ignore injected events.
                right = k.vk == 0xA3 or (k.vk == 0x11 and k.flags & 1)
                if right and msg in (0x100, 0x104) and not down:
                    down, chord = True, False
                elif right and msg in (0x101, 0x105) and down:
                    if not chord:
                        events.put(("toggle", user.GetForegroundWindow()))
                    down = False
                elif down and not right:
                    chord = True
        return user.CallNextHookEx(None, code, msg, ptr)
    kernel.GetModuleHandleW.restype = wintypes.HMODULE
    kernel.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
    user.SetWindowsHookExW.argtypes = [ctypes.c_int, callback_type, wintypes.HINSTANCE, wintypes.DWORD]
    user.SetWindowsHookExW.restype = wintypes.HHOOK
    hook = user.SetWindowsHookExW(13, callback, kernel.GetModuleHandleW(None), 0)
    if not hook:
        events.put(("error", "Hotkey hook unavailable"))
        ready.set()
        return
    ready.set()
    msg = wintypes.MSG()
    while user.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        user.TranslateMessage(ctypes.byref(msg))
        user.DispatchMessageW(ctypes.byref(msg))
    user.UnhookWindowsHookEx(hook)


def main():
    if os.name != "nt":
        raise SystemExit("Run this prototype on Windows.")
    device = os.environ.get("MITTHU_AUDIO_DEVICE", "")
    cli = os.environ.get("MITTHU_WHISPER_CLI", "")
    model = os.environ.get("MITTHU_WHISPER_MODEL", "")
    if not device or not Path(cli).is_file() or not Path(model).is_file():
        raise SystemExit("Configure MITTHU_AUDIO_DEVICE, MITTHU_WHISPER_CLI and MITTHU_WHISPER_MODEL.")
    user, kernel = windows_api()
    events = queue.Queue()
    ready = threading.Event()
    hook = threading.Thread(target=hook_right_ctrl, args=(user, kernel, events, ready), daemon=True)
    hook.start()
    root = tk.Tk()
    root.title("Mitthu")
    icon = Path(__file__).resolve().parents[2] / "assets/icons/32x32.png"
    try:
        root._mitthu_icon = tk.PhotoImage(file=str(icon))
        root.iconphoto(True, root._mitthu_icon)
    except tk.TclError:
        pass
    root.geometry("280x90")
    label = tk.Label(root, text="Tap Right Ctrl to dictate")
    label.pack(padx=12, pady=20)
    recording = None
    temp = None
    target = None
    busy = False

    def transcribe(folder, hwnd):
        try:
            wav = Path(folder.name) / "recording.wav"
            run = subprocess.run([cli, "-m", model, "-f", str(wav), "-l", "auto", "-nt", "-np"],
                                 capture_output=True, text=True, timeout=180)
            if run.returncode:
                events.put(("error", "Transcription failed"))
            else:
                events.put(("text", (polish(run.stdout), hwnd)))
        except (OSError, subprocess.TimeoutExpired):
            events.put(("error", "Transcription failed"))
        finally:
            folder.cleanup()

    def poll():
        nonlocal recording, temp, target, busy
        try:
            while True:
                kind, value = events.get_nowait()
                if kind == "toggle" and not busy:
                    if recording is None:
                        target = value
                        temp = tempfile.TemporaryDirectory()
                        wav = str(Path(temp.name) / "recording.wav")
                        try:
                            recording = subprocess.Popen(
                                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "dshow",
                                 "-i", "audio=" + device, "-ac", "1", "-ar", "16000", "-y", wav],
                                stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                            label.config(text="Recording… tap Right Ctrl to stop")
                        except OSError:
                            temp.cleanup()
                            label.config(text="Audio capture unavailable")
                    else:
                        proc, folder, hwnd = recording, temp, target
                        recording = temp = None
                        busy = True
                        label.config(text="Transcribing…")
                        def finish():
                            try:
                                proc.communicate(input=b"q\n", timeout=5)
                            except subprocess.TimeoutExpired:
                                proc.kill()
                                proc.wait()
                            transcribe(folder, hwnd)
                        threading.Thread(target=finish, daemon=True).start()
                elif kind == "text":
                    busy = False
                    text, hwnd = value
                    if text and hwnd and user.GetForegroundWindow() == hwnd:
                        try:
                            type_unicode(user, text)
                            label.config(text="Inserted")
                        except OSError:
                            label.config(text="Insertion blocked")
                    else:
                        label.config(text="No text or focus changed")
                elif kind == "error":
                    busy = False
                    label.config(text=value)
        except queue.Empty:
            pass
        root.after(50, poll)

    def close():
        if recording is not None:
            recording.kill()
            recording.wait()
            temp.cleanup()
        root.destroy()
    root.protocol("WM_DELETE_WINDOW", close)
    root.after(50, poll)
    root.mainloop()


if __name__ == "__main__":
    main()
