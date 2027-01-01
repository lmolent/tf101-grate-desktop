#!/usr/bin/env python3
# Quick settings popup (GNOME Shell style) for TF101 labwc/Wayland.
# Layer-shell overlay: top-right, below the desktop top bar (44px), no decorations.
# Sliders: volume (ALSA via ctypes libasound), brightness (sysfs, [10%, 100%]).
# Toggles: Wi-Fi (NM gir), Bluetooth (BlueZ D-Bus), Do Not Disturb (dunstctl),
# Auto-brightness, Keyboard (wvkbd), Airplane Mode, Show percentages.
# Power menu via wofi. No CLI subprocesses for state probes (fast, native).
import ctypes
import os
import subprocess

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
try:
    gi.require_version("NM", "1.0")
    from gi.repository import NM
except Exception:
    NM = None
from gi.repository import Gtk, Gio, GLib, Gtk4LayerShell

BL = "/sys/class/backlight/backlight"
BAT = "/sys/class/power_supply/sbs-5-000b"
CFG = os.path.expanduser("~/.config/autobrightness")
ENABLED = os.path.join(CFG, "enabled")
MANUAL = os.path.join(CFG, "manual-until")
SHOW_PCT = os.path.expanduser("~/.config/waybar/show-percent")
BL_MIN_PCT = 10
BAR_H = 36  # waybar height; popup drops below it

# ---------- brightness ----------
def max_bl():
    try:
        return int(open(BL + "/max_brightness").read().strip())
    except (OSError, ValueError):
        return 248


def read_bl():
    try:
        return int(open(BL + "/brightness").read().strip())
    except (OSError, ValueError):
        return 0


def set_bl(v):
    try:
        with open(BL + "/brightness", "w") as f:
            f.write(str(max(1, v)))
    except OSError:
        pass


# ---------- volume (ALSA via ctypes libasound) ----------
_asound = None


def _als():
    global _asound
    if _asound is None:
        _asound = ctypes.CDLL("libasound.so.2")
    return _asound


def _mixer_open():
    """Return (handle, selem_id) for the first 'Master' element, or None."""
    try:
        lib = _als()
        lib.snd_mixer_open.restype = ctypes.c_int
        lib.snd_mixer_open.argtypes = [ctypes.POINTER(ctypes.c_void_p),
                                       ctypes.c_char_p, ctypes.c_int]
        lib.snd_mixer_attach.restype = ctypes.c_int
        lib.snd_mixer_attach.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        lib.snd_mixer_selem_first_id.restype = ctypes.c_int
        lib.snd_mixer_selem_first_id.argtypes = [ctypes.c_void_p,
                                                 ctypes.POINTER(ctypes.c_void_p)]
        lib.snd_mixer_selem_next_id.restype = ctypes.c_int
        lib.snd_mixer_selem_next_id.argtypes = [ctypes.c_void_p,
                                                ctypes.c_void_p]
        lib.snd_mixer_selem_id_get_name.restype = ctypes.c_char_p
        lib.snd_mixer_selem_id_get_name.argtypes = [ctypes.c_void_p]
        lib.snd_mixer_find_selem.restype = ctypes.c_int
        lib.snd_mixer_find_selem.argtypes = [ctypes.c_void_p,
                                             ctypes.c_void_p, ctypes.c_void_p]
        lib.snd_mixer_selem_get_playback_volume.restype = ctypes.c_int
        lib.snd_mixer_selem_get_playback_volume.argtypes = [
            ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(ctypes.c_int)]
        lib.snd_mixer_selem_set_playback_volume_all.restype = ctypes.c_int
        lib.snd_mixer_selem_set_playback_volume_all.argtypes = [
            ctypes.c_void_p, ctypes.c_int]
        lib.snd_mixer_selem_get_playback_switch.restype = ctypes.c_int
        lib.snd_mixer_selem_get_playback_switch.argtypes = [
            ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(ctypes.c_int)]
        lib.snd_mixer_selem_set_playback_switch_all.restype = ctypes.c_int
        lib.snd_mixer_selem_set_playback_switch_all.argtypes = [
            ctypes.c_void_p, ctypes.c_int]
        lib.snd_mixer_close.restype = ctypes.c_int
        lib.snd_mixer_close.argtypes = [ctypes.c_void_p]

        handle = ctypes.c_void_p()
        if lib.snd_mixer_open(ctypes.byref(handle), b"default", 0) != 0:
            return None, None
        if lib.snd_mixer_attach(handle, b"default") != 0:
            lib.snd_mixer_close(handle)
            return None, None
        sid = ctypes.c_void_p()
        if lib.snd_mixer_selem_first_id(handle, ctypes.byref(sid)) != 0:
            lib.snd_mixer_close(handle)
            return None, None
        while True:
            if lib.snd_mixer_selem_id_get_name(sid) == b"Master":
                elem = ctypes.c_void_p()
                if lib.snd_mixer_find_selem(handle, sid, ctypes.byref(elem)) == 0:
                    return handle, elem
                break
            if lib.snd_mixer_selem_next_id(handle, sid) != 0:
                break
        lib.snd_mixer_close(handle)
        return None, None
    except Exception:
        return None, None


