import json
from pathlib import Path

from lionscliapp.application import application
from lionscliapp.ctx import ctx
from lionscliapp.paths import get_project_root


def get_recording_name():
    return str(_get_option_value("recording")).strip()


def get_other_recording_name():
    name = str(_get_option_value("other-recording") or "").strip()
    if not name:
        raise ValueError(
            "This command requires --other-recording <name> or `inputlog set other-recording <name>`."
        )
    return name


def get_recordings_dir():
    value = _get_option_value("projpath.recordings")
    if isinstance(value, Path):
        return value

    path = Path(value).expanduser()
    if not path.is_absolute():
        path = get_project_root() / path
    return path


def get_recording_path(name=None):
    recording_name = str(name or get_recording_name()).strip()
    if not recording_name:
        raise ValueError("recording name cannot be empty")
    return get_recordings_dir() / f"{recording_name}.json"


def load_recording(name=None):
    return json.loads(get_recording_path(name).read_text(encoding="utf-8"))


def save_recording(data, name=None, indent=0):
    path = get_recording_path(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_format_json(data, indent), encoding="utf-8")
    return path


def list_recordings():
    recordings_dir = get_recordings_dir()
    if not recordings_dir.exists():
        return []
    return sorted(path.stem for path in recordings_dir.glob("*.json"))


def copy_recording(source_name=None, dest_name=None):
    source = get_recording_path(source_name)
    dest = get_recording_path(dest_name or get_other_recording_name())
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    return source, dest


def rename_recording(source_name=None, dest_name=None):
    source = get_recording_path(source_name)
    dest = get_recording_path(dest_name or get_other_recording_name())
    dest.parent.mkdir(parents=True, exist_ok=True)
    source.replace(dest)
    return source, dest


def delete_recording(name=None):
    path = get_recording_path(name)
    path.unlink()
    return path


def _get_option_value(key):
    if key in ctx:
        return ctx[key]
    return application["options"][key]["default"]


def _format_json(data, indent):
    if indent == 0:
        return json.dumps(data, separators=(",", ":")) + "\n"
    return json.dumps(data, indent=indent) + "\n"
