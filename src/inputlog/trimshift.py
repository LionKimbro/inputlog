MODIFIER_KEY_NAMES = frozenset(
    {
        "shift",
        "shift_l",
        "shift_r",
        "ctrl",
        "ctrl_l",
        "ctrl_r",
        "alt",
        "alt_l",
        "alt_r",
    }
)


def trimshift_recording(recording):
    events = []
    down = set()

    for event in recording["events"]:
        if event["type"] == "key_down":
            key = event["payload"]["key"]
            if key in MODIFIER_KEY_NAMES:
                if key in down:
                    continue
                down.add(key)

        elif event["type"] == "key_up":
            key = event["payload"]["key"]
            if key in MODIFIER_KEY_NAMES:
                down.discard(key)

        events.append(event)

    return {
        "events": events,
        "metadata": recording["metadata"],
    }