def vol_get():
    """Return (percent, muted) for ALSA Master control."""
    handle, elem = _mixer_open()
    if handle is None:
        return 0, False
    try:
        lib = _als()
        vol = ctypes.c_int()
        if lib.snd_mixer_selem_get_playback_volume(elem, 0, ctypes.byref(vol)) != 0:
            return 0, False
        sw = ctypes.c_int()
        muted = False
        if lib.snd_mixer_selem_get_playback_switch(elem, 0, ctypes.byref(sw)) == 0:
            muted = (sw.value == 0)
        maxv = 65536
        return int(round(vol.value * 100 / maxv)), muted
    finally:
        try:
            _als().snd_mixer_close(handle)
        except Exception:
            pass


def vol_set(pct):
    handle, elem = _mixer_open()
    if handle is None:
        return
    try:
        _als().snd_mixer_selem_set_playback_volume_all(
            elem, int(round(pct * 65536 / 100)))
    finally:
        try:
            _als().snd_mixer_close(handle)
        except Exception:
            pass


def vol_mute(muted):
    handle, elem = _mixer_open()
    if handle is None:
        return
    try:
        _als().snd_mixer_selem_set_playback_switch_all(
            elem, 0 if muted else 1)
    finally:
        try:
            _als().snd_mixer_close(handle)
        except Exception:
            pass


# ---------- toggles ----------
def wifi_state():
    """Return (on, ssid_or_None) via NetworkManager gir."""
    if NM is None:
        return False, None
    try:
        client = NM.Client.new()
        if not client.wireless_get_enabled():
            return False, None
        ssid = None
        for dev in client.get_devices():
            if isinstance(dev, NM.DeviceWifi):
                if dev.get_state() == NM.DeviceState.ACTIVATED:
                    ap = dev.get_active_access_point()
                    if ap is not None:
                        try:
                            ssid = ap.get_ssid().get_data().decode("utf-8", "replace")
                        except Exception:
                            ssid = None
                break
        return True, ssid
    except Exception:
        return False, None


def _dbus_call(bus, dest, path, iface, method, in_sig, *args):
    conn = Gio.bus_get_sync(bus, None)
    proxy = Gio.DBusProxy.new_sync(conn, Gio.DBusProxyFlags.NONE, None,
                                   dest, path, iface, None)
    return proxy.call_sync(method, args, in_sig, "", -1, None)


def bt_state():
    try:
        return bool(_dbus_call(Gio.BusType.SYSTEM, "org.bluez",
                               "/org/bluez/hci0", "org.freedesktop.DBus.Properties",
                               "Get", "ss", "org.bluez.Adapter1", "Powered")[0])
    except Exception:
        return False


def bt_power(on):
    try:
        _dbus_call(Gio.BusType.SYSTEM, "org.bluez",
                   "/org/bluez/hci0", "org.freedesktop.DBus.Properties",
                   "Set", "ssv", "org.bluez.Adapter1", "Powered",
                   GLib.Variant.new_boolean(on))
    except Exception:
        pass


def dnd_state():
    try:
        return subprocess.run(["dunstctl", "is-paused"],
                              capture_output=True, text=True, timeout=5
                              ).stdout.strip() == "true"
    except Exception:
        return False


def auto_state():
    return os.path.exists(ENABLED)


def kbd_state():
    for pid in os.listdir("/proc"):
        if pid.isdigit():
            try:
                if open(f"/proc/{pid}/comm").read().strip() == "wvkbd-mobintl":
                    return True
            except OSError:
                continue
    return False


