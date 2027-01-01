#!/usr/bin/env python3
# Activities (GNOME-style app grid) for TF101 labwc/Wayland.
# Full-screen layer-shell overlay: search on top, icon grid below.
# Apps from /usr/share/applications + ~/.local/share/applications, launched
# via Gio.DesktopAppInfo. No subprocess calls at startup (fast open).
import configparser
import os

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import Gtk, Gio, GLib, Gtk4LayerShell

APP_DIRS = [
    "/usr/share/applications",
    os.path.expanduser("~/.local/share/applications"),
    os.path.expanduser("~/.config/applications"),
]
ICON_SIZE = 64
COLUMNS = 4


def parse_desktop_file(path):
    """Return dict(name, icon, appinfo) or None if not a launchable app."""
    try:
        cp = configparser.ConfigParser(interpolation=None)
        cp.optionxform = str  # case-sensitive keys
        with open(path, encoding="utf-8", errors="replace") as f:
            cp.read_file(f)
        sec = cp["Desktop Entry"]
    except Exception:
        return None
    if sec.get("Type", "") != "Application":
        return None
    if sec.get("NoDisplay", "false").lower() == "true":
        return None
    if sec.get("Hidden", "false").lower() == "true":
        return None
    name = sec.get("Name", "").strip()
    if not name:
        return None
    try:
        appinfo = Gio.DesktopAppInfo.new_from_filename(path)
    except Exception:
        appinfo = None
    return {"name": name, "icon": sec.get("Icon", "").strip(),
            "path": path, "appinfo": appinfo}


def load_apps():
    seen = set()
    apps = []
    for d in APP_DIRS:
        try:
            names = sorted(os.listdir(d))
        except OSError:
            continue
        for n in names:
            if not n.endswith(".desktop"):
                continue
            p = os.path.join(d, n)
            if p in seen:
                continue
            seen.add(p)
            a = parse_desktop_file(p)
            if a:
                apps.append(a)
    apps.sort(key=lambda a: a["name"].lower())
    return apps


class AppCell(Gtk.Box):
    """One grid cell: icon + name. Emits 'launch' with the app dict."""

    def __init__(self, app):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.app = app
        self.set_hexpand(True)
        self.set_halign(Gtk.Align.CENTER)
        self.add_css_class("app-cell")
        icon = Gtk.Image.new_from_icon_name(app["icon"] or "application-x-executable")
        icon.set_pixel_size(ICON_SIZE)
        icon.set_halign(Gtk.Align.CENTER)
        self.append(icon)
        lab = Gtk.Label(label=app["name"])
        lab.set_halign(Gtk.Align.CENTER)
        lab.set_ellipsize(3)  # END
        lab.set_max_width_chars(16)
        self.append(lab)
        btn = Gtk.Button()
        btn.set_child(self)
        btn.add_css_class("app-btn")
        btn.connect("clicked", self._on_click)
        self._btn = btn

    def _on_click(self, _btn):
        self.get_root().launch_app(self.app)


class Activities(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Activities")
        Gtk4LayerShell.init_for_window(self)
        Gtk4LayerShell.set_layer(self, Gtk4LayerShell.Layer.OVERLAY)
        for edge in (Gtk4LayerShell.Edge.TOP, Gtk4LayerShell.Edge.BOTTOM,
                     Gtk4LayerShell.Edge.LEFT, Gtk4LayerShell.Edge.RIGHT):
            Gtk4LayerShell.set_anchor(self, edge, True)
        Gtk4LayerShell.set_keyboard_mode(self,
                                         Gtk4LayerShell.KeyboardMode.EXCLUSIVE)
        Gtk4LayerShell.set_exclusive_zone(self, 0)
        Gtk4LayerShell.set_namespace(self, "activities")
        self.set_default_size(1280, 800)
        self._build_ui()
        self.apps = load_apps()
        self._populate(self.apps)

    def _build_ui(self):
        css = Gtk.CssProvider()
        css.load_from_data(b"""
            window { background: rgba(20, 22, 26, 0.94); color: #eeeeee; }
            .app-btn { background: transparent; border: none; border-radius: 12px;
                       padding: 14px 8px; }
            .app-btn:hover { background: rgba(255, 255, 255, 0.10); }
            .app-cell label { font-size: 14px; }
        """)
        Gtk.StyleContext.add_provider_for_display(
            self.get_display(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        vbox.set_margin_top(28)
        vbox.set_margin_bottom(28)
        vbox.set_margin_start(40)
        vbox.set_margin_end(40)
        self.set_child(vbox)

        self.search = Gtk.SearchEntry()
        self.search.set_placeholder_text("Type to search")
        self.search.set_hexpand(True)
        self.search.connect("search-changed", self._on_search)
        vbox.append(self.search)

        self.flow = Gtk.FlowBox()
        self.flow.set_column_spacing(16)
        self.flow.set_row_spacing(16)
        self.flow.set_max_children_per_line(COLUMNS)
        self.flow.set_selection_mode(Gtk.SelectionMode.NONE)
        self.flow.set_homogeneous(True)
        scroll = Gtk.ScrolledWindow()
        scroll.set_child(self.flow)
        scroll.set_vexpand(True)
        vbox.append(scroll)

        # Escape closes
        keyctl = Gtk.EventControllerKey()
        keyctl.connect("key-pressed", self._on_key)
        self.add_controller(keyctl)

    def _on_key(self, _ctl, keyval, _keycode, _state):
        if keyval == 65307:  # Escape
            self.close()
            return True
        return False

    def _populate(self, apps):
        for child in list(self.flow):
            self.flow.remove(child)
        for app in apps:
            cell = AppCell(app)
            self.flow.append(cell._btn)

    def _on_search(self, entry):
        q = entry.get_text().strip().lower()
        if not q:
            self._populate(self.apps)
        else:
            self._populate([a for a in self.apps
                            if q in a["name"].lower()])

    def launch_app(self, app):
        if app["appinfo"] is not None:
            try:
                app["appinfo"].launch([], None)
            except Exception:
                pass
        self.close()


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.tf101.Activities",
                         flags=Gio.ApplicationFlags.FLAGS_NONE)

    def do_activate(self):
        win = self.get_active_window()
        if win is None:
            win = Activities(self)
        win.present()


if __name__ == "__main__":
    App().run()
