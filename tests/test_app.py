import json

import lionscliapp as app
import pytest

from inputlog import app as inputlog_app


def _ensure_recordings_dir(tmp_path):
    recordings_dir = tmp_path / ".inputlog" / "recordings"
    recordings_dir.mkdir(parents=True, exist_ok=True)
    return recordings_dir


def _active_recording_path(tmp_path, name="default"):
    return _ensure_recordings_dir(tmp_path) / f"{name}.json"


def test_cmd_rec_writes_recording_json(monkeypatch, tmp_path, capsys):
    app.reset()
    inputlog_app.declare()

    monkeypatch.setattr(
        inputlog_app.recorder,
        "record",
        lambda: {
            "events": [{"dt": 0.0, "type": "mouse_move", "payload": {"x": 1, "y": 2}}],
            "metadata": {
                "created_at": "2026-01-01T00:00:00+00:00",
                "screen_width": 800,
                "screen_height": 600,
            },
        },
    )

    app.execroot.g["execroot"] = tmp_path

    inputlog_app.cmd_rec()

    out = capsys.readouterr().out
    recording_path = _active_recording_path(tmp_path)

    assert "Recording started." in out
    assert "Saved recording to" in out
    assert recording_path.exists()


def test_cmd_amend_appends_events_to_existing_recording(monkeypatch, tmp_path, capsys):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path

    recording_path = _active_recording_path(tmp_path)
    recording_path.write_text(
        '{"events":[{"dt":0.0,"type":"key_down","payload":{"key":"a"}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}',
        encoding="utf-8",
    )

    monkeypatch.setattr(
        inputlog_app.recorder,
        "record",
        lambda: {
            "events": [{"dt": 0.1, "type": "key_up", "payload": {"key": "a"}}],
            "metadata": {
                "created_at": "2026-01-02T00:00:00+00:00",
                "screen_width": 1024,
                "screen_height": 768,
            },
        },
    )

    inputlog_app.cmd_amend()

    out = capsys.readouterr().out
    result = recording_path.read_text(encoding="utf-8")

    assert "Amend recording started." in out
    assert "Amended recording in" in out
    assert result == '{"events":[{"dt":0.0,"type":"key_down","payload":{"key":"a"}},{"dt":0.1,"type":"key_up","payload":{"key":"a"}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}\n'


def test_cmd_amend_creates_recording_when_missing(monkeypatch, tmp_path, capsys):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path

    monkeypatch.setattr(
        inputlog_app.recorder,
        "record",
        lambda: {
            "events": [{"dt": 0.0, "type": "mouse_move", "payload": {"x": 1, "y": 2}}],
            "metadata": {
                "created_at": "2026-01-01T00:00:00+00:00",
                "screen_width": 800,
                "screen_height": 600,
            },
        },
    )

    inputlog_app.cmd_amend()

    out = capsys.readouterr().out
    recording_path = _active_recording_path(tmp_path)
    result = recording_path.read_text(encoding="utf-8")

    assert "Amend recording started." in out
    assert "Saved recording to" in out
    assert result == '{"events":[{"dt":0.0,"type":"mouse_move","payload":{"x":1,"y":2}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}\n'


def test_cmd_append_appends_events_from_other_log(tmp_path, capsys):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path
    app.ctx["append"] = "prior.json"

    recording_path = _active_recording_path(tmp_path)
    recording_path.write_text(
        '{"events":[{"dt":0.0,"type":"key_down","payload":{"key":"a"}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}',
        encoding="utf-8",
    )
    (tmp_path / "prior.json").write_text(
        '{"events":[{"dt":0.1,"type":"key_up","payload":{"key":"a"}}],"metadata":{"created_at":"2026-01-02T00:00:00+00:00","screen_width":1024,"screen_height":768}}',
        encoding="utf-8",
    )

    inputlog_app.cmd_append()

    out = capsys.readouterr().out
    result = recording_path.read_text(encoding="utf-8")

    assert "Appended recording from" in out
    assert result == '{"events":[{"dt":0.0,"type":"key_down","payload":{"key":"a"}},{"dt":0.1,"type":"key_up","payload":{"key":"a"}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}\n'


