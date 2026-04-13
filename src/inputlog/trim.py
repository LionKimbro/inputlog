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
        last_event = event

        while j < len(events) and events[j]["type"] == "mouse_move":
            last_event = events[j]
            j += 1

        trimmed.append(
            {
                "dt": round(float(last_event["dt"]), 6),
                "type": "mouse_move",
                "payload": last_event["payload"],
            }
        )
        i = j

    return {
        "events": trimmed,
        "metadata": recording["metadata"],
    }
