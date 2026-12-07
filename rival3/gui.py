import sys

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk  # noqa: E402

from . import control, device, protocol, settings, tray, watch  # noqa: E402

CSS = b"""
.r3 { background: #121316; color: #e8e8ea; }
.r3 label { color: #e8e8ea; }
.r3 .title { font-size: 22px; font-weight: 300; letter-spacing: 6px; }
.r3 .dim, .r3 .section { color: #80838c; font-size: 11px; }
.r3 .section { font-weight: bold; letter-spacing: 2px; }
.r3 .card { background: #1a1c20; border-radius: 14px; padding: 16px; }
.r3 button {
    background: #24262c; background-image: none; border: none; box-shadow: none;
    text-shadow: none; border-radius: 8px; padding: 7px 10px; min-height: 20px;
}
.r3 button:hover { background: #2e3138; }
.r3 button:checked, .r3 button.apply { background: #e8620c; }
.r3 button:checked label, .r3 button.apply label { color: #ffffff; }
.r3 button.apply { padding: 11px; border-radius: 10px; }
.r3 button.apply:hover { background: #f5761f; }
.r3 spinbutton, .r3 spinbutton entry {
    background: #24262c; background-image: none; color: #e8e8ea; border: none;
    box-shadow: none;
}
.r3 spinbutton { border-radius: 8px; }
.r3 spinbutton:disabled { opacity: 0.35; }
.r3 scale trough { background: #2e3138; border: none; min-height: 4px; }
.r3 scale highlight { background: #e8620c; border: none; }
.r3 scale slider {
    background: #e8e8ea; background-image: none; border: none; box-shadow: none;
    min-width: 14px; min-height: 14px; border-radius: 7px;
}
.r3 .colors:disabled, .r3 scale:disabled, .r3 button:disabled { opacity: 0.35; }
"""

MODES = [("off", "Off"), ("color", "Colour"), ("default", "Mouse default")]
FLASHES = [("keep", "Unchanged"), ("off", "Off"), ("color", "Colour"),
           ("random", "Random")]
HINTS = {"off": "Saved in the mouse",
         "color": "Kept while Rival 3 runs: enable Start at login in the tray",
         "default": "Saved in the mouse"}


def styled(widget, *classes):
    for name in classes:
        widget.get_style_context().add_class(name)
    return widget


def label(text, *classes, **kwargs):
    kwargs.setdefault("xalign", 0)
    return styled(Gtk.Label(label=text, **kwargs), *classes)


class Choice:
    """A row of mutually exclusive buttons."""

    def __init__(self, options, active, on_change=None):
        self.widget = Gtk.Box(spacing=6, homogeneous=True)
        self.value = active
        self.buttons = {}
        first = None
        for value, text in options:
            button = Gtk.RadioButton.new_with_label_from_widget(first, text)
            first = first or button
            button.set_mode(False)  # look like a button, not a radio dot
            self.buttons[value] = button
            button.set_active(value == active)
            button.connect("toggled", self._toggled, value, on_change)
            self.widget.pack_start(button, True, True, 0)

    def select(self, value):
        self.buttons[value].set_active(True)

    def _toggled(self, button, value, on_change):
        if button.get_active():
            self.value = value
            if on_change:
                on_change(value)


def card(*rows):
    box = styled(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10),
                 "card")
    for row in rows:
        box.pack_start(row, False, False, 0)
    return box


def to_rgba(color):
    rgba = Gdk.RGBA()
    rgba.parse(color)
    return rgba


def to_hex(rgba):
    return "#%02x%02x%02x" % tuple(
        round(v * 255) for v in (rgba.red, rgba.green, rgba.blue))


