# hyprforge – audit report

> Sections 1–7 are the audit of **swayforge** (2026-10-29), the Sway version hyprforge was ported
> from – the code they talk about is the same apart from the compositor parts. Section 8 covers the
> port to Hyprland (2026-12-09).

Proof of concept, written by Claude, no warranty. This report covers what was checked, what was
fixed, what was **actually** tested and what could not be tested in the audit environment.

## 1. Executive summary

swayforge rendered Sway/Waybar/Rofi/Mako/GTK/Vesktop configs from Jinja templates, plus three
front-ends (CLI, Textual TUI, local web-view "hyprforge app") and a few system helpers (mounts,
updates, backups, screen saver, desktop widgets). The rendering core is solid: all 300+ theme ×
layout combinations render balanced CSS, valid JSON and a complete sway config.

The real risks were in the edges around your data: a typo in `settings.toml` locked every app out,
a wrongly typed hand-edited value crashed config generation, configs and settings were written
non-atomically, and the installer deleted the installed app before copying the new one. These are
fixed and covered by tests. A unit-test suite (now 49 tests) and a CI workflow were added.

## 2. Confirmed bugs fixed

| # | Severity | Where | Bug (reproduced before the fix) | Fix | Regression test |
|---|---|---|---|---|---|
| 1 | High | `settings.py` `load()` | A syntax error in `settings.toml` raised `SystemExit` – Settings, the app, `apply` and the bar scripts all refused to start, so you could not repair it from inside hyprforge. | Broken file is copied once to `settings.toml.broken-DATE`, defaults are used, a message goes to stderr / `LOAD_ERRORS`. | `test_settings.test_broken_file_does_not_lock_you_out` |
| 2 | High | `settings.py` `_merge()` | A hand-edited value of the wrong type (`radius = "round"`) crashed `render_all` with `TypeError: unsupported operand type(s) for -: 'str' and 'int'`. A plain value replacing a whole section did the same. | `_fits()` coerces numbers given as strings and falls back to the default otherwise; sections can't be replaced by scalars. | `test_settings.test_wrong_types_fall_back` |
| 3 | Medium (data loss) | `settings.py` `save()`, `render.py` `Writer` | Settings and every generated config were written in place – a crash, power loss or full disk mid-write left a truncated file. | New `fsutil.atomic_write` (temp file in same dir, fsync, keep mode, `os.replace`). | `test_settings.test_save_is_atomic_and_round_trips`, `test_safety.Atomic` |
| 4 | Medium (broken install) | `install.sh` | `rm -rf $APP/hyprforge` ran before the copy – an interrupted or failed copy left no working hyprforge. | Copy to `hyprforge.new`, `compileall` check, then swap. | `test_safety.Install` (syntax only, see §5) |

| 5 | High (data loss) | `cleanup.py` `wipeable_drives()` | A drive counted as "external" when lsblk only reported `HOTPLUG=1` – many laptops report their **internal NVMe** that way, so a second internal disk (e.g. a Windows drive) without mounted partitions could be offered for wiping. | External = USB/SD/FireWire transport or kernel `removable`; hot-plug alone no longer counts. Plus an independent kernel check (`system_disks()`: `/proc/self/mounts`, `/proc/swaps`, `/etc/fstab`, `/sys` partitions and dm/md slaves) that refuses any disk in use and runs again before every wipe step; the drive's serial number must match too. | `tests/test_disks.py` (fake `/sys`, `/proc`, `/dev`) |

Fixed earlier in the same work session (already pushed, listed for completeness):
updater blocked by edited files → stash + backup branch (`ce96078`, covered by
`test_safety.Updater`); Thunar "Open terminal here" / "could not find fallback terminal emulator"
(exo helper with `X-XFCE-Binaries` + `xdg-terminal-exec` shim); Vesktop screen sharing portal config.

## 3. Checked and found OK

- **Backup import** (`tools.import_`): members are filtered (no absolute paths, no `..`, no links)
  and extracted with `filter="data"` – a hostile archive stays inside HOME (`test_hostile_archive_stays_inside_home`).
- **Shell use**: no `shell=True` with user input; the `mounts.py` f-string commands only contain
  `shlex.quote`d values.
