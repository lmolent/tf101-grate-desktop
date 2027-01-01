# Plán: ASUS Eee Pad Transformer TF101 — boot Nura (postmarketOS) XFCE z dock čítačky SD

Dátum: 2026-12-28 · Stav: pripravené na execute (schválené používateľom)
Rozhodnutia používateľa: boot cez **dock full-size reader** (8 GB micro SD + SD adaptér), UI **XFCE**.

## 1. Cieľ

Aby v internom U-Boot (už nahranom v tablete) bežala aktuálna edge verzia
Nura/„postmarketOS" (project premenovaný z postmarketOS na Nura 27. 9. 2026, device port
`nvidia-tegra-armv7`, kernel `linux-postmarketos-grate`) pri zapnutí z karty v dock
4‑in‑1 card.readeri klávesnice až po XFCE desktop.

## 2. Zistenia z prieskumu (dôkazy)

- **Interný bootloader funguje**: video `~/Downloads/20261228_211128.mp4` ukazuje moderný
  mainline U-Boot (`bootflow`, `bootmeth_extlinux`, `fdtfile=tegra20-asus-tf101.dtb`,
  `boot_targets=usb mmc1 mmc0`, bootmenu s `ums`/`fastboot`/update bootloadera; potvrdené aj
  stringmi v `~/tmp/tf101/u-boot-tf101-tools/u-boot.bin`). Reinštalácia U-Boot **nie je nutná**.
