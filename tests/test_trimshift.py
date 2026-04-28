from inputlog import trimshift


def test_trimshift_deduplicates_modifier_key_down_until_key_up():
    recording = {
        "events": [
            {"dt": 0.0, "type": "key_down", "payload": {"key": "shift"}},
            {"dt": 0.01, "type": "key_down", "payload": {"key": "shift"}},
            {"dt": 0.02, "type": "key_down", "payload": {"key": "ctrl_l"}},
            {"dt": 0.03, "type": "key_down", "payload": {"key": "ctrl_l"}},
            {"dt": 0.04, "type": "key_down", "payload": {"key": "f"}},
            {"dt": 0.05, "type": "key_up", "payload": {"key": "shift"}},
            {"dt": 0.06, "type": "key_down", "payload": {"key": "shift"}},
            {"dt": 0.07, "type": "key_up", "payload": {"key": "ctrl_l"}},
            {"dt": 0.08, "type": "key_down", "payload": {"key": "ctrl_l"}},
        ],
        "metadata": {"created_at": "2026-01-01T00:00:00+00:00", "screen_width": 800, "screen_height": 600},
    }

    result = trimshift.trimshift_recording(recording)

    assert result == {
        "events": [
            {"dt": 0.0, "type": "key_down", "payload": {"key": "shift"}},
            {"dt": 0.02, "type": "key_down", "payload": {"key": "ctrl_l"}},
            {"dt": 0.04, "type": "key_down", "payload": {"key": "f"}},
            {"dt": 0.05, "type": "key_up", "payload": {"key": "shift"}},
            {"dt": 0.06, "type": "key_down", "payload": {"key": "shift"}},
            {"dt": 0.07, "type": "key_up", "payload": {"key": "ctrl_l"}},
            {"dt": 0.08, "type": "key_down", "payload": {"key": "ctrl_l"}},
        ],
        "metadata": {"created_at": "2026-01-01T00:00:00+00:00", "screen_width": 800, "screen_height": 600},
    }


def test_trimshift_leaves_non_modifier_repeats_alone():
    recording = {
        "events": [
            {"dt": 0.0, "type": "key_down", "payload": {"key": "f"}},
            {"dt": 0.01, "type": "key_down", "payload": {"key": "f"}},
            {"dt": 0.02, "type": "key_down", "payload": {"key": "f"}},
            {"dt": 0.03, "type": "key_up", "payload": {"key": "f"}},
        ],
        "metadata": {"created_at": "2026-01-01T00:00:00+00:00", "screen_width": 800, "screen_height": 600},
    }

    result = trimshift.trimshift_recording(recording)

    assert result == recording
