#!/bin/sh
# Assemble the TF101 grate image from the official Nura image.
# Must be run as root (sudo): mounts the image and chroots into it.
# Usage: sudo scripts/assemble-image.sh [path-to-tf101.img]
set -e
REPO=$(cd "$(dirname "$0")/.." && pwd)
IMG="${1:-$REPO/build/tf101.img}"
STAGE="$REPO/build/stage/usr/local/lib"
MNT=/mnt/tf101
[ -f "$IMG" ] || { echo "image not found: $IMG"; exit 1; }
[ "$(id -u)" = "0" ] || { echo "run as root (sudo)"; exit 1; }

LOOP=$(losetup -fP --show "$IMG")
echo "loop: $LOOP"
mkdir -p "$MNT/root" "$MNT/boot"
mount "${LOOP}p2" "$MNT/root"
mount "${LOOP}p1" "$MNT/boot"
mount --bind /proc "$MNT/root/proc"
mount --bind /sys "$MNT/root/sys"
mount --bind /dev "$MNT/root/dev"
mount --bind /dev/pts "$MNT/root/dev/pts" 2>/dev/null || true
cp /etc/resolv.conf "$MNT/root/etc/resolv.conf"

cleanup() {
    umount -R "$MNT/root" 2>/dev/null || true
    umount "$MNT/boot" 2>/dev/null || true
    losetup -d "$LOOP" 2>/dev/null || true
}
trap cleanup EXIT

echo "== installing grate kernel =="
chroot "$MNT/root" sh -c 'apk update && apk add linux-postmarketos-grate'

echo "== installing grate Mesa libs =="
mkdir -p "$MNT/root/home/user/grate-mesa/lib"
cp -a "$STAGE"/* "$MNT/root/home/user/grate-mesa/lib/" 2>/dev/null || true
# keep only the needed bits: libgbm, libEGL, libGLES*, libgallium, dri_gbm, grate_dri
# (stage/usr/local/lib contains the full install; prune docs/share if present)
find "$MNT/root/home/user/grate-mesa/lib" -maxdepth 1 -type f ! -name '*.so*' \
    ! -name '*.so.*' -delete 2>/dev/null || true

echo "== installing session files =="
cp "$REPO/scripts/labwc-grate-session" "$MNT/root/usr/local/bin/" 2>/dev/null || \
    echo "WARN: scripts/labwc-grate-session missing (create it first)"
cp "$REPO/config/wayland-sessions/labwc-grate.desktop" \
    "$MNT/root/usr/share/wayland-sessions/" 2>/dev/null || \
    echo "WARN: labwc-grate.desktop missing (create it first)"
# lightdm: autologin into labwc-grate, keep xfce as fallback
mkdir -p "$MNT/root/etc/lightdm/lightdm.conf.d"
printf '[Seat:*]\nautologin-user=user\nautologin-session=labwc-grate\nuser-session=xfce\n' \
    > "$MNT/root/etc/lightdm/lightdm.conf.d/99-tf101-grate.conf"

echo "== installing user configs and scripts =="
mkdir -p "$MNT/root/home/user/.config/labwc" "$MNT/root/home/user/.config/waybar" \
         "$MNT/root/home/user/.config/systemd/user" "$MNT/root/home/user/.local/bin"
cp "$REPO/config/labwc/rc.xml" "$MNT/root/home/user/.config/labwc/rc.xml"
cp "$REPO/config/labwc/autostart" "$MNT/root/home/user/.config/labwc/autostart"
chmod +x "$MNT/root/home/user/.config/labwc/autostart"
cp "$REPO/config/waybar/config" "$MNT/root/home/user/.config/waybar/config"
cp "$REPO/config/waybar/style.css" "$MNT/root/home/user/.config/waybar/style.css"
cp "$REPO/scripts/*.py" "$REPO/scripts/bright-step" \
   "$REPO/scripts/autobrightness-toggle" "$REPO/scripts/activities" \
   "$REPO/scripts/quick-settings" "$REPO/scripts/toggle-keyboard" \
   "$REPO/scripts/net-status.py" "$REPO/scripts/vol-status.py" \
   "$REPO/scripts/battery-status.py" "$REPO/scripts/waybar-percent-toggle" \
   "$MNT/root/home/user/.local/bin/" 2>/dev/null || true
chmod +x "$MNT/root/home/user/.local/bin/"* 2>/dev/null || true
cp "$REPO/scripts/autobrightness.service" \
    "$MNT/root/home/user/.config/systemd/user/autobrightness.service" 2>/dev/null || true
# home files owned by uid 10000 (pmOS default user)
chown -R 10000:10000 "$MNT/root/home/user" 2>/dev/null || true

echo "== verify =="
chroot "$MNT/root" sh -c 'ls -la /home/user/grate-mesa/lib/ | head -6; \
  cat /etc/lightdm/lightdm.conf.d/99-tf101-grate.conf; \
  ls /usr/share/wayland-sessions/'
echo "done. Flash with: make flash DEVICE=<device> CONFIRM=1"
