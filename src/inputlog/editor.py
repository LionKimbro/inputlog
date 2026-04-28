import tkinter as tk
from tkinter import messagebox

from inputlog import schema


ROW_HEIGHT = 64
CANVAS_WIDTH = 920

g = {}


def edit_recording(path, recording):
    _reset_state(path, recording)
    _build_window()
    _refresh_rows()
    g["root"].mainloop()


def build_rows(events):
    rows = []
    i = 0

    while i < len(events):
        event = events[i]

        if event["type"] == "mouse_move":
            j = i + 1
            while j < len(events) and events[j]["type"] == "mouse_move":
                j += 1

            if j - i > 1:
                rows.append(_build_move_run_row(events, i, j - 1))
            else:
                rows.append(_build_event_row(events, i))
            i = j
            continue

        rows.append(_build_event_row(events, i))
        i += 1

    return rows


def delete_range(events, start, end):
    del events[start:end + 1]


def set_dt_range(events, start, end, value):
    value = round(float(value), 6)
    for index in range(start, end + 1):
        events[index]["dt"] = value


def collapse_move_run_to_one(events, start, end):
    last_event = events[end]
    events[start:end + 1] = [
        {
            "dt": round(float(last_event["dt"]), 6),
            "type": "mouse_move",
            "payload": dict(last_event["payload"]),
        }
    ]


def keep_first_n(events, start, end, n):
    if end - start + 1 <= n:
        return
    del events[start + n:end + 1]


def keep_last_n(events, start, end, n):
    count = end - start + 1
    if count <= n:
        return
    del events[start:end - n + 1]


def keep_first_and_last_n(events, start, end, n):
    count = end - start + 1
    if count <= n * 2:
        return
    del events[start + n:end - n + 1]


def insert_label_after(events, index, text):
    events.insert(index + 1, schema.make_label(text))


def _reset_state(path, recording):
    g.clear()
    g["path"] = path
    g["recording"] = recording
    g["rows"] = []
    g["selected_row"] = None