def test_cmd_append_creates_recording_when_missing(tmp_path, capsys):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path
    app.ctx["append"] = "prior.json"

    (tmp_path / "prior.json").write_text(
        '{"events":[{"dt":0.0,"type":"mouse_move","payload":{"x":1,"y":2}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}',
        encoding="utf-8",
    )

    inputlog_app.cmd_append()

    out = capsys.readouterr().out
    recording_path = _active_recording_path(tmp_path)
    result = recording_path.read_text(encoding="utf-8")

    assert "Saved recording to" in out
    assert result == '{"events":[{"dt":0.0,"type":"mouse_move","payload":{"x":1,"y":2}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}\n'


def test_cmd_test_prints_events(monkeypatch, capsys):
    app.reset()
    inputlog_app.declare()

    monkeypatch.setattr(
        inputlog_app.recorder,
        "test_stream",
        lambda fn: fn({"dt": 0.0, "type": "key_down", "payload": {"key": "a"}}),
    )

    inputlog_app.cmd_test()

    out = capsys.readouterr().out

    assert "Event test started." in out
    assert '{"dt":0.0,"type":"key_down","payload":{"key":"a"}}' in out
    assert "Event test stopped." in out


def test_cmd_play_reads_and_plays_recording(monkeypatch, tmp_path, capsys):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path

    recording_path = _active_recording_path(tmp_path)
    recording_path.write_text(
        '{"events":[{"dt":0.0,"type":"key_down","payload":{"key":"a"}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}',
        encoding="utf-8",
    )

    seen = {}
    monkeypatch.setattr(
        inputlog_app.player,
        "play",
        lambda recording: (
            seen.setdefault("recording", recording),
            {"completed": True, "index": None, "labels_added": 0},
        )[1],
    )

    inputlog_app.cmd_play()

    out = capsys.readouterr().out

    assert "Playing recording from" in out
    assert "Playback complete." in out
    assert seen["recording"]["events"][0]["type"] == "key_down"


def test_cmd_play_reports_abort(monkeypatch, tmp_path, capsys):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path

    recording_path = _active_recording_path(tmp_path)
    recording_path.write_text(
        '{"events":[{"dt":0.0,"type":"key_down","payload":{"key":"a"}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}',
        encoding="utf-8",
    )

    monkeypatch.setattr(
        inputlog_app.player,
        "play",
        lambda recording: {"completed": False, "index": 17, "labels_added": 0},
    )

    inputlog_app.cmd_play()

    out = capsys.readouterr().out

    assert "Playing recording from" in out
    assert "Playback aborted by user input at event index 17." in out


def test_cmd_play_saves_inserted_labels(monkeypatch, tmp_path, capsys):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path

    recording_path = _active_recording_path(tmp_path)
    recording_path.write_text(
        '{"events":[{"dt":0.0,"type":"key_down","payload":{"key":"a"}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}',
        encoding="utf-8",
    )

    def fake_play(recording):
        recording["events"].append(
            {"dt": 0.0, "type": "label", "payload": {"text": "key A pressed"}}
        )
        return {"completed": True, "index": None, "labels_added": 1}

    monkeypatch.setattr(inputlog_app.player, "play", fake_play)

    inputlog_app.cmd_play()

    out = capsys.readouterr().out
    result = recording_path.read_text(encoding="utf-8")

    assert "Inserted 1 playback labels into" in out
    assert '"type":"label"' in result