- **App server**: listens on 127.0.0.1 only, random token per start, every `/api/` call needs it,
  `/static/` cannot escape its folder, values are validated against the field list (`test_app.AppServer`).

## 4. Remaining known issues / limits

- **Not testable here** (no display, no GTK, no Sway, no root): the GTK desktop widgets, the native
  app window (GTK4 + WebKit), Thunar integration, real screen sharing, mounts and wiping. They were
  only syntax- and import-checked.
- **Textual TUI**: the TUI smoke test (`tests/test_tui.py`) runs only where Textual is installed –
  in CI, not in the audit container (pip was blocked there).
- **HOME with spaces**: the sway config calls `~/.local/bin/hyprforge` unquoted in `exec` lines.
  Fedora never creates such a HOME, so this is documented rather than changed.
- **Thumbnail cache** (`~/.cache/hyprforge`) is never pruned; grows with the number of wallpapers.
- No dry-run flag for `apply`/`mount`; destructive actions (wipe, reset) do ask for confirmation.

## 5. Tests executed (actual results)

Run in the audit container (Python 3.13, no Textual, no GTK):

```
python3 -m unittest discover -s tests      → Ran 25 tests … OK (1 skipped: textual not installed)
python3 -m compileall -q hyprforge tests   → OK
bash -n install.sh extras/*/*.sh           → OK (part of the suite)
```

GitHub Actions (`.github/workflows/tests.yml`, Ubuntu, Python 3.12 and 3.13, Textual installed, so
the TUI smoke test runs there): run 40791210329 – syntax and unit tests **passed** on both versions.
The pyflakes step is report-only for now (it reports style findings in older modules; the run log
could not be downloaded from the audit container, so they are not listed here).

Also run during the session, outside the suite: headless Chromium (Playwright) render of every app
page with fake `swaymsg/pactl/nmcli/bluetoothctl/ip` – no JavaScript errors; screenshots of all skins.

## 6. Security and data-loss assessment

- No remote surface: the app server is loopback + token.
- Writes to your files are atomic; your own settings are never dropped because of one bad value.
- The updater never discards local changes (stash + backup branch).
- Restore cannot write outside HOME.
- Remaining risk: tools that run `sudo` (packages, mounts, wipe) are only as safe as their confirm
  prompts – they are not covered by automated tests.

## 7. Ranked roadmap

1. **Config history & rollback** – keep the last N rendered config sets, "undo last apply". Small effort, high value.
2. **Health check page** (`hyprforge doctor`): portals, pipewire, missing packages, broken settings file. Small–medium.
3. **Dry-run for apply** – show which files would change (diff) before writing. Small.
4. **Local assistant** (Ollama + small model, answers from README/CUSTOMIZING/your settings). Medium; optional package.
5. **Profiles** – export/import named look profiles (theme + layout + widgets). Small.
6. **Accessibility** – larger-text preset, high-contrast theme check in CI. Small.

## 8. Recommended next phase

Config history + `doctor`, then a GTK/Sway test run in a Fedora VM (nested Sway with
`WLR_BACKENDS=headless`) so the widgets and the native window get real automated coverage.


## Review round 2 (2026-11-15)

Measured first, then changed. Numbers from the audit container (your PC will differ, the ratios hold).

