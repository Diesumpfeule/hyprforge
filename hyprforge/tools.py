"""Small helpers called from shortcuts and the bar."""
from __future__ import annotations

import json
import os
import subprocess
import tarfile
import time
from pathlib import Path

from . import compositor, layouts, paths, render, settings, themes
from .system import have, notify, run


def rofi_menu(options: list[str], prompt: str, width: str = "360px", lines: int | None = None,
              extra: list[str] | None = None, message: str = "") -> str | None:
    if not have("rofi"):
        return None
    lines = lines or len(options)
    theme = (f"window {{ width: {width}; location: center; anchor: center; x-offset: 0; y-offset: 0; }} "
             f"listview {{ lines: {lines}; }}")
    args = ["rofi", "-dmenu", "-i", "-p", prompt, "-theme-str", theme, *(extra or [])]
    if message:
        args += ["-mesg", message]
    r = subprocess.run(args, input="\n".join(options), text=True, capture_output=True)
    return r.stdout.strip() or None


def rofi_menu_ex(options: list[str], prompt: str, mesg: str = "", keys: list[str] | None = None,
                 width: str = "760px", lines: int = 12) -> tuple[int | None, int]:
    """Like rofi_menu, but returns (index, exit code): 0 = Enter, 10, 11 … = keys[0], keys[1] …"""
    if not have("rofi"):
        return None, 1
    theme = (f"window {{ width: {width}; location: center; anchor: center; x-offset: 0; y-offset: 0; }} "
             f"listview {{ lines: {lines}; }}")
    args = ["rofi", "-dmenu", "-i", "-format", "i", "-p", prompt, "-theme-str", theme]
    if mesg:
        args += ["-mesg", mesg]
    for n, k in enumerate(keys or []):
        args += [f"-kb-custom-{n + 1}", k]
    if keys and any(k.lower().startswith("alt+") for k in keys):
        args += ["-kb-accept-alt", "Shift+Return"]       # rofi binds Alt+… by default in places
    r = subprocess.run(args, input="\n".join(o.replace("\n", " ") for o in options), text=True, capture_output=True)
    try:
        return int(r.stdout.strip()), r.returncode
    except ValueError:
        return None, r.returncode


def _wired() -> bool:
    return layouts.get(settings.load()["bar"]["layout"]).id == "wired"


def power() -> None:
    I = render.I
    wired = _wired()
    opts = {
        ("[lock]" if wired else "\U000f033e  Lock"): ["sh", "-c", "pidof hyprlock || exec hyprlock"],
        ("[logout]" if wired else "\U000f0343  Log out"): None,
        ("[suspend]" if wired else "\U000f04b2  Suspend"): ["systemctl", "suspend"],
        ("[reboot]" if wired else "\U000f0709  Reboot"): ["systemctl", "reboot"],
        ("[shutdown]" if wired else f"{I['power']}  Shut down"): ["systemctl", "poweroff"],
    }
    choice = rofi_menu(list(opts), "> power" if wired else "Power", width="420px")
    if not choice or choice not in opts:
        return
    if opts[choice] is None:
        compositor.exit_session()
        return
    subprocess.Popen(opts[choice], start_new_session=True)


def exit_session(ask: bool = True) -> None:
    """`hyprforge exit` – leave Hyprland, after a yes in Rofi (the old Super+Shift+E)."""
    if ask:
        wired = _wired()
        yes = "[yes, exit]" if wired else "\U000f0343  Yes, log out"
        no = "[stay]" if wired else "\U000f0156  No, stay"
        if rofi_menu([no, yes], "> exit?" if wired else "Exit Hyprland?", width="420px",
                     message="This ends your session – unsaved work in open apps is lost.") != yes:
            return
    compositor.exit_session()


def sound(action: str, event: str = "bell") -> None:
    """hyprforge sound test|play EVENT|build – the generated system sounds."""
    import time
    from . import sounds
    s = settings.load()
    pack = sounds.pack_for(s, s["theme"]["name"], s["bar"]["layout"])
    sounds.install(pack, float(s["sound"]["volume"]), force=action == "build")
    if action == "build":
        print(f"sound pack '{pack}' written to {sounds.THEME_DIR}")
    elif action == "play":
        sounds.play(event)
    else:
        for ev in ("desktop-login", "message-new-instant", "dialog-warning", "dialog-error", "complete"):
            print(ev)
            sounds.play(ev)
            time.sleep(2.2)


