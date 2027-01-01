#!/usr/bin/env python3
# Quick settings popup (GNOME Shell style) for TF101 labwc/Wayland.
# Layer-shell overlay: top-right, below the desktop top bar (44px), no decorations.
# Sliders: volume (ALSA Master via amixer), brightness (sysfs, [10%, 100%]).
# Toggles: Wi-Fi, Bluetooth, Do Not Disturb (dunstctl), Auto-brightness,
# Keyboard (wvkbd), Airplane Mode (wifi+bt off). Power menu via wofi.
import os
import re
import subprocess

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import Gtk, Gio, GLib, Gtk4LayerShell

BL = "/sys/class/backlight/backlight"
BAT = "/sys/class/power_supply/sbs-5-000b"
CFG = os.path.expanduser("~/.config/autobrightness")
ENABLED = os.path.join(CFG, "enabled")
MANUAL = os.path.join(CFG, "manual-until")
SHOW_PCT = os.path.expanduser("~/.config/waybar/show-percent")
BL_MIN_PCT = 10
BAR_H = 44  # waybar height; popup drops below it


def run(cmd, timeout=10):
    try:
        return subprocess.run(cmd, capture_output=True, text=True,
                              timeout=timeout).stdout.strip()
    except Exception:
        return ""


def read_int(path):
    try:
        return int(open(path).read().strip())
    except (OSError, ValueError):
        return None


# ---------- brightness ----------
def max_bl():
    return read_int(BL + "/max_brightness") or 248


def read_bl():
    return read_int(BL + "/brightness") or 0


def set_bl(v):
    try:
        with open(BL + "/brightness", "w") as f:
            f.write(str(max(1, v)))
    except OSError:
        pass


# ---------- volume ----------
def vol_get():
    out = run(["amixer", "get", "Master"])
    m = re.search(r"\[(\d+)%\]", out)
    return (int(m.group(1)) if m else 0), ("[off]" in out)


def vol_set(pct):
    run(["amixer", "set", "Master", f"{pct}%"])


def vol_mute(muted):
    run(["amixer", "set", "Master", "mute" if muted else "unmute"])


# ---------- toggles ----------
def wifi_state():
    """Return (on, ssid_or_None)."""
    out = run(["nmcli", "-t", "-f", "WIFI", "general"])
    on = out.strip() in ("on", "enabled")
    ssid = None
    if on:
        conns = run(["nmcli", "-t", "-f", "NAME,TYPE",
                     "connection", "show", "--active"])
        for line in conns.splitlines():
            name, _, typ = line.partition(":")
            if typ == "802-11-wireless":
                ssid = name
                break
    return on, ssid


def bt_state():
    return "Powered: yes" in run(["bluetoothctl", "show"], timeout=4)


def dnd_state():
    return run(["dunstctl", "is-paused"]).strip() == "true"


def auto_state():
    return os.path.exists(ENABLED)


def kbd_state():
    return bool(subprocess.run(["pgrep", "-x", "wvkbd-mobintl"],
                               capture_output=True).returncode == 0)


def battery_pct():
    return read_int(BAT + "/capacity") or 0


