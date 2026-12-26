"""Inspect or restore a window through AT-SPI without reading its text."""
import sys


def windows():
    import gi
    gi.require_version("Atspi", "2.0")
    from gi.repository import Atspi

    desktop = Atspi.get_desktop(0)
    if desktop is None:
        return
    for i in range(desktop.get_child_count()):
        try:
            app = desktop.get_child_at_index(i)
            for j in range(min(app.get_child_count(), 100)):
                window = app.get_child_at_index(j)
                pid, path = window.get_process_id(), window.path
                if pid > 0 and path:
                    yield f"{pid}:{path}", window, window.get_state_set().contains(Atspi.StateType.ACTIVE)
        except Exception:
            continue


def active_window():
    found = {identity for identity, _, active in windows() if active}
    return next(iter(found)) if len(found) == 1 else None


def focus_window(identity):
    for candidate, window, _ in windows():
        if candidate == identity:
            component = window.get_component_iface()
            return bool(component and component.grab_focus())
    return False


if __name__ == "__main__":
    try:
        if len(sys.argv) == 3 and sys.argv[1] == "--focus":
            sys.exit(0 if focus_window(sys.argv[2]) else 1)
        identity = active_window()
        if identity:
            print(identity)
        else:
            sys.exit(1)
    except Exception:
        sys.exit(1)
