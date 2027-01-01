# TF101 Grate Desktop

ASUS Transformer TF101 (Tegra 20) on postmarketOS: real 3D acceleration
(GLES 2.0 via the `grate` Gallium driver) and a lightweight, touch-friendly,
GNOME-style desktop on labwc + Wayland.

## What is in here

- `docs/` — project plans, designs and ledgers (boot/grate spike, tablet UX,
  Activities grid, power-button debug).
- `scripts/` — device scripts:
  - `activities.py` — GNOME-style app grid (layer-shell overlay).
  - `quick-settings.py` — GNOME-style quick settings popup (sliders + toggles).
  - `autobrightness.py` — ambient-light auto-brightness daemon (AL3000A sensor).
  - `bright-step` — brightness step with a 10% floor (brightness 0 gates input).
  - `power-key-lock-v8.py` — power button: lock + s2idle (resume-safe).
  - `net-status.py`, `vol-status.py`, `battery-status.py` — waybar status modules.
  - `waybar-percent-toggle` — icon-only vs icon+value waybar formats.
- `config/` — waybar config + style, labwc `rc.xml` + `autostart`.

## Key facts

- Native build on device (musl); Mesa must be built with `-mtls-dialect=gnu`
  (gnu2 crashes with SIGILL on armv7).
- Session: `labwc-grate` (lightdm autologin, XFCE kept as fallback).
- The dock keyboard has no Super key on some layouts — the house key *is* Super.
- Brightness 0 disables dock keyboard input in hardware — brightness is
  clamped to >= 10%.
- GTK4 apps need `GSK_RENDERER=cairo` and layer-shell needs
  `LD_PRELOAD=/usr/lib/libgtk4-layer-shell.so.0` on this system Mesa.

See `docs/tf101-boot.md` for the full history.
