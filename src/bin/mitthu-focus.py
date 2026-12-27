"""Track, inspect or restore a window through AT-SPI without reading its text."""
import json
import os
import subprocess
import sys
import time

RUNTIME_DIR = os.path.join(os.environ.get("XDG_RUNTIME_DIR", f"/tmp/mitthu-runtime-{os.getuid()}"), "mitthu")
TRACK_PATH = os.path.join(RUNTIME_DIR, "focus.json")
FOCUS_LOG_PATH = os.path.join(RUNTIME_DIR, "focus.log")
MAX_FOCUS_LOG_BYTES = 65536
MAX_ALT_TAB_ATTEMPTS = 3


def _atspi():
    import gi
    gi.require_version("Atspi", "2.0")
    from gi.repository import Atspi
    return Atspi


def windows():
    Atspi = _atspi()
    desktop = Atspi.get_desktop(0)
    if desktop is None:
        return
    for i in range(desktop.get_child_count()):
        try:
            app = desktop.get_child_at_index(i)
            if (app.get_name() or "").lower() in ("gnome-shell", "mitthu"):
                continue
            for j in range(min(app.get_child_count(), 100)):
                window = app.get_child_at_index(j)
                pid, path = window.get_process_id(), window.path
                if pid > 0 and path:
                    yield f"{pid}:{path}", window, window.get_state_set().contains(Atspi.StateType.ACTIVE)
        except Exception:
            continue


def identity_of(accessible):
    try:
        pid, path = accessible.get_process_id(), accessible.path
        if pid > 0 and path:
            return f"{pid}:{path}"
    except Exception:
        pass
    return None


def read_tracked_info():
    try:
        with open(TRACK_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def read_tracked():
    ident = read_tracked_info().get("identity")
    return ident if isinstance(ident, str) and ident else None


def tracked_monitor(identity):
    data = read_tracked_info()
    if identity and data.get("identity") == identity:
        monitor = data.get("monitor")
        if (isinstance(monitor, list) and len(monitor) == 4
                and all(isinstance(v, int) for v in monitor)):
            return monitor
    return None


def write_tracked(identity, app="", name="", monitor=None):
    os.makedirs(RUNTIME_DIR, exist_ok=True)
    tmp = f"{TRACK_PATH}.tmp.{os.getpid()}"
    data = {"identity": identity, "app": app, "name": name, "ts": time.time()}
    if monitor:
        try:
            data["monitor"] = [int(v) for v in monitor]
        except (TypeError, ValueError):
            pass
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f)
        os.chmod(tmp, 0o600)
        os.replace(tmp, TRACK_PATH)
    except OSError:
        pass


def clear_tracked(identity=None):
    try:
        if identity is not None and read_tracked() != identity:
            return
        os.unlink(TRACK_PATH)
    except OSError:
        pass


def pick_active(live, tracked):
    """Pick the focused window even when stale ACTIVE flags stay set.

    live is a list of (identity, is_active). tracked is the last window seen
    gaining focus by the tracker. Stale ACTIVE flags never clear on some apps,
    so the tracker value wins while that window still exists.
    """
    live_ids = {identity for identity, _ in live}
    if tracked and tracked in live_ids:
        return tracked
    active = {identity for identity, active in live if active}
    if len(active) == 1:
        return next(iter(active))
    return None


def active_window():
    live = [(identity, active) for identity, _, active in windows()]
    return pick_active(live, read_tracked())


def _ydotool_env():
    env = os.environ.copy()
    env.setdefault(
        "YDOTOOL_SOCKET",
        os.path.join(os.environ.get("XDG_RUNTIME_DIR", f"/tmp/mitthu-runtime-{os.getuid()}"), ".ydotool_socket"),
    )
    return env