def sensitivity():
    """The CPI and polling page; has show_values(values)."""
    saved = settings.load()
    try:
        rate_now = device.read_polling()
    except device.DeviceError:
        rate_now = saved["polling"]

    spins, grid = [], Gtk.Grid(row_spacing=6, column_spacing=8)
    for n in range(protocol.MAX_CPI_LEVELS):
        spin = Gtk.SpinButton.new_with_range(
            protocol.CPI_MIN, protocol.CPI_MAX, protocol.CPI_STEP)
        spin.set_numeric(True)
        spin.set_hexpand(True)
        spins.append(spin)
        grid.attach(label("Level %d" % (n + 1), "dim"), 0, n, 1, 1)
        grid.attach(spin, 1, n, 1, 1)

    def count_changed(value):
        for n, spin in enumerate(spins):
            spin.set_sensitive(n < value)
        for n, button in active.buttons.items():
            button.set_sensitive(n <= value)
        if active.value > value:
            active.select(value)

    numbers = [(n, str(n)) for n in range(1, protocol.MAX_CPI_LEVELS + 1)]
    active = Choice(numbers, saved["cpi_active"])
    count = Choice(numbers, len(saved["cpi"]), on_change=count_changed)
    rate = Choice([(r, str(r)) for r in sorted(protocol.POLLING)], rate_now)
    status = label("Nothing is sent until you press the button. The mouse "
                   "cannot report its CPI levels.", "dim", xalign=0.5,
                   wrap=True, max_width_chars=40)

    def show_values(values):
        levels = values["cpi"]
        for n, spin in enumerate(spins):
            spin.set_value(levels[n] if n < len(levels) else levels[-1])
        count.select(len(levels))
        count_changed(len(levels))
        active.select(values["cpi_active"])

    def apply(_button):
        levels = []
        for spin in spins[:count.value]:
            spin.update()
            step = protocol.CPI_STEP
            levels.append(int(round(spin.get_value() / step) * step))
        _sent, message = control.performance(levels, active.value, rate.value)
        status.set_text(message)

    button = styled(Gtk.Button(label="Save to mouse"), "apply")
    button.connect("clicked", apply)

    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
    for widget in (
            card(label("CPI LEVELS", "section"), count.widget, grid,
                 label("Active level", "dim"), active.widget),
            card(label("POLLING RATE (HZ)", "section"), rate.widget),
            button, status):
        page.pack_start(widget, False, False, 0)
    show_values(saved)
    page.show_values = show_values
    return page


