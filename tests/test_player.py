import threading

from inputlog import player


class DummyMouseController:
    def __init__(self):
        self.actions = []
        self._position = None

    @property
    def position(self):
        return self._position

    @position.setter
    def position(self, value):
        self._position = value
        self.actions.append(("position", value))

    def press(self, button):
        self.actions.append(("press", button))

    def release(self, button):
        self.actions.append(("release", button))

    def scroll(self, dx, dy):
        self.actions.append(("scroll", dx, dy))


class DummyKeyboardController:
    def __init__(self):
        self.actions = []

    def press(self, key):
        self.actions.append(("press", key))

    def release(self, key):
        self.actions.append(("release", key))


class DummyMouseModule:
    class Button:
        left = "LEFT"
        right = "RIGHT"
        middle = "MIDDLE"

    def __init__(self, ctrl):
        self._ctrl = ctrl

    def Controller(self):
        return self._ctrl


class DummyKeyboardModule:
    class Key:
        ctrl = "CTRL"
        ctrl_l = "CTRL_L"
        ctrl_r = "CTRL_R"
        alt = "ALT"
        alt_l = "ALT_L"
        alt_r = "ALT_R"
        shift = "SHIFT"
        shift_l = "SHIFT_L"
        shift_r = "SHIFT_R"

    class KeyCode:
        @staticmethod
        def from_vk(vk):
            return f"VK:{vk}"

    def __init__(self, ctrl):
        self._ctrl = ctrl

    def Controller(self):
        return self._ctrl


def test_play_replays_events_in_order(monkeypatch):
    mouse_ctrl = DummyMouseController()
    key_ctrl = DummyKeyboardController()
    mouse = DummyMouseModule(mouse_ctrl)
    keyboard = DummyKeyboardModule(key_ctrl)
    sleeps = []

    monkeypatch.setattr(player, "_import_pynput", lambda: (keyboard, mouse))
    monkeypatch.setattr(player.time, "sleep", lambda dt: sleeps.append(dt))
    monkeypatch.setattr(player, "_start_abort_watch", lambda keyboard, mouse: (_NeverAbortEvent(), lambda: None))

    recording = {
        "events": [
            {"dt": 0.0, "type": "mouse_move", "payload": {"x": 10, "y": 20}},
            {"dt": 0.25, "type": "mouse_down", "payload": {"button": "left", "x": 10, "y": 20}},
            {"dt": 0.5, "type": "key_down", "payload": {"key": "a"}},
            {"dt": 0.0, "type": "key_up", "payload": {"key": "a"}},
            {"dt": 0.1, "type": "mouse_scroll", "payload": {"dx": 0, "dy": -1, "x": 12, "y": 22}},
            {"dt": 0.0, "type": "mouse_up", "payload": {"button": "left", "x": 10, "y": 20}},
        ],
        "metadata": {"created_at": "2026-01-01T00:00:00+00:00", "screen_width": 800, "screen_height": 600},
    }

    result = player.play(recording)

    assert result == {"completed": True, "index": None}
    assert mouse_ctrl.actions == [
        ("position", (10, 20)),
        ("position", (10, 20)),
        ("position", (10, 20)),
        ("press", "LEFT"),
        ("position", (12, 22)),
        ("scroll", 0, -1),
        ("position", (10, 20)),
        ("release", "LEFT"),
    ]
    key_actions = [
        action for action in key_ctrl.actions
        if action in {("press", "a"), ("release", "a")}
    ]
    assert key_actions == [
        ("press", "a"),
        ("release", "a"),
    ]


def test_get_key_supports_virtual_keys():
    class DummyKeyboard:
        class Key:
            enter = "ENTER"

        class KeyCode:
            @staticmethod
            def from_vk(vk):
                return f"VK:{vk}"

    assert player._get_key(DummyKeyboard, "enter") == "ENTER"
    assert player._get_key(DummyKeyboard, "vk:162") == "VK:162"


def test_play_releases_modifiers_before_and_after(monkeypatch):
    mouse_ctrl = DummyMouseController()
    key_ctrl = DummyKeyboardController()
    mouse = DummyMouseModule(mouse_ctrl)
    keyboard = DummyKeyboardModule(key_ctrl)

    monkeypatch.setattr(player, "_import_pynput", lambda: (keyboard, mouse))
    monkeypatch.setattr(player.time, "sleep", lambda dt: None)
    monkeypatch.setattr(player, "_start_abort_watch", lambda keyboard, mouse: (_NeverAbortEvent(), lambda: None))

    recording = {
        "events": [
            {"dt": 0.0, "type": "key_down", "payload": {"key": "ctrl"}},
            {"dt": 0.0, "type": "key_down", "payload": {"key": "i"}},
            {"dt": 0.0, "type": "key_up", "payload": {"key": "i"}},
        ],
        "metadata": {"created_at": "2026-01-01T00:00:00+00:00", "screen_width": 800, "screen_height": 600},
    }

    player.play(recording)

    assert key_ctrl.actions[:9] == [
        ("release", "CTRL"),
        ("release", "CTRL_L"),
        ("release", "CTRL_R"),
        ("release", "ALT"),
        ("release", "ALT_L"),
        ("release", "ALT_R"),
        ("release", "SHIFT"),
        ("release", "SHIFT_L"),
        ("release", "SHIFT_R"),
    ]
    assert key_ctrl.actions[-9:] == [
        ("release", "CTRL"),
        ("release", "CTRL_L"),
        ("release", "CTRL_R"),
        ("release", "ALT"),
        ("release", "ALT_L"),
        ("release", "ALT_R"),
        ("release", "SHIFT"),
        ("release", "SHIFT_L"),
        ("release", "SHIFT_R"),
    ]


def test_play_returns_false_when_user_input_aborts(monkeypatch):
    mouse_ctrl = DummyMouseController()
    key_ctrl = DummyKeyboardController()
    mouse = DummyMouseModule(mouse_ctrl)
    keyboard = DummyKeyboardModule(key_ctrl)

    monkeypatch.setattr(player, "_import_pynput", lambda: (keyboard, mouse))
    monkeypatch.setattr(player, "_start_abort_watch", lambda keyboard, mouse: (_AbortNowEvent(), lambda: None))

    recording = {
        "events": [
            {"dt": 0.5, "type": "key_down", "payload": {"key": "a"}},
        ],
        "metadata": {"created_at": "2026-01-01T00:00:00+00:00", "screen_width": 800, "screen_height": 600},
    }

    result = player.play(recording)

    assert result == {"completed": False, "index": -1}


def test_handle_abort_input_ignores_injected_events():
    event = threading.Event()

    result = player._handle_abort_input(event, True)

    assert result is None
    assert event.is_set() is False


def test_handle_abort_input_stops_on_real_input():
    event = threading.Event()

    result = player._handle_abort_input(event, False)

    assert result is False
    assert event.is_set() is True


class _NeverAbortEvent:
    def is_set(self):
        return False

    def wait(self, timeout):
        return False


class _AbortNowEvent:
    def is_set(self):
        return True

    def wait(self, timeout):
        return True
