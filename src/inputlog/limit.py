def limit_recording(recording, trim):
    trim = float(trim)
    events = []

    for event in recording["events"]:
        events.append(
            {
                "dt": round(min(float(event["dt"]), trim), 6),
                "type": event["type"],
                "payload": event["payload"],
            }
        )

    return {
        "events": events,
        "metadata": recording["metadata"],
    }