def test_cmd_trim_rewrites_recording(tmp_path, capsys):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path

    recording_path = _active_recording_path(tmp_path)
    recording_path.write_text(
        '{"events":[{"dt":0.0,"type":"mouse_move","payload":{"x":1,"y":1}},{"dt":0.1,"type":"mouse_move","payload":{"x":2,"y":2}},{"dt":0.2,"type":"mouse_move","payload":{"x":3,"y":3}},{"dt":0.3,"type":"mouse_move","payload":{"x":4,"y":4}},{"dt":0.4,"type":"mouse_move","payload":{"x":5,"y":5}},{"dt":0.5,"type":"mouse_move","payload":{"x":6,"y":6}},{"dt":0.6,"type":"mouse_move","payload":{"x":7,"y":7}},{"dt":0.7,"type":"mouse_move","payload":{"x":8,"y":8}},{"dt":0.8,"type":"mouse_move","payload":{"x":9,"y":9}},{"dt":0.9,"type":"mouse_move","payload":{"x":10,"y":10}},{"dt":1.0,"type":"mouse_move","payload":{"x":11,"y":11}},{"dt":1.1,"type":"mouse_move","payload":{"x":12,"y":12}},{"dt":1.2,"type":"key_down","payload":{"key":"a"}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}',
        encoding="utf-8",
    )

    inputlog_app.cmd_trim()

    out = capsys.readouterr().out
    result = recording_path.read_text(encoding="utf-8")

    assert "Trimmed recording in" in out
    assert result == '{"events":[{"dt":0.0,"type":"mouse_move","payload":{"x":1,"y":1}},{"dt":0.1,"type":"mouse_move","payload":{"x":2,"y":2}},{"dt":0.2,"type":"mouse_move","payload":{"x":3,"y":3}},{"dt":0.3,"type":"mouse_move","payload":{"x":4,"y":4}},{"dt":0.4,"type":"mouse_move","payload":{"x":5,"y":5}},{"dt":0.7,"type":"mouse_move","payload":{"x":8,"y":8}},{"dt":0.8,"type":"mouse_move","payload":{"x":9,"y":9}},{"dt":0.9,"type":"mouse_move","payload":{"x":10,"y":10}},{"dt":1.0,"type":"mouse_move","payload":{"x":11,"y":11}},{"dt":1.1,"type":"mouse_move","payload":{"x":12,"y":12}},{"dt":1.2,"type":"key_down","payload":{"key":"a"}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}\n'


def test_cmd_expand_rewrites_recording_pretty(tmp_path, capsys):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path

    recording_path = _active_recording_path(tmp_path)
    recording_path.write_text(
        '{"events":[{"dt":0.0,"type":"mouse_move","payload":{"x":1,"y":1}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}',
        encoding="utf-8",
    )

    inputlog_app.cmd_expand()

    out = capsys.readouterr().out
    result = recording_path.read_text(encoding="utf-8")

    assert "Expanded recording in" in out
    assert result == '{\n  "events": [\n    {\n      "dt": 0.0,\n      "type": "mouse_move",\n      "payload": {\n        "x": 1,\n        "y": 1\n      }\n    }\n  ],\n  "metadata": {\n    "created_at": "2026-01-01T00:00:00+00:00",\n    "screen_width": 800,\n    "screen_height": 600\n  }\n}\n'


def test_cmd_compact_rewrites_recording_compact(tmp_path, capsys):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path

    recording_path = _active_recording_path(tmp_path)
    recording_path.write_text(
        '{\n  "events": [\n    {\n      "dt": 0.0,\n      "type": "mouse_move",\n      "payload": {\n        "x": 1,\n        "y": 1\n      }\n    }\n  ],\n  "metadata": {\n    "created_at": "2026-01-01T00:00:00+00:00",\n    "screen_width": 800,\n    "screen_height": 600\n  }\n}\n',
        encoding="utf-8",
    )

    inputlog_app.cmd_compact()

    out = capsys.readouterr().out
    result = recording_path.read_text(encoding="utf-8")

    assert "Compacted recording in" in out
    assert result == '{"events":[{"dt":0.0,"type":"mouse_move","payload":{"x":1,"y":1}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}\n'


def test_cmd_edit_opens_editor(monkeypatch, tmp_path):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path

    recording_path = _active_recording_path(tmp_path)
    recording_path.write_text(
        '{"events":[{"dt":0.0,"type":"mouse_move","payload":{"x":1,"y":1}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}',
        encoding="utf-8",
    )

    seen = {}
    monkeypatch.setattr(
        inputlog_app.editor,
        "edit_recording",
        lambda path, data: seen.update({"path": path, "data": data}),
    )

    inputlog_app.cmd_edit()

    assert seen["path"] == recording_path
    assert seen["data"]["events"][0]["type"] == "mouse_move"


def test_cmd_limit_clamps_dt_values(tmp_path, capsys):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path
    app.ctx["trim"] = "0.1"

    recording_path = _active_recording_path(tmp_path)
    recording_path.write_text(
        '{"events":[{"dt":0.176025,"type":"mouse_move","payload":{"x":1,"y":1}},{"dt":0.05,"type":"key_down","payload":{"key":"a"}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}',
        encoding="utf-8",
    )

    inputlog_app.cmd_limit()

    out = capsys.readouterr().out
    result = recording_path.read_text(encoding="utf-8")

    assert "Limited recording in" in out
    assert "trim=0.1" in out
    assert result == '{"events":[{"dt":0.1,"type":"mouse_move","payload":{"x":1,"y":1}},{"dt":0.05,"type":"key_down","payload":{"key":"a"}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}\n'


