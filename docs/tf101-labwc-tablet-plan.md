# TF101 labwc „AI-terminal + RDP" Tablet — Implementation Plan

> **Pre agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans (native).
> Toto je **konfiguračná úloha na vzdialenom zariadení** (TF101 cez SSH), nie code repo —
> žiadne TDD/commits; „testy" sú verification kroky (funguje to?). Steps: checkbox `- [ ]`.

**Goal:** Z labwc+grate (už beží, ~59 FPS) urobiť použiteľný tablet pre terminál (AI agenti, SSH/Mosh) + RDP k Windows, s on-screen keyboard fallback.

**Architecture:** Konfigurácia existujúceho labwc+grate do tablet UX: foot terminál, remmina RDP, wvkbd keyboard, waybar panel, wofi launcher, swaybg wallpaper, labwc keybindy. Všetko v `/home/user/.config/`, autostart cez labwc. Session = labwc-grate (autologin); zmeny sa aplikujú labwc reloadom (Super+Shift+R) alebo reloginom.

**Tech Stack:** labwc 0.20.3, wlroots, grate Mesa (GLES2), foot, remmina/FreeRDP, wvkbd-mobintl, waybar, wofi, swaybg, dunst.

**Spec:** `/home/lm/.opencode/plan/tf101-labwc-tablet-design.md`

## Global Constraints
- Tegra20, 1 GB RAM, GLES2 (grate) — držať to ľahké.
- grate knižnice: `/home/user/grate-mesa/lib` (už v labwc-grate-session waappe).
- Config: `/home/user/.config/`.
- HW dock klávesnica: **paralelná tracka** (diagnostika keď docknutá) — primárny input.

## Review Focus (riziká na overenie)
- wvkbd **auto-show** na textovom poli (labwc input-method? alebo len manuálny toggle).
- remmina na Wayland/touch — render + prijíma touch?
- XWayland dostupnosť (fallback ak remmina zlyhá — xfreerdp/rdesktop X11).
- waybar moduly (batéria/wifi) — fungujú na TF101?
- HW dock klávesnica detekcia keď docknutá.

## Tasks

### Task 1: labwc keybindy + autostart
**Files:** Create `~/.config/labwc/rc.xml`; Modify `~/.config/labwc/autostart`
- [ ] Step 1: rc.xml keybindy: Super+T→foot, Super+D→wofi, Super+K→wvkbd toggle, Super+Q→close, Super+Shift+R→reload.
- [ ] Step 2: autostart pridať: `waybar`, `swaybg` (wallpaper), `dunst`.
- [ ] Step 3: Reload labwc. **Verify:** Super+T otvorí foot, Super+D wofi, wallpaper vidno.

### Task 2: waybar panel
**Files:** Modify `~/.config/waybar/config`, `style.css`
- [ ] Step 1: moduly: `wlr/taskbar`, `clock`, `battery`, `network`, custom launcher btn (→wofi), custom keyboard btn (→wvkbd toggle).
- [ ] Step 2: css štýl.
- [ ] Step 3: **Verify:** panel renderuje s moduly; tlačidlá fungujú.

### Task 3: wvkbd on-screen keyboard
- [ ] Step 1: toggle (Super+K → `pkill -USR1 wvkbd-mobintl || wvkbd-mobintl &`).
- [ ] Step 2: **Verify:** Super+K zobrazí keyboard; písmo v foot funguje.
- [ ] Step 3: Otestovať auto-show na text field (input-method) — poznamenať ak unsupported.

### Task 4: remmina RDP
- [ ] Step 1: Overiť remmina nainštalovaná; spustiť.
- [ ] Step 2: Pridať Windows connection (používateľ dodá host/creds); connect.
- [ ] Step 3: **Verify:** remote desktop sa zobrazí + touch/keyboard input funguje.
- [ ] Fallback ak zlyhá: xfreerdp (CLI, XWayland).

### Task 5: Full UX test + HW klávesnica
- [ ] Step 1: End-to-end: boot → labwc → panel → terminál → RDP → keyboard.
- [ ] Step 2: (Paralelne, keď docknutá) HW klávesnica: `/proc/bus/input/devices`, lsusb, dmesg → diagnostika + fix.

## Size
~2–3 h. HW klávesnica diagnostika paralelne (keď docknutá).