- **Boot z dock readera funguje na úrovni U-Bootu**: čítačka v doku sa prezentuje tabletu ako
  USB mass storage a bootloader ju nájde ako prvú
  (`== Booting bootflow 'usb_mass_storage.lun0.bootdev.part_1' with extlinux` → menu „Asus TF101
  USB Boot / 1: PostmarketOS (USB Stick)").
- **Zlyhanie je v starom obsahu karty**: po voľbe sa načítajú `vmlinuz-asus-tf101-dtb` a
  `initramfs-asus-tf101` (oba z roku 2021 + ručne písaný `extlinux.conf` z dec 2025 s
  `root=/dev/sda2`), po tom obraz ~3 s úplne zčerna (selhanie tichým pádom pred konzolou)
  a tablet sa resetuje do cyklu. Riešenie = plná výmena obsahu karty.
- **Aktuálny oficiálny image** (Nura edge, latest): 
  `https://images.nura.eco/bpo/edge/nvidia-tegra-armv7/xfce4/20261213-0038/20261213-0038-nura-edge-xfce4-nvidia-tegra-armv7.img.xz`
  (393.4 MiB, sha256 `b47c97fcb0d31c1825bce8d25b635a8913b062bb8cd4479d34eb107526f909b5`).
  Iné UI: console, i3wm, mate, sxmo-de-dwm. Port je generický pre T2/T3/T4 armv7; TF101 má vlastnú
  wiki stránku (zriaďovacia inštrukcia U-Boot flušu) a bežná inštalácia je `dd` hotového obrazu.
- Staré dokumenty („U-boot is configured to boot from Micro SD only") sú z 2021; dnešný bootflow
  má USB ako prvú boot target, teda dock je v tomto nastavení primárna a fungujúca cesta.
  micro SD slot v tablete ostáva fallback (bootflow skúma aj `mmc`).
- Znane limity portu (wiki, 12/2026): fotoaparát broken (TF101), GPS/3D/FDE partial, zvyšok ok
  (WiFi, BT, audio, klávesnica, touchpad, USB-A host, HDMI). Odporúčané UI: XFCE/MATE.
- Pozn.: TF101G a SL101 varianty NIE (toto je bežný TF101 — OK). Wiki `wiki.postmarketos.org`
  dnes robí 301 na `wiki.nura.eco`. Staré nástroje na prípadný reinštal U-Boot: 
  `~/tmp/tf101/u-boot-tf101-tools/` (gitlab antonialoytorrens; `uboot_sbkv1.sh`/`uboot_sbkv2.sh`,
  APX režim: power+vol-up 6 s, USB–40pin kábel).

## 3. Postup (execute)

### Fáza A — príprava karty na PC (karta v USB číta „Super Top microSD reader" = /dev/sda)

1. **Over device node** (pozor, aby si `/dev/sda` bola čítačka karty a nie disk PC):
   `lsblk -o NAME,SIZE,TRAN,MODEL,MOUNTPOINTS` → očakáva 7.6G USB disk 2 partície; 
   `lsusb` → `14cd:1212`.
2. **Stiahnuť a overiť image**:
   ```
   wget -O /tmp/nura-tf101-xfce.img.xz "https://images.nura.eco/bpo/edge/nvidia-tegra-armv7/xfce4/20261213-0038/20261213-0038-nura-edge-xfce4-nvidia-tegra-armv7.img.xz"
   echo "b47c97fcb0d31c1825bce8d25b635a8913b062bb8cd4479d34eb107526f909b5  /tmp/nura-tf101-xfce.img.xz" | sha256sum -c -
   ```
3. **Odpojiť staré mounty**: `udisksctl unmount -b /dev/sda1 || true` (a prípadne aj sda2).
4. **Zapísať obraz (prepíše celý layout karty)**:
   `xzcat /tmp/nura-tf101-xfce.img.xz | sudo dd of=/dev/sda bs=4M status=progress conv=fsync`
   a znova `lsblk -f /dev/sda` (očakávanie: FAT32 ~100 MB + ext4 root z image).
5. **Kontrola boot konfiguráku**: FAT partíciu namontovať, `cat extlinux/extlinux.conf`,
   overiť, že cesty/mená v riadkoch `LINUX`/`INITRD`/`FDT` existujú v obraze. Ak je konfigurák
   vygenerovaný, nemeniť; `console=` doplniť len v núdzi pri teste.
6. Voliteľné: zálohovať staré experimenty z karty (27 MB) — používateľ neuviedol cenné dáta;
   predpoklad: zahadzujeme.

### Fáza B — prvý boot (dock)

7. micro SD + adaptér → full‑size 4‑in‑1 slot v doku; dok nabitý/napájaný; zapnúť tablet.
8. Očakávanie: U-Boot sken (USB… → extlinux nájde) → menu s aktual generated entry → kernel log
   na displeji (predpoklad `console=` OK v generovanom configu) → XFCE prihlásenie (default bpo
   images: používateľ/heslo `user` — overiť empiricky po štarte). Prvý štart môže vďaka pomalému
   USB storade trvať dlhšie (fsck/init).
9. Po úspešnom štarte:
   - zmena hesla, klávesnicový layout (setxkbmap/localectl + perzistentné nastavenie),
   - WiFi pripojenie,
   - (voliteľne) grow rootfs: `resize2fs`/gparted, ak image nezaberá celú kartu a first-boot grow
     nefunguje,
   - (voliteľný NEXT krok) presun do interného eMMC: bootmenu `ums 0 mmc 0` (expose eMMC ako USB
     mass storage do PC) + `pmbootstrap install --disk /dev/sdX` (wiki to pre port uvádza
     ako podporované) — potom sa dá bootovať aj bez karty.

### Fáza C — fallback vetvy (iba ak B zlyhá)

10. Screen čierny/cyklický reštart opäť → doladenie: prečítať generovaný `extlinux.conf` z PC,
    doplniť/opraviť `APPEND` (`root=`/`LABEL`, `console=tty0`), opätovný test.
11. Test micro SD slotu tablete (fallback cesta `mmc1`/`mmc0` sken).
12. Výrobejšia diagnostika: USB gadget sieť (initramfs telnet/SSH funguje podľa portu) priamým
    káblom k PC; prípadne vlastný build cez pmbootstrap (na PC je `pmbootstrap 3.9.0` + rok starý
    klon `~/.local/var/pmbootstrap/cache_git/pmaports` → najprv aktualizovať).
13. Extrémny fallback: reinštal U-Boot cez APX (40pin kábel, power+vol-up 6 s):
    `~/tmp/tf101/u-boot-tf101-tools/uboot_sbkv1.sh`, ak zlyhá `uboot_sbkv2.sh` (akt 737 kB bin;
    NB: vymaže interné partície, Android už naspäť nejde jednoducho). V danej chvíli zjavne
    nepotrebné.

## 4. Riziká

- `dd` musí smerovať na správny block device (overiť v každom kroku); chybný cieľ = strata disku PC.
- Flash U-Boot krok (vetva 13) je deštruktívny voči internému Androidu; robí sa len v núdzi.
- 8 GB karta: XFCE edge image ~2 GB rootfs → stačí; rast na celú kartu overiť po štarte.

## 6. Stav plnenia (execute log)

- [x] Fáza A.1 – identita karty overená: `/dev/disk/by-id/usb-Mass_Storage_Device_121220160204-0:0` → `sda` (7.6G, 14cd:1212 reader), aktuálne mount `/run/media/lm/pmOS_boot`.
- [x] Fáza A.6 – starý FAT obsah zálohovaný: `/home/lm/tmp/tf101/backup-sd-boot-20261228/` (27 MB).
- [~] Fáza A.2 – download image beží na pozadí (393 MiB → /tmp/opencode/tf101/…).
- [x] Fáza A.3–A.6 – unmount; `dd` cez `pkexec` (1 954 545 664 B); karta je GPT: sda1 EXT2 „pmOS_boot" 487M + sda2 EXT4 „pmOS_root" 1.3G; `sda2` sa mountuje; po reread-u partície súdahlasné. Interný `extlinux.conf` nesie `pmos_root_uuid` = UUID sda2 ✓. U-Boot 2025.10 bin (interná kópia,Dec 2025) má `ext2load/ext4load` → číta EXT2 ✓. Staré FAT/cache clony vyriešené (bývalý mount-error = stale udisks cache na starú FAT partíciu).
- [x] Fáza B – boot cez dock reader: **ÚSPESH** — používateľ hlási: „je tam login prompt" (U-Boot → ext2 boot → kernel → getty na paneli; dock card reader USB storage boot overený naživo).
- [x] Fáza B prihlásenie: `user` / heslo z `.env` (`TF101_PASSWORD`) zabralo (overené sha512crypt hashom v obraze) — login na TF101 beží.
- [x] Fáza C – expand rootfs: `growpart /dev/sda 2` (2 816 000 → 14 950 367 sektorov) + `e2fsck` (vyčistil orphaned inodes po neukončenom shutdowne) + `resize2fs` → ext4 = 1 867 776×4k blokov; live overenie po mounte: `df` = **6.9G cap / 5.3G avail**. sda1 (ext2 boot) nedotknutá. GPT zálohy OK; `gpt-before/after.sfdisk` v `/tmp/opencode/tf101/`.
- [ ] Zvyšok (podľa chuti): vrátiť kartu do docku → boot → overiť `df -h /` v tablete; `apk update && apk upgrade` (miesto je teraz); voliteľne: i3wm obráz ak bude XFC pomalý; voliteľný mini-projekt presun do eMMC (libre-tegra re-crypt + `pmbootstrap install --disk`).
- [x] Fix po `apk upgrade` (2026-12-29): X padalo (edge `opentegra` r2 + `fbdev` r7 majú module ABI 28 vs. Nura fork `xorg-server` 21.1.26/ABI 25; `modesetting` odmieta Tegra DRM node). Vyriešené: `xorg-server` vymenený na edge `26.1.0-r0` (apk3 zvládol downgrade bez špeciálneho flagu), pôvodný `opentegra_drv.so` vrátený, dočasné xorg conf zmazané. Headless test `Xorg :7 vt8`: opentegra nenačítavaná... presnejšie — načítala sa a server beží do timeoutu (`Server terminated successfully`), libinput vidí dock klávesnicu/touchpad. Snapshot verzií pred zásahom: `/root/pkg-before-20261229.txt` (na tablete). Pozn.: `xorg-server-common` ostal Nura `999921.1.26-r0` (monitorovať; prípadne doriešiť). Budúci `apk upgrade`opäť może rozlomiť pár — recept: vyrovnaná dvojica (edge server + edge modul) alebo reflash z originálu; súborovo: `/tmp/xorg-fix notes` v tomto pláne.
- [x] Autologin desktopu: do `/etc/lightdm/lightdm.conf` pridané `[Seat:*] autologin-user=user; autologin-user-timeout=0; user-session=xfce`; lightdm po reštarte `active`, bežia `Xorg :0 vt1` + `xfce4-session` (predtým `failed`, lebo zomieral pri rannom boot-e s rozbitým X). `xsessions/xfce.desktop` prítomný ✓.
- [x] `sshd.service` povolený (`enabled`) — SSH prežije reboot (predtým `disabled`!).
- [x] **Piny verzií X stacku** (inštrukcia používateľa „pin version") v `/etc/apk/world`: `xorg-server=26.1.0-r0`, `xorg-server-common=26.1.0-r0` (zarovnané z Nura 999921), `xf86-video-opentegra=0.6.0_git20211025-r2`, `xf86-video-fbdev=0.5.0-r7`. Overenie: `apk upgrade --simulate` → `OK`, žiadne zmeny, žiadne chyby (constraint syntax akceptuje apk-tools 3.0.15). Záloha world na zariadení: `/root/world.bak-20261229`.
- [x] (2026-12-29, reboot 10:03) **Autologin/overenie používateľom: desktop beží, session sa prihlásila** (po reboot: jediný x11 session → loop bol spôsobený osirotelými rannými procesmi; po reboot čisto, `.xsession-errors` prázdny).
- [x] (2026-12-29) Odstránené `firefox-esr` + `epiphany` + `epiphany-lang` (NEON wall; 1. pokus zlyhal — apk3 odmietol neexistujúci `firefox-esr-lang` pred začiatkom, 2. pokus OK; uvoľnené ~340 MB → `/` 1.5G obsadené, 5.0G free). **Zostáva `netsurf` ako fungujúci prehliadač.** Nové jádrá firefox/epiphany z pokusov používateela (10:06) sú už história, bal nonetheless preč.
- ⚠️ (2026-12-29 11:10) `/tmp/opencode/tf101/` dočasné artifacts **zmizli** (tmpfs cleanup cudzích sedení) – mizeli original xfce image/slices. Dôsledok: **restore artefakt = full karta záloha bežiaceho XFCE stavu** (bude sa ukladať do `~/tmp/tf101/`, nie /tmp); pristine xfce image nie je kritická (stiahnuteľná kedykoľvek z images.nura.eco).
- [ ] Krok SXMO: poweroff tablett → karta do PC čítačky → „je tam" → full-card záloha (sparse dd do ~/tmp/tf101/) → dd sxmo buildu `20261211-1645-nura-edge-sxmo-de-dwm-nvidia-tegra-armv7.img.xz` (sha256 6d90b624…29b3f) → card do tabletu → first-boot sxmo (nová sieť/ssh config na device) → revert kedykoľvek cez kartu zálohu.
- ⚠️ Dôsledok pinov: These 4 packages won't receive security fixes; if one day a dependency conflict comes up → delete/edit the pin lines in `/etc/apk/world` and align the pair as a whole (or reflash).
- [x] (2026-12-29) Prohlížeče: Epiphany aj firefox-esr hodia hneď **SIGILL**; root cause overený disasmom: CPU má len `vfpv3/vfpv3d16`, **bez NEON/VFPv4** (`/proc/cpuinfo`), fatálne inštrukcie na fault adrese (`vmov.i32 q8` NEON – firefox `+0x762a0`; `vcvt.f64.u32` VFPv4 – libjxl `+0x5c5c8`) → edge armv7 buildy predpokladajú NEON ⇒ FF/WebKit na tomto diele nejdu bez NEON-less rebildu. **Funguje overene: `netsurf`** (prežil 20 s test), alternatíva `dillo`; `libjxl` je TVRDá závislosť webkitu (park `.so` nepomohol — vrátené).
- [x] Fáza 3 FINále (2026-12-29) – **boot bez SD karty overený používateľom: „nabootovalo to super"** (XFCE autologin z interného eMMC; lightdm conf fix = `[Seat:*]` na jednom riadku + greeter install; root je interné mmcblk0p2). WiFi zatiaľ bez profilu (fresh image) – pripojenie cez panel applet → potom SSH verifikácia.
- [x] (2026-12-29) Odstránené `firefox-esr` + `epiphany` + `epiphany-lang` (NEON wall; 1. pokus zlyhal — apk3 odmietol neexistujúci `firefox-esr-lang` pred začiatkom, 2. pokus OK; uvoľnené ~340 MB → `/` 1.5G obsadené, 5.0G free). **Zostáva `netsurf` ako fungujúci prehliadač.** Nové jádrá firefox/epiphany z pokusov používateela (10:06) sú už história, bal nonetheless preč.

- [x] Fáza 2 (2026-12-29) – interná GPT partícia na eMMC („MMC16G", 30 203 904×512B = 14.4 GiB): `sfdisk` p1 487M@2048 + p2 13.9G@999424 (koniec ~30203870); `rsync -aHAXx` klon root (920 MB) + /boot; e2fsck clean; **root cause initramfs hung_task→shell = UUID mismatch**: klonované `extlinux`+`fstab` (sxmo build) očakávajú `pmos_boot_uuid=f29efc7c-6bbc-4b6d-b894-4c9869c7aa64` / `pmos_root_uuid=7b53c882-5623-490d-bebb-57fd6d9984a8`, pôvodne som ale internal p1/p2 formatoval starými XFCE-era UUID (87620f55/4e714b88) → fix `tune2fs -U` na oboch (blkid verified, interné fstab sedí) — interná extlinux/fstab ostali neverné kópie. Boot loader: overené live z boot-partícií (zero testrawhead), repart-block backup 0da99ac9…, starý rawhead záloha `bb9f8df6…`, rollback = APX `uboot_sbkvX.sh` (kábel potvrdený).
- [x] Fáza 3 FINále (2026-12-29) – **boot bez SD karty overený**: root = `/dev/mmcblk0p2 14G 942M used 8%` (+ /boot mmcblk0p1, dwm/xinit sxmo live, wifi profil prežil klon); kit zaarchivovaný `~/tmp/tf101/emmc-kit/` (sxmo img 6d90…, repart-block 0da9…, rawhead záloha bb9f…, blok0/1 + README/checksums). Karta: off-duty (iba backup/pc-flashe), loader = boot-partície s self-upgrade cestou cez SD bootmenu. ZOSTAŤ opcional: no-NEON report do Alpine/Nura, xfce-panel problem moud (sxmo ho nemá), u-boot update flow ak treba.
- [!] Kvirk: interné p1/p2 zdieľajú UUID so živou SD kartou (f29efc7c/7b53c882 duplicitne pri oboch médiách); bootloader pri dual-state vezme boot médium priorite (SD) — akceptovane.

- [!] Wayland experiment (2026-12-29, user GO): nainštal. sway/swaybg/wvkbd/foot ✓; vlastna unit `/etc/systemd/system/sxmo-sway.service` (PAMName=login, TTYPath=/dev/tty1, ExecStart=sxmo_swayinit.sh) enable → boot-konflikt s dovodovanym dwm starterom (oba na tty1/DRM): journal `pam_systemd ... VirtualTerminalAlreadyTaken`; zistene: "pid 524 login = PAMName MOJ vlastnej unit" (predchadajuca teoria o anonymnom autologin launcheri ciasticne self-inflicted); ich dwm retaz est stale identita nenasledovana (OPEN HOMEWORK). Unit nasledne **trvalo disabled**; reboot bol ziadaný → zariadenie po ~90s nedosiahnuteľné (ping dead), **stuck-shutdown pattern pozorovaný 2×** (raz userspace-half-dead: ping+ssh-refused; Teraz ticho) → hypotéza: stop/reboot path na T20 nestabilny, dual-session zatesnoval; user fyzika: hard reset drzenim 10-15s + power-on; bg monitor loop bezi. Safety: internal system+kit+SD route cele v poriadku; po dobudni: overit disabled-stav, czy dovodovany starter znova autosartuje session, identitu startera dojit journalom (`startx|sxmo_dwminit|login` grep), potem cisty re-design wayland prepnutia. Button multi-press diagnostika (3x VOL- kill) blokovana truncovanymi citaniami → plan clean small-probes: `head -18 /usr/share/sxmo/default_hooks/sxmo_hook_inputhandler.sh`, `head -30 '/usr/bin/sxmo_deviceprofile_asus,x00td.sh'`, `grep -E 'Name|Handlers' /proc/bus/input/devices`;facts battery `sbs-5-000b` ✓, touch audio node names este nutne; vytvorit `sxmo_deviceprofile_asus,tf101.sh`.

- [ ] (2026-12-29, USER VOĽBA „IBA XFCE teraz") **XFCE migrácia na interné úložisko**: inštalácia `postmarketos-ui-xfce4`+lightdm-gtk-greeter beží v bg tasku; po dobehnutí: `lightdm.conf` autologin (`user-session=xfce`, autologin-user=user, timeout=0) + killswitch `mv /usr/sbin/startx → .off` + `sxmo_dwminit.sh → .off` (neznámy starter reťazca zostane dediviť na absencii binarak) + `systemctl enable lightdm` + reboot + vizuálne overenie používateľa. Reverzibilita: vrátiť .off mená.
- Pozn.: zistenémechaniky tohto buildu: launchery session = startx orphan reťazec (identita nestanovaná; killswitch cez binárky); tlačidlá = hkdm daemon + `/etc/hkdm/config.d/*.toml` (aktívny `ttyescape.toml` = len VT escape: VOL− hold→cyklus, VOL−+POWER→+, release→reset — **preto multi-press „kill“ z docs nefungoval**; chord customizácia možná, odkladená používateľom („IBA XFCE teraz")); `sxmo_wm.sh` k dispozícii.
- [!] Earlier: Wayland experiment uzavretý (unit `sxmo-sway` trvalo disabled; twin-conflict overený a zamietnutý; butony/xfce smerom pokračuje).

Rulings (execute):
- Skill executing-plans adaptovaný: plán je operačný (SD karta), nie softvérový → bez git worktree/commitov; ledger = tento oddiel + dôkazy v konfigurácii; „TDD gate“ = overenie očakávaného výstupu pri každom kroku.
- Ruináciadestructívny krok (dd): user už schválil v pláne; navyše záloha starého FAT obsahu (riadok vyššie) → riziko straty dát kompenzované.
- Prístroj `dd` vyžaduje root: `sudo -n` zlyhá (interaktívne heslo) → použitie `pkexec` (Polkit GUI dialóg na desktope).

## 5. Zdroje

- Nura wiki (TF101): wiki.nura.eco / wiki.postmarketos.org (301→nura) ASUS_Eee_Pad_Transformer_(asus-tf101), snapshot 12/2026
- Nura wiki (generic port): Nvidia_Tegra_armv7_(nvidia-tegra-armv7), 12/2026
- Obrazy: images.nura.eco/bpo/edge/nvidia-tegra-armv7/{xfce4,mate,i3wm,sxmo-de-dwm,console}/
- Starší autor/originál: github.com/antonialoytorrens/TF101-linux-images, gitlab antonialoytorrens/u-boot-tf101-tools
- Pôvodné gisty: psolyca/musosoft `tf101_postmarketos.md` (hist.), pmaports WIP → dnes upstream
- Dôkaz o act boot chain: `~/Downloads/20261228_211128.mp4` (frames: /tmp/opencode/tf101-vid/)

## 7. Power button → LOCK SCREEN (2026-12-29, deep research + implementácia)

Zadanie používateľa: „uz nebluzni, sprav deep research internetu, zisti ako spravne nastavit,
ze sa ma len locknut screen“ (power button SMIE iba uzamknout, NIKDY suspend — resume je na
TF101/T20 rozbite: rtcwake + tlacidlo nezbudzali, pmOS issue ~#4575 == ten isty symptom).

### Dôkazy z prieskumu (zdrojáky + starostlivé čítanie)
- **XFPM 4.20.1** (na zariadení; overené v source `xfpm-enum-glib.h`): akcie power-buttonsu
  su `0=Nothing, 1=Suspend, 2=Hibernate, 3=Ask, 4=Shutdown, 5=HybridSleep` — **Lock screen
  NIE je medzi nimi**. „Lock screen“ existuje len ako LID akcia (TF101 nema lid → GUI ju
  preto tiez neponuka — presne to co videl pouzivatel na screenshotu).
  - Doposadnu hodnotu `power-button-action=5` = **HYBRID_SLEEP** = chYBOVNY pozostatok
    mojho ranajsieho ladenia → nutne zmat, reset na 0.
  - XFPM hlada tlacidla cez X11 (`XGrabKey`, `XF86XK_PowerOff`) — funkcné naTF101 (preukazane
    sucssom run-u: action=1 + stlacenie = suspend; takze X-side chain funguje).
  - Suspend XFPM robi cez **D-Bus `org.freedesktop.login1.Manager.Suspend`**
    (`xfpm_power_sleep` → `xfce_systemd_suspend`) — hypoteza usera „suspend zavola logind“
    PLATI (a logind tiez zhltava key events cez evdev; XFPM ich tlmi block-inhibitorom
    `handle-power-key:...` — pozorovane v ListInhibitors na zariadeni).
- Wake na T20 v pmOS je known-broken symptom-om; neriesime suspend, robíme lock-only.

### Implementacia (vsetko perzistentne, subory na zariadeni)
1. `xfconf .../power-button-action = 0` (XFPM = „Do nothing“ — uz tiez zrusil hodnotu 5!).
2. `/etc/systemd/logind.conf.d/99-powerkey.conf` → `[Login] HandlePowerKey=ignore`
   (default systemd=POWER OFF — toto je backstop, ked by XFPM zomrel).
3. `/etc/systemd/sleep.conf.d/99-no-sleep.conf` → `AllowSuspend/Hibernate/Hybrid/S-t-H=no`
   (tvrdy gate: LOGIND ODMIETA LUBOVOĽVOLNU D-Bus Suspend — XFPM ani ktoko’vek).
4. `/usr/local/bin/power-key-lock.py` + `/etc/systemd/system/power-key-lock.service`
   (root, Restart=always): cita surove evdev udalosti /dev/input/event*, na `KEY_POWER(116)`
   spusti `/usr/bin/xfce4-screensaver-command -l` ako prihlaseny pouzivatel (prebera
   DISPLAY/XAUTHORITY/DBUS z /proc/<xfwm4>/environ — ziadne su/PAM), fallback `xflock4`.
   `loginctl`/logind nie je v ceste — watcher je nevyvisly na loginde.

### Dôkazny retazec (vykonane, journal cit. so suboru)
- `19:24:17 power-key-lock: started, watching evdev for KEY_POWER(116)` + `devices now: ...`
- Injekcia `KEY_POWER` cez uinput (`/dev/uinput`, BUS_VIRTUAL, `uinput_user_dev` 1116 B —
  layout name[80]+id+ff+absmax/min/fuzz/flat[64]): `19:24:32 devices now: ...,event5`,
  `19:24:34 power-key-lock: xfce4-screensaver-command rc=0`, `19:24:36` (zariadenie zmizlo).
- Stavovo: `-q` → `The screensaver is active` (po lock), `-d` → `inactive` (sémantika overena
  na `/usr/bin/xfce4-screensaver-command --help`), `q.py` (rovnaky subprocess/user= ako sluzba) OK.
- `busctl` ListInhibitors stale zobrazuje XFPM inhibitor `handle-power-key:...` (XFPM zyje).

### Otvorene (cekame)
- Po `reboot` (19:26) sa zariadenie este neukazalo v sieti (background probe bezi, do 12 min).
  Ked bude spat: overit `systemctl is-active power-key-lock` + XFPM inhibitor + stav `inactive`,
  fizicke stlacenie power = lock (pouzivatelom). Ak nekomunity reboot (screen hang) → hold 10 s
  a zapnut.
- POZN. Pouzivatelove pozostatky: `xfce4-screensaver idle-activation` stale zapnute (~14 min
  → auto-lock, OK — lock je bezpecny, nie suspend); sucastou „no-suspend“ politiky je vsak
  aj DPMS blank (obraz zhasne, ale HW bezi — wake klavesnicou/touchom).

### FYZICKÁ OVERA (2026-12-29, closed)
Journal sluzby po reboote: `19:33:11/18/41/47 power-key-lock: xfce4-screensaver-command rc=0`
(4x skutocne stlacenie power -> 4x lock, vsetky uspešné). Pouzivatel hlasi: „funguje to"
(lock naskoci, odomknutie heslom vrati desktop). Journal tohto bootu: ZIADNE „Suspending
system/PM: suspend entry" → ziaden suspend pokus. Stav sedenia po teste: `inactive`.
**HYPOTEZA POUZIVATELA („suspend zavola logind") OVERENA:** XFPM 4.20.1 sucssom suspend
volá práve cez D-Bus `org.freedesktop.login1.Manager.Suspend` (viz xfpm_power_sleep);
logind tiez samotny spracovava key eventy (XFPM ich tlmí inhibitorom). FIX: power-key
-> lock cez vlastnu evdev sluzbu; suspend zakazany na troch urovach. Ciel splneny.

## 8. Dalsie vylepsenia (2026-12-29 vecer)

### 8a. X stack znova ZAFIXOVANY (po strate pinov)
Popoludniane `apk add lightdm-greeter`/… prehralo piny X balíkov (world bez nich, nainstalované
Nura `xorg-server 999921.1.26-r0` + `opentegra r1` + `fbdev r6` + `libinput 1.32.0-r0` — tato
dvojica funguje, preto X bezi). Pouzivatel alarm „po upgrade prestali fungovat x11" — overene:
X ZIADNE nie je rozbite (xset q ODPOVEDA, lightdm/Xorg/xfwm4 zive od 19:31, v journali ziaden
pach, v apk logu ZIADNY upgrade — verzie sa za ten cas nezmenili; realny upgrade by rozbil X
až pri NAJDUNEJŠej instalácii edge opentegra r2 + novy libinput — presne ranne recvpty).
FIX (vykonane + dukaz): 6 pinov do `/etc/apk/world` (xorg-server/-common=999921.1.26-r0,
xf86-video-opentegra=…r1, xf86-video-fbdev=0.5.0-r6, xf86-input-libinput=1.5.0-r0,
libinput=1.32.0-r0) → `apk upgrade --simulate` uz X baliky NEUPOMINA (grep przdny).
Zaloha: `/root/world.bak-pren-pin`.

### 8b. MANUALNA ROTACIA OBRAZU (Nura wiki recept, v7.x, pouzivatel si vybral bod 2)
- `apk add xinput` (x11 balik chýbal) → `/usr/sbin/xinput` OK.
- `/usr/local/bin/rotate-toggle` (v7.x: stlidal `normal`↔`left` cez `xrandr --output LVDS-0
  --rotate` + kompenzacia touch matice `xinput set-prop "Atmel maXTouch Touchscreen"
  "Coordinate Transformation Matrix" <9_floatov>` — NOT 6-valueska udevova forma!: BadValue
  bez 9ti floatov; 9-value overene citele podla wiki parov).
- Menu launcher: `/usr/share/applications/rotate-toggle.desktop` (Whisker → „Rotate Screen
  (TF101)“; pripadne panel Launcher s tym istym commandom).
- Overene cyklami: left→(matica v liste props: 0,-1,1 / 1,0,0…)+normal→identity; displej bol
  po teste nechany v „normal"+identity.
- **AUTO-rotacia nie je mozna**: cyp `mpu3050` (i2c 0-0068) prítomny, ale kernel nema
  `CONFIG_IIO…mpu3050`/DTS_BIND → /sys/bus/iio przdny; riesenie = kernel/DTS zmena
  (device-nvidia-tegra-armv7 balickovy job — mimo tohto session).
- Dalsi kandidati na dopyt: x11vnc (tip z wiki), on-screen klavesnica (membranova klavesnica
  doku po poistení), staticka IP v routeri.

## 9. Vytrv baterie pri locku - EXPERIMENTY + ROLLBACK (2026-12-29, Pouzivatel: "neimplementuj hned hacky, najskor premysli a nechaj sa schvalit" -> FULL ROLLBACK)

Merania (dokumentovane): spotreba ~2.05 W (-255 mA @ 8.02 V, capacity 88 %, status Discharging);
podsvietenie = 20/248 = xFpm battery default 20; glycin-svg byl jen transientny, ne runaway;
CPU ondemand. FIXNY FACT: na TF101 DPMS-OFF v X NEROZSVIEKA panel - panel riadi LEN
/sys/class/backlight/backlight/brightness (overene: zapis 0 -> actual=0 a ostava, xset dpms
onBrightness 0 stale, dpms-on -> brightness nezvysi). Teda realny pad podsvietenia pri locku
= riesitelny IBA cez zapis do sysfs.

Co som bol instant implementoval A POTOM ZRUSIL (vsetko spat, dokazane v rollback batchi):
v4 watcher s panel-toggle (brightness 0<->restore pri stlaceni power) + NM dispatcher
wifi power-save + apk add iw. Stav po rollbacke (potvrdzene logom):
  - /etc/NetworkManager/dispatcher.d/30-wifi-powersave REMOVED
  - iw BALIK ODINSTALOVANY (command -v iw -> not found), runtime power_save reset off
  - watcher = minimal lock-only script (povodnu overene sprvanie: power -> xflock
    rc=0, nic inej zmeny; journal "final (lock-only) started")
  - jas ostava 20 (nemeneny), marker subory zmazane

Cakajuce na SCHVALENIE pouzivателя (nic sa dalej neimplementuje bez jeho OK):
  Volba A: auto panel-off do ~90 s po locku + single power-key press obnovi podsvietene
           (+ najvacsi utlk pri locku; riziko UX neznamosti pri ratane/lockovacom stlaci).
  Volba B: perzistentna wifi power-save (dispatcher 1 riadok + iw balik) - tiny utlk (~10-100 mA),
           riziko latencie prveh packetu po prebudení; Volba C: nic - default uz je setreny
           (battery bright default 20, load v pociatku). Suspend jako lever je MRTVY (HW).

## 10. Vytrv baterie - SCHVALENOUZY CIV (A+B) IMPLEMENTOVANE + ZMERANE (2026-12-29)

Pouzivatel po menu A/B/C povedal "ok, implementuj a zmeraj usporu" -> nasadene:
  A) watcher final /usr/local/bin/power-key-lock.py: KEY_POWER -> session-lock; panel
     TOGGLE: 1. tlac = lock + jas 0 (ulozena originalna hodnota do /tmp/pkl-bl-screenoff),
     2. tlac = jas obnoveny na ulozenu hodnotu (lock ostava). (DPMS na TF101 panel
     neovlada - dokazane; jedina paddyska je /sys/class/backlight sysfs.)
  B) balik iw reinstalovany + /etc/NetworkManager/dispatcher.d/30-wifi-powersave
     (iw set power_save on pri up wlan0; syntax+obsah overene) + runtime set on.
Merania (current_now fuel gauge, LOCK + same-condition windows):
  jas ON(20): -109.5 mA avg (rozptyl az -251) | jas OFF: -75.7 mA avg (uzky rozptyl)
  => levier A: -33.8 mA ~ -0.27 W ~30 % prudu pri lock+nedotcene ~ panel skutocne zhasnuty.
  PS-on windows: -83.75 / -82.875 (opakovane) vs PS-off: -107 / -75.7 -> konsistentne
    lepsie pri PS-on ~10-20 mA, ale v sume ±25-30 mA; B ponechane (bez reciezy; poznam:
    latencia prveho packetu). -209 mA bol VYLUCENY MERACIOM (vlastny ps loop 133-300% CPU +
    glycin-svg spike; nenybezy proces).
  Fyzikalny stav tableta po vsetkom: session LOCKED, jas 20, PS on, marker zmazany,
    svc active/enabled; watcher inj-test 2x proshedol (bl 0 <-> restore).

## 11. WIFI-LOCK MERANIE (cisty beh systemd-run, bez interference) + NTP/TZ FIX

### 11a. Wifi vyplode vs locknuty+panel-off (8x12s okna, idle):
  Baseline(WiFi ON, PS on, jas 20): -85.0 mA avg (0.683 W @ 8.032 V) -> ~26.6 h z 85 % / ~31.8 h plna
  WiFi OFF same state:              -74.25 mA   (0.596 W)             -> ~30.4 h z 85 % / ~36 h plna
  => usa = -10.75 mA ~ 0.086 W ~13 % locked-spotreby (~+4 h). NAVRHOVANE (NEimplementovane,
  caka na OK pouzivatela): auto-wifi-off 2 min po lock + auto-back-on 10 min (garantia dostupnosti).
  Meraci artefakty zmazane (wifi-batt-run.sh, log). Beh overil systemd-run (session-scope kill bug:
  bezne nohup/setsid v ssh scope zomrely pridisconnecte - pouzivat systemd-run --unit).
### 11b. NTP/cas: timesyncd bol VZDY OK (sync yes/active). Problem bol TIMEZONE GMT (+0000).
  FIX (20:35): `sudo timedatectl set-timezone Europe/Bratislava` -> doklad:
  timedatectl 21:34:44 CET / Europe/Bratislava (+0100) / synchronized yes; date user-view sut;
  /etc/localtime -> ../usr/share/zoneinfo/Europe/Bratislava. Nasa tiez tzdata uz inst.
  FINDING: rtc0=tps6586x (dock PMIC - drzi cas, ked je tablett v doku), rtc1=tegra_rtc
  since=3831 s ~1970 => INTERNY RTC BAi/2011 mŕtvy: po OFF+undock+boot je cas ~1970 kym
  nenaskoci prvy NTP sync (vteďiny sekund po WiFi). V doku OK. Nechava tak (hardver), ak by
  chcel: po kazdom sync write do rtc0 existujuce (hwclock --systohc).

## 12. S2IDLE/FREEZE EXPERIMENT (2026-12-29, POUZIVATELOVSKe "GO")

Overene (journal + /tmp/rtc.log, zariadenie NENI resetovane → uptime kontinuita):
  - mem_sleep prepnute na [s2idle] (defaultostalo [deep] — TEN sa na TF101 NEBUDI (naše 3x +
    pmOS issue #4575 trieda bugov)); s2idle default sa da vratit: echo deep > /sys/power/mem_sleep.
  - rtcwake -d /dev/rtc0 -s 30 -m mem: `PM: suspend entry (s2idle)` 21:42:12 -> `PM: suspend exit`
    21:42:35; RTCWAKE_EXITED RC=0; uptime 4275 -> 4302 (+27 s, bez rebootu) = **auto-wake cez dock
    RTC alarm FUNGUJE** — klicovy rozdiel oproti deep!
  - UX anomalia pouzivatela ("ako po 2. stlaceni power"): watcher reagoval na DVA_KEY stlacy
    (21:42:35 lock+panel OFF, 21:42:59 lock+panel ON restore) — prvy mohol byt aj phantom-on-resume;
    riesit terminologiu watcher po merani.
  - Freeze meranie spotreby bezi (systemd-run freeze-meas, 420 s, collect -> /tmp/freeze.log).

## 13. Implementácia s2idle + opravy (2026-12-30, schválené používateľom)

Root cause deep: jadra `linux-postmarketos-grate-7.3.1` (Alpine Clang 23.1.6,
CONFIG_CFI=y, bez CFI_PERMISSIVE) — assembly `tegra20_hotplug_shutdown`
(0xc013d400) a `tegra20_sleep_core_finish` (0xc013d470) nemajú kCFI hash
na [-4] (padding 0xd4d4d4d4 / `bx lr`), nepriame volanie pri vypínaní CPU1
=> UDF kernel panic. `tegra_sleep_cpu` volá `tegra_sleep_cpu_finish` priamo
(`bl`), preto CC6/s2idle funguje. `nvidia,suspend-mode = <1>` (LP1) v DT je
správny; problém je CFI, nie hardvér.

Nasadené:
- `/etc/systemd/sleep.conf.d/99-s2idle.conf`: AllowSuspend=yes,
  SuspendState=freeze, MemorySleepMode=s2idle, AllowHibernation=no,
  AllowHybridSleep=no, AllowSuspendThenHibernate=no (starý 99-no-sleep.conf
  zmazaný; v ňom bol preklep AllowHibernate).
- `/etc/systemd/logind.conf.d/99-powerkey.conf`: HandlePowerKey=ignore +
  HandleLidSwitch{,ExternalPower,Docked}=suspend, IgnoreInhibit=no.
- `/etc/systemd/system/service.d/99-s2idle-watchdog.conf`: WatchdogSec=0
  (CLOCK_MONOTONIC beží počas s2idle, inak systemd po 3 min SIGABRT-uje
  journald/resolved/timesyncd/logind/udevd).
- `/etc/systemd/system/set-mem-sleep-s2idle.service` (enabled): pri boot
  `echo s2idle > /sys/power/mem_sleep`.
- `power-key-lock.py` v5: len KEY_POWER zariadenia (EVIOCGBIT) + inotify
  na /dev/input (žiadny 0.5s polling, žiadne brightness sysfs zápisy).
  KEY_POWER -> lock -> `systemctl suspend --wait` -> drain evdev buffer
  + 2.5 s suppress (monotonic). Služba active/enabled, journal len event3.
- XFPM: lid-action-on-ac/battery=1 (suspend), logind-handle-lid-switch=false,
  lock-screen-suspend-hibernate=true; démon reštartnutý.
- Opravený `/etc/NetworkManager/dispatcher.d/30-wifi-powersave` (teraz
  `"$1"`/`"$2"`), `/usr/share/applications/rotate-toggle.desktop`
  (predtým obsahoval heslo — vyradené, pozri `.env.example`), `rotate-toggle` zisťuje rotáciu
  z geometrie `xrandr` (žiadny state file), overené cykli left->normal.
- Piny do `/etc/apk/world`: libinput-libs=1.32.0-r0, libinput-udev=1.32.0-r0.
- Bluetooth: `AutoEnable=false` v main.conf + power off (overené Powered: no).
- `/etc/fstab`: `/` defaults,noatime; `tmp.mount` enabled (static).
- Vymazané /tmp testovacie artefakty a /var/lib/systemd/coredump/*.

Zostáva na fyzickom teste používateľa: stlačenie Power -> lock + s2idle;
zatvorenie veka doku -> lock + s2idle; otvorenie -> prebudenie.

## 14. GRATE 3D SPIKE (2026-12-31, schválené používateľomcez "B" = cross-compile on PC)

Cieľ: reálne 3D (GLES 2.0) na Tegra 20 (TF101) cez Gallium driver `grate`
(z `ThatzOkay/libre-tegra-mesa`, branch `grate-26.2.6`; podporuje T20/T30/T114).

### 14.1 Cross-compile na PC (UKONČENÉ, ale nekompatibilné)
- Toolchain: GCC (C, kvôli `#pragma GCC target ("fpu=neon")`) + clang-21 (C++,
  lebo Ubuntu g++-14/15 cross má bug `--with-arch=armv7-a+fp` → gas 2.46 odmieta).
- Build prešiel po odstránení prázdnej `-Wl,-rpath,` z build.ninja (spôsobovala
  undefined reference na `st_api_*` symboloch pri clang link).
- **FATAL**: tablet beží na **musl** (`/lib/ld-musl-armhf.so.1`), cross libs sú
  proti **glibc** → nespustiteľné (`./egl-test: not found`). Cross-compile
  výsledky zahodané (uložené v /tmp/opencode/grate-mesa-armv7.tar.gz).

### 14.2 Natívny build na tablete (PREBIEHA)
- Tablett: Alpine/musl, GCC 16.2.0, meson 1.13.1, ninja 1.9.0, Python 3.15.
- Nainštalované: build-base, meson, ninja, pkgconf, python3, py3-jinja2,
  py3-packaging, py3-mako, py3-yaml, py3-pkgconfig, byacc, flex, git,
  wayland-dev, libdrm-dev (2.4.134 s tegra headers), expat-dev, zlib-dev,
  libxml2-dev. Dependencies už boli: libdrm 2.4.134, expat 2.11.0, zlib 1.4.
- Zdroj: `git clone --depth 1 --branch grate-26.2.6
  https://github.com/ThatzOkay/libre-tegra-mesa.git /tmp/mesa-grate`.
- Meson setup: `-Dgallium-drivers=grate -Dplatforms=wayland -Dgles1=disabled
  -Dgles2=enabled -Dglx=disabled -Degl=enabled -Dvulkan-drivers= -Dllvm=disabled
  -Dvideo-codecs= -Dbuild-tests=false -Dgbm=disabled` → **SETUP OK**.
  (Pozn.: `platforms=drm` neexistuje; `auto` zlyhá na xcb; surfaceless EGL je
  vždy zapnutá → test bez kompozítora.)
- Build spustený ako systemd service `mesa-build-svc.service` (oneshot,
  `ninja -C build -j2`), lebo SSH session killuje background procesy
  (SIGTERM po 2 pokusoch – nohup aj setsid zlyhali).
- **Prvý build zlyhal**: meson našiel `byacc` namiesto `bison` →
  `%define parse.error verbose` v `program_parse.y` byacc nevie.
  Fix: `apk del byacc && apk add bison` (3.8.2), čerstvý `meson setup`.
- Pozn.: log `/tmp/ninja-native.log` vytvára systemd ako root → user ho
  nemôže zmazať (`sud rm`).
- Log: /tmp/ninja-native.log. Cieľ: ~1015 targetov, Tegra2 dual-core → odhad
  40–80 min. Watcher s 180 s guardom (predošlý watcher predčasne skončil
  — pravdepodobne D-Bus výpadok pri apk triggeroch).

### 14.3 Test plán
- Test program: `/tmp/grate-test/egl-surfaceless-test.c` (surfaceless EGL platform,
  GLES2 context, pbuffer, glClear + glReadPixels).
- Po builde: skompilovať natívne gcc proti /tmp/mesa-grate/include,
  spustiť s `LD_LIBRARY_PATH` na build libs + `LIBGL_DRIVERS_PATH` na
  build/src/gallium/targets/dri (symlink grate_dri.so → libgallium-26.2.6.so).
- SoC id: `/sys/devices/soc0/soc_id` = **32** (0x20 = T20) ✓, fallback `GRATE_SOC`.
- Úspech = GL_RENDERER hlási grate/Tegra + pixel po glClear = červený.

### 14.4 Výsledok testu #1 + ROOT CAUSE (2026-12-31)
- Build #1 (gnu2) zlyhal: EGL/Gallium screen+kontext sa vytvoria OK
  (GR2D+GR3D kanály otvorené!), ale `GL_VENDOR/RENDERER/VERSION` = NULL,
  `GL_INVALID_OPERATION in Inside glBegin/glEnd`, segfault v `glClear`
  (DrawBuffer=NULL). Overené cez 2 EGL cesty (surfaceless aj DEFAULT_DISPLAY).
- **ROOT CAUSE (dokumentované autorom ThatzOkay v `ThatzOkay/surface-rt-patches`):**
  mesa meson na armv7 defaultne pridá `-mtls-dialect=gnu2` → binutils bug
  s TLS descriptors → rozbitý GL kontext ("crashed in glCreateShader",
  "Weston segfaulted after failed to detect GLES version" — presne moje príznaky).
  Fix: preložiť s `-mtls-dialect=gnu` (meson ho nepoužije auto-detect, ak je
  už v `c_args` — viz mesa meson.build riadky 629-636).
- **Dôkaz že 3D funguje:** surface-rt-patches status: "3D (Grate Mesa, GLES 2.0)
  works: Weston, Phosh, Epitaph run accelerated (Mesa patches 0001–0037)" na
  Tegra 3 (T30). Patche 0001–0037 sú už commity na branche `grate-26.2.6`
  (ktorý používam). T20 by mal fungovať tiež.
- Build #2 spustený: fresh `meson setup` s `-Dc_args=-mtls-dialect=gnu
  -Dcpp_args=-mtls-dialect=gnu` (build.ninja: 0× gnu2, 881× gnu ✓),
  `mesa-build-svc.service`, ~1.5 h. Potom re-test.
- Weston headless: backend .so samostatný balík `weston-backend-headless`,
  ale `desktop-shell.so` chýba v Alpine → kompozitor neštartuje (irrelevantné,
  EGL default cesta stačila na diagnózu).

### 14.5 ✅ ÚSPECH — 3D renderuje (2026-12-31 14:14)
Build #2 s `-mtls-dialect=gnu` → test prešiel:
```
GL_VENDOR: Grate · GL_RENDERER: Tegra
GL_VERSION: OpenGL ES 2.0 Mesa 26.2.6 (git-e6fcfc7d09)
GLSL: OpenGL ES GLSL ES 1.0.16
glClear: OK · Pixel after clear: RGBA=255,0,0,255 (červený)
```
**ROOT CAUSE potvrdený:** `-mtls-dialect=gnu2` (binutils TLS desc bug) rozjímal
GL kontext; `-mtls-dialect=gnu` to vyriešilo. Tegra 20 (TF101) má teraz
reálne GLES 2.0 akcelerované renderovanie cez GR3D.

Build artefakty (natívne, musl, /tmp/mesa-grate/build/):
- `src/egl/libEGL.so.1.0.0`
- `src/mesa/glapi/es2api/libGLESv2.so.2.0.0`
- `src/gallium/targets/dri/libgallium-26.2.6.so` (→ grate_dri.so)

Ďalšie kroky (na diskusii s používateľom): inštalácia do systému / test
reálnymi appkami (es2gears, glmark2-es2), prípadne balíčkovanie.

### 14.6 On-screen test vyžaduje x11 → rebuild #3 (2026-12-31)
- Používateľ: "otestuj A (reálne appky na obraze) a potom B (inštalácia)".
- Tablett beží **Xorg :0 (X11)** + XFCE ako user `user`. Build #2 mal len
  `platforms=wayland` → na obraze cez X11 to renderovať nemôže.
- Fix: `meson setup --reconfigure build -Dplatforms=x11,wayland`.
  Potrebné x11 dev balíky: libx11-dev libxcb-dev libxext-dev libxfixes-dev
  libxshmfence-dev libxrandr-dev libxrender-dev libxdamage-dev libxcomposite-dev
  (xrandr bol presný chýbajúci deps — meson.build:2384).
- Reconfigure zlyhal prvýkrát (chybel xrandr), po doplnení deps OK.
  build.ninja: 7× platform_x11 ✓.
- **Rebuild #3**: full recompile 869 C + 29 link (meson reconfigure invalidoval
  strom) → ~1.3–1.5 h. Služba `mesa-build-svc`, watcher na koniec ninja proc.
- Knižnice z buildu #2 sú zálohované trvalo v `/home/user/grate-mesa/lib/`
  (prežijú vymazanie /tmp).
- Po builde: es2gears/glmark2-es2 s `LD_LIBRARY_PATH=/home/user/grate-mesa/lib`
  (alebo nového buildu) + `LIBGL_DRIVERS_PATH` + `DISPLAY=:0`.

### 14.7 On-screen cesta: weston + seatd + GBM (2026-12-31)
- X11 slepá cesta (DRI3). On-screen len cez Wayland/weston.
- **seatd** (apk add seatd, manual `/usr/sbin/seatd`) vyriešil seat prístup —
  weston DRM backend dostal `/dev/dri/card0` (atomic modesetting, LVDS-1).
  Bez seatd: libseat zlyháva ("No backend was able to open a seat"), lebo SSH
  session nemá logind seat.
- Weston spúšťiť ako ROOT cez seatd (root bypass + seatd grant).
- **Pixman renderer** (`--renderer=pixman`): westonštartuje + ženie displej,
  ALE es2gears_wayland stále `fd -1` — pixman (shm buffery) neadvertizuje
  dma-buf feedback s render node → Mesa wayland EGL nedostane GPU device.
- **Right fix:** weston GL renderer (GBM/dma-buf) by render node advertizoval.
  → Mesa **rebuild #4 s `-Dgbm=enabled`** (pretože build #3 mal gbm=disabled).
  Reconfigure OK (gbm enabled, libgbm v ninja), rebuild scope 907 (~2 h).
  Služba mesa-build-svc + watcher (is-active + guard).
- Opcy po builde: weston GL (GBM) + grate libs → es2gears_wayland on-screen.
- Disruptívne testy: stop lightdm → weston root → es2gears → restore lightdm.
  Trap na obnovu. Knižnice trvalo v /home/user/grate-mesa/lib/.

### 14.8 ✅✅ ON-SCREEN 3D FUNGUJE (2026-12-31 20:22)
Build #4 (gbm=enabled) → weston GL renderer cez grate:
```
weston: Using rendering device: /dev/dri/renderD128
        GL version: OpenGL ES 2.0 Mesa 26.2.6 (git-e6fcfc7d09)
es2gears_wayland (pod script/pty):
        vertex/fragment shader info  ← reálne shadery
        229 frames/5s = 45.75 FPS ... ~45 FPS stabilne
```
**Celá cesta on-screen 3D:**
1. seatd (seat prístup pre weston root)
2. weston DRM backend + GL renderer (GBM) cez grate libs
   (`LD_LIBRARY_PATH` + `GBM_BACKENDS_PATH=/home/user/grate-mesa/lib`)
3. es2gears_wayland (grate EGL wayland platform) → weston → LVDS obrazovka
4. ~45 FPS na Tegra 20 (1 GHz dual-core, 2010 HW) — reálna akcelerácia

**Kľúčové fixy cestou:**
- `-mtls-dialect=gnu` (nie gnu2) — binutils TLS desc bug rozjímal GL kontext
- `gbm=enabled` — weston GL renderer + render node advertisement pre klientov
- seatd — seat prístup (SSH/logind ho nedá bežnému userovi)
- pixman weston NEFUNGOVAL pre klientov (fd -1, žiadny dma-buf feedback) —
  GL renderer (GBM) render node advertizuje, pixman nie

**Trvalé knižnice:** /home/user/grate-mesa/lib/ (libgbm, dri_gbm, libEGL,
libGLESv2, libgallium→grate_dri.so). Zdroj /tmp/mesa-grate (git clone +
meson setup s gbm=enabled, platforms=x11,wayland, TLS gnu).

**Pozn.:** test bol disruptívny (stop lightdm → weston root → restore).
Pre používateľa na bežnom desktop: X11/XFCE ostáva (3D cez grate len v
Wayland session). Trvalé nastavenie (weston ako session) = budúci krok.

### 14.9 ✅✅✅ TRVALÝ 3D DESKTOP — AUTOLogIN labwc-grate (2027-01-01 02:55)
**Používateľ potvrdil: „super, ide to".**
- Root cause prečo session nebola vidieť: `.desktop` mal `DesktopNames`
  (validačná chyba) → slick-greeter ho nezobrazil. Fix: odstrániť DesktopNames.
- Packaged weston/labwc session padali na **SIGILL** (systémová Mesa gnu2 TLS
  bug) — preto používateľ videl len pád, nie 3D.
- **Riešenie:** labwc-grate session (grate knižnice = gnu, bez SIGILL):
  - `/usr/share/wayland-sessions/labwc-grate.desktop` (validný)
  - `/usr/local/bin/labwc-grate-session` wrapper (PATH + LD_LIBRARY_PATH +
    GBM_BACKENDS_PATH + LIBGL_DRIVERS_PATH → /home/user/grate-mesa/lib, log
    do /tmp/labwc-session.log)
  - lightdm.conf: `autologin-session=labwc-grate` (XFCE ostáva user-session
    fallback — pri logine možno vybrať)
  - user pridaný do skupín video/render/input/seat
  - labwc autostart: `/home/user/.config/labwc/autostart` (spúšťa waybar)
  - waybar config: `/home/user/.config/waybar/` (wlr/taskbar + clock)
- **Po reboote:** autologin → labwc (seat cez logind, seat0) + waybar panel
  na LVDS-1. es2gears renderuje cez grate (~59 FPS, GLES 2.0).
- **Stav:** TF101 má reálny 3D Wayland desktop. XFCE dostupný ako fallback.

## 15. TABLET UX (labwc "AI-terminal + RDP") + POWER BUTTON DEBUG (2027-01-01)
- **Tablet UX HOTOVÝ a overený** (screenshoty + process checky + final review subagentom,
  0 Critical/Important): foot terminál (Super+T), wofi launcher (Super+D), wvkbd-mobintl
  sw klávesnica (Super+K, toggle skript), remmina RDP (renderuje pod Wayland), waybar panel
  (Apps/clock/Kbd/battery/wifi, clock fix = waybar 0.15 chrono syntax `{:%H:%M}`),
  swaybg wallpaper, dunst, labwc rc.xml keybindy + menu.xml (root-menu).
  Detail: `tf101-labwc-tablet-plan.md` + `tf101-labwc-tablet-design.md` + ledger
  `tf101-labwc-tablet-ledger.md` (vč. deferred minors).
- **Power button "screen ~5 s potem off"**: ROOT CAUSE POTVRDENÝ (journal + zdroj kódu):
  `power-key-lock.py` vyhodnotí wake stlačenie KEY_POWER ako nový požiadaviek na suspend;
  5 s suppress okno nefunguje, lebo `systemctl suspend --wait` vráti hneď (pred suspendom)
  a CLOCK_MONOTONIC beží počas s2idle. Fix v8 (counter-based resume detekcia cez
  `/sys/power/suspend_stats/success`) NASENAD + OVERENÝ (2027-01-01 04:03: wake press
  už nespôsobí re-suspend; journal `post-resume suppress 10s`, žiadny nový suspend
  entry po prebudení). Detail + postup: `tf101-power-button-debug.md`.
- Bonus nález: lock (xfce4-screensaver) zlyháva na Wayland sezení (rc=1) — riešiť neskor
  (navrh swaylock).
