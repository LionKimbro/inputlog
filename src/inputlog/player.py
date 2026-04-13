import time


BUTTON_NAMES = {
    "left": "left",
    "right": "right",
    "middle": "middle",
}

MODIFIER_KEY_NAMES = (
    "ctrl",
    "ctrl_l",
    "ctrl_r",
    "alt",
    "alt_l",
    "alt_r",
    "shift",
    "shift_l",
    "shift_r",
    "cmd",
    "cmd_l",
    "cmd_r",
)


def play(recording):
    keyboard, mouse = _import_pynput()
    mouse_ctrl = mouse.Controller()
    key_ctrl = keyboard.Controller()

    _release_all_modifiers(key_ctrl, keyboard)

    try:
        _move_mouse_to_initial_position(mouse_ctrl, recording["events"])

        for event in recording["events"]:
            _sleep_for_event(event)
            _play_event(event, mouse_ctrl, key_ctrl, mouse, keyboard)
    finally:
        _release_all_modifiers(key_ctrl, keyboard)


def _import_pynput():
    try:
        from pynput import keyboard, mouse
    except ImportError as exc:
        raise RuntimeError(
            "Playback requires the 'pynput' package to be installed."
        ) from exc

    return keyboard, mouse


def _move_mouse_to_initial_position(mouse_ctrl, events):
    initial = _find_initial_mouse_position(events)
    if initial is None:
        return

    mouse_ctrl.position = (initial["x"], initial["y"])


def _find_initial_mouse_position(events):
    for event in events:
        if event["type"] == "mouse_move":
            return event["payload"]
    return None


def _sleep_for_event(event):
    dt = float(event["dt"])
    if dt > 0:
        time.sleep(dt)


def _play_event(event, mouse_ctrl, key_ctrl, mouse, keyboard):
    event_type = event["type"]
    payload = event["payload"]

    if event_type == "mouse_move":
        mouse_ctrl.position = (payload["x"], payload["y"])
        return

    if event_type == "mouse_down":
        mouse_ctrl.position = (payload["x"], payload["y"])
        mouse_ctrl.press(_get_button(mouse, payload["button"]))
        return

    if event_type == "mouse_up":
        mouse_ctrl.position = (payload["x"], payload["y"])
        mouse_ctrl.release(_get_button(mouse, payload["button"]))
        return

    if event_type == "mouse_scroll":
        if "x" in payload and "y" in payload:
            mouse_ctrl.position = (payload["x"], payload["y"])
        mouse_ctrl.scroll(payload["dx"], payload["dy"])
        return

    if event_type == "key_down":
        key_ctrl.press(_get_key(keyboard, payload["key"]))
        return

    if event_type == "key_up":
        key_ctrl.release(_get_key(keyboard, payload["key"]))
        return

    raise ValueError(f"Unknown event type: {event_type!r}")


def _get_button(mouse, name):
    button_name = BUTTON_NAMES.get(name)
    if button_name is None:
        raise ValueError(f"Unknown mouse button: {name!r}")

    return getattr(mouse.Button, button_name)


def _get_key(keyboard, name):
    char = _get_key_char(name)
    if char is not None:
        return char

    special = getattr(keyboard.Key, name, None)
    if special is not None:
        return special

    if name.startswith("vk:"):
        return keyboard.KeyCode.from_vk(int(name[3:]))

    return name


def _get_key_char(name):
    if len(name) != 1:
        return None
    return name


def _release_all_modifiers(key_ctrl, keyboard):
    for name in MODIFIER_KEY_NAMES:
        key = getattr(keyboard.Key, name, None)
        if key is None:
            continue

        try:
            key_ctrl.release(key)
        except Exception:
            continue
