<p align="center">
  <img src="docs/img/banner.svg" alt="hyprforge" width="100%">
</p>

<p align="center">
  <b>Fedora + Hyprland</b> · real blur &amp; transparency · motion presets · 26 themes × 14 layouts · 120 apps · reset-friendly
</p>

> ⚠ **Proof of concept, written by Claude (AI) – no warranty, use at your own risk.** See [Disclaimer](#disclaimer).

Set up **Hyprland on Fedora** in one go – then tweak everything from the **hyprforge app** (graphical,
with live previews) or the terminal app, like KDE's System Settings but for Hyprland. Built for AMD
graphics, with a focus on gaming, IT tools, keyboard-driven use and **frequent resets**.

hyprforge is the Hyprland sibling of [swayforge](https://github.com/Diesumpfeule/swayforge): same
themes, layouts, apps and tools, but on a compositor that can actually do **see-through windows with
real blur, animated everything and gradient borders**. Coming from swayforge? See
[Switching from swayforge](#switching-from-swayforge).

- **Installer** – pick apps, clean-up, theme and layout, run once, reboot.
- **hyprforge app** (`Super+Ctrl+I`) – every setting in a real window: themes and layouts as live
  mini desktops, wallpapers, screensavers playing as previews, devices, apps, system tools.
  [More below](#hyprforge-app-graphical-settings).
- **Terminal settings** (`Super+I`) – theme, layout, appearance, bar, displays, audio, system sounds, Bluetooth,
  network, keyboard/mouse, terminal & prompt, shortcuts, power, boot & login, security,
  apps (installed + find & install), cleanup & drive wiping, files.
- **System sounds** – generated sound packs (gothic church bells, classic bleeps, glass chimes …),
  off by default.
- **Transparency that looks right** – windows, bar, launcher and notifications can be see-through
  with Hyprland's blur behind them (4 blur styles: *Kawase*, *Acrylic*, *Aurora*, *Fluid jar*).
  Games and videos always stay fully opaque. [More below](#transparency-blur--animations).
- **Animations per layout** – 7 motion presets (calm, classic, aero, terminal, gothic, chrome,
  playful) with matching curves and springs; *Auto* picks the one that fits your layout.
- **Every layout frames windows its own way** – bevelled gradient borders for Classic 98, glass
  edges with big soft shadows for Glass/Win 7, an accent glow for Wired, chrome for Metalheart,
  blood-red glow for Dread – optionally spinning.
- **Tiling only** by default – dwindle tiling (master or scrolling selectable), dialogs tile too;
  workspaces do the rest.
- **26 colour themes × 14 layouts** (incl. *Modern 11* and a *Touch* layout with on-screen keyboard) – every theme recolours Hyprland, Waybar, Rofi, kitty/Alacritty,
  Spaceship, fastfetch, GTK apps, Discord (Vesktop/Vencord/BetterDiscord theme), mako, hyprlock, btop, cava, MangoHud, the boot screen and the
  login screen. One Nerd Font everywhere.
- **Your tweaks always win** – every generated file has a companion file that belongs to you.

> New here after a while? Read **[docs/CUSTOMIZING.md](docs/CUSTOMIZING.md)** – it's the
> "how do I change X again?" cheat sheet.

## Screenshots

<table>
  <tr>
    <td><img src="docs/img/type-o_modern.png" alt="Type O"><br><sub><b>Type O</b> · Modern islands · bat motif</sub></td>
    <td><img src="docs/img/rust_win98.png" alt="Rust"><br><sub><b>Rust</b> · Classic 98 · rose motif</sub></td>
  </tr>
  <tr>
    <td><img src="docs/img/green-night_win98.png" alt="Green Night"><br><sub><b>Green Night</b> · Classic 98 · moon motif</sub></td>
    <td><img src="docs/img/wired_wired.png" alt="Wired"><br><sub><b>Wired</b> · Wired layout · network motif</sub></td>
  </tr>
  <tr>
    <td><img src="docs/img/phosphor_solid.png" alt="Phosphor"><br><sub><b>Phosphor</b> · Solid bar · CRT motif</sub></td>
    <td><img src="docs/img/catppuccin-mocha_modern.png" alt="Catppuccin Mocha"><br><sub><b>Catppuccin Mocha</b> · Modern islands · forge motif</sub></td>
  </tr>
  <tr>
    <td><img src="docs/img/luna_winxp.png" alt="Luna XP"><br><sub><b>Luna (XP blue)</b> · Luna XP · Bliss wallpaper, GTK app</sub></td>
    <td><img src="docs/img/luna_winxp_menu.png" alt="Luna XP start menu"><br><sub><b>Luna</b> · the Luna start menu</sub></td>
  </tr>
  <tr>
    <td><img src="docs/img/hollow-fog_dread.png" alt="Hollow Fog"><br><sub><b>Hollow Fog</b> · Dread · foggy dead-tree wallpaper, inventory-style launcher</sub></td>
    <td><img src="docs/img/blood-ward_dread.png" alt="Blood Ward"><br><sub><b>Blood Ward</b> · Dread · black &amp; oxblood</sub></td>
  </tr>
  <tr>
    <td><img src="docs/img/noir_glass.png" alt="Noir"><br><sub><b>Noir</b> · Glass islands · black &amp; white, compact launcher</sub></td>
    <td><img src="docs/img/noir-blue_glass.png" alt="Noir Blue"><br><sub><b>Noir Blue</b> · Glass islands · same with a blue accent</sub></td>
  </tr>
  <tr>
    <td><img src="docs/img/catppuccin-mocha_win11.png" alt="Modern 11"><br><sub><b>Catppuccin Mocha</b> · Modern 11 · centered taskbar</sub></td>
    <td><img src="docs/img/tokyo-night_touch.png" alt="Touch"><br><sub><b>Tokyo Night</b> · Touch · big tap targets + on-screen keyboard</sub></td>
  </tr>
  <tr>
    <td><img src="docs/img/metalheart-blood_metalheart.jpg" alt="Metalheart Blood"><br><sub><b>Metalheart Blood</b> · Metalheart · chrome heart, chrome + blood red</sub></td>
    <td><img src="docs/img/metalheart-mono_metalheart.jpg" alt="Metalheart Mono"><br><sub><b>Metalheart Mono</b> · Metalheart · chrome, black &amp; white</sub></td>
  </tr>
  <tr>
    <td><img src="docs/img/metalheart-green_metalheart.jpg" alt="Metalheart Green"><br><sub><b>Metalheart Green</b> · Metalheart · chrome + Type O green</sub></td>
    <td><img src="docs/img/metalheart-blood_metalheart_launcher.jpg" alt="Metalheart launcher"><br><sub><b>Metalheart Blood</b> · the launcher with its chrome title strip</sub></td>
  </tr>
</table>

<sub>Rendered from the real generated configs (bar, colours, fastfetch art, fonts) on a headless stage –
Hyprland's blur, window opacity and animations don't show on these pictures.</sub>

---

## Install (after every reset)

1. Install **Fedora 43 or newer** – any spin works (Workstation, KDE, Sway, Everything netinstall …).
   Log in and open a terminal.
2. Get this repo onto the machine:
   ```sh
   git clone https://github.com/Diesumpfeule/hyprforge.git && cd hyprforge
   ```
3. Run it:
   ```sh
   ./install.sh
   ```

The installer asks for your sudo password once and walks you through
**Apps → Clean-up → Look → Wallpapers (optional) → Summary → Install**. Reboot when it's done and
pick *Hyprland* at the login screen (with hyprforge's login screen it starts by itself).

Fedora doesn't ship Hyprland yet. hyprforge enables the COPR
[nett00n/hyprland](https://copr.fedorainfracloud.org/coprs/nett00n/hyprland/) – a community build of
Hyprland 0.57+, hyprlock, hypridle, hyprpaper, the Hyprland portal and a new enough Waybar. hyprforge
needs **Hyprland 0.57 or newer** (its Lua config); `hyprforge doctor` tells you when yours is older.

### Switching from swayforge

On swayforge, *Settings → About & updates → Switch to Hyprland* (or `swayforge switch-hyprland`) does
everything in one go:

1. installs Hyprland (COPR above) and hyprforge from GitHub;
2. takes your settings, own themes, layouts, notes and app selection along, and translates the
   shortcuts, window rules and autostarts in `~/.config/sway/custom.conf` into
   `~/.config/hypr/custom.lua` (`hyprforge migrate-swayforge` does the same by hand). Your own
   Waybar, Rofi, kitty, Alacritty, GTK and zsh files keep your additions and include hyprforge's
   files instead of swayforge's;
3. makes the login screen start Hyprland;
4. after your **first successful Hyprland login** a terminal opens and removes Sway (sway, SwayFX,
   swaybg, swayidle, swaylock, the Sway portal …) after a dry run that stops if anything else would go
   with it. Your Sway and swayforge configs are packed into one archive in
   `~/.local/share/hyprforge/backups/` first, then swayforge itself is removed.

If Hyprland doesn't come up, nothing is removed: pick *Sway* at the login screen and you're back.

### The fast way from the second time on

**Updating:** *Settings → About & updates* shows the installed version of hyprforge and wolfforge
and whether GitHub has a newer one. *Update from GitHub* pulls both, installs them and applies
your settings again. Your settings, themes and tweaks stay. On the command line:
`hyprforge version` / `hyprforge update`. When everything worked, the update terminal closes by itself
and the settings app restarts in its own window with the new version. If a step fails, the terminal
stays open so you can read why.

**Crashes:** if hyprforge, the installer, wolfforge or one of their helpers crashes, you get a
notification and a report in `~/.local/share/hyprforge/crashes/`. A terminal app keeps its window
open with the error until you press Enter. *About & updates* lists recent reports.

`Super+I → System & files → Export` saves settings, app selection, your themes, ASCII art,
tweaks and the CS2 translator into one file. After the next reset:

```sh
./install.sh --restore ~/hyprforge-backup.tar.gz   # everything back, no questions
./install.sh --yes                                 # just the saved profile, no questions
./install.sh --dry-run                             # only show what would happen
```

Tip: commit your exported backup (or `~/.config/hyprforge/`) to a private repo too.

## What you can install

**Bold** = ticked by default · \* = Flatpak (only when there's no maintained RPM).
Everything is optional except the Hyprland base.

| Group | Apps |
|---|---|
| Desktop | **Hyprland base** (Hyprland, hyprlock, hypridle, hyprpaper, polkit agent, portal – from COPR), **Thunar file manager**, **Image & video viewers**, **Terminal tools**, **cava** |
| Gaming | **Steam**, **GameMode + MangoHud**, **Protontricks**, **ProtonPlus**, **Prism Launcher**, **Heroic Games Launcher**, **Discord**, Vesktop*, Lutris, Bottles, Wine + Winetricks, Gamescope, CoreCtrl, RetroArch, ProtonUp-Qt*, Dolphin, PCSX2*, Ruffle*, Gale (Thunderstore mod manager), Limo* (mod manager for almost any game), OpenRGB |
| Free games | 0 A.D., OpenRA*, Battle for Wesnoth, Warzone 2100, Freeciv, OpenTTD, Mindustry*, Luanti*, Veloren*, Xonotic*, SuperTuxKart, DDraceNetwork, Hedgewars, Endless Sky, Cataclysm: DDA, Shattered Pixel Dungeon*, SuperTux, small classics (Neverball, X-Moto, Pingus, Frozen Bubble) |
| Browser | **Firefox**, Brave, **LibreWolf**, **[wolfforge](https://github.com/Diesumpfeule/wolfforge)** (LibreWolf overhaul), Chromium, Zen Browser* |
| Dev | **Visual Studio Code**, VSCodium, **Python**, **uv**, Thonny, **Compilers & build tools**, **Podman**, **GitHub CLI + tig**, Node.js, Rust, **tmux**, **Distrobox**, opencode (AI coding agent + setup for your home server) |
| IT & Security | **Network tools**, **Wireshark**, **Virtual machines (KVM)**, Tailscale, Remmina, Password audit tools, **KeePassXC**, **Malware & rootkit scanners**, USBGuard, Pentest basics, Kali container, Ghidra*, WireGuard tools |
| OSINT | Metadata & lookup (ExifTool, mat2, whois, dig), pipx, Sherlock, Maigret, Holehe, OSINT pack in the Kali container (SpiderFoot, theHarvester, Recon-ng, Metagoofil, Maltego) |
| VPN & Tor | Proton VPN (official repo), Mullvad VPN (official repo), OpenVPN + WireGuard for NetworkManager, Tor Browser, Tor service + torsocks, Mullvad Browser* |
| Media | OBS Studio, **VLC**, Kdenlive, Audacity, EasyEffects, LibreOffice, ONLYOFFICE*, GIMP, Inkscape, Krita, Blender, Spotify*, Obsidian*, Thunderbird, qBittorrent, **yt-dlp**, Syncthing, **7-Zip + unrar** |
| USB & SD | **balenaEtcher**, **Raspberry Pi Imager**, Fedora Media Writer, **GParted** |
| Maker | FreeCAD, KiCad, PrusaSlicer |
| System | RPM Fusion, codecs, AMD video acceleration, firmware updates, Timeshift, Bluetooth, Flathub |
| Boot & login | themed Plymouth boot screen, tuigreet login |
| Own tools | [CS2 chat translator](https://github.com/Diesumpfeule/cs2translate), voiceforge (voice changer + soundboard – own page *Voice changer* in the app, see `extras/voice`) |

**LibreWolf follows your theme:** with [wolfforge](https://github.com/Diesumpfeule/wolfforge) installed,
every theme change also re-themes LibreWolf (toolbar, tabs, start page, new tab) – hyprforge writes
`~/.local/share/hyprforge/generated/palette.json`, wolfforge picks it up.

Missing something? Add it to `~/.config/hyprforge/catalog.toml` – see
[docs/CUSTOMIZING.md](docs/CUSTOMIZING.md#recipes).

## Packages: Fedora first

1. **Fedora repos** whenever possible
2. **RPM Fusion / COPR / vendor RPM repos** – Steam & Discord (RPM Fusion), ProtonPlus (COPR), Heroic & balenaEtcher (official RPMs from GitHub), Brave / LibreWolf / VS Code / VSCodium (vendor repos)
3. **Flatpak** only when there's no maintained RPM (Spotify, Obsidian, Zen, Prism Launcher, Vesktop, PCSX2, Ruffle, Ghidra …) – marked **[Flatpak]**

hyprforge also switches dnf to **Enter = yes** (`[Y/n]` instead of `[y/N]`). That applies to
`dnf remove` too – read before pressing Enter.

## hyprforge app (graphical settings)

`hyprforge gui`, `Super+Ctrl+I` or *hyprforge app* in the app launcher opens the graphical
settings app. It does everything the terminal app does – the terminal app stays as it is, both
work on the same settings.

- **Look:** themes and layouts as small live desktops (bar, start menu, window frames,
  notification, wallpaper), accent colours, your own theme with a colour editor, a theme from your
  wallpaper, wallpapers (paged thumbnails, videos, animated loops, downloadable collections),
  transparency, corners, gaps and effects with a live preview, bar modules
- **Devices:** displays with an arrangement picture, audio output/input, system sounds,
  Bluetooth, Wi-Fi and VPN, keyboard and mouse
- **Work & play:** terminal and prompt, every shortcut and the autostart, apps (what is installed,
  find and install from Fedora / COPR / RPM Fusion / Flathub), CS2 translator and Steam cache
- **System:** screensavers playing as small animations (watch one full screen with *Preview here*
  or a double-click, or the real terminal one), power and lock, boot and login screens,
  security scans and reports, cleanup and wiping USB sticks, mounting drives, backups and config
  files, updates
- **Find a setting** (`Ctrl+F`) searches every option; **Apply to desktop** (`Ctrl+S`) writes
  everything at once, **Undo changes** goes back. The app itself recolours to the theme you try.

<table>
  <tr>
    <td><img src="docs/img/studio_themes.png" alt="hyprforge app – themes"></td>
    <td><img src="docs/img/studio_display.png" alt="hyprforge app – displays"></td>
  </tr>
  <tr>
    <td><img src="docs/img/studio_saver.png" alt="hyprforge app – screensavers"></td>
    <td><img src="docs/img/studio_network.png" alt="hyprforge app – network"></td>
  </tr>
</table>

Anything that needs your password (installing, scanning, the boot screen …) opens a terminal with
the exact command, like in the terminal app. The app runs as a small local server (127.0.0.1 only,
with a random key) in a GTK window (`python3-gobject` + `webkitgtk6.0`, installed by
`install.sh`); without those it opens in a Chromium-type browser window or your normal browser.

## Themes

| Theme | Style |
|---|---|
| Catppuccin Mocha / Latte, Dracula, Everforest, Gruvbox, Nord, Rosé Pine, Tokyo Night | classics |
| **Clean** | neutral base for building your own |
| **Rust** | black, sage green, rust orange · Classic 98 layout · autumn-leaves wallpaper |
| **Green Night** | deep green, blue, moon-white · Classic 98 layout · moonlit night wallpaper |
| **Type O** | gothic black & deep green · pointed-arch wallpaper |
| **Phosphor** / **Amber** | green / amber CRT · Terminus font · BIOS wallpaper |
| **Luna** / **Luna Olive** / **Luna Silver** | the Windows XP look: blue, olive or silver taskbar, big green Start button, beige windows · Luna XP layout · "Bliss" hill wallpaper |
| **Noir** / **Noir Blue** | pure black and white – no colour at all (Noir) or with a blue accent (Noir Blue), rounded corners · Glass islands layout · inspired by the look of [43PR's dotfiles](https://github.com/43PR/dotfiles) (MIT; colours and the idea only, no code or images taken) |
| **Hollow Fog** / **Blood Ward** | survival-horror mood: fog-grey and rust, or black and oxblood · Dread layout · foggy dead-tree wallpaper with a lone street lamp |
| **Wired** | full-on hacker: black, red, static, network nodes · Wired layout |
| **Metalheart Blood** / **Mono** / **Green** | Y2K "Metalheart" / depthcore chrome (after the 2001 design book): gunmetal and chrome with blood red, pure black & white, or Type O green · Metalheart layout · a riveted chrome heart with cables and clamps in a chrome ring, ball bearings, liquid chrome ribbons, Frutiger-Aero bubbles, HUD rings, radar, scope and a hex dump · chrome-heart ASCII motif |
| **Requiem** | gothic cathedral: black, bone white, crimson, a touch of deep green · Cathedral layout · plain dark wallpaper – drop your own into the wallpaper folder |

Retro themes bring their own style (square corners, retro font, layout). Switch to another theme
and your own values come back. **Make your own:** `Theme → Edit colours → Save as my theme`.

**Wallpapers:** drop images into `~/Pictures/Wallpapers` (*Theme → Open wallpaper folder*, drag
them in, press ↻) and pick one from the list. A localized Pictures folder (e.g. `~/Bilder`) works too.
The theme motifs hyprforge draws itself are saved there as `hyprforge-<theme>.png` – pick, copy or delete them like any other wallpaper.

**Theme from wallpaper:** `Theme → Wallpaper → Theme from wallpaper` (or
`hyprforge theme --from-wallpaper IMAGE`) sets the image as wallpaper and builds a whole theme from
its colours. Background and text take the picture's main hue but stay calm, the accents are its
most striking colours, and every text colour is checked for contrast. Dark or light follows the
picture, or you force one. Your bar, terminal, Rofi, GTK apps and LibreWolf all follow. Each new
picture replaces the last "From wallpaper" theme. To keep one, name it and press *Save as my
theme*, or use `--save "NAME"` on the command line.

## Layouts

| Layout | Look |
|---|---|
| Modern islands | floating rounded islands at the top |
| Solid bar | one continuous bar at the top |
| **Classic 98** | bottom taskbar, Start button, 3D bevelled buttons, sunken tray (GTK apps too) |
| **Luna XP** | bottom taskbar in blue with a big green *start* button, rounded task buttons, light-blue tray with the clock, red power button, XP-style start menu with a blue header, yellow balloon notifications, beige GTK buttons with orange hover rings and blue title bars |
| **Glass islands** | see-through floating islands with a hairline edge, the focused workspace outlined in the accent, compact centred launcher with a rounded search and outlined selection, hairline notifications |
| **Dread** | dark survival-horror: top bar of worn inventory slots, rust rule, blood-red glow on the focused workspace, ☠ power button, centred inventory-style launcher with key hints, grim notifications, flat square GTK |
| **Glass 7** | bottom glass taskbar, round start orb, icon-only task buttons |
| Modern 11 | centred rounded taskbar with start button and icon tasks, widgets on the left |
| Touch | tall bottom bar with big tap targets, on-screen keyboard button, large menus |
| **Wired** | text only, `[brackets]`, no icons, seconds ticking, terminal-style launcher |
| Minimal | only workspaces, clock, tray, power |
| Sidebar | vertical icon bar on the left |
| Cathedral | gothic: stone bar with a crimson double rule, roman-numeral workspaces, ✠ around the clock, framed launcher and notifications |
| **Metalheart** | Y2K chrome: gunmetal strip on a glowing accent rule, chrome plates with a specular band (badge, clock, power key), HUD readouts with tiny spaced-out labels, two-digit workspace keys lit from inside, a hex code ticking over, a launcher with a chrome title strip and status line, notifications with a node footer, chrome GTK buttons |

Any layout works with any theme. `Super+Shift+B` cycles bar layouts, `Super+Shift+T` cycles themes.

**Make your own:** *hyprforge app → Theme & layout maker*. Layout maker: drag modules between
left, centre and right (or into the tray to remove them), put the bar on any edge, pick the look of
any layout above, and set height, floating gap, corners, opacity, spacing, text size, workspace style
(`1 2 3`, `I II III`, `● ○ ○`, `[1]`) and icons/text. Theme maker: every colour with live preview,
drag colours between slots or from the suggestion tray, harmony tools (from accent, tint, dark ↔ light,
warmer/cooler), contrast check for every important pair, export/import as a `.toml` file.
Both have undo/redo (Ctrl+Z / Ctrl+Y). Your layouts live in `~/.config/hyprforge/layouts/`, your
themes in `~/.config/hyprforge/themes/`.
Text on coloured surfaces (start buttons, selections, title bars) picks a readable colour by itself,
so e.g. Luna XP with a white-accent theme stays legible.

**Bar transparency:** *Settings → Layout → Transparency* makes the bar, launcher and notifications of
any layout 10–80 % see-through (bevelled and gradient layouts too; text and borders stay solid), with
Hyprland's blur behind them. “Off – layout default” brings back the original look.

## Transparency, blur & animations

*Settings → Appearance* (app: live sliders):

| Setting | What it does |
|---|---|
| **Window opacity** (active / inactive) | 30–100 %. Default 100 % / 94 %: the window you work in is solid, the others let a bit of wallpaper through. |
| **Blur** + **strength** 1–10 | real background blur behind see-through windows, bar, launcher and notifications |
| **Blur style** | *Kawase* (clean frosted glass), *Acrylic* (Windows-like, a little grain and tint), *Aurora* (more colour, brighter), *Fluid jar* (strong, glassy) |
| **Shadows**, **glow**, **gradient borders**, **spinning border**, **dim inactive** | the window frame of your layout – turn any of it off |
| **Wobble**, **motion blur** | Hyprland 0.57's playful extras, off by default |
| **Animations** | *Auto* (fits the layout), *Calm*, *Classic*, *Aero*, *Terminal*, *Gothic*, *Chrome*, *Playful* or *Off* |
| **Animation speed** | 0.5× – 2× |
| **Tiling** | *Dwindle* (default, splits like a spiral), *Master* (one big window + stack), *Scrolling* (endless row, like niri) |

**Never see-through:** games (Steam games via Proton, Wine, Gamescope, Minecraft …), video players, anything
Hyprland reports as *game* or *video* content, the screensaver, and everything in gaming mode. Games
also get tearing allowed (lower input lag, when *Allow tearing* is on) and keep the screen awake while
fullscreen.

Gaming mode (`Super+Shift+G`) switches all effects off at once – no gaps, borders, rounding, blur,
shadows, transparency or animations – and back on when you toggle it again.

## ASCII art

Classic shaded ASCII art: each motif is drawn from simple shapes, lit from the top left and
turned into characters from a density ramp – dense letters for lit surfaces, dots and commas for
shadows. Banners (installer, settings, boot screen, power menu, start page) use shaded capitals.
Everywhere it appears, dense characters take the accent colour and light ones a darker shade.

```
@@@@@@-  :*@@@@@= @@@@@@+   :+@@@@@* @@@@@@-
@@=...  .@@=   @@ @@= -@@  .@@=    : @@=...
%%%%%%: -%%    =% %%%*%%-  -%%  -*** %%%%%%:
##=     .##=   ## ##=:+##  .##=   ## ##=
**=      :******= **=  +**  :+****** ******+
```

```
      '
                wUvxkr        .
  o#adqmwqQ     hkdYu)     ZqO0mmOcf
0h*ahdpdkkkbOCY QLdxC/-OqbbdmZmmO0OQu{
 jb*ohbdbhhkpqppokQXu(bpmwmmOmwmmOL|!
 QamUZdpmwqqppb#@8Mbx_cZmO0OQ000Xnc|!
 n]! JkkqmkkwpbaW*awx+(mO0ZLXJJX~ ~-!
     cOr?-UqqdULbbkQ{~[Xm0U[!}f/l
      -   )CL}!|X00j+~!{vU}l   i
           1+   )f[~~!   ]!
   *             ]r[l
                                  +
```

Motifs: `forge` · `anvil` · `bat` · `moon` · `rose` · `skull` · `lantern` · `crt` · `terminal` ·
`gamepad` · `cyberdeck` · `wired` · `rosewindow` – or your own `~/.config/hyprforge/ascii/NAME.txt`.
`scripts/make_art.py` regenerates them (needs numpy, scipy, Pillow – only for development).

**Animated:** a glint of light sweeps across the art every few seconds and lone sparks twinkle. You
see it in the settings app, in the installer and in LibreWolf (start page and new tab, via wolfforge).
A new terminal plays a one-second ignite animation before fastfetch draws its logo; any key skips
it. Turn it off under *Theme → Animate the ASCII art*.

The installer opens with a short animation (about 1.5 s): the motif ignites out of sparks, then the
name is forged left to right. Any key skips it; `HYPRFORGE_NO_INTRO=1` turns it off.

## Terminal greeting

Every new terminal can greet you with a real animation next to the fastfetch system info (any key
skips, the last frame stays as the logo): your ASCII motif **spinning in 3D**, the **spinning donut**,
a **tumbling cube**, **fire**, or **your own GIF / video** turned into coloured block art (videos need
ffmpeg; frames are cached). Or the classic ignite-and-move intro. *Settings → Terminal & prompt →
Greeting animation*; try any of them with `hyprforge hello --anim donut`.

## Desktop widgets

*Settings → Desktop widgets*: clocks (dot matrix, digital, analog), music player, system monitor,
**workspace preview** (every workspace with its windows – or a small picture from your last visit –
click to go there), calendar, weather (wttr.in, your city or automatic), network speed with a graph,
free space, battery, sticky note (click to edit), focus timer (25/5, notification at the end) and
Clippy with tips. Each one goes to any corner or edge centre; they sit under your windows.
`Super+O` shows all workspaces big, like an exposé – click one, or press its number.

## Apps, cleanup & drives

- **Settings → Apps → Installed** – everything installed, grouped like the installer, plus
  **Other** for what you installed yourself (dnf or Flatpak). Shows source (Fedora, RPM Fusion,
  COPR, Flatpak, vendor repo) and size; *Uninstall* opens a terminal where dnf/flatpak ask once more.
  The Hyprland base can't be removed from here.
- **Settings → Apps → Find & install** – type a name (`steam`, `fastfetch`, `discord` …) and get
  the exact install command. The sources are asked in the order of the repo hierarchy, and the list
  keeps that order, so take the topmost entry that has what you want:
  1. **Fedora** – your enabled repos (`dnf`), including RPM Fusion/COPR repos you already enabled
  2. **COPR** – community builds, searched online (only projects built for your Fedora version)
  3. **RPM Fusion** – free + nonfree, searched online even if you haven't enabled it yet (the
     command then enables it first)
  4. **Flathub** – searched online

  Only dnf and the COPR/Flathub APIs are used, never an arbitrary web page, and every name that
  comes back is checked before it can reach a shell command. Nothing runs by itself: you see the
  command, *Install in terminal* runs it, and dnf/flatpak ask once more. Already installed apps are
  marked. From a terminal: `hyprforge find fastfetch`.
- **Settings → Cleanup & drives** – frees space with plain, well-known commands, each with its size:
  package cache, unneeded packages, old logs (keeps 2 weeks), crash dumps, trash, thumbnails,
  unused Flatpak runtimes. Plus ncdu and BleachBit if installed (installer → System → Cleanup tools).
- **Drive wiper** – for USB sticks, SD cards and external SSDs. Only USB/SD/FireWire drives (or ones
  the kernel marks removable) are listed – internal drives never show up, even NVMe disks that call
  themselves "hot-pluggable". A second, independent check asks the kernel (`/proc`, `/sys`) which disks
  hold anything mounted, swap, LUKS/LVM/RAID members or an `/etc/fstab` entry; those are refused too,
  and that check runs again before every single step of the wipe.
  - *Quick*: new partition table and empty file system in seconds.
  - *Secure*: zero-fill every byte, or discard/TRIM all blocks on SSDs and SD cards.
  - Then format as exFAT, FAT32, ext4 or leave it empty.

  You type the device name to confirm. The terminal re-checks the drive (size, serial number and
  removability) right before it starts. `hyprforge wipe` does the same from the command line. Note that flash
  wear levelling can keep stray old blocks – for secrets, use encryption from the start.

## Wallpapers

**Settings → Wallpapers** lists every picture in `~/Pictures/Wallpapers` (sub-folders included) with a
filter box and a **real preview** next to it. The preview is drawn by the [kitty](https://sw.kovidgoyal.net/kitty/)
terminal through its graphics protocol (`kitten icat` with Unicode placeholders – no image library of our
own, the picture scrolls and redraws with the rest of the interface). Outside kitty (another terminal, tmux,
SSH) the page still works, it just shows a note instead of the picture. Buttons: *Set as wallpaper*,
*Theme from wallpaper* (colours of the picture → whole theme), *Open folder*.

**Collections you can download** (at the bottom of the same page, or in the installer's optional
*Wallpapers* step – nothing is ticked by default):

| Collection | Size | Licence |
|---|---|---|
| [dharmx/walls](https://github.com/dharmx/walls) – 47 folders (anime, nature, minimal, nord, gruvbox, architecture, …) | about 3 GB of pictures, folders from 2 MB to 535 MB, sizes shown per folder | none stated – the images belong to their authors, fine as a private wallpaper |
| [D3Ext/aesthetic-wallpapers](https://github.com/D3Ext/aesthetic-wallpapers) – one flat folder, 378 pictures | about 610 MB | MIT |

**Both collections are by other people and are not mine.** I did not make, host or curate any of these pictures; all credit goes to the repository owners and the original artists: [github.com/dharmx/walls](https://github.com/dharmx/walls) and [github.com/D3Ext/aesthetic-wallpapers](https://github.com/D3Ext/aesthetic-wallpapers).

hyprforge does **not** ship these pictures. Your computer downloads only the folders you tick from the
original repository (git sparse checkout, no history; the temporary clone is deleted afterwards) into
`~/Pictures/Wallpapers/<collection>/<folder>/`. Videos and GIFs are skipped. The choice is saved in your
profile, so a reset-and-reinstall fetches the same folders again.

```
hyprforge wallpapers list                       what exists, sizes, which folders you already have (*)
hyprforge wallpapers install dharmx/nord aesthetic
```

## VPN

**Settings → Network → VPN** manages VPNs through NetworkManager: import the file your provider gave you
(OpenVPN `.ovpn` or WireGuard `.conf` – files in Downloads and your home folder are found automatically),
then **Connect / Disconnect**, toggle **Auto-connect** or **Delete** (asks twice). Passwords are never stored by
hyprforge: if a VPN needs one, a terminal opens and `nmcli` asks for it. OpenVPN needs the
`NetworkManager-openvpn` package (hyprforge tells you if it's missing); WireGuard works out of the box.
If Tailscale is installed, up/down/status buttons appear as well.

## Doctor

*Settings → Doctor* or `hyprforge doctor`: one look at everything hyprforge needs – the desktop's
programs, sound and portal services, your settings file, whether the generated configs match your
settings (and whether Hyprland accepts them – `hyprctl configerrors`), the Hyprland and Waybar versions,
fonts, free disk space, hyprforge's background helpers, your
last backup. Problems come first, each with the command or the place in Settings that fixes it.
`hyprforge doctor --fix` (or the *Fix* buttons) runs the safe repairs: write the configs again, reload
Hyprland, restart the portals. `--all` also lists what is fine, `--online` looks for a newer version.

## Automatic backup

*Settings → System & files → Automatic backup* (off by default): at login, when the last backup is
old enough (daily … monthly), hyprforge writes a small archive of your settings, themes, layouts,
app selection and tool configs into a folder you choose and keeps only the newest few.
`hyprforge backup` makes one right now. After a reset: `./install.sh --restore FILE`.

## Undo for Apply

Every Apply keeps a copy of your settings, plus your own theme and layout if one is in use (the last 15).
*System & files → Undo Apply* (app and terminal settings) or `hyprforge undo` goes back to the version
before; the list (`hyprforge history`) shows what changed each time, e.g. `theme.name: nord → rust`, and
can go back to any of them. Going back applies that version again, so every generated file is exactly
as it was. Your own files (custom.lua, style.css …) are never changed by Apply anyway.

## Cyberdeck mode

For small screens and small computers like a Raspberry Pi – **off by default**. *Settings → Cyberdeck mode*:
*Compact* (slim bar, smaller text, tiny gaps, only the important bar modules, battery on), *Low power*
(no blur, shadows, animations or desktop widgets), *Touch screen* (Touch layout) and one *scale* for every
screen. It works on a copy of your settings: switching it off brings everything back exactly as before.

## Microphone level that stays

*Settings → Audio → Keep microphone volume* (on by default): the level you set in hyprforge – the app,
the terminal settings or scrolling on the bar's microphone – is remembered per microphone and set again
at every login. Apps with automatic gain control (Discord/Vesktop, browsers) that turn it down get
undone right away. `hyprforge mic` shows the state; `hyprforge mic set 80` sets and keeps a level.

## Clipboard history

`Super+V` opens everything you copied – type to search, Enter copies it back, `Alt+P` pins, `Alt+D`
deletes. The hyprforge app has a page with picture previews. It forgets on its own: keep at most
25–1000 entries, forget after 15 minutes … 30 days (pinned entries stay). Passwords copied from a
password manager (KeePassXC, Bitwarden …) are never stored, and *Pause* stops recording. Everything
stays in one file only you can read (`~/.local/share/hyprforge/clipboard.db`).

## Privacy guard

*Settings → Privacy guard* (or `hyprforge privacy`) shows which app may use the camera, microphone,
screen, location, network and your files – and who uses camera, microphone, screen sharing and the
internet right now. Flatpak apps list their exact permissions (risky ones first) and you can take
single permissions away (`flatpak override`, “Reset” brings them back). Apps installed with dnf have
no sandbox – they can do everything you can – so they are listed as such.

## Mount drives

**Steam downloads GBs before CS2?** That is Steam's *shader pre-caching*, not a lost cache: Valve
republishes the game's pre-cache as one big file (CS2: ~7 GB, no delta), so Steam fetches it again
whenever it changed. The optional add-on **steamtune** (installer → *Own tools*, off by default) explains
it for your system and helps – in **Settings → Games** (limit and move fields per drive) or on the command line (`hyprforge steam` / `steamtune`):

- `steamtune` – what Steam downloaded and when, shader cache size per drive
- `steamtune limit 1 30G` – cap the cache on library 1 (Steam has no limit of its own); `steamtune prune`
  drops the cache of the longest-unplayed games until it fits – also done at every login
- `steamtune move 1 /mnt/games/sc` – keep that library's cache on another drive (`... back` undoes it)
- `steamtune window 03-06` – Steam auto-updates only at night

Everything that changes files needs Steam closed; `config.vdf` is backed up first. You can also switch
*Properties → Shader Pre-Caching* off per game in Steam. Dropped caches are fetched again if pre-caching is on.

*Settings → Mount drives* (or `hyprforge mount`): pick a partition, internal or external. Give it
a name, press *Mount permanently*, and it shows up at `/mnt/NAME` and in Thunar's sidebar, now and
after every reboot. hyprforge adds a line to `/etc/fstab` using the partition's UUID:

- Every entry gets `nofail` and a 5-second timeout, so a missing drive never blocks booting.
- NTFS, exFAT and FAT drives belong to you. A fresh empty Linux drive gets handed to you too.
- `/etc/fstab` is backed up first and checked with `findmnt --verify`. If the check finds a new
  error, the backup goes straight back.
- *Remove* unmounts the drive and deletes only hyprforge's line. The data on the drive stays.
- System partitions (`/`, `/boot`, EFI, swap) never show up.

```
hyprforge mount                     list: mounted by hyprforge / can be added
hyprforge mount add nvme1n1p2 games
hyprforge mount remove games
```

## Security

*Settings → Security* (or the command line) runs free scanners from the Fedora repos:

| Tool | What it does |
|---|---|
| **ClamAV** | malware scan of Downloads, your home folder, a USB drive or any path – found files go to a quarantine folder (never deleted), signatures update automatically |
| **rkhunter + chkrootkit** | look for rootkits and backdoors |
| **Lynis** | security audit with a hardening score and tips |
| **USBGuard** (optional) | blocks USB devices you haven't allowed – everything plugged in at install time is allowed |
| Overviews | connected USB devices, drives, ports open to the network, autostart entries and cron jobs |

Every run leaves a report (`~/.local/share/hyprforge/security/`). Optional **weekly scan** in the
background with a notification. Linux malware is rare – ClamAV mainly catches Windows malware in
downloads and on USB sticks, so you don't pass it on. Rootkit checkers sometimes raise false alarms:
read the report before acting.

## Keys

| Key | Action |
|---|---|
| `Super+Enter` | terminal |
| `Super+R` | app launcher + run (Rofi combi) |
| `Super+W` / `Super+D` | browser / file manager |
| `Super+Q` | close window |
| `Super+Shift+F` | real fullscreen (games, video – hides the bar) |
| `Super+H J K L` or arrows / `+Shift` | move focus / move window |
| `Super+1…0` / `+Shift` | workspace / move window to workspace |
| `Super+A` | maximize (the bar stays) |
| `Super+Space` | focus between tiled and floating windows |
| `Super+Tab` | previous workspace |
| `Super+Ctrl+←/→` / `+Shift` | focus the next monitor / move the workspace there |
| `Super+O` | all workspaces big (overview) |
| `Super+Shift+X` | lock (hyprlock) |
| `Super+N` / `Super+Shift+N` | dismiss notifications / do not disturb |
| `Super+Shift+C` / `Super+Shift+E` | reload Hyprland / exit (asks first) |
| `Super+drag` / `Super+right-drag` | move / resize a window with the mouse |
| three-finger swipe | next / previous workspace (touchpad) |
| `Super+I` / `Super+Ctrl+I` | hyprforge settings (terminal) / hyprforge app (graphical) |
| `Super+F1` | show all shortcuts |
| `Ctrl+Shift+Esc` | task manager (btop) – also a bar button |
| `Super+Shift+G` | gaming mode on/off – also a bar button |
| `Super+Shift+A` / `Super+Shift+I` | audio / network settings |
| `Super+Escape` | power menu (also the bar's ⏻ button) – acts at once, no second question |
| `Super+V` | clipboard history |
| `Super+Shift+S` | screenshot area and edit · `Print` = area to clipboard |
| `Super+Shift+T` / `Super+Shift+B` | next theme / next bar layout |
| `Super+Ctrl+T` | CS2 write-back box (when cs2translate is installed) |

**Tiling only (default):** every window tiles – dialogs too; use workspaces instead of floating or
tabbed windows. Preselect splits, resize mode, floating, pinning, tab groups and the scratchpad
(a Hyprland *special workspace*) are still in *Settings → Apps & shortcuts* without a key – give them
one if you want them, or switch *Appearance → Tiling only* off.

**Your own Hyprland config:** `~/.config/hypr/custom.lua` is yours and loads last, so it wins over
everything hyprforge generates. It's plain Hyprland Lua – e.g.
`hl.bind("SUPER + F9", hl.dsp.exec_cmd("pavucontrol"))` or
`hl.window_rule({ match = { class = "^steam$" }, workspace = "5 silent" })`.
Reload with `Super+Shift+C`; mistakes show up in `hyprctl configerrors` and in the Doctor.

**Bar:** click speaker/Bluetooth/network → matching settings page; right-click = mute/advanced;
scroll = volume. Volume and brightness keys show a themed on-screen display.

**Gaming mode:** no gaps or borders, notifications muted, no auto-lock, power profile
"performance". Toggle again to restore everything.

## Boot & login screens

- **Boot screen (Plymouth):** BIOS/POST, ASCII art, Wired, Classic PC or Minimal – in your theme
  colours, font and ASCII art. `Settings → Boot & login → Install boot screen` (rebuilds the
  initramfs, about a minute). Re-run after changing the theme if you want them to match.
- **Login (tuigreet):** keyboard-only text login with your ASCII art, replaces SDDM.
  Emergency: `Ctrl+Alt+F3`, log in, run `bash ~/.local/share/hyprforge/generated/boot/restore-sddm.sh`.

## Command line

```
hyprforge                     settings app   (--page audio|network|layout|boot|…)
hyprforge install             installer      (--yes, --dry-run, --profile FILE)
hyprforge apply               regenerate configs + reload
hyprforge theme NAME          switch theme   (--list, --next)
hyprforge layout NAME         switch layout  (--list, --next)
hyprforge boot / login        install boot screen / login screen
hyprforge gamemode            toggle gaming mode
hyprforge hello               animated greeting next to fastfetch (--anim spin|donut|cube|fire|video)
hyprforge doctor              check everything hyprforge needs (--fix, --all, --online)
hyprforge backup              settings backup now (backup list shows them)
hyprforge notifications       notifications you missed (Super+Ctrl+N)
hyprforge undo                back to the version before the last apply (history: list | restore N)
hyprforge clip                clipboard history (list, clear, pause, resume)
hyprforge privacy             who may use camera, mic, network, files (revoke APP PERMISSION)
hyprforge widgets overview    every workspace big (Super+O)
hyprforge screenshare         check screen sharing (--report writes one file to send)
hyprforge discordshare        Discord screen sharing: pass/fail check (`fix` sets everything up)
hyprforge version / update    installed versions · update both from GitHub
hyprforge scan [TARGET]       malware scan: downloads | home | drives | PATH
hyprforge audit rootkit|system  rkhunter + chkrootkit / Lynis
hyprforge steam [...]         Steam shader-cache helper (optional add-on steamtune)
hyprforge find TERM            find an app: Fedora → COPR → RPM Fusion → Flathub
hyprforge wallpapers [list|install …]  wallpaper collections
hyprforge wipe [DEVICE]       wipe + format a USB stick / SD card / external SSD (no DEVICE = list)
hyprforge import-sway FILE    translate a Sway config's shortcuts, rules and autostarts into custom.lua
hyprforge migrate-swayforge   take swayforge's settings, themes, layouts and shortcuts along
hyprforge exit                leave Hyprland (asks first; --yes doesn't)
hyprforge export [FILE]       back up;  hyprforge restore FILE
```

Install log: `~/.local/share/hyprforge/install.log`

## Repository layout

```
install.sh                 entry point after a reset
docs/CUSTOMIZING.md        how to change things (start here)
extras/cs2/                CS2 chat translator + watcher (auto-starts with CS2)
extras/opencode/           opencode installer + home-server (Ollama) setup script
hyprforge/
  data/catalog.toml        everything the installer can install
  data/themes/*.toml       colour themes
  templates/*.j2           config templates (waybar, rofi, kitty, hyprlock, …)
  hyprconf.py              writes ~/.config/hypr/hyprland.lua (look, motion, rules, keys, autostart)
  compositor.py            talks to Hyprland (IPC socket, events, dispatchers)
  importer.py / migrate.py Sway config → Lua · coming from swayforge
  render.py                turns settings + theme + layout into config files
  layouts.py               bar/UI layouts
  ascii.py                 shaded banner font + ASCII motifs (data/art/)
  apps.py / cleanup.py     installed-apps overview, cleanup, drive wiper
  finder.py                app search across Fedora, COPR, RPM Fusion, Flathub
  kittyimg.py / wallpacks.py  kitty image preview · downloadable wallpaper collections (data/wallpapers.toml)
  boot.py                  Plymouth boot screens + tuigreet login
  tui/                     the installer and settings apps (Textual)
scripts/make_art.py        regenerates the ASCII art (dev only)
scripts/make_banner.py     regenerates docs/img/banner.svg
scripts/make_screenshots.py renders README screenshots on a headless stage (throw-away HOME)
scripts/hypr_api.py        reads Hyprland's sources → tests/data/hyprland-api.json (every option,
                           rule, dispatcher; the tests check each generated hyprland.lua against it)
```

## Discord & screen sharing

hyprforge writes a Discord theme (`hyprforge.theme.css`, colours, font and corner radius of your current theme) into the
theme folder of every Vesktop / Vencord / BetterDiscord it finds (the client must have been started once), and switches it
on in Vesktop/Vencord by itself (BetterDiscord: enable it once under *Settings → Themes*). It follows every theme change
(Vesktop reloads it live) and the layout too: bevelled buttons and title-bar headers for Classic 98 / Luna XP, a mono
terminal look for Wired, worn slots for Dread, double rules for Cathedral, hairline glass for Glass, lit accent edges for
Metalheart.
Vesktop is in the app catalog (Apps page). Plain Discord from the official package cannot load themes.

Screen sharing works out of the box: hyprforge routes the screen-cast portal to
`xdg-desktop-portal-hyprland` (`~/.config/xdg-desktop-portal/hyprland-portals.conf`) and gives Flatpak
Vesktop/Discord access to PipeWire. After the first apply, quit and restart the client once.

Hyprland's portal brings its own picker (screen, window or region) and can remember your choice
(`~/.config/hypr/xdph.conf`, 60 fps). hyprforge also starts Flatpak Vesktop/Discord on Wayland. Still nothing happens when you press
*Share screen*? Run `hyprforge screenshare` (or *System & files → Check screen sharing* in the
app): it checks every piece, restarts the portals and tells you what is missing.
`hyprforge screenshare --report` writes `~/hyprforge-screenshare-report.txt` (versions, portal logs,
config files – no passwords) when you need help finding the cause.

### Discord: the screen picker is empty or black

Discord is an Electron app. Started under XWayland it can only capture other XWayland windows, never
your Hyprland screen. It has to run **natively on Wayland with Chromium's PipeWire capturer**, and behind
it PipeWire, `xdg-desktop-portal` and `xdg-desktop-portal-hyprland` have to be running.
*Settings → Doctor → Fix Discord screenshare* (or `hyprforge discordshare fix`) sets that up:

1. installs `pipewire`, `wireplumber`, `xdg-desktop-portal`, `xdg-desktop-portal-hyprland` and
   `xdg-desktop-portal-gtk` – only the missing ones, asks for the sudo password then;
2. routes screen sharing to Hyprland's portal (`~/.config/xdg-desktop-portal/hyprland-portals.conf`)
   and writes the picker settings (`~/.config/hypr/xdph.conf`);
3. checks that the session has `XDG_CURRENT_DESKTOP=Hyprland` and `WAYLAND_DISPLAY` (Hyprland hands
   them to systemd and D-Bus itself; a running session is updated if they're missing);
4. finds Discord and Vesktop (RPM, Flatpak or a downloaded binary) and puts a launcher in
   `~/.local/share/applications` that starts them with
   `--enable-features=UseOzonePlatform,WebRTCPipeWireCapturer --ozone-platform=wayland`;
   Flatpak installs also get `flatpak override --user` (Wayland socket, PipeWire);
5. enables and restarts the PipeWire and portal user services.

Running it again changes nothing that is already right; every file it replaces is backed up to
`~/.local/share/hyprforge/backups/` first. Nothing outside your home folder is touched apart from the
packages. *Check* (or `hyprforge discordshare`) lists every item with PASS / FAIL. Afterwards quit
Discord completely (also from the tray) and start it from the app menu – started from a terminal it
doesn't get the flags. To undo, delete the launcher files from `~/.local/share/applications`.

**Why not xwaylandvideobridge?** It is built for KDE Plasma and is no longer maintained. Running Discord natively on Wayland solves the problem at the source instead.

## Screensavers

*Settings → Power & lock → Screensaver when it locks.* Instead of a plain lock, an animated full-screen scene starts after
“Lock after (minutes)”: **Matrix rain** (built in, in your theme colours), **cmatrix** (the real program, install it on the Apps
page), Starfield, Pipes, Fire, Game of Life, a bouncing logo or a big clock. The first key press or mouse move locks the screen
(hyprlock) and closes the scene, so the desktop is never visible in between. “Preview screensaver” shows it in a window,
`hyprforge screensaver list` / `hyprforge screensaver preview NAME` do the same from a terminal. Set “Screen off after” higher
than “Lock after”, otherwise the screen goes dark before you see anything. Not active in gaming mode.

## Animated wallpapers

Videos and GIFs (`.mp4 .webm .mkv .mov .gif`) in your Wallpapers folder show up in the *Wallpapers* page with a ▶ and work like any
picture (preview = first frame). They play through **mpvpaper** (Apps page → *Animated wallpapers*, built from source into `~/.local`).
*Make live wallpaper: Aurora / Tide* renders a small seamless loop (800×450, 12 fps, a few hundred KB) in your theme colours.

Made to be light: hardware video decoding, no audio, no cache, and a small guard process that **pauses** the video whenever a fullscreen
window covers it, in gaming mode, while the screen is locked or the screensaver runs, and (optionally) on battery. Settings →
Appearance → *Animated wallpaper* has the switches and an optional frame-rate limit (a limit turns hardware decoding off, so leave it
at “as the video is” unless you want it). Pictures stop the player again, so nothing runs when you use a normal wallpaper.

## CS2 chat translator

Bundled in `extras/cs2/`. The installer item *Own tools → CS2 chat translator* sets it up: a
watcher started by Hyprland runs the overlay while CS2 runs, coloured in your theme. Once per reset:
Steam launch option `-condebug`, CS2 display mode *Fullscreen windowed*. Positioning, test run,
options and log: *Settings → Games*. Write back (type in your language, sent translated to the
chat): launch option `-netconport 2121`, then `Super+Ctrl+T`. Details: [extras/cs2/README.md](extras/cs2/README.md).

## Gaming tips

- Steam launch option for performance + FPS overlay: `gamemoderun mangohud %command%`
  (for CS2 add `-condebug` for the chat translator)
  (MangoHud on/off: right Shift+F12).
- Install Proton-GE via **ProtonPlus**, then pick it per game in Steam.
- Turn on FreeSync under Displays; "Allow tearing in games" lowers input lag.

## Tests

```bash
python3 -m unittest discover -s tests
```

Everything runs in a throw-away HOME – no root, no Hyprland needed. Every generated `hyprland.lua`
(26 themes × 14 layouts, every motion preset, blur style and tiling layout) is run through a stand-in
for Hyprland's `hl` API built from the Hyprland 0.57 sources: unknown options, wrong value types,
unknown rule effects, dispatchers, animation leaves or events fail the test. It needs Lua 5.4
(`lua5.4`, or Fedora's `lua` package); without it that check is skipped. The audit report is in [docs/AUDIT.md](docs/AUDIT.md).

## Credits

The bundled colour themes are based on these palettes – all credit for the colours goes to
their authors: [Catppuccin](https://github.com/catppuccin/catppuccin),
[Dracula](https://draculatheme.com), [Everforest](https://github.com/sainnhe/everforest),
[Gruvbox](https://github.com/morhetz/gruvbox), [Nord](https://www.nordtheme.com),
[Rosé Pine](https://rosepinetheme.com) and
[Tokyo Night](https://github.com/enkia/tokyo-night-vscode-theme).
The retro themes (Type O, Rust, Green Night, Phosphor, Amber, Wired, Clean) and all ASCII art
are original to this project; "Type O" and "Rust" are fan-made tributes and not affiliated with
anyone.

Built on great free software: [Hyprland](https://hypr.land) and its tools (hyprlock, hypridle,
hyprpaper, xdg-desktop-portal-hyprland), the [nett00n/hyprland](https://copr.fedorainfracloud.org/coprs/nett00n/hyprland/)
COPR, [Waybar](https://github.com/Alexays/Waybar),
[Rofi](https://github.com/davatorium/rofi), [Spaceship](https://spaceship-prompt.sh),
[Nerd Fonts](https://www.nerdfonts.com), [Textual](https://textual.textualize.io) and Fedora.
- Wallpaper collections (optional download, **not mine**, not part of this repository): [dharmx/walls](https://github.com/dharmx/walls) and [D3Ext/aesthetic-wallpapers](https://github.com/D3Ext/aesthetic-wallpapers) – all pictures belong to their respective authors.

## Disclaimer

**This is a proof of concept** – not finished, not polished and not tested on every setup.
The code was written by **Claude**, an AI model by Anthropic, following my ideas and
instructions. It is provided **as is, without any warranty**, and I take **no responsibility**
for anything it does to your system, your data or your accounts. Read the scripts before you
run them – use at your own risk.

## Contributions

This is a personal project: pull requests and outside code are not accepted. Feel free to fork it.

## License

MIT – see [LICENSE](LICENSE).