def _send_alt_tab():
    try:
        result = subprocess.run(
            ["ydotool", "key", "56:1", "15:1", "15:0", "56:0"],
            env=_ydotool_env(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3,
        )
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _wait_tracked(identity, timeout):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if read_tracked() == identity:
            return True
        time.sleep(0.05)
    return False


def focus_window(identity):
    if read_tracked() == identity:
        return True
    live = list(windows())
    # Never cycle the desktop for a window that has already closed.
    if not any(candidate == identity for candidate, _, _ in live):
        return False
    # AT-SPI grab_focus works for GTK apps only.
    for candidate, window, _ in live:
        if candidate != identity:
            continue
        try:
            component = window.get_component_iface()
            if component and component.grab_focus() and _wait_tracked(identity, 0.5):
                return True
        except Exception:
            pass
        break
    # Chromium and Electron apps ignore grab_focus. Cycle windows with
    # Alt+Tab until the focus tracker sees the start window again.
    for _ in range(MAX_ALT_TAB_ATTEMPTS):
        if read_tracked() == identity:
            return True
        if not _send_alt_tab():
            return False
        if _wait_tracked(identity, 0.5):
            return True
    return False


def _monitor_from_extents(ext):
    try:
        import gi
        gi.require_version("Gdk", "3.0")
        from gi.repository import Gdk
        display = Gdk.Display.get_default()
        if display is None:
            return None
        cx, cy = ext.x + ext.width // 2, ext.y + ext.height // 2
        best = None
        for i in range(display.get_n_monitors()):
            g = display.get_monitor(i).get_geometry()
            rect = (g.x, g.y, g.width, g.height)
            if g.x <= cx < g.x + g.width and g.y <= cy < g.y + g.height:
                return list(rect)
            dist = min(abs(cx - g.x), abs(cx - (g.x + g.width))) + min(
                abs(cy - g.y), abs(cy - (g.y + g.height)))
            if best is None or dist < best[0]:
                best = (dist, rect)
        return list(best[1]) if best else None
    except Exception:
        return None


def _monitor_for_window(accessible):
    try:
        Atspi = _atspi()
        component = accessible.get_component_iface()
        if component:
            box = component.get_extents(Atspi.CoordType.SCREEN)
            if box.width > 0 and box.height > 0:
                return _monitor_from_extents(box)
    except Exception:
        pass
    return None


def monitor_for(identity):
    """Return the geometry [x, y, w, h] of the monitor that holds the window."""
    for candidate, window, _ in windows():
        if candidate == identity:
            return _monitor_for_window(window)
    return None


def run_tracker():
    Atspi = _atspi()
    from gi.repository import GLib

    os.makedirs(RUNTIME_DIR, exist_ok=True)
    listeners = []
    last_log = {"key": None, "ts": 0.0}

    def write_focus_log(app, name):
        key = (app, name)
        now = time.monotonic()
        if last_log["key"] == key and now - last_log["ts"] < 0.5:
            return
        last_log["key"] = key
        last_log["ts"] = now
        try:
            if os.path.getsize(FOCUS_LOG_PATH) > MAX_FOCUS_LOG_BYTES:
                os.unlink(FOCUS_LOG_PATH)
        except OSError:
            pass
        try:
            fd = os.open(FOCUS_LOG_PATH, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            with os.fdopen(fd, "a", encoding="utf-8") as lf:
                lf.write(f"{time.strftime('%H:%M:%S')} {app} | {name}\n")
            os.chmod(FOCUS_LOG_PATH, 0o600)
        except OSError:
            pass

    def on_event(ev):
        try:
            src = ev.source
            if src is None:
                return False
            ident = identity_of(src)
            if not ident:
                return False
            if ev.type == "window:deactivate":
                clear_tracked(ident)
                return False
            if ev.type == "object:state-changed:active":
                if int(ev.detail1) != 1:
                    return False
            elif ev.type != "window:activate":
                return False
            parent = src.get_parent()
            if parent is None or parent.get_role_name() != "application":
                return False
            app = parent.get_name() or ""
            if app.lower() in ("mitthu", "gnome-shell"):
                return False
            name = src.get_name() or ""
            write_tracked(ident, app, name, _monitor_for_window(src))
            write_focus_log(app, name)
        except Exception:
            pass
        return False

    for event_name in ("window:activate", "window:deactivate", "object:state-changed:active"):
        listener = Atspi.EventListener.new(on_event)
        listener.register(event_name)
        listeners.append(listener)

    live = list(windows())
    info = read_tracked_info()
    tracked_id = info.get("identity") if isinstance(info.get("identity"), str) else None
    refreshed = False
    if tracked_id:
        for ident, window, _ in live:
            if ident == tracked_id:
                write_tracked(ident, str(info.get("app", "")), str(info.get("name", "")),
                              _monitor_for_window(window))
                refreshed = True
                break
    if not refreshed:
        active = [(ident, window) for ident, window, is_active in live if is_active]
        if len(active) == 1:
            ident, window = active[0]
            write_tracked(ident, "", "", _monitor_for_window(window))
        elif tracked_id and not any(ident == tracked_id for ident, _, _ in live):
            clear_tracked(tracked_id)

    GLib.MainLoop().run()


if __name__ == "__main__":
    try:
        if len(sys.argv) == 3 and sys.argv[1] == "--focus":
            sys.exit(0 if focus_window(sys.argv[2]) else 1)
        if len(sys.argv) == 3 and sys.argv[1] == "--monitor":
            rect = monitor_for(sys.argv[2])
            if rect:
                print(f"{rect[0]} {rect[1]} {rect[2]} {rect[3]}")
                sys.exit(0)
            sys.exit(1)
        if len(sys.argv) == 2 and sys.argv[1] == "--track":
            run_tracker()
            sys.exit(0)
        identity = active_window()
        if identity:
            print(identity)
        else:
            sys.exit(1)
    except Exception:
        sys.exit(1)
