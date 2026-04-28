from datetime import UTC
from datetime import datetime


EVENT_TYPES = frozenset(
    {
        "mouse_move",
        "mouse_down",
        "mouse_up",
        "mouse_scroll",
        "key_down",
        "key_up",
        "label",
    }
)


def make_event(dt, event_type, payload):
    if event_type not in EVENT_TYPES:
        raise ValueError(f"Unknown event type: {event_type!r}")

    return {
        "dt": round(float(dt), 6),
        "type": event_type,
        "payload": payload,
    }


def make_metadata(screen_width, screen_height):
    return {
        "created_at": datetime.now(UTC).isoformat(),
        "screen_width": int(screen_width),
        "screen_height": int(screen_height),
    }


def make_recording(events, metadata):
    return {
        "events": events,
        "metadata": metadata,
    }


def make_label(text, dt=0.0):
    return make_event(dt, "label", {"text": str(text)})
