#!/usr/bin/env python3
# Volume status for waybar custom/volume: Nerd Font glyph by level
# (+ % when ~/.config/waybar/show-percent exists).
import os
import re
import subprocess

try:
    out = subprocess.run(["amixer", "get", "Master"],
                         capture_output=True, text=True, timeout=5).stdout
    m = re.search(r"\[(\d+)%\]", out)
    pct = int(m.group(1)) if m else 0
except Exception:
    pct = 0

if pct == 0:
    glyph = chr(0xF0581)      # nf-md-volume_off
elif pct >= 50:
    glyph = chr(0xF057E)      # nf-md-volume_high
elif pct >= 25:
    glyph = chr(0xF0580)      # nf-md-volume_medium
else:
    glyph = chr(0xF057F)      # nf-md-volume_low

if os.path.exists(os.path.expanduser("~/.config/waybar/show-percent")):
    print(f"{glyph} {pct}%")
else:
    print(glyph)
