# TF101 power button debug — "screen on ~5s then off again"

Stav: Phase 1 (root cause investigation) — FIX ZAKÁZANÝ dovtedy, kym nie su dukaz.
Datum zahajenia: 2027-01-01. Pouzivatel: "stale problem, bol aj na XFCE"; "opat sa vypol - asi po 5s".

## Symptom
- Stlacenie power (zariadenie v suspende): screen sa ~5 s zapne, potom znova vypne.
- Zariadenie je potom nedostupne (No route to host = suspend, wifi off).
- Problem existoval AJ na XFCE session → nie je to labwc/grate/Wayland-specific.

## Znane fakty (z planu tf101-boot.md §9-13 + recon)
- Power button ovlada SYSTEMOVA sluzba `/usr/local/bin/power-key-lock.py` v5
  (systemd, session-nezavisla → preto rovnake sprvanie na XFCE aj labwc).
- v5 logika: KEY_POWER (len zariadenie, EVIOCGBIT) -> lock -> `systemctl suspend --wait`
  -> **drain evdev buffer + 2.5 s suppress (monotonic)**.
- logind: HandlePowerKey=ignore (99-powerkey.conf); XFPM inhibitor handle-power-key zije.
- mem_sleep = s2idle (deep sa na TF101 NEBUDI); SuspendState=freeze; WatchdogSec=0.
- §12 uz pozorhovalo "watcher reagoval na DVA_KEY stlacy... prvý mohol byt phantom-on-resume".
- Wake cez dock RTC alarm (rtcwake) fungoval (§12); power button ako wake source: neoverene.
- Zariadenie momentálne v suspende; SSH capture loop bezi (chyba az bude waked).

## ROOT CAUSE (POTVRDENÉ 2027-01-01, journal + zdroj kódu power-key-lock.py)
1. Sluzba power-key-lock.py nedokaze rozlisit "stlacenie, ktorym som prebudil zariadenie"
   od "noveho poziadavku na suspend". Kazde KEY_POWER val=1 -> lock + suspend.
2. Ochranne suppress okno (5 s) je NEUCINNÉ, lebo `systemctl suspend --wait` na tomto
   systemd vrati rc=0 hneď (pred suspendom): drain+suppress sa nastavia ~1 s po stlaceni,
   okno vyprsi pocas suspendu; CLOCK_MONOTONIC na tomto jadre BEZI pocas s2idle (§13),
   tak po prebudení monotonic() >> suppress_until → fantóm/reálne wake stlacenie sa
   spracuje ako novy stlac → suspend znova.
Dôkaz (journal -u power-key-lock + kernel PM):
  03:57:14 power pressed -> lock+suspend | 03:57:16 PM suspend entry | 03:57:27 PM exit
  03:57:27 power pressed -> lock+suspend | 03:57:30 PM entry | 03:57:42 PM exit
  03:57:42 power pressed -> lock+suspend | 03:57:44 PM entry | 04:00:54 PM exit
  04:00:54 power pressed -> lock+suspend | 04:00:55 logind suspend | 04:00:57 PM entry
  04:01:28 PM exit (wake) — ziadna dalsia reakcia sluzby (wake bez KEY_POWER?)
  suspend_stats: success=4 fail=0; mem_sleep=[s2idle]; wakeup: gpio-keys event_count=10.
Symptom pouzivatela = presne toto: prebudenie power -> ~5 s screen -> znova suspend.

## Bonus nález (samostatny, riesit neskor)
- `lock: xfce4-screensaver-command rc=1` + `xflock4 rc=1`: lock ZLYHAVA na Wayland (labwc)
  sezení — xfce4-screensaver vracia X. Power = suspend bez locku. Navrh: swaylock neskor.

## Hypotézy (vyvrátené / nahradené root cause)
- H1 (fantóm prezil suppress): POTVRDENÁ v zmysle "wake stlacenie sa spracuje ako novy
  stlac", ale presná príčina = bod 2 vyššie (suppress okno nastavené pred suspendom).
