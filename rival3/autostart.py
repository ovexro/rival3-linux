"""The optional "Start at login" desktop entry."""
import os

ENTRY = """[Desktop Entry]
Type=Application
Name=Rival 3
Exec="{command}" --hidden
Icon=rival3
X-GNOME-Autostart-enabled=true
"""


def path():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, "autostart", "rival3.desktop")


def command():
    return os.path.expanduser("~/.local/bin/rival3-gui")


def is_enabled():
    return os.path.exists(path())


def set_enabled(enabled):
    if enabled:
        os.makedirs(os.path.dirname(path()), exist_ok=True)
        with open(path(), "w") as f:
            f.write(ENTRY.format(command=command()))
    elif is_enabled():
        os.remove(path())
