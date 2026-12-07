"""Re-apply colours after a replug or resume; notice changes from the CLI."""
import os

from gi.repository import Gio, GLib

from . import device, settings


class Watcher:
    def __init__(self, on_settings, on_status):
        self.on_settings, self.on_status = on_settings, on_status
        self.seen = None
        directory = os.path.dirname(settings.path())
        os.makedirs(directory, exist_ok=True)
        self.monitor = Gio.File.new_for_path(directory).monitor_directory(
            Gio.FileMonitorFlags.WATCH_MOVES, None)
        self.monitor.connect("changed", self._changed)
        try:
            self.bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
            self.bus.signal_subscribe(
                "org.freedesktop.login1", "org.freedesktop.login1.Manager",
                "PrepareForSleep", "/org/freedesktop/login1", None,
                Gio.DBusSignalFlags.NONE, self._sleep)
        except GLib.Error:
            self.bus = None
        self._poll()
        GLib.timeout_add_seconds(2, self._poll)

    def _poll(self):
        found = device.find_node()
        if not found:
            self.seen = None
        elif found[1] != self.seen:
            try:
                device.apply(settings.load(), persist=False)
                self.seen = found[1]
            except device.DeviceError as e:
                self.on_status(str(e))  # try again at the next poll
        return True

    def _sleep(self, *args):
        going_down = args[5].unpack()[0]
        if not going_down:
            self.seen = None

    def _changed(self, _monitor, file, other, _event):
        names = [f.get_basename() for f in (file, other) if f]
        if "settings.json" in names:
            self.on_settings()