def content(on_applied=None):
    """Build the window body.

    The returned widget has show_values(values) and show_status(text).
    """
    provider = Gtk.CssProvider()
    provider.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(
        Gdk.Screen.get_default(), provider,
        Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    root = styled(Gtk.Box(orientation=Gtk.Orientation.VERTICAL), "r3")
    inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14,
                    margin=22)
    inner.set_size_request(340, -1)
    root.pack_start(inner, True, True, 0)

    saved = settings.load()
    brightness = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,
                                          0, 100, 5)
    brightness.set_value(saved["brightness"])
    brightness.set_draw_value(False)

    zones = styled(Gtk.Grid(row_spacing=4, column_spacing=6,
                            column_homogeneous=True), "colors")
    pickers = {}
    for column, zone in enumerate(protocol.ZONES):
        picker = Gtk.ColorButton(rgba=to_rgba(saved[zone]), hexpand=True,
                                 title="%s colour" % zone.title())
        pickers[zone] = picker
        zones.attach(label(zone.title(), "dim", xalign=0.5), column, 0, 1, 1)
        zones.attach(picker, column, 1, 1, 1)

    same = Gtk.Button(label="Use front colour everywhere")
    same.connect("clicked", lambda _b: [
        pickers[z].set_rgba(pickers["front"].get_rgba())
        for z in protocol.ZONES[1:]])

    status = label("", "dim", xalign=0.5, wrap=True, max_width_chars=40)

    def mode_changed(value):
        for widget in (zones, same, brightness):
            widget.set_sensitive(value == "color")
        status.set_text(HINTS[value])

    mode = Choice(MODES, saved["mode"], on_change=mode_changed)
    mode_changed(saved["mode"])

    flash_color = Gtk.ColorButton(rgba=to_rgba(saved["flash_color"]),
                                  title="Click flash colour")

    def flash_changed(value):
        flash_color.set_sensitive(value == "color")

    flash = Choice(FLASHES, saved["flash"], on_change=flash_changed)
    flash_changed(saved["flash"])

    def apply(_button):
        values = {"mode": mode.value, "flash": flash.value,
                  "flash_color": to_hex(flash_color.get_rgba()),
                  "brightness": int(brightness.get_value())}
        values.update((z, to_hex(p.get_rgba())) for z, p in pickers.items())
        sent, message, _ = control.change(**values)
        status.set_text(message)
        if sent and on_applied:
            on_applied()

    button = styled(Gtk.Button(label="Apply"), "apply")
    button.connect("clicked", apply)

    lighting = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
    for widget in (
            card(label("LIGHTING", "section"), mode.widget),
            card(label("ZONES", "section"), zones, same,
                 label("Brightness", "dim"), brightness),
            card(label("CLICK FLASH", "section"), flash.widget, flash_color),
            button, status):
        lighting.pack_start(widget, False, False, 0)

    pointer = sensitivity()
    stack = Gtk.Stack(vhomogeneous=True)
    stack.add_titled(lighting, "lighting", "Lighting")
    stack.add_titled(pointer, "sensitivity", "Sensitivity")
    switcher = Gtk.StackSwitcher(stack=stack, halign=Gtk.Align.CENTER)
    for widget in (
            label("RIVAL 3", "title", xalign=0.5),
            label("Unofficial Linux control", "dim", xalign=0.5),
            switcher, stack):
        inner.pack_start(widget, False, False, 0)
    root.stack = stack

    def show_values(values):
        pointer.show_values(values)
        mode.select(values["mode"])
        brightness.set_value(values["brightness"])
        flash.select(values["flash"])
        flash_color.set_rgba(to_rgba(values["flash_color"]))
        for zone, picker in pickers.items():
            picker.set_rgba(to_rgba(values[zone]))

    root.show_values = show_values
    root.show_status = status.set_text
    return root


class App(Gtk.Application):
    """Single instance: starting it again just shows the window."""

    def __init__(self):
        super().__init__(application_id="io.github.ovexro.Rival3",
                         flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.window = self.body = self.tray = self.watcher = None

    def do_command_line(self, command_line):
        hidden = "--hidden" in command_line.get_arguments()[1:]
        if self.window is None:
            self._build()
            if hidden:
                # give the panel a moment; never stay hidden without an icon
                GLib.timeout_add(3000, self._show_if_no_tray)
                return 0
        self.show_window()
        return 0

    def _build(self):
        self.window = Gtk.ApplicationWindow(
            application=self, title="Rival 3", resizable=False)
        self.window.set_icon_name("rival3")
        self.body = content(on_applied=lambda: self.tray and self.tray.sync())
        self.body.show_all()
        self.window.add(self.body)
        self.window.connect("delete-event", self._on_close)
        self.tray = tray.create(self)
        self.watcher = watch.Watcher(self._reload, self.body.show_status)

    def _reload(self):
        self.body.show_values(settings.load())
        if self.tray:
            self.tray.sync()

    def _on_close(self, window, _event):
        if self.tray and self.tray.visible():
            window.hide()
            return True  # keep running in the tray
        return False

    def _show_if_no_tray(self):
        if not (self.tray and self.tray.visible()):
            self.show_window()
        return False

    def show_window(self):
        self.window.present()

    def toggle_window(self):
        if self.window.get_visible():
            self.window.hide()
        else:
            self.window.present()

    def change(self, **changes):
        """Apply a change made from the tray."""
        sent, message, values = control.change(**changes)
        if sent:
            self.body.show_values(values)
        else:
            self.show_window()  # make the error visible
        self.body.show_status(message)
        self.tray.sync()


def main():
    GLib.set_prgname("rival3")
    return App().run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