def battery_pct():
    try:
        return int(open(BAT + "/capacity").read().strip())
    except (OSError, ValueError):
        return 0


class QuickSettings(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Quick settings")
        self._vol_timeout = None
        self._was_active = False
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
        self.connect("notify::is-active", self._on_active_changed)

    def _on_active_changed(self, _win, _pspec):
        # Close when focus leaves (click outside), like a GNOME menu.
        if self.is_active():
            self._was_active = True
        elif self._was_active:
            self.close()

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

        # Volume slider (initial value from ALSA)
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

        # Fast initial values (sysfs + ALSA only; slow probes refresh later)
        self.bright_scale.set_value(read_bl() * 100 // max_bl() if max_bl() else BL_MIN_PCT)
        pct, _muted = vol_get()
        self.vol_scale.set_value(pct)

        # Escape closes
        keyctl = Gtk.EventControllerKey()
        keyctl.connect("key-pressed", self._on_key)
        self.add_controller(keyctl)

    def _on_key(self, _ctl, keyval, _keycode, _state):
        if keyval == 65307:  # Escape
            self.close()
            return True
        return False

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
        self.bat_pill.set_text(f"{battery_pct()}%")
        # Sequential on the main thread: NM.Client / GIO calls must not run
        # in worker threads (g_main_context assertions + sluggish refresh).
        wifi_on, _ssid = wifi_state()
        bt_on = bt_state()
        self._set_toggle("Wi-Fi", wifi_on)
        self._set_toggle("Bluetooth", bt_on)
        self._set_toggle("Auto-brightness", auto_state())
        self._set_toggle("Do Not Disturb", dnd_state())
        self._set_toggle("Keyboard", kbd_state())
        self._set_toggle("Airplane Mode", not wifi_on and not bt_on)
        self._set_toggle("Show percentages", os.path.exists(SHOW_PCT))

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
        try:
            client = NM.Client.new()
            client.wireless_set_enabled(not on)
        except Exception:
            pass
        self._refresh_all()

    def _toggle_bt(self, btn):
        bt_power(not bt_state())
        self._refresh_all()

    def _toggle_auto(self, btn):
        os.makedirs(CFG, exist_ok=True)
        if os.path.exists(ENABLED):
            os.remove(ENABLED)
        else:
            open(ENABLED, "w").close()
        self._refresh_all()

    def _toggle_dnd(self, btn):
        try:
            subprocess.run(["dunstctl", "resume" if dnd_state() else "pause"],
                           capture_output=True, timeout=5)
        except Exception:
            pass
        self._refresh_all()

    def _toggle_keyboard(self, btn):
        try:
            subprocess.run(["/home/user/.local/bin/toggle-keyboard"],
                           capture_output=True, timeout=5)
        except Exception:
            pass
        self._refresh_all()

    def _toggle_airplane(self, btn):
        try:
            client = NM.Client.new()
            if wifi_state()[0] or bt_state():
                client.wireless_set_enabled(False)
                bt_power(False)
            else:
                client.wireless_set_enabled(True)
                bt_power(True)
        except Exception:
            pass
        self._refresh_all()

    def _toggle_percent(self, btn):
        try:
            subprocess.run(["/home/user/.local/bin/waybar-percent-toggle"],
                           capture_output=True, timeout=10)
        except Exception:
            pass
        self._refresh_all()

    def _on_power(self, btn):
        choice = ""
        try:
            choice = subprocess.run(["wofi", "--dmenu", "--prompt", "Power:"],
                                    capture_output=True, text=True,
                                    timeout=30).stdout.strip()
        except Exception:
            pass
        if choice == "Suspend":
            subprocess.run(["systemctl", "suspend"])
        elif choice == "Reboot":
            subprocess.run(["systemctl", "reboot"])
        elif choice == "Power off":
            subprocess.run(["systemctl", "poweroff"])


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.tf101.QuickSettings",
                         flags=Gio.ApplicationFlags.FLAGS_NONE)

    def do_activate(self):
        win = self.get_active_window()
        if win is not None and win.is_visible():
            win.close()
            return
        if win is None:
            win = QuickSettings(self)
        win.present()
        GLib.idle_add(win._refresh_all)


if __name__ == "__main__":
    App().run()
