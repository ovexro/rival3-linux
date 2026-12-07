"""Remember the last applied settings (the colours cannot be read back)."""
import json
import os
import tempfile

from . import protocol

MODES = ("off", "color", "default")
FLASHES = ("keep",) + protocol.FLASHES  # keep: send nothing about it
# "default" and "keep" mean a first run changes nothing on its own.
DEFAULTS = {"mode": "default", "front": "#ff6a00", "middle": "#ff6a00",
            "rear": "#ff6a00", "brightness": 100,
            "flash": "keep", "flash_color": "#ffffff",
            # shown in the window; sent only when the user applies them
            "cpi": [800, 1600, 3200], "cpi_active": 1, "polling": 1000}


def path():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, "rival3", "settings.json")


def _valid(key, value):
    if key == "mode":
        return value in MODES
    if key == "cpi":
        try:
            protocol.cpi(value)
        except (ValueError, TypeError):
            return False
        return True
    if key == "cpi_active":
        return type(value) is int and 1 <= value <= protocol.MAX_CPI_LEVELS
    if key == "polling":
        return type(value) is int and value in protocol.POLLING
    if key == "flash":
        return value in FLASHES
    if key == "brightness":
        return type(value) is int and 0 <= value <= 100
    try:
        protocol.parse_color(value)
    except (ValueError, AttributeError):
        return False
    return True


def load():
    """Saved settings, falling back to defaults for anything missing or bad."""
    result = dict(DEFAULTS)
    try:
        with open(path()) as f:
            saved = json.load(f)
    except (OSError, ValueError):
        return result
    if isinstance(saved, dict):
        result.update((k, saved[k]) for k in DEFAULTS
                      if k in saved and _valid(k, saved[k]))
    result["cpi_active"] = min(result["cpi_active"], len(result["cpi"]))
    return result


def save(values):
    directory = os.path.dirname(path())
    os.makedirs(directory, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(values, f, indent=2)
        os.replace(temp, path())
    finally:
        if os.path.exists(temp):
            os.remove(temp)