| Area | Before | After | What changed |
|---|---|---|---|
| Theme switch (Apply) | ~0.75 s of it drawing a 4K wallpaper every time | once per theme, in your screen's size | picture cached per theme + content, size from the largest screen |
| Small commands (volume keys, bar, `clip store` on every copy) | 110–145 ms | 60–90 ms | Jinja loaded only when configs are rendered; clipboard path imports less |
| Theme files | parsed 23 files on every lookup | parsed once per change | cache keyed by file time and size (themes and your layouts) |
| Apply | `session` ran twice (direct + through Sway's reload) | once | also removes a real bug: two swayidle instances |
| Session start | 9 `gsettings` calls one after another, `flatpak list` every time | in parallel, no flatpak call when nothing is to do | |
| Reload | widgets, clipboard watcher, mic keeper and gammastep restarted every time | left alone when already running | no widget flicker, no colour-temperature flicker |
| Clipboard at its limit | whole database rewritten (VACUUM) on every copy | deleted entries overwritten in place | `PRAGMA secure_delete` |
| Workspace pictures | a screenshot every 20 s, forever | only after a switch or when a window changed | |
| Privacy guard scan | two flatpak calls per app, one after another | 8 in parallel | |
| Test suite | 65 s | 25 s | |

Bugs found and fixed in this round (each with a regression test where it can be tested without a desktop):
- App: choices with a value like `1.0` (widget size “Normal”, opacity “Solid”, scales) could not be selected –
  the browser sends `1` (`test_app.test_state_and_validation`). Found by a click-through test of every control.
- `hyprforge privacy --json` and other option-first sub-commands were rejected by the argument parser.
- Two swayidle instances after every Apply (see table).
- Hand-edited texts ended up unchecked in Sway/shell lines (`power.location`, keyboard layout, font …): now
  validated against patterns, numbers clamped (`test_settings.Tidy`).
- A half-written export could replace a good backup file: archives are written to `.part` and renamed.
- Dead code removed (old theme dialog, unused helpers); an own lint (undefined names, unused imports) and
  `node --check` for the app's scripts run in CI and must pass.

New: `hyprforge doctor`, automatic backups, notification history, a *Voice changer* page in the app.
Still not testable here: everything that needs a running Sway, GTK or PipeWire (see section 4).

## 8. Port to Hyprland (2026-12-09)

**What changed:** the Sway config template became `hyprconf.py`, which writes Hyprland's Lua config
(Hyprland 0.57 dropped the old hyprlang `.conf`). Everything that talked to `swaymsg` now goes through
`compositor.py` (Hyprland's IPC socket, `hyprctl` as fallback) and gets the same shape of data back, so
widgets, the overview, the screensaver, the animated-wallpaper guard, gaming mode and the display page
kept their logic. swaylock/swayidle/swaybg → hyprlock/hypridle/hyprpaper; the wlr portal → the
Hyprland portal; SwayFX is gone (Hyprland has blur, shadows, glow and rounding built in). New:
window opacity + 4 blur styles, 7 motion presets, per-layout window frames, dwindle/master/scrolling,
a Sway-config translator (`import-sway`) and `migrate-swayforge`.

**How it was checked without a running Hyprland:**

- `scripts/hypr_api.py` reads the Hyprland 0.57.2 sources and writes `tests/data/hyprland-api.json`:
  407 config options with type and range, 60 window-rule effects, layer-rule effects, monitor and
  workspace-rule fields, 52 dispatchers, animation leaves, events, bind flags and modifiers.
- `tests/hyprcheck.py` runs a generated `hyprland.lua` with real Lua 5.4 against a stand-in `hl` built
  from that file. It rejects unknown options, wrong types (an integer option given `2.5`, a bad colour
  string), out-of-range values, unknown rule effects or match properties, RE2-incompatible look-arounds,
  unknown dispatchers, lower-case modifiers, undefined curves, bad animation styles and unknown events,
  and it calls every bind function and event handler once. It was itself tested with broken configs.
- `test_render` runs it for all 26 themes × 14 layouts, every motion preset, blur style (weakest and
  strongest), tiling layout, extreme opacity/speed values, tiling-only, and a two-monitor setup with
  per-model settings, rotation and VRR. hyprlock/hypridle configs are checked for balance and content.
- The IPC layer is tested with recorded-style `hyprctl -j` answers (scaled 4K monitor, special
  workspace, floating window): logical sizes, refresh rate in mHz, the scratchpad staying out.
- The Sway importer and `migrate-swayforge` are tested end to end in a throw-away HOME.

**Not testable here:** a real Hyprland session – the look of blur/animations, hyprlock, the portal's
picker, tearing in games. Inside a session hyprforge runs `Hyprland --verify-config` on its own file
before writing it and shows `hyprctl configerrors` in the Doctor, so a mistake there is caught at the
first apply instead of breaking the desktop.

**Known limits:** Hyprland comes from a community COPR (Fedora has no package yet), so its updates follow
that COPR. Hyprland plugins are not used (none are built for 0.57 in the COPR). README screenshots are
taken on a headless Sway stage (no GPU in CI), so they show the bar and colours but not blur or opacity.

