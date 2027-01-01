#!/usr/bin/env python3
# power-key-lock v8: KEY_POWER -> lock session -> s2idle freeze via logind.
# v8 fix: detect the REAL resume via /sys/power/suspend_stats counters (the old
# 5s suppress window was set before the suspend happened, because
# `systemctl suspend --wait` returns immediately on this systemd; CLOCK_MONOTONIC
# advances during s2idle here, so the window expired before the wake event arrived
# and every wake press was treated as a new suspend request -> re-suspend loop).
# Now: remember success/fail counters before suspend, poll until they change
# (polling is frozen during suspend, so the first poll after resume sees the
# change), then drain the evdev buffer and suppress KEY_POWER for 10s.
# Only KEY_POWER devices, inotify for new devices, no brightness sysfs writes.
import os, select, struct, subprocess, time, fcntl, ctypes

EV_KEY, KEY_POWER, EVSZ = 1, 116, 16
FMT = "=llHHi"
LOCK_CMD = ["/usr/bin/xfce4-screensaver-command", "-l"]
FB_CMD = ["/usr/sbin/xflock4"]
EVIOCGBIT_KEY = 0x80204521
IN_NONBLOCK = 0x800
IN_CLOEXEC = 0x80000
IN_CREATE = 0x100
IN_MOVED_TO = 0x80
suppress_until = 0.0

def session_env():
    prefer = {"xfwm4": 3, "Xfdesktop": 2, "xfce4-panel": 2, "xfce4-session": 2}
    best = (0, None, None)
    for pid in (p for p in os.listdir("/proc") if p.isdigit()):
        try:
            raw = open("/proc/%s/environ" % pid, "rb").read()
            status = open("/proc/%s/status" % pid).read()
        except OSError:
            continue
        uid = name = None
        for ln in status.splitlines():
            if ln.startswith("Uid:"): uid = int(ln.split()[1])
            elif ln.startswith("Name:"): name = ln.split()[1]
        if uid is None or uid == 0:
            continue
        env = {}
        for kv in raw.split(b"\x00"):
            if b"=" in kv:
                k, _, v = kv.partition(b"=")
                env[k.decode("utf-8", "replace")] = v.decode("utf-8", "replace")
        if not env.get("DISPLAY"): continue
        score = prefer.get(name, 1)
        if score > best[0]: best = (score, env, uid)
    return best[1], best[2]

def lock_session():
    env, uid = session_env()
    if env is not None:
        runenv = dict(os.environ)
        runenv.update({
            "DISPLAY": env.get("DISPLAY", ":0"),
            "XAUTHORITY": env.get("XAUTHORITY", "/dev/null"),
            "DBUS_SESSION_BUS_ADDRESS": env.get("DBUS_SESSION_BUS_ADDRESS", "unix:path=/run/user/%d/bus" % uid),
            "XDG_RUNTIME_DIR": env.get("XDG_RUNTIME_DIR", "/run/user/%d" % uid),
            "HOME": env.get("HOME", "/home/user"),
            "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
        })
        for cmd in (LOCK_CMD, FB_CMD):
            try:
                p = subprocess.run(cmd, capture_output=True, text=True, timeout=8, env=runenv, user=uid)
                print("lock: %s rc=%d" % (os.path.basename(cmd[0]), p.returncode), flush=True)
                if p.returncode == 0:
                    break
            except Exception as e:
                print("lock: %s failed: %s" % (os.path.basename(cmd[0]), e), flush=True)
    else:
        print("lock: no graphical session", flush=True)
    time.sleep(1.0)
    try:
        p = subprocess.run(["systemctl", "suspend", "--wait"], capture_output=True, text=True, timeout=600)
        print("suspend: rc=%d %s" % (p.returncode, (p.stdout or p.stderr).strip()[:120]), flush=True)
    except Exception as e:
        print("suspend: failed: %s" % e, flush=True)

def suspend_stat(name):
    try:
        return int(open("/sys/power/suspend_stats/" + name).read().strip())
    except OSError:
        return -1