def _build_window():
    root = tk.Tk()
    root.title("inputlog editor")
    root.geometry("1280x840")
    root.rowconfigure(0, weight=1)
    root.columnconfigure(0, weight=1)

    main = tk.Frame(root)
    main.grid(sticky="nsew")
    main.rowconfigure(0, weight=1)
    main.columnconfigure(0, weight=1)

    left = tk.Frame(main)
    left.grid(row=0, column=0, sticky="nsew")
    left.rowconfigure(1, weight=1)
    left.columnconfigure(0, weight=1)

    info = tk.Label(
        left,
        text=str(g["path"]),
        anchor="w",
        padx=10,
        pady=8,
    )
    info.grid(row=0, column=0, sticky="ew")

    canvas = tk.Canvas(left, background="#f2efe8", width=CANVAS_WIDTH, highlightthickness=0)
    scrollbar = tk.Scrollbar(left, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.grid(row=1, column=0, sticky="nsew")
    scrollbar.grid(row=1, column=1, sticky="ns")

    right = tk.Frame(main, padx=12, pady=12)
    right.grid(row=0, column=1, sticky="ns")

    selected = tk.StringVar(value="No selection")
    dt_var = tk.StringVar(value="0.0")
    label_var = tk.StringVar(value="label")
    status = tk.StringVar(value="Loaded recording")

    tk.Label(right, text="Selection", anchor="w").pack(fill="x")
    tk.Label(right, textvariable=selected, justify="left", anchor="w", wraplength=280).pack(fill="x", pady=(0, 12))

    tk.Label(right, text="Set dt").pack(anchor="w")
    tk.Entry(right, textvariable=dt_var).pack(fill="x", pady=(0, 8))
    tk.Button(right, text="Apply Dt", command=_handle_set_dt).pack(fill="x")

    tk.Label(right, text="Label text").pack(anchor="w", pady=(12, 0))
    tk.Entry(right, textvariable=label_var).pack(fill="x", pady=(0, 8))
    tk.Button(right, text="Insert Label After", command=_handle_insert_label).pack(fill="x")

    tk.Label(right, text="Edit").pack(anchor="w", pady=(12, 0))
    tk.Button(right, text="Delete", command=_handle_delete).pack(fill="x")
    tk.Button(right, text="Collapse To One", command=_handle_collapse).pack(fill="x")
    tk.Button(right, text="Keep First 3", command=_handle_keep_first_three).pack(fill="x")
    tk.Button(right, text="Keep Last 3", command=_handle_keep_last_three).pack(fill="x")
    tk.Button(right, text="Keep First/Last 3", command=_handle_keep_ends_three).pack(fill="x")

    tk.Label(right, text="File").pack(anchor="w", pady=(12, 0))
    tk.Button(right, text="Save Compact", command=_handle_save_compact).pack(fill="x")
    tk.Button(right, text="Save Expanded", command=_handle_save_expanded).pack(fill="x")
    tk.Button(right, text="Reload", command=_handle_reload).pack(fill="x")

    tk.Label(right, textvariable=status, justify="left", anchor="w", wraplength=280).pack(fill="x", pady=(12, 0))

    canvas.bind("<Button-1>", _handle_canvas_click)
    canvas.bind("<MouseWheel>", _handle_mousewheel)

    g["root"] = root
    g["canvas"] = canvas
    g["selected_text"] = selected
    g["dt_var"] = dt_var
    g["label_var"] = label_var
    g["status"] = status


def _refresh_rows():
    g["rows"] = build_rows(g["recording"]["events"])
    _draw_rows()
    _update_selection_text()


def _draw_rows():
    canvas = g["canvas"]
    canvas.delete("all")

    width = CANVAS_WIDTH
    rows = g["rows"]

    for idx, row in enumerate(rows):
        top = idx * ROW_HEIGHT
        bottom = top + ROW_HEIGHT - 4
        selected = idx == g["selected_row"]
        fill = _get_row_fill(row, selected)

        canvas.create_rectangle(12, top + 8, width - 12, bottom, fill=fill, outline="#9a8f7a", tags=(f"row:{idx}",))
        canvas.create_text(24, top + 18, anchor="nw", text=row["title"], font=("Segoe UI", 10, "bold"), tags=(f"row:{idx}",))
        canvas.create_text(24, top + 40, anchor="nw", text=row["detail"], font=("Consolas", 9), tags=(f"row:{idx}",))

    canvas.configure(scrollregion=(0, 0, width, max(ROW_HEIGHT * max(len(rows), 1), 600)))


def _build_move_run_row(events, start, end):
    count = end - start + 1
    duration = round(sum(float(events[i]["dt"]) for i in range(start, end + 1)), 6)
    last = events[end]["payload"]

    return {
        "kind": "move_run",
        "start": start,
        "end": end,
        "title": f"mouse_move x{count} -> ({last['x']}, {last['y']})",
        "detail": f"start={start}  end={end}  duration={duration:.6f}s",
    }


def _build_event_row(events, index):
    event = events[index]
    event_type = event["type"]
    payload = event["payload"]

    if event_type == "label":
        title = f"label: {payload['text']}"
    else:
        title = f"{event_type} {payload}"

    return {
        "kind": event_type,
        "start": index,
        "end": index,
        "title": title,
        "detail": f"start={index}  duration={float(event['dt']):.6f}s",
    }


def _get_row_fill(row, selected):
    if selected:
        return "#fff4c2"

    if row["kind"] == "label":
        return "#dff3df"

    return "#ffffff"


def _get_selected_row():
    if g["selected_row"] is None:
        return None
    if g["selected_row"] >= len(g["rows"]):
        g["selected_row"] = None
        return None
    return g["rows"][g["selected_row"]]


def _require_selection():
    row = _get_selected_row()
    if row is None:
        messagebox.showinfo("inputlog", "Select a row first.")
        return None
    return row


def _handle_canvas_click(event):
    row_index = int(g["canvas"].canvasy(event.y) // ROW_HEIGHT)
    if 0 <= row_index < len(g["rows"]):
        g["selected_row"] = row_index
        _draw_rows()
        _update_selection_text()


def _handle_mousewheel(event):
    g["canvas"].yview_scroll(int(-event.delta / 120), "units")


def _handle_delete():
    row = _require_selection()
    if row is None:
        return

    delete_range(g["recording"]["events"], row["start"], row["end"])
    _after_edit("Deleted selection.")


def _handle_set_dt():
    row = _require_selection()
    if row is None:
        return

    try:
        value = float(g["dt_var"].get())
    except ValueError:
        messagebox.showerror("inputlog", "dt must be a number.")
        return

    set_dt_range(g["recording"]["events"], row["start"], row["end"], value)
    _after_edit(f"Set dt to {value}.")


def _handle_insert_label():
    row = _require_selection()
    if row is None:
        return

    text = g["label_var"].get().strip()
    if not text:
        messagebox.showerror("inputlog", "Label text cannot be empty.")
        return

    insert_label_after(g["recording"]["events"], row["end"], text)
    _after_edit("Inserted label.")


def _handle_collapse():
    row = _require_selection()
    if row is None or row["kind"] != "move_run":
        messagebox.showinfo("inputlog", "Select a collapsed mouse_move run.")
        return

    collapse_move_run_to_one(g["recording"]["events"], row["start"], row["end"])
    _after_edit("Collapsed move run to one event.")


def _handle_keep_first_three():
    row = _require_selection()
    if row is None or row["kind"] != "move_run":
        messagebox.showinfo("inputlog", "Select a collapsed mouse_move run.")
        return

    keep_first_n(g["recording"]["events"], row["start"], row["end"], 3)
    _after_edit("Kept first 3 move events.")


def _handle_keep_last_three():
    row = _require_selection()
    if row is None or row["kind"] != "move_run":
        messagebox.showinfo("inputlog", "Select a collapsed mouse_move run.")
        return

    keep_last_n(g["recording"]["events"], row["start"], row["end"], 3)
    _after_edit("Kept last 3 move events.")


def _handle_keep_ends_three():
    row = _require_selection()
    if row is None or row["kind"] != "move_run":
        messagebox.showinfo("inputlog", "Select a collapsed mouse_move run.")
        return

    keep_first_and_last_n(g["recording"]["events"], row["start"], row["end"], 3)
    _after_edit("Kept first and last 3 move events.")


def _handle_save_compact():
    _save_recording(compact=True)


def _handle_save_expanded():
    _save_recording(compact=False)


def _handle_reload():
    content = g["path"].read_text(encoding="utf-8")
    import json
    g["recording"] = json.loads(content)
    g["selected_row"] = None
    _refresh_rows()
    g["status"].set("Reloaded from disk.")


def _save_recording(compact):
    import json

    if compact:
        content = json.dumps(g["recording"], separators=(",", ":")) + "\n"
    else:
        content = json.dumps(g["recording"], indent=2) + "\n"

    g["path"].write_text(content, encoding="utf-8")
    g["status"].set("Saved.")


def _after_edit(message):
    g["selected_row"] = None
    _refresh_rows()
    g["status"].set(message)


def _update_selection_text():
    row = _get_selected_row()
    if row is None:
        g["selected_text"].set("No selection")
        return

    g["selected_text"].set(
        f"{row['title']}\n{row['detail']}"
    )
