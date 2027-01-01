#!/usr/bin/env python3
# Auto-brightness daemon for TF101 (Dynaimage AL3000A ambient light sensor).
# Polls /sys/bus/iio/devices/iio:device2/in_illuminance_input (lux) every 5s
# and adjusts /sys/class/backlight/backlight/brightness. Clamped to [10%, 100%]
# (brightness 0 gates dock keyboard input - never go there).
# Enabled flag: ~/.config/autobrightness/enabled (created on first run, F6 toggles).
# Manual override: ~/.config/autobrightness/manual-until (epoch) - daemon skips
# while fresh (written by bright-step).
import os, time

ALS = "/sys/bus/iio/devices/iio:device2/in_illuminance_input"
BL = "/sys/class/backlight/backlight"
CFG = os.path.expanduser("~/.config/autobrightness")
ENABLED = os.path.join(CFG, "enabled")
MANUAL = os.path.join(CFG, "manual-until")
# (lux threshold, brightness %) - pick last band whose threshold <= lux
BANDS = [(0, 10), (10, 20), (30, 35), (100, 50), (300, 70), (800, 100)]
POLL = 5.0
MIN_CHANGE = 25  # absolute brightness units (~10% of 248)


def read_int(path):
    try:
        return int(open(path).read().strip())
    except (OSError, ValueError):
        return None


def set_brightness(v):
    try:
        with open(os.path.join(BL, "brightness"), "w") as f:
            f.write(str(v))
        return True
    except OSError as e:
        print("autobrightness: write failed:", e, flush=True)
        return False


def main():
    os.makedirs(CFG, exist_ok=True)
    if not os.path.exists(ENABLED):
        open(ENABLED, "w").close()
    print("autobrightness: started", flush=True)
    while True:
        try:
            if os.path.exists(ENABLED):
                lux = read_int(ALS)
                cur = read_int(os.path.join(BL, "brightness"))
                maxb = read_int(os.path.join(BL, "max_brightness"))
                if lux is not None and cur is not None and maxb:
                    manual_until = read_int(MANUAL) or 0
                    if time.time() < manual_until:
                        pass  # user just changed it manually - leave it alone
                    else:
                        target_pct = 10
                        for thr, pct in BANDS:
                            if lux >= thr:
                                target_pct = pct
                        target = max(1, (maxb * target_pct) // 100)
                        if abs(target - cur) >= MIN_CHANGE:
                            if set_brightness(target):
                                print(f"autobrightness: lux={lux} -> {target} ({target_pct}%)", flush=True)
        except Exception as e:
            print("autobrightness: loop error:", e, flush=True)
        time.sleep(POLL)


if __name__ == "__main__":
    main()
