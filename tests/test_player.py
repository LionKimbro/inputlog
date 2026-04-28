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
    monkeypatch.setattr(player, "_import_pynput", lambda: (keyboard, mouse))
    monkeypatch.setattr(player, "_start_abort_watch", lambda keyboard, mouse, state: (lambda: None))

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

    assert result == {"completed": True, "index": None, "labels_added": 0}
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


def test_play_ignores_label_events(monkeypatch):
    mouse_ctrl = DummyMouseController()
    key_ctrl = DummyKeyboardController()
    mouse = DummyMouseModule(mouse_ctrl)
    keyboard = DummyKeyboardModule(key_ctrl)

    monkeypatch.setattr(player, "_import_pynput", lambda: (keyboard, mouse))
    monkeypatch.setattr(player, "_start_abort_watch", lambda keyboard, mouse, state: (lambda: None))

    recording = {
        "events": [
            {"dt": 0.0, "type": "label", "payload": {"text": "marker"}},
            {"dt": 0.0, "type": "key_down", "payload": {"key": "a"}},
        ],
        "metadata": {"created_at": "2026-01-01T00:00:00+00:00", "screen_width": 800, "screen_height": 600},
    }

    result = player.play(recording)

    assert result == {"completed": True, "index": None, "labels_added": 0}
    assert ("press", "a") in key_ctrl.actions


def test_play_releases_modifiers_before_and_after(monkeypatch):
    mouse_ctrl = DummyMouseController()
    key_ctrl = DummyKeyboardController()
    mouse = DummyMouseModule(mouse_ctrl)
    keyboard = DummyKeyboardModule(key_ctrl)

    monkeypatch.setattr(player, "_import_pynput", lambda: (keyboard, mouse))
    monkeypatch.setattr(player, "_start_abort_watch", lambda keyboard, mouse, state: (lambda: None))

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
    monkeypatch.setattr(
        player,
        "_start_abort_watch",
        lambda keyboard, mouse, state: state["abort_event"].set() or (lambda: None),
    )

    recording = {
        "events": [
            {"dt": 0.5, "type": "key_down", "payload": {"key": "a"}},
        ],
        "metadata": {"created_at": "2026-01-01T00:00:00+00:00", "screen_width": 800, "screen_height": 600},
    }

    result = player.play(recording)

    assert result == {"completed": False, "index": -1, "labels_added": 0}


def test_handle_key_press_queues_label_instead_of_aborting():
    state = player._make_play_state()
    state["current_index"] = 5

    key = type("K", (), {"char": "a"})()
    result = player._handle_key_press(state, key, False)

    assert result is None
    assert state["abort_event"].is_set() is False
    assert state["labels_added"] == 1
    assert state["pending_labels"] == [
        (5, {"dt": 0.0, "type": "label", "payload": {"text": "key A pressed"}})
    ]


def test_handle_key_press_only_records_first_instance_of_letter():
    state = player._make_play_state()
    state["current_index"] = 2

    key = type("K", (), {"char": "a"})()

    player._handle_key_press(state, key, False)
    player._handle_key_press(state, key, False)

    assert state["labels_added"] == 1


def test_handle_key_press_ignores_case_for_letter_labels():
    state = player._make_play_state()
    state["current_index"] = 3

    lower = type("K", (), {"char": "a"})()
    upper = type("K", (), {"char": "A"})()

    player._handle_key_press(state, lower, False)
    player._handle_key_press(state, upper, False)

    assert state["labels_added"] == 1
    assert state["pending_labels"][0][1]["payload"]["text"] == "key A pressed"


def test_handle_key_press_non_letter_aborts():
    state = player._make_play_state()

    key = type("K", (), {"char": None})()
    result = player._handle_key_press(state, key, False)

    assert result is False
    assert state["abort_event"].is_set() is True


def test_apply_pending_labels_inserts_without_index_drift():
    recording = {
        "events": [
            {"dt": 0.0, "type": "key_down", "payload": {"key": "x"}},
            {"dt": 0.1, "type": "key_down", "payload": {"key": "y"}},
        ],
        "metadata": {"created_at": "2026-01-01T00:00:00+00:00", "screen_width": 800, "screen_height": 600},
    }
    state = player._make_play_state()
    state["pending_labels"] = [
        (-1, {"dt": 0.0, "type": "label", "payload": {"text": "key A pressed"}}),
        (0, {"dt": 0.0, "type": "label", "payload": {"text": "key B pressed"}}),
        (0, {"dt": 0.0, "type": "label", "payload": {"text": "key C pressed"}}),
    ]

    player._apply_pending_labels(recording, state)

    assert recording["events"] == [
        {"dt": 0.0, "type": "label", "payload": {"text": "key A pressed"}},
        {"dt": 0.0, "type": "key_down", "payload": {"key": "x"}},
        {"dt": 0.0, "type": "label", "payload": {"text": "key B pressed"}},
        {"dt": 0.0, "type": "label", "payload": {"text": "key C pressed"}},
        {"dt": 0.1, "type": "key_down", "payload": {"key": "y"}},
    ]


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

