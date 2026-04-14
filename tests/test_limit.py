from inputlog import limit


def test_limit_recording_clamps_each_dt():
    recording = {
        "events": [
            {"dt": 0.176025, "type": "mouse_move", "payload": {"x": 1, "y": 1}},
            {"dt": 0.1, "type": "key_down", "payload": {"key": "a"}},
            {"dt": 0.08, "type": "key_up", "payload": {"key": "a"}},
        ],
        "metadata": {"created_at": "2026-01-01T00:00:00+00:00", "screen_width": 800, "screen_height": 600},
    }

    result = limit.limit_recording(recording, 0.1)

    assert result == {
        "events": [
            {"dt": 0.1, "type": "mouse_move", "payload": {"x": 1, "y": 1}},
            {"dt": 0.1, "type": "key_down", "payload": {"key": "a"}},
            {"dt": 0.08, "type": "key_up", "payload": {"key": "a"}},
        ],
        "metadata": {"created_at": "2026-01-01T00:00:00+00:00", "screen_width": 800, "screen_height": 600},
    }
