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

echo "== installing grate kernel + desktop packages =="
chroot "$MNT/root" sh -c 'apk update && apk add \
    linux-postmarketos-grate \
    labwc labwc-menu-generator lightdm lightdm-gtk-greeter \
    waybar foot wofi swaybg dunst wvkbd \
    remmina netsurf gtk4-layer-shell python3 py3-gobject3 mesa-demos seatd \
    font-adwaita-mono-nerd postmarketos-ui-xfce4 \
    tmux vim git'

echo "== pruning unused base apps =="
# Leaf apps nothing depends on (apk del refuses if a package is still needed,
# so this is safe). Firefox/epiphany/chromium are not in the base image;
# they are listed anyway in case a future base image ships them.
chroot "$MNT/root" sh -c 'for p in w3m xcalc sfeed clickclack ttyescape firefox epiphany chromium; do apk del --no-scripts "$p" 2>/dev/null || true; done'

echo "== device groups for user =="
chroot "$MNT/root" sh -c 'addgroup -S seat 2>/dev/null || true; \
    adduser user render 2>/dev/null || true; \
    adduser user seat 2>/dev/null || true; \
    adduser user input 2>/dev/null || true; \
    adduser user video 2>/dev/null || true'

echo "== installing hosts ad/tracker blocker =="
chroot "$MNT/root" sh -c 'grep -q "StevenBlack unified hosts" /etc/hosts 2>/dev/null || { \
    printf "# StevenBlack unified hosts blocker\n" >> /etc/hosts && \
    wget -q -O - https://raw.githubusercontent.com/StevenBlack/hosts/master/hosts >> /etc/hosts; }' \
    || echo "WARN: hosts blocker download failed (offline?)"

echo "== installing grate Mesa libs =="
mkdir -p "$MNT/root/home/user/grate-mesa/lib"
cp -a "$STAGE"/* "$MNT/root/home/user/grate-mesa/lib/"
# keep only the needed bits: libgbm, libEGL, libGLES*, libgallium, dri_gbm, grate_dri
find "$MNT/root/home/user/grate-mesa/lib" -maxdepth 1 -type f ! -name '*.so*' \
    ! -name '*.so.*' -delete 2>/dev/null || true

echo "== installing session files =="
cp "$REPO/scripts/labwc-grate-session" "$MNT/root/usr/local/bin/"
cp "$REPO/config/wayland-sessions/labwc-grate.desktop" \
    "$MNT/root/usr/share/wayland-sessions/"
# lightdm: autologin into labwc-grate, keep xfce as fallback
mkdir -p "$MNT/root/etc/lightdm/lightdm.conf.d"
printf '[Seat:*]\nautologin-user=user\nautologin-session=labwc-grate\nuser-session=xfce\n' \
    > "$MNT/root/etc/lightdm/lightdm.conf.d/99-tf101-grate.conf"

echo "== installing power-key-lock (system service) =="
cp "$REPO/scripts/power-key-lock.py" "$MNT/root/usr/local/bin/power-key-lock.py"
chmod +x "$MNT/root/usr/local/bin/power-key-lock.py"
cp "$REPO/config/systemd/system/power-key-lock.service" \
    "$MNT/root/etc/systemd/system/power-key-lock.service"
mkdir -p "$MNT/root/etc/systemd/system/multi-user.target.wants"
ln -sf ../power-key-lock.service \
    "$MNT/root/etc/systemd/system/multi-user.target.wants/power-key-lock.service"

echo "== installing user configs and scripts =="
mkdir -p "$MNT/root/home/user/.config/labwc" "$MNT/root/home/user/.config/waybar" \
         "$MNT/root/home/user/.config/systemd/user/default.target.wants" \
         "$MNT/root/home/user/.config/autostart" "$MNT/root/home/user/.config/foot" \
         "$MNT/root/home/user/.local/bin"
cp "$REPO/config/labwc/rc.xml" "$MNT/root/home/user/.config/labwc/rc.xml"
cp "$REPO/config/labwc/autostart" "$MNT/root/home/user/.config/labwc/autostart"
cp "$REPO/config/labwc/menu.xml" "$MNT/root/home/user/.config/labwc/menu.xml"
chmod +x "$MNT/root/home/user/.config/labwc/autostart"
cp "$REPO/config/waybar/config" "$MNT/root/home/user/.config/waybar/config"
cp "$REPO/config/waybar/style.css" "$MNT/root/home/user/.config/waybar/style.css"
cp "$REPO/config/foot/foot.ini" "$MNT/root/home/user/.config/foot/foot.ini"
cp "$REPO/config/autostart/remmina-applet.desktop" \
    "$MNT/root/home/user/.config/autostart/remmina-applet.desktop"
# NOTE: *.py glob must stay UNQUOTED or the shell will not expand it
cp "$REPO"/scripts/*.py "$REPO"/scripts/bright-step \
   "$REPO"/scripts/autobrightness-toggle "$REPO"/scripts/activities \
   "$REPO"/scripts/quick-settings "$REPO"/scripts/toggle-keyboard \
   "$REPO"/scripts/waybar-percent-toggle \
   "$MNT/root/home/user/.local/bin/"
chmod +x "$MNT/root/home/user/.local/bin/"*
cp "$REPO/scripts/autobrightness.service" \
    "$MNT/root/home/user/.config/systemd/user/autobrightness.service"
ln -sf ../autobrightness.service \
    "$MNT/root/home/user/.config/systemd/user/default.target.wants/autobrightness.service"
# home files owned by uid 10000 (pmOS default user)
chown -R 10000:10000 "$MNT/root/home/user"

echo "== verify =="
chroot "$MNT/root" sh -c 'command -v labwc waybar foot lightdm wofi dunst; \
  ls /home/user/.config/labwc/; \
  ls /home/user/.local/bin/; \
  ls -la /home/user/.config/systemd/user/default.target.wants/ \
         /etc/systemd/system/multi-user.target.wants/power-key-lock.service; \
  grep -E "^(render|seat):" /etc/group; \
  grep -c "0.0.0.0" /etc/hosts; \
  ls /home/user/grate-mesa/lib/ | head -6'
echo "done. Flash with: make flash DEVICE=<device> CONFIRM=1"
