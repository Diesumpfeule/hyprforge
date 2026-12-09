# Customizing hyprforge – "how do I change X again?"

## The one rule

hyprforge **generates** config files from `~/.config/hyprforge/settings.toml` + the theme +
the layout. Next to every generated file there is a file that **belongs to you** and is loaded
last – put your changes there and they always win.

| What | Your file | Generated file (don't edit) |
|---|---|---|
| Hyprland (keys, rules, look, input …) | `~/.config/hypr/custom.lua` | `~/.config/hypr/hyprland.lua` |
| Waybar modules / clicks | `~/.config/waybar/config.jsonc` | `~/.config/waybar/hyprforge.jsonc` |
| Waybar look | `~/.config/waybar/style.css` | `~/.config/waybar/hyprforge.css` |
| Rofi | `~/.config/rofi/config.rasi` | `~/.config/rofi/themes/hyprforge.rasi` |
| kitty | `~/.config/kitty/kitty.conf` | `~/.config/kitty/hyprforge.conf` |
| Alacritty | `~/.config/alacritty/alacritty.toml` | `~/.config/alacritty/hyprforge.toml` |
| zsh | `~/.zshrc` | `~/.local/share/hyprforge/generated/zshrc.zsh` |
| Spaceship prompt | `~/.spaceshiprc.zsh` | `~/.local/share/hyprforge/generated/spaceship.zsh` |
| GTK apps | `~/.config/gtk-3.0/gtk.css`, `gtk-4.0/gtk.css` | `…/hyprforge.css` next to them |

Every other generated file (fastfetch, mako, hyprlock, hypridle, hyprpaper, fonts, btop, MangoHud, cava) contains the
line **`hyprforge generated`**. Delete that line and the file is yours – hyprforge never touches it
again. In the settings app, the **✎** button next to each option opens the right file, and
`System & files` lists all of them.

After editing: press `Ctrl+S` in the settings app or run `hyprforge apply`.

## Recipes

**Add a shortcut** → `~/.config/hypr/custom.lua` (plain Hyprland Lua, loaded last)
```lua
hl.bind("SUPER + P", hl.dsp.exec_cmd("keepassxc"))
hl.bind("SUPER + SHIFT + P", function() hl.exec_cmd("notify-send hi") end)   -- any Lua works
```
Modifiers are upper case (`SUPER`, `SHIFT`, `CTRL`, `ALT`), joined with ` + `.

**Change an existing shortcut** → settings app → *Apps & shortcuts* (or `[keys]` in settings.toml).

**Always open an app on a workspace / floating** → `custom.lua`
```lua
hl.window_rule({ name = "steam-ws", match = { class = "^steam$" }, workspace = "9 silent" })
hl.window_rule({ name = "mpv-float", match = { class = "^mpv$" }, float = true, size = "1280 720", center = true })
```
`hyprctl clients` shows the class and title of every open window. Tiling only is the default
(*Appearance → Tiling only*); `custom.lua` loads after it, so a single `float = true` there still
works for that one app. Regexes are RE2 – no look-ahead; use `"negative:…"` to match everything else.

**More see-through for one app** → `custom.lua`
```lua
hl.window_rule({ name = "kitty-glass", match = { class = "^kitty$" }, opacity = "0.85 0.75" })
```

**Change any Hyprland option** → `custom.lua` (wins over the generated values)
```lua
hl.config({ decoration = { rounding = 14, blur = { size = 8, passes = 3 } } })
hl.animation({ leaf = "windowsIn", enabled = true, speed = 4, bezier = "overshoot", style = "popin 80%" })
```

**Autostart something** → settings app → *Apps & shortcuts → Autostart*, one command per line.

**Different clock in the bar** → `~/.config/waybar/config.jsonc`
```jsonc
{
  "include": ["~/.config/waybar/hyprforge.jsonc"],
  "clock": { "format": "{:%H:%M:%S}", "interval": 1 }
}
```

**Change a bar colour** → `~/.config/waybar/style.css` (below the `@import` line)
```css
#clock { color: #ff8800; }
```

**Your own colour theme** → settings app → *Theme → Edit colours → Save as my theme*.
It's stored as `~/.config/hyprforge/themes/<name>.toml`. You can also copy any file from
`hyprforge/data/themes/` there and edit it. A theme can carry a style:
```toml
[style]
radius = 0             # square corners
layout = "win98"       # modern | glass | solid | win98 | winxp | dread | win7 | wired | minimal | sidebar
font = "Terminess Nerd Font"
font_size = 13
wallpaper = "crt"      # gradient | plain | crt | gothic | rust | night | wired
ascii = "skull"        # any ASCII art name
boot = "bios"          # bios | ascii | wired | classic | minimal
```

**Your own ASCII art** → put `name.txt` (max ~40 columns) into `~/.config/hyprforge/ascii/`.
Pick it under *Theme → ASCII art*. It shows up in fastfetch, the login and the boot screen.

**A different font everywhere** → *Appearance → Font*. Use a Nerd Font so the bar icons work
(`JetBrainsMono Nerd Font`, `Terminess Nerd Font` are installed). More Nerd Fonts:
download from nerdfonts.com into `~/.local/share/fonts/` and run `fc-cache -f`.

**Window borders, transparency, blur, animations** → *Appearance*: border width (0 = none),
gradient/glow/spinning border, window opacity, blur strength and style, motion preset and speed,
tiling layout (dwindle / master / scrolling).

**Wallpaper** → *Theme → Wallpaper*: theme motif, solid colour or any image from
`~/Pictures/Wallpapers` (the drawn theme motifs end up there as `hyprforge-<theme>.png`).

**Monitors** → *Displays* (inside Hyprland). Settings are stored per monitor model
(`desc:Make Model Serial` in hyprland.lua), so they survive plugging into another port.

**Boot screen / login** → *Boot & login*. Boot screen changes need *Install boot screen* again
(rebuilds initramfs). Back to the graphical login: *Back to SDDM*.

**Add an app to the installer** → create `~/.config/hyprforge/catalog.toml`:
```toml
[[group]]
id = "mine"
label = "My stuff"

  [[group.items]]
  id = "obs"
  label = "OBS"
  desc = "Streaming"
  default = true
  dnf = ["obs-studio"]
```

**CS2 chat translator** → options (font size, transparency, `--ohne-original` …) in
`~/.config/hyprforge/cs2.args`; your own overlay colours: `"theme_locked": true` in
`~/.config/cs2translate.json`; the program itself: `extras/cs2/cs2translate.py`,
then run the installer item again. Settings → *Apps & shortcuts* has position/test/log buttons.

**Feed in an old Sway config** → `hyprforge import-sway ~/old-config` – keys, window rules,
workspace assignments and autostarts are translated to Lua and land in `custom.lua` (a backup of the
old one is kept); the look stays with the theme. Lines it can't translate are added as comments.
Coming from swayforge: `hyprforge migrate-swayforge` takes settings, themes and layouts along too.

## Where things live

| Path | What |
|---|---|
| `~/.config/hyprforge/settings.toml` | all settings (safe to edit by hand) |
| `~/.config/hyprforge/profile.toml` | your app selection for `./install.sh --yes` |
| `~/.config/hyprforge/themes/` | your themes |
| `~/.config/hyprforge/ascii/` | your ASCII art |
| `~/.local/share/hyprforge/app/` | the installed copy of hyprforge |
| `~/.local/share/hyprforge/generated/` | generated helper files, boot/login scripts |
| `~/.local/share/hyprforge/backups/` | automatic backups of files hyprforge replaced |
| `~/.local/share/hyprforge/install.log` | install log |

## Updating hyprforge itself

`git pull` in your clone, then `./install.sh` again (or just copy the `hyprforge/` folder to
`~/.local/share/hyprforge/app/` and run `hyprforge apply`).

## Something broke?

- **Hyprland shows a red error bar** → `hyprctl configerrors` lists file and line. hyprforge checks
  its own `hyprland.lua` before writing it (`Hyprland --verify-config` inside a session) and refuses
  broken ones, so the line is usually in your `custom.lua`. *Doctor* shows the same.
- **Hyprland doesn't start at all** → `Ctrl+Alt+F3`, log in, rename `~/.config/hypr/custom.lua`,
  run `hyprforge apply`, `sudo systemctl restart greetd`.
- **Restore an old file** → *System & files → Automatic backups → Restore selected*.
- **Login screen won't start** → `Ctrl+Alt+F3`, log in,
  `bash ~/.local/share/hyprforge/generated/boot/restore-sddm.sh`, reboot.
- **Boot screen looks wrong** → `sudo plymouth-set-default-theme -R bgrt` restores Fedora's.
