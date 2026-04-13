from inputlog import trim


def test_trim_recording_collapses_consecutive_mouse_moves():
    recording = {
        "events": [
            {"dt": 0.0, "type": "mouse_move", "payload": {"x": 1, "y": 1}},
            {"dt": 0.1, "type": "mouse_move", "payload": {"x": 2, "y": 2}},
            {"dt": 0.2, "type": "mouse_move", "payload": {"x": 3, "y": 3}},
            {"dt": 0.3, "type": "mouse_down", "payload": {"button": "left", "x": 3, "y": 3}},
            {"dt": 0.4, "type": "mouse_move", "payload": {"x": 4, "y": 4}},
            {"dt": 0.5, "type": "mouse_move", "payload": {"x": 5, "y": 5}},
        ],
        "metadata": {"created_at": "2026-01-01T00:00:00+00:00", "screen_width": 800, "screen_height": 600},
    }

    result = trim.trim_recording(recording)

    assert result == {
        "events": [
            {"dt": 0.2, "type": "mouse_move", "payload": {"x": 3, "y": 3}},
            {"dt": 0.3, "type": "mouse_down", "payload": {"button": "left", "x": 3, "y": 3}},
            {"dt": 0.5, "type": "mouse_move", "payload": {"x": 5, "y": 5}},
        ],
        "metadata": {"created_at": "2026-01-01T00:00:00+00:00", "screen_width": 800, "screen_height": 600},
    }


def test_trim_recording_leaves_non_consecutive_mouse_moves_alone():
    recording = {
        "events": [
            {"dt": 0.0, "type": "mouse_move", "payload": {"x": 1, "y": 1}},
            {"dt": 0.1, "type": "key_down", "payload": {"key": "a"}},
            {"dt": 0.2, "type": "mouse_move", "payload": {"x": 2, "y": 2}},
        ],
        "metadata": {"created_at": "2026-01-01T00:00:00+00:00", "screen_width": 800, "screen_height": 600},
    }

    result = trim.trim_recording(recording)

    assert result == recording
