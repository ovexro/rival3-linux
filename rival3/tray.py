"""Tray icon (XApp, as used by Cinnamon, MATE and Xfce on Linux Mint)."""
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk  # noqa: E402

from . import autostart, settings  # noqa: E402

COLORS = [("White", "#ffffff"), ("Red", "#ff0000"), ("Orange", "#ff6a00"),
          ("Green", "#00ff00"), ("Blue", "#0000ff"), ("Purple", "#8000ff")]


def create(app):
    """Return a Tray, or None where XApp is not available."""
    try:
        gi.require_version("XApp", "1.0")
        from gi.repository import XApp
    except (ValueError, ImportError):
        return None
    return Tray(app, XApp)


class Tray:
    def __init__(self, app, xapp):
        from .gui import FLASHES, MODES

        self.app, self.xapp = app, xapp
        self.syncing = False
        self.menu = Gtk.Menu()
        self.modes, first = {}, None
        for value, text in MODES:
            item = Gtk.RadioMenuItem.new_with_label_from_widget(first, text)
            first = first or item
            item.connect("toggled", self._on_mode, value)
            self.menu.append(item)
            self.modes[value] = item
        parent, colors = Gtk.MenuItem(label="One colour"), Gtk.Menu()
        parent.set_submenu(colors)
        self.menu.append(parent)
        for text, value in COLORS:
            item = Gtk.MenuItem(label=text)
            item.connect("activate", self._on_color, value)
            colors.append(item)
        parent, menu = Gtk.MenuItem(label="Click flash"), Gtk.Menu()
        parent.set_submenu(menu)
        self.menu.append(parent)
        self.flashes, first = {}, None
        for value, text in FLASHES:
            item = Gtk.RadioMenuItem.new_with_label_from_widget(first, text)
            first = first or item
            item.connect("toggled", self._on_flash, value)
            menu.append(item)
            self.flashes[value] = item
        self.menu.append(Gtk.SeparatorMenuItem())
        self._item("Open window", lambda _i: app.show_window())
        self.login = Gtk.CheckMenuItem(label="Start at login")
        self.login.connect("toggled", self._on_login)
        self.menu.append(self.login)
        self._item("Quit", lambda _i: app.quit())
        self.sync()
        self.menu.show_all()

        self.icon = xapp.StatusIcon()
        self.icon.set_name("rival3")
        self.icon.set_icon_name("rival3")
        self.icon.set_tooltip_text("Rival 3")
        self.icon.set_secondary_menu(self.menu)
        self.icon.connect("activate", self._on_activate)

    def _item(self, text, handler):
        item = Gtk.MenuItem(label=text)
        item.connect("activate", handler)
        self.menu.append(item)

    def sync(self):
        """Make the menu show the saved settings, without applying anything."""
        self.syncing = True
        values = settings.load()
        self.modes[values["mode"]].set_active(True)
        self.flashes[values["flash"]].set_active(True)
        self.login.set_active(autostart.is_enabled())
        self.syncing = False

    def visible(self):
        return self.icon.get_state() == self.xapp.StatusIconState.NATIVE

    def _on_mode(self, item, value):
        if not self.syncing and item.get_active():
            self.app.change(mode=value)

    def _on_flash(self, item, value):
        if not self.syncing and item.get_active():
            self.app.change(flash=value)

    def _on_color(self, _item, value):
        self.app.change(mode="color", front=value, middle=value, rear=value)

    def _on_login(self, item):
        if self.syncing:
            return
        try:
            autostart.set_enabled(item.get_active())
        except OSError as e:
            self.app.body.show_status(str(e))
            self.app.show_window()
            self.sync()

    def _on_activate(self, _icon, button, _time):
        if button == 1:
            self.app.toggle_window()
