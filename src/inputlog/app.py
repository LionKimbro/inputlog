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
    print("Tkinter UI is not implemented yet. Use: inputlog rec | inputlog play | inputlog print | inputlog trim | inputlog trimshift | inputlog limit | inputlog expand | inputlog compact | inputlog edit")


def declare():
    app.declare_app("inputlog", __version__)
    app.describe_app(
        "Record keyboard and mouse input into .inputlog/recording.json."
    )
    app.declare_projectdir(".inputlog")
    app.declare_key("trim", "0.1")
    app.describe_key("trim", "Maximum dt used by the limit command.")

    app.declare_cmd("rec", cmd_rec)
    app.describe_cmd("rec", "Record input events until the stop hotkey is pressed.")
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


def _print_event(event):
    print(recorder.format_event(event), flush=True)
