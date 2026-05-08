import json
import time
from pathlib import Path

import lionscliapp as app

from inputlog import __version__
from inputlog import editor
from inputlog import limit
from inputlog import player
from inputlog import recorder
from inputlog import trim
from inputlog import trimshift


def cmd_rec():
    print("Recording started. Press Ctrl+Shift+Alt+R to stop.")
    data = recorder.record()
    app.write_json("recording.json", data, "p0")
    path = app.get_path("recording.json", "p")
    print(f"Saved recording to {path}")


def cmd_amend():
    path = app.get_path("recording.json", "p")
    print("Amend recording started. Press Ctrl+Shift+Alt+R to stop.")
    new_data = recorder.record()

    if path.exists():
        data = app.read_json("recording.json", "p")
        data["events"].extend(new_data["events"])
        app.write_json("recording.json", data, "p0")
        print(f"Amended recording in {path}")
    else:
        app.write_json("recording.json", new_data, "p0")
        print(f"Saved recording to {path}")


def cmd_append():
    source_path = _get_append_path()
    source_data = json.loads(source_path.read_text(encoding="utf-8"))
    path = app.get_path("recording.json", "p")

    if path.exists():
        data = app.read_json("recording.json", "p")
        data["events"].extend(source_data["events"])
        app.write_json("recording.json", data, "p0")
        print(f"Appended recording from {source_path} into {path}")
    else:
        app.write_json("recording.json", source_data, "p0")
        print(f"Saved recording to {path}")


def cmd_play():
    path = app.get_path("recording.json", "p")
    data = app.read_json("recording.json", "p")
    print(f"Playing recording from {path}")
    result = player.play(data)
    if result["labels_added"]:
        app.write_json("recording.json", data, "p0")
        print(f"Inserted {result['labels_added']} playback labels into {path}")
    if result["completed"]:
        print("Playback complete.")
    else:
        print(f"Playback aborted by user input at event index {result['index']}.")
    _write_play_report(result)


def cmd_trim():
    path = app.get_path("recording.json", "p")
    data = app.read_json("recording.json", "p")
    trimmed = trim.trim_recording(data)
    app.write_json("recording.json", trimmed, "p0")
    print(f"Trimmed recording in {path}")


def cmd_limit():
    path = app.get_path("recording.json", "p")
    data = app.read_json("recording.json", "p")
    limited = limit.limit_recording(data, app.ctx["trim"])
    app.write_json("recording.json", limited, "p0")
    print(f"Limited recording in {path} with trim={app.ctx['trim']}")


def cmd_trimshift():
    path = app.get_path("recording.json", "p")
    data = app.read_json("recording.json", "p")
    trimmed = trimshift.trimshift_recording(data)
    app.write_json("recording.json", trimmed, "p0")
    print(f"Trimmed modifier repeats in {path}")


def cmd_expand():
    path = app.get_path("recording.json", "p")
    data = app.read_json("recording.json", "p")
    app.write_json("recording.json", data, "p2")
    print(f"Expanded recording in {path}")


def cmd_compact():
    path = app.get_path("recording.json", "p")
    data = app.read_json("recording.json", "p")
    app.write_json("recording.json", data, "p0")
    print(f"Compacted recording in {path}")


def cmd_edit():
    path = app.get_path("recording.json", "p")
    data = app.read_json("recording.json", "p")
    editor.edit_recording(path, data)


def cmd_test():
    print("Event test started. Press Ctrl+Shift+Alt+R to stop.")
    recorder.test_stream(_print_event)
    print("Event test stopped.")


def cmd_default():
    print("Tkinter UI is not implemented yet. Use: inputlog rec | inputlog amend | inputlog --append other.json append | inputlog play | inputlog print | inputlog trim | inputlog trimshift | inputlog limit | inputlog expand | inputlog compact | inputlog edit")


def declare():
    app.declare_app("inputlog", __version__)
    app.describe_app(
        "Record keyboard and mouse input into .inputlog/recording.json."
    )
    app.declare_projectdir(".inputlog")
    app.declare_key("trim", "0.1")
    app.describe_key("trim", "Maximum dt used by the limit command.")
    app.declare_key("append", "")
    app.describe_key("append", "Path to a prior inputlog JSON file used by the append command.")
    app.declare_key("report", "")
    app.describe_key("report", "Path to write a completion-status report after 'play' (empty = no report).")

    app.declare_cmd("rec", cmd_rec)
    app.describe_cmd("rec", "Record input events until the stop hotkey is pressed.")
    app.declare_cmd("amend", cmd_amend)
    app.describe_cmd("amend", "Record a fresh segment and append it to .inputlog/recording.json.")
    app.declare_cmd("append", cmd_append)
    app.describe_cmd("append", "Append events from another inputlog JSON file into .inputlog/recording.json.")
    app.declare_cmd("play", cmd_play)
    app.describe_cmd("play", "Replay input events from .inputlog/recording.json.")
    app.declare_cmd("trim", cmd_trim)
    app.describe_cmd("trim", "For long mouse_move runs, keep only the first 5 and last 5 moves.")
    app.declare_cmd("trimshift", cmd_trimshift)
    app.describe_cmd("trimshift", "Remove repeated key_down events for shift, ctrl, and alt until their key_up arrives.")
    app.declare_cmd("limit", cmd_limit)
    app.describe_cmd("limit", "Clamp every event dt to the configured trim value.")
    app.declare_cmd("expand", cmd_expand)
    app.describe_cmd("expand", "Rewrite .inputlog/recording.json with 2-space indentation.")
    app.declare_cmd("compact", cmd_compact)
    app.describe_cmd("compact", "Rewrite .inputlog/recording.json in compact single-line form.")
    app.declare_cmd("edit", cmd_edit)
    app.describe_cmd("edit", "Open a tkinter editor for .inputlog/recording.json.")
    app.declare_cmd("print", cmd_test)
    app.describe_cmd("print", "Print detected input events until the stop hotkey is pressed.")

    app.declare_cmd("", cmd_default)


def main():
    declare()
    app.main()


if __name__ == "__main__":
    main()


def _write_play_report(result):
    report_path_str = app.ctx["report"]
    if not report_path_str:
        return
    status = "normal" if result["completed"] else "user-aborted"
    report = {
        "ts": str(int(time.time())),
        "completion-status": status,
        "abort-index": result["index"],
        "labels-added": result["labels_added"],
    }
    Path(report_path_str).expanduser().resolve().write_text(
        json.dumps(report), encoding="utf-8"
    )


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
