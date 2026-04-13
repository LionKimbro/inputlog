import ctypes
import json
import threading
import time

from inputlog import schema


g = {}
STOP_HOTKEY = "<ctrl>+<alt>+<shift>+r"


def record():
    keyboard, mouse = _import_pynput()
    _reset_state(keyboard)
    _store_initial_mouse_position(mouse)
    _start_listeners(mouse, keyboard)
    _wait_until_recording_stops()
    _stop_listeners()
    _drop_stop_hotkey_tail()
    return schema.make_recording(g["events"], _make_metadata())


def test_stream(fn):
    keyboard, mouse = _import_pynput()
    _reset_state(keyboard)
    g["event_fn"] = fn
    _store_initial_mouse_position(mouse)
    _start_listeners(mouse, keyboard)
    _wait_until_recording_stops()
    _stop_listeners()


def _import_pynput():
    try:
        from pynput import keyboard, mouse
    except ImportError as exc:
        raise RuntimeError(
            "Recording requires the 'pynput' package to be installed."
        ) from exc

    return keyboard, mouse


def _reset_state(keyboard):
    g.clear()
    g["events"] = []
    g["event_fn"] = None
    g["last_ts"] = None
    g["lock"] = threading.Lock()
    g["stop_event"] = threading.Event()
    g["mouse_listener"] = None
    g["keyboard_listener"] = None
    g["hotkey"] = keyboard.HotKey(
        keyboard.HotKey.parse(STOP_HOTKEY),
        _handle_stop_hotkey,
    )


def _store_initial_mouse_position(mouse):
    x, y = mouse.Controller().position
    _append_event("mouse_move", {"x": int(x), "y": int(y)})


def _start_listeners(mouse, keyboard):
    g["mouse_listener"] = mouse.Listener(
        on_move=on_move,
        on_click=on_click,
        on_scroll=on_scroll,
    )
    g["keyboard_listener"] = keyboard.Listener(
        on_press=on_press,
        on_release=on_release,
    )
    g["mouse_listener"].start()
    g["keyboard_listener"].start()


def _wait_until_recording_stops():
    try:
        g["stop_event"].wait()
    except KeyboardInterrupt:
        g["stop_event"].set()


def _stop_listeners():
    if g["mouse_listener"] is not None:
        g["mouse_listener"].stop()
        g["mouse_listener"].join()

    if g["keyboard_listener"] is not None:
        g["keyboard_listener"].stop()
        g["keyboard_listener"].join()


def _drop_stop_hotkey_tail():
    hotkey_names = {
        "ctrl",
        "ctrl_l",
        "ctrl_r",
        "shift",
        "shift_l",
        "shift_r",
        "alt",
        "alt_l",
        "alt_r",
        "r",
    }

    while g["events"]:
        event = g["events"][-1]
        if event["type"] not in {"key_down", "key_up"}:
            break

        if event["payload"]["key"] not in hotkey_names:
            break

        g["events"].pop()


def _make_metadata():
    width, height = _get_screen_size()
    return schema.make_metadata(width, height)


def _get_screen_size():
    try:
        user32 = ctypes.windll.user32
        return user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
    except Exception:
        return 0, 0


def on_move(x, y):
    if g["stop_event"].is_set():
        return False

    _append_event("mouse_move", {"x": int(x), "y": int(y)})


def on_click(x, y, button, pressed):
    if g["stop_event"].is_set():
        return False

    event_type = "mouse_down" if pressed else "mouse_up"
    payload = {
        "button": _get_button_name(button),
        "x": int(x),
        "y": int(y),
    }
    _append_event(event_type, payload)


def on_scroll(x, y, dx, dy):
    if g["stop_event"].is_set():
        return False

    _append_event(
        "mouse_scroll",
        {
            "dx": int(dx),
            "dy": int(dy),
            "x": int(x),
            "y": int(y),
        },
    )


def on_press(key):
    if g["stop_event"].is_set():
        return False

    g["hotkey"].press(g["keyboard_listener"].canonical(key))
    if g["stop_event"].is_set():
        return False

    key_name = _get_key_name(key)
    _append_event("key_down", {"key": key_name})


def on_release(key):
    if g["keyboard_listener"] is not None:
        g["hotkey"].release(g["keyboard_listener"].canonical(key))

    key_name = _get_key_name(key)

    if not g["stop_event"].is_set():
        _append_event("key_up", {"key": key_name})

    if g["stop_event"].is_set():
        return False


def _append_event(event_type, payload):
    now = time.monotonic()

    with g["lock"]:
        if g["last_ts"] is None:
            dt = 0.0
        else:
            dt = max(0.0, now - g["last_ts"])

        event = schema.make_event(dt, event_type, payload)
        g["events"].append(event)
        g["last_ts"] = now

    if g["event_fn"] is not None:
        g["event_fn"](event)

def _get_key_name(key):
    char = getattr(key, "char", None)
    if char:
        return _normalize_key_char(char)

    name = getattr(key, "name", None)
    if name:
        return name.lower()

    vk = getattr(key, "vk", None)
    if vk is not None:
        return f"vk:{vk}"

    return str(key).lower()


def _normalize_key_char(char):
    if len(char) == 1:
        code = ord(char)
        if 1 <= code <= 26:
            return chr(ord("a") + code - 1)

    return char.lower()


def _get_button_name(button):
    name = getattr(button, "name", None)
    if name:
        return name

    return str(button).split(".")[-1].lower()


def _handle_stop_hotkey():
    g["stop_event"].set()


def format_event(event):
    return json.dumps(event, separators=(",", ":"))
