import lionscliapp as app

from inputlog import __version__
from inputlog import player
from inputlog import recorder
from inputlog import trim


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
    player.play(data)
    print("Playback complete.")


def cmd_trim():
    path = app.get_path("recording.json", "p")
    data = app.read_json("recording.json", "p")
    trimmed = trim.trim_recording(data)
    app.write_json("recording.json", trimmed, "p0")
    print(f"Trimmed recording in {path}")


def cmd_expand():
    path = app.get_path("recording.json", "p")
    data = app.read_json("recording.json", "p")
    app.write_json("recording.json", data, "p2")
    print(f"Expanded recording in {path}")


def cmd_test():
    print("Event test started. Press Ctrl+Shift+Alt+R to stop.")
    recorder.test_stream(_print_event)
    print("Event test stopped.")


def cmd_default():
    print("Tkinter UI is not implemented yet. Use: inputlog rec | inputlog play | inputlog print | inputlog trim | inputlog expand")


def declare():
    app.declare_app("inputlog", __version__)
    app.describe_app(
        "Record keyboard and mouse input into .inputlog/recording.json."
    )
    app.declare_projectdir(".inputlog")

    app.declare_cmd("rec", cmd_rec)
    app.describe_cmd("rec", "Record input events until the stop hotkey is pressed.")
    app.declare_cmd("play", cmd_play)
    app.describe_cmd("play", "Replay input events from .inputlog/recording.json.")
    app.declare_cmd("trim", cmd_trim)
    app.describe_cmd("trim", "Collapse consecutive mouse_move events to the last move in each run.")
    app.declare_cmd("expand", cmd_expand)
    app.describe_cmd("expand", "Rewrite .inputlog/recording.json with 2-space indentation.")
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