def test_cmd_trimshift_rewrites_modifier_repeats(tmp_path, capsys):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path

    recording_path = _active_recording_path(tmp_path)
    recording_path.write_text(
        '{"events":[{"dt":0.0,"type":"key_down","payload":{"key":"shift"}},{"dt":0.01,"type":"key_down","payload":{"key":"shift"}},{"dt":0.02,"type":"key_down","payload":{"key":"f"}},{"dt":0.03,"type":"key_down","payload":{"key":"shift"}},{"dt":0.04,"type":"key_up","payload":{"key":"shift"}},{"dt":0.05,"type":"key_down","payload":{"key":"shift"}},{"dt":0.06,"type":"key_up","payload":{"key":"shift"}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}',
        encoding="utf-8",
    )

    inputlog_app.cmd_trimshift()

    out = capsys.readouterr().out
    result = recording_path.read_text(encoding="utf-8")

    assert "Trimmed modifier repeats in" in out
    assert result == '{"events":[{"dt":0.0,"type":"key_down","payload":{"key":"shift"}},{"dt":0.02,"type":"key_down","payload":{"key":"f"}},{"dt":0.04,"type":"key_up","payload":{"key":"shift"}},{"dt":0.05,"type":"key_down","payload":{"key":"shift"}},{"dt":0.06,"type":"key_up","payload":{"key":"shift"}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}\n'


def test_cmd_list_shows_available_recordings_and_active_marker(tmp_path, capsys):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path
    app.ctx["recording"] = "beta"

    _active_recording_path(tmp_path, "alpha").write_text("{}", encoding="utf-8")
    _active_recording_path(tmp_path, "beta").write_text("{}", encoding="utf-8")

    inputlog_app.cmd_list()

    out = capsys.readouterr().out

    assert "alpha" in out
    assert "beta *" in out


def test_cmd_copy_copies_active_recording(tmp_path, capsys):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path
    app.ctx["recording"] = "alpha"
    app.ctx["other-recording"] = "beta"

    source_path = _active_recording_path(tmp_path, "alpha")
    source_path.write_text(
        '{"events":[],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}\n',
        encoding="utf-8",
    )

    inputlog_app.cmd_copy()

    out = capsys.readouterr().out
    dest_path = _active_recording_path(tmp_path, "beta")

    assert "Copied recording from" in out
    assert dest_path.read_text(encoding="utf-8") == source_path.read_text(encoding="utf-8")


def test_cmd_rename_moves_active_recording(tmp_path, capsys):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path
    app.ctx["recording"] = "alpha"
    app.ctx["other-recording"] = "beta"

    source_path = _active_recording_path(tmp_path, "alpha")
    source_path.write_text(
        '{"events":[],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}\n',
        encoding="utf-8",
    )

    inputlog_app.cmd_rename()

    out = capsys.readouterr().out
    dest_path = _active_recording_path(tmp_path, "beta")

    assert "Renamed recording from" in out
    assert source_path.exists() is False
    assert dest_path.exists() is True


def test_cmd_delete_removes_active_recording(tmp_path, capsys):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path
    app.ctx["recording"] = "alpha"

    source_path = _active_recording_path(tmp_path, "alpha")
    source_path.write_text(
        '{"events":[],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}\n',
        encoding="utf-8",
    )

    inputlog_app.cmd_delete()

    out = capsys.readouterr().out

    assert "Deleted recording" in out
    assert source_path.exists() is False


def test_cmd_play_writes_recording_name_into_report(monkeypatch, tmp_path):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path
    app.ctx["recording"] = "beta"
    app.ctx["report"] = str(tmp_path / "inputlog-report.json")

    recording_path = _active_recording_path(tmp_path, "beta")
    recording_path.write_text(
        '{"events":[{"dt":0.0,"type":"key_down","payload":{"key":"a"}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}',
        encoding="utf-8",
    )

    monkeypatch.setattr(
        inputlog_app.player,
        "play",
        lambda recording: {"completed": True, "index": None, "labels_added": 0},
    )

    inputlog_app.cmd_play()

    report = json.loads((tmp_path / "inputlog-report.json").read_text(encoding="utf-8"))

    assert report["recording"] == "beta"


