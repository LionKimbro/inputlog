import threading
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


class PlaybackAborted(Exception):
    def __init__(self, index):
        super().__init__(f"Playback aborted at event index {index}")
        self.index = index


def play(recording):
    keyboard, mouse = _import_pynput()
    mouse_ctrl = mouse.Controller()
    key_ctrl = keyboard.Controller()
    abort_event, stop_watch = _start_abort_watch(keyboard, mouse)

    _release_all_modifiers(key_ctrl, keyboard)

    try:
        _raise_if_aborted(abort_event, -1)
        _move_mouse_to_initial_position(mouse_ctrl, recording["events"])

        for index, event in enumerate(recording["events"]):
            _sleep_for_event(event, abort_event)
            _raise_if_aborted(abort_event, index)
            _play_event(event, mouse_ctrl, key_ctrl, mouse, keyboard)
            _raise_if_aborted(abort_event, index)
    except PlaybackAborted as exc:
        return {
            "completed": False,
            "index": exc.index,
        }
    finally:
        stop_watch()
        _release_all_modifiers(key_ctrl, keyboard)

    return {
        "completed": True,
        "index": None,
    }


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


def _sleep_for_event(event, abort_event):
    dt = float(event["dt"])
    if dt <= 0:
        return

    deadline = time.monotonic() + dt
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return

        if abort_event.wait(min(remaining, 0.01)):
            return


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


def _start_abort_watch(keyboard, mouse):
    abort_event = threading.Event()

    keyboard_listener = keyboard.Listener(
        on_press=lambda key, injected=False: _handle_abort_input(abort_event, injected),
        on_release=lambda key, injected=False: _handle_abort_input(abort_event, injected),
    )
    mouse_listener = mouse.Listener(
        on_move=lambda x, y, injected=False: _handle_abort_input(abort_event, injected),
        on_click=lambda x, y, button, pressed, injected=False: _handle_abort_input(abort_event, injected),
        on_scroll=lambda x, y, dx, dy, injected=False: _handle_abort_input(abort_event, injected),
    )

    keyboard_listener.start()
    mouse_listener.start()

    def stop_watch():
        keyboard_listener.stop()
        mouse_listener.stop()
        keyboard_listener.join()
        mouse_listener.join()

    return abort_event, stop_watch


def _handle_abort_input(abort_event, injected):
    if not injected:
        abort_event.set()
        return False


def _raise_if_aborted(abort_event, index):
    if abort_event.is_set():
        raise PlaybackAborted(index)
