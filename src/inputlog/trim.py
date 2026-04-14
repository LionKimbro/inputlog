def trim_recording(recording):
    events = recording["events"]
    trimmed = []
    i = 0

    while i < len(events):
        event = events[i]

        if event["type"] != "mouse_move":
            trimmed.append(event)
            i += 1
            continue

        j = i

        while j < len(events) and events[j]["type"] == "mouse_move":
            j += 1

        move_run = events[i:j]
        trimmed.extend(_trim_move_run(move_run))
        i = j

    return {
        "events": trimmed,
        "metadata": recording["metadata"],
    }


def _trim_move_run(move_run):
    if len(move_run) <= 10:
        return move_run

    return move_run[:5] + move_run[-5:]
