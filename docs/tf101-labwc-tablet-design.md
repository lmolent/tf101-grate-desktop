# Design: TF101 labwc „AI-terminal + RDP" tablet

Dátum: 2027-01-01 · Stav: návrh na schválenie
Nadväzuje na: `tf101-boot.md` §14 (grate 3D + labwc-grate autologin funguje, ~59 FPS).

## Intent / Why
TF101 (Tegra20, 1 GB RAM, GLES2) ako **fokusovaný tablet** pre:
- **terminál** pre AI agentov (CLI tooly) + SSH/Mosh
- **RDP** k remote Windows

HW dock klávesnica = primárny input; sw klávesnica (wvkbd) = fallback.
Browser vynechaný (Tegra20 príliš pomalý). Základ labwc+grate už funguje.

## Goals
- Použiteľný tablet: spustiť terminál, RDP, prepínať okná, keyboard.
- Ľahké (Tegra20, 1 GB).
- 3D cez grate (GR3D).

## Non-goals
- Browser, full desktop (file manager, auto-rotácia), hry.
- X11 appky okrem nutného (XWayland len ak treba).

## Constraints
- Tegra20, GLES2 (grate), labwc 0.20.3, 1 GB RAM.
- grate knižnice: `/home/user/grate-mesa/lib` (LD_LIBRARY_PATH + GBM_BACKENDS_PATH + LIBGL_DRIVERS_PATH).
- HW dock klávesnica: **nevyriešená** (undocked; undocked sa nedetectuje) — kritické, ale paralelná tracka.

## Approach — A (focused), podľa Project-Cascadia blueprint
| Čo | Nástroj | Pozn |
|----|---------|------|
| Terminál | **foot** | Super+T; AI agenti, SSH/Mosh; tmux voliteľne |
| RDP | **remmina** (GUI + FreeRDP) | moja voľba (touch tap-to-connect); ⚖️ xfreerdp = ľahší CLI alt |
| Keyboard (fallback) | **wvkbd-mobintl** | Super+K toggle (`pkill -USR1`); virtual-keyboard-v1 |
| Panel | **waybar** | launcher btn, keyboard toggle, hodiny, batéria, wifi, taskbar |
| Launcher | **wofi** | app list s ikonami |
| Wallpaper | **swaybg** | farba alebo obrázok |
| Notifikácie | **dunst** | voliteľné |
| Keybindy | labwc **rc.xml** | Super+T (term), Super+D (launcher), Super+K (kbd), Super+Q (close) |
| X11 appky | **XWayland** | len ak treba (xfreerdp/rdesktop) |

## Open / parallel
- **HW dock klávesnica**: nedetectuje sa (undocked). Keď docknutá → diagnostika
  (`/proc/bus/input/devices`, lsusb, dmesg, driver). Primárny input — musí fungovať.
- **RDP client**: remmina (moja voľba) — potvrdiť, alebo xfreerdp.

## What's left (builder)
- Config súbory: waybar config+css, labwc rc.xml + autostart, wofi, swaybg.
- Overiť pri builde: XWayland dostupnosť, wvkbd toggle v labwc, remmina na Wayland/touch.
- Test: terminál (foot), RDP connect, keyboard (wvkbd + hw keď docknutá).

## Size
~2–3 h (inštalácia + config + test). Keyboard diagnostika paralelne (keď docknutý).