def start() -> None:
    """Start menu for the Win98/Win7 layouts: rofi with the layout's start-menu look."""
    subprocess.Popen(["rofi", "-show", "drun"], start_new_session=True)


def parse_mako_history(text: str) -> list[dict]:
    """`makoctl history` (JSON of old and new mako versions, or plain text) → [{app, summary, body}]."""
    out: list[dict] = []
    try:
        data = json.loads(text)
    except ValueError:
        data = None
    if data is not None:
        items = data.get("data", data) if isinstance(data, dict) else data
        if items and isinstance(items[0], list):
            items = items[0]
        for n in items or []:
            if not isinstance(n, dict):
                continue
            val = lambda k: (n.get(k, {}).get("data") if isinstance(n.get(k), dict) else n.get(k)) or ""  # noqa: E731
            out.append({"app": str(val("app-name") or val("app_name")), "summary": str(val("summary")),
                        "body": str(val("body"))})
        return out
    cur: dict | None = None
    for line in text.splitlines():                       # "Notification 12: Summary" + indented fields
        if line.startswith("Notification "):
            cur = {"app": "", "summary": line.split(":", 1)[1].strip() if ":" in line else "", "body": ""}
            out.append(cur)
        elif cur is not None and line.strip().startswith("App name:"):
            cur["app"] = line.split(":", 1)[1].strip()
        elif cur is not None and line.strip().startswith("Body:"):
            cur["body"] = line.split(":", 1)[1].strip()
    return out


def notifications() -> int:
    """Rofi list of the notifications you missed (mako keeps the last ones). Enter copies the text."""
    if not have("makoctl"):
        notify("Notifications", "mako is not running")
        return 1
    r = run(["makoctl", "history", "-j"])
    if r.returncode != 0 or not r.stdout.strip():
        r = run(["makoctl", "history"])
    items = parse_mako_history(r.stdout)
    if not items:
        notify("Notifications", "Nothing in the history yet")
        return 0
    rows = [" · ".join(x for x in (n["app"], n["summary"], " ".join(n["body"].split())[:120]) if x) for n in items]
    choice = rofi_menu(rows, "Notifications", width="820px", lines=min(len(rows), 14), message="Enter copies the text")
    if choice and have("wl-copy"):
        subprocess.run(["wl-copy"], input=choice.encode())
    return 0


def keys() -> None:
    s = settings.load()
    rows = []
    for _aid, label, key, _cmd in settings.keybinds(s):
        if key.strip():
            rows.append(f"{key.replace('$mod', 'Super'):<26} {label}")
    rows += [f"{'Super+h/j/k/l or arrows':<26} Move focus",
             f"{'Super+Shift+h/j/k/l/arrows':<26} Move window",
             f"{'Super+1…0':<26} Switch workspace",
             f"{'Super+Shift+1…0':<26} Move window to workspace",
             f"{'Super+mouse drag':<26} Move (left) / resize (right) window"]
    if s["general"]["mod"] == "Mod1":
        rows = [r.replace("Super", "Alt") for r in rows]
    rofi_menu(rows, "Shortcuts", width="760px", lines=min(len(rows), 18))


def clip() -> None:
    from . import clipboard
    clipboard.pick()


def shot(mode: str) -> None:
    out_dir = Path(os.environ.get("XDG_PICTURES_DIR", paths.HOME / "Pictures")) / "Screenshots"
    out_dir.mkdir(parents=True, exist_ok=True)
    f = out_dir / time.strftime("Screenshot_%Y-%m-%d_%H-%M-%S.png")
    if mode in ("area", "edit"):
        geo = run(["slurp"]).stdout.strip()
        if not geo:
            return
        args = ["grim", "-g", geo]
    else:
        name = compositor.focused_output()
        args = ["grim"] + (["-o", name] if name else [])
    if mode == "edit":
        grim = subprocess.run(args + ["-"], capture_output=True)
        subprocess.Popen(["swappy", "-f", "-", "-o", str(f)], stdin=subprocess.PIPE).communicate(grim.stdout)
        return
    subprocess.run(args + [str(f)])
    if f.exists():
        with open(f, "rb") as fh:
            subprocess.run(["wl-copy", "--type", "image/png"], stdin=fh)
        notify("Screenshot saved", f"{f.name} – also on the clipboard")


