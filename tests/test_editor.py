from inputlog import editor
from inputlog import schema


def test_build_rows_collapses_mouse_move_runs_for_display():
    events = [
        {"dt": 0.0, "type": "mouse_move", "payload": {"x": 1, "y": 1}},
        {"dt": 0.1, "type": "mouse_move", "payload": {"x": 2, "y": 2}},
        {"dt": 0.2, "type": "mouse_move", "payload": {"x": 3, "y": 3}},
        {"dt": 0.3, "type": "key_down", "payload": {"key": "a"}},
    ]

    rows = editor.build_rows(events)

    assert rows == [
        {
            "kind": "move_run",
            "start": 0,
            "end": 2,
            "title": "mouse_move x3 -> (3, 3)",
            "detail": "start=0  end=2  duration=0.300000s",
        },
        {
            "kind": "key_down",
            "start": 3,
            "end": 3,
            "title": "key_down {'key': 'a'}",
            "detail": "start=3  duration=0.300000s",
        },
    ]


def test_collapse_move_run_to_one_keeps_last_position():
    events = [
        {"dt": 0.0, "type": "mouse_move", "payload": {"x": 1, "y": 1}},
        {"dt": 0.1, "type": "mouse_move", "payload": {"x": 2, "y": 2}},
        {"dt": 0.2, "type": "mouse_move", "payload": {"x": 3, "y": 3}},
        {"dt": 0.3, "type": "key_down", "payload": {"key": "a"}},
    ]

    editor.collapse_move_run_to_one(events, 0, 2)

    assert events == [
        {"dt": 0.2, "type": "mouse_move", "payload": {"x": 3, "y": 3}},
        {"dt": 0.3, "type": "key_down", "payload": {"key": "a"}},
    ]


def test_keep_first_and_last_n_removes_interior():
    events = [
        {"dt": 0.0, "type": "mouse_move", "payload": {"x": 1, "y": 1}},
        {"dt": 0.1, "type": "mouse_move", "payload": {"x": 2, "y": 2}},
        {"dt": 0.2, "type": "mouse_move", "payload": {"x": 3, "y": 3}},
        {"dt": 0.3, "type": "mouse_move", "payload": {"x": 4, "y": 4}},
        {"dt": 0.4, "type": "mouse_move", "payload": {"x": 5, "y": 5}},
        {"dt": 0.5, "type": "mouse_move", "payload": {"x": 6, "y": 6}},
        {"dt": 0.6, "type": "mouse_move", "payload": {"x": 7, "y": 7}},
    ]

    editor.keep_first_and_last_n(events, 0, 6, 2)

    assert events == [
        {"dt": 0.0, "type": "mouse_move", "payload": {"x": 1, "y": 1}},
        {"dt": 0.1, "type": "mouse_move", "payload": {"x": 2, "y": 2}},
        {"dt": 0.5, "type": "mouse_move", "payload": {"x": 6, "y": 6}},
        {"dt": 0.6, "type": "mouse_move", "payload": {"x": 7, "y": 7}},
    ]


def test_insert_label_after_adds_label_event():
    events = [
        {"dt": 0.0, "type": "key_down", "payload": {"key": "a"}},
    ]

    editor.insert_label_after(events, 0, "checkpoint")

    assert events == [
        {"dt": 0.0, "type": "key_down", "payload": {"key": "a"}},
        schema.make_label("checkpoint"),
    ]
