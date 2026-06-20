import json
import os
import sys
import tempfile
import time
from pathlib import Path

import lionscliapp as app

from inputlog import __version__
from inputlog import editor
from inputlog import limit
from inputlog import player
from inputlog import recorder
from inputlog import recordings
from inputlog import trim
from inputlog import trimshift


def cmd_rec():
    print("Recording started. Press Ctrl+Shift+Alt+R to stop.")
    data = recorder.record()
    path = recordings.save_recording(data, indent=0)
    print(f"Saved recording to {path}")


def cmd_amend():
    path = recordings.get_recording_path()
    print("Amend recording started. Press Ctrl+Shift+Alt+R to stop.")
    new_data = recorder.record()

    if path.exists():
        data = recordings.load_recording()
        data["events"].extend(new_data["events"])
        recordings.save_recording(data, indent=0)
        print(f"Amended recording in {path}")
    else:
        recordings.save_recording(new_data, indent=0)
        print(f"Saved recording to {path}")


def cmd_append():
    source_path = _get_append_path()
    source_data = json.loads(source_path.read_text(encoding="utf-8"))
    path = recordings.get_recording_path()

    if path.exists():
        data = recordings.load_recording()
        data["events"].extend(source_data["events"])
        recordings.save_recording(data, indent=0)
        print(f"Appended recording from {source_path} into {path}")
    else:
        recordings.save_recording(source_data, indent=0)
        print(f"Saved recording to {path}")


def cmd_play():
    report = _make_play_report()
    _update_play_report(report, "running", "initializing")

    stage = "recording-load"
    try:
        _update_play_report(report, "running", stage)
        path = recordings.get_recording_path()
        data = recordings.load_recording()

        stage = "playback"
        _update_play_report(report, "running", stage)
        print(f"Playing recording from {path}")
        result = player.play(data)
        report["abort-index"] = result["index"]
        report["labels-added"] = result["labels_added"]

        if result["labels_added"]:
            stage = "recording-save"
            _update_play_report(report, "running", stage)
            recordings.save_recording(data, indent=0)
            print(f"Inserted {result['labels_added']} playback labels into {path}")

        stage = "complete"
        if result["completed"]:
            print("Playback complete.")
            _update_play_report(report, "normal", stage)
        else:
            print(f"Playback aborted by user input at event index {result['index']}.")
            _update_play_report(report, "user-aborted", stage)
    except BaseException as exc:
        _report_play_error(report, stage, exc)
        raise


def cmd_trim():
    path = recordings.get_recording_path()
    data = recordings.load_recording()
    trimmed = trim.trim_recording(data)
    recordings.save_recording(trimmed, indent=0)
    print(f"Trimmed recording in {path}")


def cmd_limit():
    path = recordings.get_recording_path()
    data = recordings.load_recording()
    limited = limit.limit_recording(data, app.ctx["trim"])
    recordings.save_recording(limited, indent=0)
    print(f"Limited recording in {path} with trim={app.ctx['trim']}")


def cmd_trimshift():
    path = recordings.get_recording_path()
    data = recordings.load_recording()
    trimmed = trimshift.trimshift_recording(data)
    recordings.save_recording(trimmed, indent=0)
    print(f"Trimmed modifier repeats in {path}")


def cmd_expand():
    path = recordings.get_recording_path()
    data = recordings.load_recording()
    recordings.save_recording(data, indent=2)
    print(f"Expanded recording in {path}")


def cmd_compact():
    path = recordings.get_recording_path()
    data = recordings.load_recording()
    recordings.save_recording(data, indent=0)
    print(f"Compacted recording in {path}")


def cmd_edit():
    path = recordings.get_recording_path()
    data = recordings.load_recording()
    editor.edit_recording(path, data)


def cmd_list():
    active = recordings.get_recording_name()
    names = recordings.list_recordings()
    if not names:
        print("No recordings found.")
        return

    for name in names:
        marker = " *" if name == active else ""
        print(f"{name}{marker}")


def cmd_copy():
    source, dest = recordings.copy_recording()
    print(f"Copied recording from {source} to {dest}")


def cmd_rename():
    source, dest = recordings.rename_recording()
    print(f"Renamed recording from {source} to {dest}")


def cmd_delete():
    path = recordings.delete_recording()
    print(f"Deleted recording {path}")


def cmd_test():
    print("Event test started. Press Ctrl+Shift+Alt+R to stop.")
    recorder.test_stream(_print_event)
    print("Event test stopped.")


def cmd_default():
    print("Tkinter UI is not implemented yet. Use: inputlog rec | inputlog amend | inputlog --append other.json append | inputlog play | inputlog print | inputlog trim | inputlog trimshift | inputlog limit | inputlog expand | inputlog compact | inputlog edit | inputlog list | inputlog copy | inputlog rename | inputlog delete")