def theme_cmd(name: str | None, nxt: bool, list_: bool) -> int:
    all_t = themes.all_themes()
    if list_:
        cur = settings.load()["theme"]["name"]
        for tid, t in all_t.items():
            print(("* " if tid == cur else "  ") + f"{tid:<20} {t.label}")
        return 0
    s = settings.load()
    if nxt:
        ids = list(all_t)
        cur = s["theme"]["name"]
        name = ids[(ids.index(cur) + 1) % len(ids)] if cur in ids else ids[0]
    if not name or name not in all_t:
        print("Unknown theme. Available:", ", ".join(all_t))
        return 1
    themes.apply_style(s, all_t[name], all_t.get(s["theme"]["name"]))
    s["theme"]["name"] = name
    settings.save(s)
    res = render.apply(s)
    notify("Theme changed", all_t[name].label)
    for e in res.errors:
        print(e)
    return 1 if res.errors else 0


def theme_from_wallpaper(image: str, mode: str = "auto", save_as: str = "") -> int:
    from . import wallpalette
    img = os.path.abspath(os.path.expanduser(image))
    if not os.path.isfile(img):
        print(f"{image}: not found")
        return 1
    try:
        t = wallpalette.make_theme(img, mode, label=save_as,
                                   tid=themes.slug(save_as) if save_as else wallpalette.LIVE_ID)
    except ImportError:
        print("Needs Pillow: sudo dnf install python3-pillow")
        return 1
    s = settings.load()
    s["theme"]["wallpaper"] = img
    s["theme"]["accent"] = ""
    print(f"{t.label}: {'dark' if t.dark else 'light'} theme → ~/.config/hyprforge/themes/{t.id}.toml")
    settings.save(s)
    return theme_cmd(t.id, False, False)


def layout_cmd(name: str | None, nxt: bool, list_: bool) -> int:
    s = settings.load()
    cur = s["bar"]["layout"] if layouts.custom(s["bar"]["layout"]) else layouts.get(s["bar"]["layout"]).id
    every = layouts.all_layouts()
    if list_:
        for l in every:
            print(("* " if l["id"] == cur else "  ") + f"{l['id']:<14} {l['label']} – {l['desc']}")
        return 0
    ids = [l["id"] for l in every]
    if nxt:
        name = ids[(ids.index(cur) + 1) % len(ids)] if cur in ids else ids[0]
    if name not in ids:
        print("Unknown layout. Available:", ", ".join(ids))
        return 1
    s["bar"]["layout"] = name
    settings.save(s)
    res = render.apply(s)
    notify("Layout changed", layouts.get(name).label)
    return 1 if res.errors else 0


# ── Export / import (for quick resets) ───────────────────────────────
EXPORT_FILES = [
    paths.CONFIG_DIR, paths.HYPR_CUSTOM,
    paths.XDG_CONFIG / "waybar/style.css", paths.XDG_CONFIG / "kitty/kitty.conf",
    paths.XDG_CONFIG / "alacritty/alacritty.toml", paths.XDG_CONFIG / "rofi/config.rasi",
    paths.XDG_CONFIG / "waybar/config.jsonc", paths.XDG_CONFIG / "gtk-3.0/gtk.css",
    paths.XDG_CONFIG / "gtk-4.0/gtk.css", paths.HOME / ".zshrc", paths.HOME / ".spaceshiprc.zsh",
    paths.XDG_DATA / "cs2translate", paths.XDG_CONFIG / "cs2translate.json", paths.XDG_CONFIG / "steamtune.json",
    paths.XDG_CONFIG / "wolfforge", paths.XDG_CONFIG / "voiceforge", paths.XDG_DATA / "voiceforge/sounds",
]


def export(dest: str, quiet: bool = False) -> int:
    out = Path(os.path.expanduser(dest))
    if out.is_dir():
        out = out / time.strftime("hyprforge-backup-%Y%m%d.tar.gz")
    tmp = out.with_name(out.name + ".part")              # a half-written archive never replaces a good one
    with tarfile.open(tmp, "w:gz") as tar:
        for p in EXPORT_FILES:
            if p.exists():
                tar.add(p, arcname=str(p.relative_to(paths.HOME)))
    os.replace(tmp, out)
    if not quiet:
        print(f"Saved: {out}")
        print("After a reset:  ./install.sh --restore", out.name)
    return 0


def import_(src: str) -> int:
    f = Path(os.path.expanduser(src))
    if not f.is_file():
        print(f"File not found: {f}")
        return 1
    with tarfile.open(f) as tar:
        members = [m for m in tar.getmembers()
                   if not m.name.startswith("/") and ".." not in Path(m.name).parts
                   and (m.isfile() or m.isdir())]
        stamp = paths.BACKUP_DIR / time.strftime("%Y%m%d-%H%M%S-import")
        for m in members:
            target = paths.HOME / m.name
            if m.isfile() and target.exists():
                (stamp / m.name).parent.mkdir(parents=True, exist_ok=True)
                (stamp / m.name).write_bytes(target.read_bytes())
        tar.extractall(paths.HOME, members=members, filter="data")
    print(f"Restored from {f.name}")
    return 0


