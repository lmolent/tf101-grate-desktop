# Design: TF101 „Activities" (GNOME-style app grid)

Dátum: 2027-01-01 · Stav: návrh na schválenie
Nadväzuje na: `tf101-labwc-tablet-plan.md` (labwc+grate desktop), quick-settings popup (layer-shell).

## Intent / Why
Používateľ: wofi funguje, ale je pomalý a „škaredý". Chce GNOME-vyzerajúci
desktop (ľahký, responzívny, dotykový). GNOME Shell na Tegra20 nejde
(mut­ter potrebuje GLES3+, tu je len GLES2 a 1 GB RAM), takže Activities
robíme ako ľahký GTK4 overlay na labwc — bez GNOME Shell.

## Goals
- Full-screen overlay (layer-shell) ako GNOME Activities: vyhľadávanie hore,
  mriežka veľkých ikon dole, tap na spustenie.
- Rýchly: otvorenie < 1 s na Tegra20 (parsing .desktop raz, ikonky z theme cache).
- Dotykový: veľké cieľové plochy (ikony ~64 px + názov), funkčná klávesnica
  (wvkbd) pre vyhľadávanie.
- Vizualne ako GNOME: tmavé pozadie, zaoblené, modré zvýraznenie.

## Non-goals
- Prehľad okien s thumbnailmi (labwc neposkytuje thumbnails) — neskôr, ak vôbec.
- Obľúbené/favority, priečinky kategórií — neskôr.
- GNOME Shell / mutter — nemožné na tomto hardvéri.

## Constraints
- labwc 0.20.3, wlroots; GTK4 + Gtk4LayerShell (1.0) — LD_PRELOAD pred
  libwayland, GSK_RENDERER=cairo (systémová Mesa gnu2 SIGILL).
- 1 GB RAM, Tegra20 1 GHz dual-core — žiadne ťažké závislosti.
- Appky čítame z /usr/share/applications + ~/.local/share/applications
  (Type=Application, NoDisplay=false), spúšťame cez Gio.DesktopAppInfo.launch.

## Approaches (rozhodnuté)
- **A) wofi (zoznam)** — rýchly, ale škaredý a pomalý v praxi. Zamietnuté.
- **B) GTK4 mriežka (vybrané)** — GNOME-vyzerajúca, dotyková, ľahká (Python+GTK4,
  žiadne nové závislosti okrem gtk4-layer-shell, už nainštalovaného).
- **C) mriežka + prehľad okien** — thumbnails nedostupné v labwc. Odložené.

## Parts of the how (moje rozhodnutia, veto možné)
- Súbor: `~/.local/bin/activities.py` + wrapper `~/.local/bin/activities`
  (LD_PRELOAD + GSK_RENDERER=cairo).
- Layer-shell: anchor všetkých okrajov (full-screen), keyboard_mode EXCLUSIVE,
  exclusive_zone 0, namespace "activities".
- Vyhľadávanie: Gtk.SearchEntry, filter podľa názvu (case-insensitive), živý.
- Spustenie: waybar tlačidlo „Apps" + Super+D (nahradí wofi).
- Zatvorenie: Escape, tap na prázdne miesto, alebo po spustení appky.

## What's left (builder)
- activities.py: čítanie .desktop, ikony (Gtk.Image icon-name, fallback generic),
  grid (FlowBox, 4 stĺpce), search filter, launch, close handling.
- Waybar custom/launcher on-click → activities; rc.xml W-d → activities.
- Test: otvorenie, filtrovanie, spustenie (foot, netsurf), zatvorenie.

## Size
Malý projekt (1 appka ~200 riadkov + 2 bindy). ~1 h.