class QuickSettings(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Quick settings")
        self._vol_timeout = None
        Gtk4LayerShell.init_for_window(self)
        Gtk4LayerShell.set_layer(self, Gtk4LayerShell.Layer.OVERLAY)
        Gtk4LayerShell.set_anchor(self, Gtk4LayerShell.Edge.TOP, True)
        Gtk4LayerShell.set_anchor(self, Gtk4LayerShell.Edge.RIGHT, True)
        Gtk4LayerShell.set_margin(self, Gtk4LayerShell.Edge.TOP, 0)
        Gtk4LayerShell.set_margin(self, Gtk4LayerShell.Edge.RIGHT, 0)
        Gtk4LayerShell.set_keyboard_mode(self,
                                         Gtk4LayerShell.KeyboardMode.ON_DEMAND)
        Gtk4LayerShell.set_exclusive_zone(self, 0)
        Gtk4LayerShell.set_namespace(self, "quick-settings")
        self.set_default_size(460, 540)
        self._build_ui()

    def _build_ui(self):
        css = Gtk.CssProvider()
        css.load_from_data(b"""
            window { background: #2e343b; border-radius: 16px; color: #eeeeee; }
            .pill { border-radius: 999px; padding: 12px 14px; background: #4a5058;
                    color: #ffffff; border: none; }
            .pill:checked { background: #3584e4; color: #ffffff; }
            .roundbtn { border-radius: 999px; padding: 12px 14px; background: #4a5058;
                        color: #ffffff; border: none; font-size: 18px; }
            .batpill { border-radius: 999px; padding: 12px 20px; background: #4a5058;
                       color: #ffffff; font-size: 16px; font-weight: bold; }
        """)
        Gtk.StyleContext.add_provider_for_display(
            self.get_display(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        vbox.set_margin_top(18)
        vbox.set_margin_bottom(18)
        vbox.set_margin_start(18)
        vbox.set_margin_end(18)
        self.set_child(vbox)

        # Top row: battery pill + power button
        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        vbox.append(top)
        self.bat_pill = Gtk.Label(label=f"{battery_pct()}%")
        self.bat_pill.set_css_classes(["batpill"])
        self.bat_pill.set_halign(Gtk.Align.START)
        self.bat_pill.set_hexpand(True)
        top.append(self.bat_pill)
        power_btn = Gtk.Button(label="⏻")
        power_btn.set_css_classes(["roundbtn"])
        power_btn.set_tooltip_text("Power")
        power_btn.connect("clicked", self._on_power)
        top.append(power_btn)

        # Volume slider (initial value from amixer)
        vbox.append(self._make_label("Volume"))
        self.vol_scale = Gtk.Scale.new_with_range(
            Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        self.vol_scale.set_digits(0)
        self.vol_scale.set_draw_value(True)
        self.vol_scale.connect("value-changed", self._on_volume_changed)
        vbox.append(self.vol_scale)

        # Brightness slider (initial value from sysfs)
        vbox.append(self._make_label("Brightness"))
        self.bright_scale = Gtk.Scale.new_with_range(
            Gtk.Orientation.HORIZONTAL, BL_MIN_PCT, 100, 1)
        self.bright_scale.set_digits(0)
        self.bright_scale.set_draw_value(True)
        self.bright_scale.connect("value-changed", self._on_brightness)
        vbox.append(self.bright_scale)

        # Toggle grid (2 columns)
        grid = Gtk.Grid(column_spacing=12, row_spacing=12)
        vbox.append(grid)
        self.toggles = {}
        self._handlers = {}
        self._add_toggle(grid, 0, 0, "Wi-Fi", self._toggle_wifi)
        self._add_toggle(grid, 1, 0, "Bluetooth", self._toggle_bt)
        self._add_toggle(grid, 0, 1, "Auto-brightness", self._toggle_auto)
        self._add_toggle(grid, 1, 1, "Do Not Disturb", self._toggle_dnd)
        self._add_toggle(grid, 0, 2, "Keyboard", self._toggle_keyboard)
        self._add_toggle(grid, 1, 2, "Airplane Mode", self._toggle_airplane)
        self._add_toggle(grid, 0, 3, "Show percentages", self._toggle_percent)

        # Fast initial values (sysfs + amixer only; slow probes refresh later)
        self.bright_scale.set_value(read_bl() * 100 // max_bl() if max_bl() else BL_MIN_PCT)
        pct, _muted = vol_get()
        self.vol_scale.set_value(pct)

    def _make_label(self, text):
        lab = Gtk.Label(label=text)
        lab.set_xalign(0)
        lab.set_halign(Gtk.Align.START)
        return lab

    def _add_toggle(self, grid, col, row, name, callback):
        btn = Gtk.ToggleButton(label=name)
        btn.set_css_classes(["pill"])
        btn.set_hexpand(True)
        self._handlers[name] = btn.connect(
            "toggled", lambda b, cb=callback: cb(b))
        self.toggles[name] = btn
        grid.attach(btn, col, row, 1, 1)

    def _refresh_all(self):
        # Fast bits first (sysfs/amixer), then slow probes in parallel so
        # toggles fill in within a few seconds instead of blocking each other.
        self.bat_pill.set_text(f"{battery_pct()}%")
        pct, muted = vol_get()
        self.vol_scale.set_value(pct)

        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            f_wifi = ex.submit(wifi_state)
            f_bt = ex.submit(bt_state)
            f_dnd = ex.submit(dnd_state)
            f_kbd = ex.submit(kbd_state)
            wifi_on, _ssid = f_wifi.result()
            bt_on = f_bt.result()
            self._set_toggle("Wi-Fi", wifi_on)
            self._set_toggle("Bluetooth", bt_on)
            self._set_toggle("Auto-brightness", auto_state())
            self._set_toggle("Do Not Disturb", f_dnd.result())
            self._set_toggle("Keyboard", f_kbd.result())
            self._set_toggle("Airplane Mode", not wifi_on and not bt_on)
            self._set_toggle("Show percentages",
                             os.path.exists(SHOW_PCT))

    def _set_toggle(self, name, on):
        btn = self.toggles.get(name)
        if btn is None:
            return
        hid = self._handlers.get(name)
        if hid:
            btn.handler_block(hid)
        btn.set_active(on)
        if hid:
            btn.handler_unblock(hid)

    def _toggle_percent(self, btn):
        run(["/home/user/.local/bin/waybar-percent-toggle"])
        self._refresh_all()

    # ---------- sliders ----------
    def _on_brightness(self, scale):
        set_bl(int(round(scale.get_value() * max_bl() / 100)))

    def _on_volume_changed(self, scale):
        # debounce: apply once the user stops dragging (120 ms idle)
        if getattr(self, "_vol_timeout", None):
            GLib.source_remove(self._vol_timeout)
        self._vol_timeout = GLib.timeout_add(120, self._apply_volume)

    def _apply_volume(self):
        self._vol_timeout = None
        vol_set(int(round(self.vol_scale.get_value())))
        return False

    # ---------- toggles ----------
    def _toggle_wifi(self, btn):
        on, _ = wifi_state()
        run(["nmcli", "radio", "wifi", "off" if on else "on"])
        self._refresh_all()

    def _toggle_bt(self, btn):
        on = bt_state()
        run(["bluetoothctl", "power", "off" if on else "on"], timeout=8)
        self._refresh_all()

    def _toggle_auto(self, btn):
        os.makedirs(CFG, exist_ok=True)
        if os.path.exists(ENABLED):
            os.remove(ENABLED)
        else:
            open(ENABLED, "w").close()
        self._refresh_all()

    def _toggle_dnd(self, btn):
        run(["dunstctl", "resume" if dnd_state() else "pause"])
        self._refresh_all()

    def _toggle_keyboard(self, btn):
        run(["/home/user/.local/bin/toggle-keyboard"])
        self._refresh_all()

    def _toggle_airplane(self, btn):
        if wifi_state()[0] or bt_state():
            run(["nmcli", "radio", "all", "off"])
            run(["bluetoothctl", "power", "off"], timeout=8)
        else:
            run(["nmcli", "radio", "all", "on"])
            run(["bluetoothctl", "power", "on"], timeout=8)
        self._refresh_all()

    def _on_power(self, btn):
        choice = run(["wofi", "--dmenu", "--prompt", "Power:"],
                     timeout=30)
        if choice == "Suspend":
            run(["systemctl", "suspend"])
        elif choice == "Reboot":
            run(["systemctl", "reboot"])
        elif choice == "Power off":
            run(["systemctl", "poweroff"])


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.tf101.QuickSettings",
                         flags=Gio.ApplicationFlags.FLAGS_NONE)

    def do_activate(self):
        win = self.get_active_window()
        if win is None:
            win = QuickSettings(self)
        win.present()
        GLib.idle_add(win._refresh_all)


if __name__ == "__main__":
    App().run()
