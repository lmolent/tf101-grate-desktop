#!/usr/bin/env python3
# Wi-Fi status for waybar custom/wifi: Nerd Font glyph (+ SSID when
# ~/.config/waybar/show-percent exists).
import os
import subprocess


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True,
                              timeout=5).stdout.strip()
    except Exception:
        return ""


on = run(["nmcli", "-t", "-f", "WIFI", "general"]) in ("on", "enabled")
ssid = None
if on:
    for line in run(["nmcli", "-t", "-f", "NAME,TYPE",
                     "connection", "show", "--active"]).splitlines():
        name, _, typ = line.partition(":")
        if typ == "802-11-wireless":
            ssid = name
            break

if os.path.exists(os.path.expanduser("~/.config/waybar/show-percent")) and ssid:
    print(f"{chr(0xF0928)} {ssid}")   # nf-md-wifi_strength_4
else:
    print(chr(0xF0928) if on else chr(0xF05AA))  # wifi_strength_4 / wifi_off