def test_cmd_play_creates_report_parent_and_writes_normal_lifecycle(
    monkeypatch, tmp_path
):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path
    app.ctx["recording"] = "beta"
    app.ctx["report"] = str(tmp_path / "reports" / "nested" / "play.json")

    recording_path = _active_recording_path(tmp_path, "beta")
    recording_path.write_text(
        '{"events":[],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}',
        encoding="utf-8",
    )
    monkeypatch.setattr(
        inputlog_app.player,
        "play",
        lambda recording: {"completed": True, "index": None, "labels_added": 0},
    )

    inputlog_app.cmd_play()

    report = json.loads(
        (tmp_path / "reports" / "nested" / "play.json").read_text(encoding="utf-8")
    )
    assert report == {
        "ts": report["ts"],
        "recording": "beta",
        "completion-status": "normal",
        "stage": "complete",
        "abort-index": None,
        "labels-added": 0,
        "error": None,
    }


def test_cmd_play_reports_malformed_recording(monkeypatch, tmp_path):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path
    app.ctx["report"] = str(tmp_path / "play.json")
    _active_recording_path(tmp_path).write_text("{not-json", encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        inputlog_app.cmd_play()

    report = json.loads((tmp_path / "play.json").read_text(encoding="utf-8"))
    assert report["completion-status"] == "error"
    assert report["stage"] == "recording-load"
    assert report["error"]["type"] == "JSONDecodeError"
    assert report["error"]["message"]


def test_cmd_play_reports_missing_recording(tmp_path):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path
    app.ctx["report"] = str(tmp_path / "play.json")

    with pytest.raises(FileNotFoundError):
        inputlog_app.cmd_play()

    report = json.loads((tmp_path / "play.json").read_text(encoding="utf-8"))
    assert report["completion-status"] == "error"
    assert report["stage"] == "recording-load"
    assert report["error"]["type"] == "FileNotFoundError"


def test_cmd_play_reports_playback_exception(monkeypatch, tmp_path):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path
    app.ctx["report"] = str(tmp_path / "play.json")
    _active_recording_path(tmp_path).write_text(
        '{"events":[],"metadata":{}}',
        encoding="utf-8",
    )
    monkeypatch.setattr(
        inputlog_app.player,
        "play",
        lambda recording: (_ for _ in ()).throw(RuntimeError("injection failed")),
    )

    with pytest.raises(RuntimeError, match="injection failed"):
        inputlog_app.cmd_play()

    report = json.loads((tmp_path / "play.json").read_text(encoding="utf-8"))
    assert report["completion-status"] == "error"
    assert report["stage"] == "playback"
    assert report["error"] == {
        "type": "RuntimeError",
        "message": "injection failed",
    }


def test_cmd_play_does_not_start_when_initial_report_cannot_be_written(
    monkeypatch, tmp_path
):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path
    app.ctx["report"] = str(tmp_path / "play.json")
    played = []
    monkeypatch.setattr(
        inputlog_app,
        "_write_json_atomically",
        lambda path, data: (_ for _ in ()).throw(PermissionError("report denied")),
    )
    monkeypatch.setattr(inputlog_app.player, "play", lambda recording: played.append(True))

    with pytest.raises(PermissionError, match="report denied"):
        inputlog_app.cmd_play()

    assert played == []


def test_cmd_play_keeps_prior_valid_report_when_a_later_update_fails(
    monkeypatch, tmp_path
):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path
    app.ctx["report"] = str(tmp_path / "play.json")
    _active_recording_path(tmp_path).write_text(
        '{"events":[],"metadata":{}}',
        encoding="utf-8",
    )
    monkeypatch.setattr(
        inputlog_app.player,
        "play",
        lambda recording: {"completed": True, "index": None, "labels_added": 0},
    )

    original_write = inputlog_app._write_json_atomically
    writes = []

    def fail_final_updates(path, data):
        writes.append(data["stage"])
        if len(writes) >= 4:
            raise OSError("final report update failed")
        original_write(path, data)

    monkeypatch.setattr(inputlog_app, "_write_json_atomically", fail_final_updates)

    with pytest.raises(OSError, match="final report update failed"):
        inputlog_app.cmd_play()

    report = json.loads((tmp_path / "play.json").read_text(encoding="utf-8"))
    assert report["completion-status"] == "running"
    assert report["stage"] == "playback"