def declare():
    app.declare_app("inputlog", __version__)
    app.describe_app(
        "Record keyboard and mouse input into .inputlog/recordings/<recording>.json."
    )
    app.declare_projectdir(".inputlog")
    app.declare_key("recording", "default")
    app.describe_key("recording", "The active recording name.")
    app.declare_key("projpath.recordings", "recordings/")
    app.describe_key(
        "projpath.recordings",
        "Directory that stores recording JSON files relative to the project directory.",
    )
    app.declare_key("trim", "0.1")
    app.describe_key("trim", "Maximum dt used by the limit command.")
    app.declare_key("append", "")
    app.describe_key("append", "Path to a prior inputlog JSON file used by the append command.")
    app.declare_key("other-recording", "")
    app.describe_key("other-recording", "The secondary recording name used by copy and rename.")
    app.declare_key("report", "")
    app.describe_key(
        "report",
        "Path to maintain a lifecycle and completion report during 'play' (empty = no report).",
    )

    app.declare_cmd("rec", cmd_rec)
    app.describe_cmd("rec", "Record input events until the stop hotkey is pressed.")
    app.declare_cmd("amend", cmd_amend)
    app.describe_cmd("amend", "Record a fresh segment and append it to the active recording.")
    app.declare_cmd("append", cmd_append)
    app.describe_cmd("append", "Append events from another inputlog JSON file into the active recording.")
    app.declare_cmd("play", cmd_play)
    app.describe_cmd("play", "Replay input events from the active recording.")
    app.declare_cmd("trim", cmd_trim)
    app.describe_cmd("trim", "For long mouse_move runs, keep only the first 5 and last 5 moves.")
    app.declare_cmd("trimshift", cmd_trimshift)
    app.describe_cmd("trimshift", "Remove repeated key_down events for shift, ctrl, and alt until their key_up arrives.")
    app.declare_cmd("limit", cmd_limit)
    app.describe_cmd("limit", "Clamp every event dt to the configured trim value.")
    app.declare_cmd("expand", cmd_expand)
    app.describe_cmd("expand", "Rewrite the active recording with 2-space indentation.")
    app.declare_cmd("compact", cmd_compact)
    app.describe_cmd("compact", "Rewrite the active recording in compact single-line form.")
    app.declare_cmd("edit", cmd_edit)
    app.describe_cmd("edit", "Open a tkinter editor for the active recording.")
    app.declare_cmd("print", cmd_test)
    app.describe_cmd("print", "Print detected input events until the stop hotkey is pressed.")
    app.declare_cmd("list", cmd_list)
    app.describe_cmd("list", "List available recordings and mark the active one.")
    app.declare_cmd("copy", cmd_copy)
    app.describe_cmd("copy", "Copy the active recording to --other-recording.")
    app.declare_cmd("rename", cmd_rename)
    app.describe_cmd("rename", "Rename the active recording to --other-recording.")
    app.declare_cmd("delete", cmd_delete)
    app.describe_cmd("delete", "Delete the active recording.")

    app.declare_cmd("", cmd_default)


def main():
    declare()
    app.main()


if __name__ == "__main__":
    main()


def _make_play_report():
    return {
        "ts": str(int(time.time())),
        "recording": recordings.get_recording_name(),
        "completion-status": "running",
        "stage": "initializing",
        "abort-index": None,
        "labels-added": 0,
        "error": None,
    }


def _update_play_report(report, status, stage):
    report["ts"] = str(int(time.time()))
    report["completion-status"] = status
    report["stage"] = stage
    report["error"] = None
    _write_play_report(report)


def _report_play_error(report, stage, exc):
    report["ts"] = str(int(time.time()))
    report["completion-status"] = "error"
    report["stage"] = stage
    report["error"] = {
        "type": type(exc).__name__,
        "message": str(exc),
    }

    try:
        _write_play_report(report)
    except BaseException as report_exc:
        print(
            f"inputlog could not update its play report after {stage} failed: "
            f"{type(report_exc).__name__}: {report_exc}",
            file=sys.stderr,
        )


def _write_play_report(report):
    report_path_str = app.ctx.get("report", "")
    if not report_path_str:
        return

    report_path = Path(report_path_str).expanduser().resolve()
    report_path.parent.mkdir(parents=True, exist_ok=True)
    _write_json_atomically(report_path, report)


def _write_json_atomically(path, data):
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as temp:
            temp_path = Path(temp.name)
            json.dump(data, temp, separators=(",", ":"))
            temp.flush()
            os.fsync(temp.fileno())
        temp_path.replace(path)
    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink()


def _print_event(event):
    print(recorder.format_event(event), flush=True)


def _get_append_path():
    raw = app.ctx["append"]
    if not raw:
        raise ValueError("append command requires --append <path-to-json>")

    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = app.execroot.get_execroot() / path

    return path.resolve()
