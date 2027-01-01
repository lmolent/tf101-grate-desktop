# TF101 „Activities" (GNOME-style app grid) — Implementation Plan

> **Pre agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans (native).
> Toto je **konfiguračná úloha na vzdialenom zariadení** (TF101 cez SSH), nie code repo —
> žiadne TDD/commits; „testy" sú verification kroky (funguje to? merané časy). Steps: checkbox `- [ ]`.

**Goal:** GNOME-style „Activities" mriežka aplikácií (full-screen layer-shell overlay,
vyhľadávanie hore, ikony v mriežke, tap na spustenie) — **ultra rýchla** (otvorenie < 1 s),
dotyková, ľahká. Nahradí wofi drun z tlačidla „Activities" a Super+D.

**Architecture:** Python + GTK4 appka `activities.py` (ako quick-settings), layer-shell
full-screen overlay, dark téma. Číta `.desktop` súbory z `/usr/share/applications` a
`~/.config/applications` (resp. `~/.local/share/applications`), ikony cez Gtk.IconTheme
(cache), spúšťa cez `Gio.DesktopAppInfo.launch`. Spúšťa sa cez wrapper (LD_PRELOAD
gtk4-layer-shell + GSK_RENDERER=cairo). Žiadne subprocess volania pri štarte.

**Tech Stack:** labwc 0.20.3, wlroots, GTK4 + Gtk4LayerShell 1.0, Python 3 (PyGObject),
grate Mesa (GLES2), Nerd Font (ikony), waybar, rc.xml.

**Spec:** `/home/lm/.opencode/plan/tf101-activities-design.md`

## Global Constraints
- Tegra20, 1 GB RAM, GLES2 (grate) — držať to ľahké a rýchle.
- GTK4 GL path SIGILLuje na systémovej Mesa (gnu2 TLS bug) → **GSK_RENDERER=cairo**
  povinné; layer-shell potrebuje **LD_PRELOAD=/usr/lib/libgtk4-layer-shell.so.0**.
- Otvorenie overlay < 1 s (merané: čas od spustenia po namapovanie okna).
- Dotyk: veľké ciele (ikony ≥ 64 px + názov), žiadna závislosť na myši.
- Spustenie: waybar tlačidlo „Activities" + Super+D (nahradí wofi).

## Review Focus (riziká na overenie)
- Otvorenie overlay: GTK4+Python startup na 1 GHz dual-core — meriť reálny čas.
- Ikony: chýbajúci icon-name / neexistujúci súbor → fallback ikona (žiadny crash).
- `.desktop` edge cases: NoDisplay=true, Hidden=true, Type != Application, duplicitné
  mená, chýbajúci Exec, Terminal=true (spustiť cez foot).
- Launch: GDesktopAppInfo.launch z layer-shell okna (zavrie overlay po spustení).
- Zamknutie/zavretie: Escape + tap na prázdne miesto zatvára overlay.

## Tasks

### Task 1: activities.py — grid core
**Files:** Create `~/.local/bin/activities.py`; Create `~/.local/bin/activities` (wrapper)
- [ ] Step 1: Parse `.desktop` files (Type=Application, NoDisplay != true, Hidden != true);
  collect (name, icon, desktop_file_path); sort by name (case-insensitive).
  **Verify:** `python3 -c` import test prints app count ≥ 20, includes foot/netsurf.
- [ ] Step 2: Layer-shell full-screen overlay (anchor all edges, keyboard_mode EXCLUSIVE,
  exclusive_zone 0, namespace "activities"), dark CSS, GSK_RENDERER=cairo via wrapper.
  **Verify:** launch → window fills screen, no title bar, screenshot.
- [ ] Step 3: SearchEntry (top) + FlowBox grid (4 columns, icon 64px + name label);
  live filter by name substring; tap/click launches via Gio.DesktopAppInfo and closes.
  **Verify:** type "foot" → only foot shown; tap foot → terminal opens, overlay closes.
- [ ] Step 4: Close on Escape / click on empty area; wrapper sets LD_PRELOAD + GSK_RENDERER.
  **Verify:** Escape closes; wrapper launches without SIGILL.

### Task 2: Wiring (waybar + rc.xml)
**Files:** Modify `~/.config/waybar/config` (custom/launcher on-click → activities);
Modify `~/.config/labwc/rc.xml` (W-d → activities); Deploy both.
- [ ] Step 1: waybar custom/launcher on-click = `/home/user/.local/bin/activities`;
  rc.xml W-d Execute → same. (Keep wofi installed as fallback.)
- [ ] Step 2: Reboot (rc.xml) + verify: Activities button opens grid; Super+D opens grid.
  **Verify:** screenshot of grid after tap; foot launches from grid.

### Task 3: Performance + touch verification
- [ ] Step 1: Measure open time: `time` from launch to mapped window (screenshot at 1 s).
  Target < 1 s. If slower: profile (GTK4 startup vs parse) and cache the app list.
- [ ] Step 2: Touch test (user): tap icon → app opens; search via wvkbd; Escape closes.
- [ ] Step 3: Edge cases: app with missing icon shows fallback; NoDisplay apps absent.

## Size
~1 h. Ultra-fast requirement is the main risk (GTK4 startup on Tegra20) — Task 3 measures it.