- H2 (nieco ine suspends po resume): VYVRÁTENÉ — journal ukazuje sluzbu ako pachatela.
- H3 (resume broken): VYVRÁTENÉ — suspend_stats fail=0, PM suspend exit v poriadku.

## Dôkazy potrebné (capture po prebudení)
- journalctl -u power-key-lock -b (timestampy lock/suspend eventov)
- journalctl -k PM: suspend entry/exit lines
- /usr/local/bin/power-key-lock.py (presna drain/suppress implementacia)
- /sys/power/suspend_stats/success+fail, wakeup_sources
- Test wake bez power: touch / volume / nabijacka / dock (aby zariadenie zostalo hore).

## Rozhodnutia
- Ruling: neimplementovat fix pred dukazom (systematic-debugging Iron Law).
- Ruling: capture cez SSH polling, lebo suspend = wifi off = ziaden dalsi wake canal z PC.

## Fix v8 (PRIPRAVENY v /tmp/opencode/power-key-lock-v8.py, CAKA NA APPROVAL)
Root cause bod 1+2 → fix: detekcia SKUTOCNEHO resume cez sysfs counter, nie clocky:
1. Pred suspendom: `s0 = suspend_stat("success")`, `f0 = suspend_stat("fail")`.
2. Po `lock_session()` (ktorá vráti hneď): poll-ovať `suspend_stat` každú 1 s
   (počas freeze je polling zmrazený), kým `success > s0` alebo `fail > f0`
   (timeout 600 s) → to je prebudenie.
3. Hneď po prebudení: `drain(fds)` + 0.5 s + `drain(fds)` (pohltiť wake event),
   potom `suppress_until = monotonic() + 10.0`.
4. Event loop: KEY_POWER ignorovať + logovať "ignored power event (post-resume)"
   kým `monotonic() < suppress_until` (mechanizmus už v kóde bol, len okno nefungovalo).
Zvyšok kódu bez zmeny (lock, session_env, inotify, refresh). Syntax overená
`python3 -m py_compile` OK.

## Postup nasadenia (SPLOČNENÝ 2027-01-01 04:03, po ANO používateľa)
1. `scp /tmp/opencode/power-key-lock-v8.py user@192.168.2.178:/tmp/pkl-v8.py`
2. `sudo cp /usr/local/bin/power-key-lock.py /usr/local/bin/power-key-lock.py.bak-v7`
   (záloha) + `sudo cp /tmp/pkl-v8.py /usr/local/bin/power-key-lock.py`
3. `sudo systemctl restart power-key-lock` + `systemctl is-active` → active,
   journal: `power-key-lock: v8 started (lock + s2idle freeze, counter-based resume detect)`
4. Fyzický test (používateľ): stlač power → suspend; stlač power znova (prebudenie)
   → očakávané: zostane hore.

## ✅ FIX OVERENÝ (2027-01-01 04:03, journal capture)
```
04:03:27 power pressed -> lock+suspend      (stlačenie #1)
04:03:28 suspend: rc=0                       (systemctl vracia hneď — root cause bod 2)
04:03:29 PM: suspend entry (s2idle)
04:03:46 PM: suspend exit                    (prebudenie #2)
04:03:47 power-key-lock: post-resume suppress 10s   ← v8 counter-detekcia funguje
        ŽIADNE nové "power pressed" po prebudení (wake event pohltaný drainom)
        ŽIADNY nový suspend entry → zariadenie zostalo hore
```
Pozn.: wake event bol pohltený `drain()` (nie suppress checkom) — suppress okno
(10 s) kryje nasledovné stlačenia. Služba active, python beží.
Zostáva (samostatne): lock na Wayland zlyháva (xfce4-screensaver rc=1) → navrh swaylock.
Používateľ potvrdil: „zda sa ze to funguje“ (2027-01-01) — spin uzavretý.
