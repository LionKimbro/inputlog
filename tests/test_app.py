import lionscliapp as app

from inputlog import app as inputlog_app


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
    recording_path = tmp_path / ".inputlog" / "recording.json"

    assert "Recording started." in out
    assert "Saved recording to" in out
    assert recording_path.exists()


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

    project_dir = tmp_path / ".inputlog"
    project_dir.mkdir(parents=True)
    recording_path = project_dir / "recording.json"
    recording_path.write_text(
        '{"events":[{"dt":0.0,"type":"key_down","payload":{"key":"a"}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}',
        encoding="utf-8",
    )

    seen = {}
    monkeypatch.setattr(
        inputlog_app.player,
        "play",
        lambda recording: seen.setdefault("recording", recording),
    )

    inputlog_app.cmd_play()

    out = capsys.readouterr().out

    assert "Playing recording from" in out
    assert "Playback complete." in out
    assert seen["recording"]["events"][0]["type"] == "key_down"


def test_cmd_trim_rewrites_recording(monkeypatch, tmp_path, capsys):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path

    project_dir = tmp_path / ".inputlog"
    project_dir.mkdir(parents=True)
    recording_path = project_dir / "recording.json"
    recording_path.write_text(
        '{"events":[{"dt":0.0,"type":"mouse_move","payload":{"x":1,"y":1}},{"dt":0.2,"type":"mouse_move","payload":{"x":2,"y":2}},{"dt":0.1,"type":"key_down","payload":{"key":"a"}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}',
        encoding="utf-8",
    )

    inputlog_app.cmd_trim()

    out = capsys.readouterr().out
    result = recording_path.read_text(encoding="utf-8")

    assert "Trimmed recording in" in out
    assert result == '{"events":[{"dt":0.2,"type":"mouse_move","payload":{"x":2,"y":2}},{"dt":0.1,"type":"key_down","payload":{"key":"a"}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}\n'


def test_cmd_expand_rewrites_recording_pretty(tmp_path, capsys):
    app.reset()
    inputlog_app.declare()
    app.execroot.g["execroot"] = tmp_path

    project_dir = tmp_path / ".inputlog"
    project_dir.mkdir(parents=True)
    recording_path = project_dir / "recording.json"
    recording_path.write_text(
        '{"events":[{"dt":0.0,"type":"mouse_move","payload":{"x":1,"y":1}}],"metadata":{"created_at":"2026-01-01T00:00:00+00:00","screen_width":800,"screen_height":600}}',
        encoding="utf-8",
    )

    inputlog_app.cmd_expand()

    out = capsys.readouterr().out
    result = recording_path.read_text(encoding="utf-8")

    assert "Expanded recording in" in out
    assert result == '{\n  "events": [\n    {\n      "dt": 0.0,\n      "type": "mouse_move",\n      "payload": {\n        "x": 1,\n        "y": 1\n      }\n    }\n  ],\n  "metadata": {\n    "created_at": "2026-01-01T00:00:00+00:00",\n    "screen_width": 800,\n    "screen_height": 600\n  }\n}\n'
