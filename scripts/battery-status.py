#!/usr/bin/env python3
# Tablet battery status for waybar custom/battery: Nerd Font glyph by level
# (+ % when ~/.config/waybar/show-percent exists).
import os

try:
    pct = int(open("/sys/class/power_supply/sbs-5-000b/capacity").read().strip())
except Exception:
    pct = -1

try:
    charging = open("/sys/class/power_supply/sbs-5-000b/status").read().strip() == "Charging"
except Exception:
    charging = False

if charging:
    glyph, val = chr(0xF12A4), str(pct)  # nf-md-battery_charging
elif pct < 0:
    glyph, val = chr(0xF0079), "?"      # nf-md-battery
elif pct == 0:
    glyph, val = chr(0xF0083), "0"      # nf-md-battery_alert
elif pct >= 75:
    glyph, val = chr(0xF12A3), str(pct)  # nf-md-battery_high
elif pct >= 40:
    glyph, val = chr(0xF12A2), str(pct)  # nf-md-battery_medium
else:
    glyph, val = chr(0xF0079), str(pct)  # nf-md-battery

if os.path.exists(os.path.expanduser("~/.config/waybar/show-percent")):
    print(f"{glyph} {val}%")
else:
    print(glyph)
