from inputlog import trim


def test_trim_recording_keeps_first_five_and_last_five_for_long_runs():
    recording = {
        "events": [
            {"dt": 0.0, "type": "mouse_move", "payload": {"x": 1, "y": 1}},
            {"dt": 0.1, "type": "mouse_move", "payload": {"x": 2, "y": 2}},
            {"dt": 0.2, "type": "mouse_move", "payload": {"x": 3, "y": 3}},
            {"dt": 0.3, "type": "mouse_move", "payload": {"x": 4, "y": 4}},
            {"dt": 0.4, "type": "mouse_move", "payload": {"x": 5, "y": 5}},
            {"dt": 0.5, "type": "mouse_move", "payload": {"x": 6, "y": 6}},
            {"dt": 0.6, "type": "mouse_move", "payload": {"x": 7, "y": 7}},
            {"dt": 0.7, "type": "mouse_move", "payload": {"x": 8, "y": 8}},
            {"dt": 0.8, "type": "mouse_move", "payload": {"x": 9, "y": 9}},
            {"dt": 0.9, "type": "mouse_move", "payload": {"x": 10, "y": 10}},
            {"dt": 1.0, "type": "mouse_move", "payload": {"x": 11, "y": 11}},
            {"dt": 1.1, "type": "mouse_move", "payload": {"x": 12, "y": 12}},
            {"dt": 1.2, "type": "mouse_down", "payload": {"button": "left", "x": 12, "y": 12}},
        ],
        "metadata": {"created_at": "2026-01-01T00:00:00+00:00", "screen_width": 800, "screen_height": 600},
    }

    result = trim.trim_recording(recording)

    assert result == {
        "events": [
            {"dt": 0.0, "type": "mouse_move", "payload": {"x": 1, "y": 1}},
            {"dt": 0.1, "type": "mouse_move", "payload": {"x": 2, "y": 2}},
            {"dt": 0.2, "type": "mouse_move", "payload": {"x": 3, "y": 3}},
            {"dt": 0.3, "type": "mouse_move", "payload": {"x": 4, "y": 4}},
            {"dt": 0.4, "type": "mouse_move", "payload": {"x": 5, "y": 5}},
            {"dt": 0.7, "type": "mouse_move", "payload": {"x": 8, "y": 8}},
            {"dt": 0.8, "type": "mouse_move", "payload": {"x": 9, "y": 9}},
            {"dt": 0.9, "type": "mouse_move", "payload": {"x": 10, "y": 10}},
            {"dt": 1.0, "type": "mouse_move", "payload": {"x": 11, "y": 11}},
            {"dt": 1.1, "type": "mouse_move", "payload": {"x": 12, "y": 12}},
            {"dt": 1.2, "type": "mouse_down", "payload": {"button": "left", "x": 12, "y": 12}},
        ],
        "metadata": {"created_at": "2026-01-01T00:00:00+00:00", "screen_width": 800, "screen_height": 600},
    }


def test_trim_recording_leaves_short_runs_alone():
    recording = {
        "events": [
            {"dt": 0.0, "type": "mouse_move", "payload": {"x": 1, "y": 1}},
            {"dt": 0.1, "type": "mouse_move", "payload": {"x": 2, "y": 2}},
            {"dt": 0.1, "type": "key_down", "payload": {"key": "a"}},
            {"dt": 0.2, "type": "mouse_move", "payload": {"x": 2, "y": 2}},
            {"dt": 0.3, "type": "mouse_move", "payload": {"x": 3, "y": 3}},
        ],
        "metadata": {"created_at": "2026-01-01T00:00:00+00:00", "screen_width": 800, "screen_height": 600},
    }

    result = trim.trim_recording(recording)

    assert result == recording