# ── Volume / brightness with on-screen display ───────────────────────
def osd(kind: str, arg: str) -> None:
    state = paths.GEN_DIR / "osd-id"
    if kind == "volume":
        if arg == "mute":
            run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"])
        else:
            step = arg.lstrip("+-")
            run(["wpctl", "set-volume", "-l", "1.5", "@DEFAULT_AUDIO_SINK@",
                 f"{step}%{'+' if arg.startswith('+') else '-'}"])
        out = run(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"]).stdout
        try:
            val = round(float(out.split()[1]) * 100)
        except (IndexError, ValueError):
            val = 0
        muted = "MUTED" in out
        title = "Muted" if muted else f"Volume {val}%"
        icon = "audio-volume-muted" if muted else ("audio-volume-high" if val > 66 else
                                                   "audio-volume-medium" if val > 33 else "audio-volume-low")
    elif kind == "mic":
        run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", "toggle"])
        out = run(["wpctl", "get-volume", "@DEFAULT_AUDIO_SOURCE@"]).stdout
        muted = "MUTED" in out
        val = 0 if muted else 100
        title = "Microphone off" if muted else "Microphone on"
        icon = "microphone-sensitivity-muted" if muted else "microphone-sensitivity-high"
    elif kind == "brightness":
        step = arg.lstrip("+-")
        run(["brightnessctl", "-q", "set", f"{step}%{'+' if arg.startswith('+') else '-'}"])
        try:
            cur = int(run(["brightnessctl", "get"]).stdout.strip())
            mx = int(run(["brightnessctl", "max"]).stdout.strip())
            val = round(cur * 100 / mx)
        except ValueError:
            val = 0
        title, icon = f"Brightness {val}%", "display-brightness"
    else:
        return
    if not have("notify-send"):
        return
    cmd = ["notify-send", "-a", "hyprforge", "-c", "osd", "-i", icon, "-h", f"int:value:{min(val, 100)}",
           "-p", title]
    try:
        cmd[1:1] = ["-r", state.read_text().strip()]
    except OSError:
        pass
    r = run(cmd)
    if r.stdout.strip().isdigit():
        state.write_text(r.stdout.strip())


# ── Gaming mode ──────────────────────────────────────────────────────
def gamemode(action: str = "toggle", text: bool = False) -> None:
    flag = paths.GEN_DIR / "gamemode"
    on = flag.exists()
    if action == "status":
        label = ("[game on]" if on else "[game]") if text else render.I["game"]
        print(json.dumps({"text": label, "class": "on" if on else "off",
                          "tooltip": "Gaming mode ON – click to leave" if on else
                          "Gaming mode: no gaps, do not disturb, no locking, full performance"},
                         ensure_ascii=False))
        return
    if not on:
        prev = run(["powerprofilesctl", "get"]).stdout.strip() if have("powerprofilesctl") else ""
        flag.write_text(prev + "\n" + compositor.signature() + "\n")   # line 2: this session only
        # until the next reload: no gaps, borders, blur, shadows or animations – every frame for the game
        compositor.eval_lua("hl.config({ general = { gaps_in = 0, gaps_out = 0, border_size = 0 }, "
                            "decoration = { rounding = 0, blur = { enabled = false }, shadow = { enabled = false }, "
                            "glow = { enabled = false }, inactive_opacity = 1.0, active_opacity = 1.0 }, "
                            "animations = { enabled = false } })")
        run(["makoctl", "mode", "-a", "do-not-disturb"])
        run(["pkill", "-x", "hypridle"])
        if prev:
            run(["powerprofilesctl", "set", "performance"])
        notify("Gaming mode on", "No gaps or effects, notifications muted, no locking")
    else:
        prev = (flag.read_text().splitlines() or [""])[0].strip()
        flag.unlink()
        run(["makoctl", "mode", "-r", "do-not-disturb"])
        if prev and have("powerprofilesctl"):
            run(["powerprofilesctl", "set", prev])
        compositor.reload()                       # restores gaps, effects + hypridle (session runs again)
        notify("Gaming mode off")
    run(["pkill", "-RTMIN+8", "waybar"])
