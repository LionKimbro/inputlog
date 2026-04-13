from inputlog import schema


def test_make_event_rounds_dt_and_keeps_payload():
    event = schema.make_event(0.1234567, "mouse_move", {"x": 3, "y": 4})

    assert event == {
        "dt": 0.123457,
        "type": "mouse_move",
        "payload": {"x": 3, "y": 4},
    }


def test_make_recording_contains_events_and_metadata():
    events = [schema.make_event(0.0, "key_down", {"key": "a"})]
    metadata = schema.make_metadata(1920, 1080)
    recording = schema.make_recording(events, metadata)

    assert recording["events"] == events
    assert recording["metadata"]["screen_width"] == 1920
    assert recording["metadata"]["screen_height"] == 1080