def has_key_power(fd):
    try:
        buf = bytearray(256)
        fcntl.ioctl(fd, EVIOCGBIT_KEY, buf)
        return bool(buf[KEY_POWER // 8] & (1 << (KEY_POWER % 8)))
    except OSError:
        return False

def try_add(name, fds):
    try:
        fd = os.open("/dev/input/" + name, os.O_RDONLY | os.O_NONBLOCK)
    except OSError:
        return False
    if not has_key_power(fd):
        try: os.close(fd)
        except OSError: pass
        return False
    fds[name] = fd
    return True

def refresh(fds):
    try:
        names = {n for n in os.listdir("/dev/input") if n.startswith("event")}
    except OSError:
        return
    for n in list(fds):
        if n not in names:
            try: os.close(fds.pop(n))
            except OSError: pass
    for n in sorted(names - set(fds), key=lambda x: int(x[5:])):
        try_add(n, fds)

def drain(fds):
    for fd in list(fds.values()):
        while True:
            try:
                if not os.read(fd, 4096):
                    break
            except (BlockingIOError, OSError):
                break

def main():
    global suppress_until
    print("power-key-lock: v8 started (lock + s2idle freeze, counter-based resume detect)", flush=True)
    libc = ctypes.CDLL("libc.so.6", use_errno=True)
    infd = libc.inotify_init1(IN_NONBLOCK | IN_CLOEXEC)
    watch = libc.inotify_add_watch(infd, b"/dev/input", IN_CREATE | IN_MOVED_TO) if infd >= 0 else -1
    fds = {}
    refresh(fds)
    print("power-key-lock: devices %s" % ",".join(sorted(fds)), flush=True)
    last_refresh = time.monotonic()
    while True:
        watch_list = list(fds.values()) + ([infd] if infd >= 0 else [])
        try:
            rd, _, _ = select.select(watch_list, [], [], 2.0)
        except OSError:
            time.sleep(1)
            continue
        if infd >= 0 and infd in rd:
            try:
                while os.read(infd, 4096):
                    pass
            except (BlockingIOError, OSError):
                pass
            before = set(fds)
            refresh(fds)
            if set(fds) != before:
                print("power-key-lock: devices %s" % ",".join(sorted(fds)), flush=True)
        if time.monotonic() - last_refresh >= 10.0:
            last_refresh = time.monotonic()
            before = set(fds)
            refresh(fds)
            if set(fds) != before:
                print("power-key-lock: devices %s" % ",".join(sorted(fds)), flush=True)
        for fd in rd:
            if infd >= 0 and fd == infd:
                continue
            try:
                data = os.read(fd, 4096)
            except OSError:
                continue
            for i in range(0, max(0, len(data) - EVSZ + 1), EVSZ):
                try:
                    _s, _u, typ, code, val = struct.unpack_from(FMT, data, i)
                except struct.error:
                    break
                if typ == EV_KEY and code == KEY_POWER and val == 1:
                    if time.monotonic() < suppress_until:
                        print("power-key-lock: ignored power event (post-resume)", flush=True)
                        continue
                    print("power-key-lock: power pressed -> lock+suspend", flush=True)
                    s0 = suspend_stat("success")
                    f0 = suspend_stat("fail")
                    lock_session()
                    # Wait for the suspend cycle to actually complete (resume).
                    # During freeze this loop is frozen too; the first poll after
                    # resume sees the incremented counter.
                    deadline = time.monotonic() + 600
                    while time.monotonic() < deadline:
                        if suspend_stat("success") > s0 or suspend_stat("fail") > f0:
                            break
                        time.sleep(1.0)
                    # Now right after resume: swallow the wake event, then suppress.
                    drain(fds)
                    time.sleep(0.5)
                    drain(fds)
                    suppress_until = time.monotonic() + 10.0
                    print("power-key-lock: post-resume suppress 10s", flush=True)

if __name__ == "__main__":
    main()