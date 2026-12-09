"""Generates every config from settings.toml + theme + layout, backs up foreign files, reloads.

Two kinds of files:
  * generated ("owned") – belong to hyprforge and are rewritten on every change.
                          Delete the line containing "hyprforge generated" and hyprforge
                          leaves that file alone from then on (you take it over).
  * yours ("stub")      – created once; they include the generated file. Whatever you
                          put there always wins.
"""
from __future__ import annotations

import json
import re
import os
import shlex
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path


from .fsutil import atomic_write

from . import art_svg
from . import ascii as asc
from . import compositor, hyprconf, layouts, livewall, paths, settings, themes
from .system import SysInfo, detect, have, run

MARK = "hyprforge generated"   # present in every file hyprforge fully owns
OLD_MARKS = ("hyprforge generiert",)
LAUNCHER = str(paths.HOME / ".local/bin/hyprforge")
MANIFEST = paths.GEN_DIR / "manifest.json"

# Nerd Font icons
I = {
    "cpu": "", "mem": "\U000f035b", "gpu": "\U000f08ae", "temp": "",
    "wifi": "\U000f05a9", "eth": "\U000f0200", "offline": "\U000f05aa",
    "vol": ["\U000f057f", "\U000f0580", "\U000f057e"], "mute": "\U000f0581",
    "head": "\U000f02cb", "bt": "\U000f00af", "bt_on": "\U000f00b1", "bt_off": "\U000f00b2",
    "bat": ["\U000f007a", "\U000f007c", "\U000f007e", "\U000f0080", "\U000f0079"],
    "charge": "\U000f0084", "light": "\U000f00e0", "awake": "\U000f0176",
    "sleep": "\U000f06ca", "power": "", "clock": "\U000f0150", "music": "",
    "tasks": "", "game": "\U000f0297", "mic": "\U000f036c", "mic_off": "\U000f036d",
    "fedora": "", "start": "\U000f035c",
}


def has_mark(text: str) -> bool:
    return MARK in text or any(m in text for m in OLD_MARKS)


# ── Colour helpers ───────────────────────────────────────────────────
def hx(color: str) -> str:
    return color.lstrip("#")


def rgb(color: str) -> tuple[int, int, int]:
    h = hx(color)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def hx_(color: str) -> str:
    return "#" + hx(color)


def rgba(color: str, alpha: float) -> str:
    r, g, b = rgb(color)
    return f"rgba({r}, {g}, {b}, {alpha})"


def mix(a: str, b: str, t: float) -> str:
    """Blend colour a towards b by t (0..1)."""
    ra, ga, ba = rgb(a)
    rb, gb, bb = rgb(b)
    return "#%02x%02x%02x" % (round(ra + (rb - ra) * t), round(ga + (gb - ga) * t), round(ba + (bb - ba) * t))


def sgr(color: str) -> str:
    """Truecolour ANSI code (for fastfetch)."""
    r, g, b = rgb(color)
    return f"38;2;{r};{g};{b}"


def luminance(color: str) -> float:
    def ch(v: int) -> float:
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb(color)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def readable(bg: str, pref: str, c: dict, need: float = 3.0) -> str:
    """Text colour for a coloured surface: the layout's own choice when it is readable, otherwise
    the theme's darkest/lightest colour (pure black/white as a last resort)."""
    if contrast(pref, bg) >= need:
        return pref
    best = max((c["crust"], c["text"]), key=lambda x: contrast(x, bg))
    if contrast(best, bg) >= need:
        return best
    return max(("#ffffff", "#000000"), key=lambda x: contrast(x, bg))


def bevel(c: dict) -> dict:
    """Colours for Win98-style 3D edges, derived from the theme."""
    face = mix(c["surface"], c["text"], 0.10)
    return {"face": face, "hi": mix(face, c["text"], 0.6), "lo": mix(face, c["crust"], 0.85),
            "dk": c["crust"], "pressed": mix(face, c["crust"], 0.35), "title": c["accent"],
            "title2": mix(c["accent"], c["base"], 0.55)}


# ── Commands ─────────────────────────────────────────────────────────
def terminal_cmd(s: dict, app_id: str = "", run_cmd: str = "") -> str:
    term = s["general"]["terminal"]
    parts = [term]
    if app_id:
        parts += ["--class", app_id]
    if run_cmd:
        parts += (["-e"] if term == "alacritty" else []) + [run_cmd]
    return " ".join(parts)


def settings_cmd(s: dict, page: str = "") -> str:
    run_cmd = f"{LAUNCHER} settings --page {page}" if page else LAUNCHER
    return terminal_cmd(s, "hyprforge-settings", run_cmd)


def btop_cmd(s: dict) -> str:
    return terminal_cmd(s, "hyprforge-btop", "btop")


def browser_cmd(s: dict) -> str:
    b = s["general"]["browser"]
    return {
        "firefox": "firefox", "chromium": "chromium-browser", "brave": "brave-browser",
        "librewolf": "librewolf", "zen": "flatpak run app.zen_browser.zen",
    }.get(b, b)


def files_cmd(s: dict) -> str:
    f = s["general"]["file_manager"]
    if f == "yazi":
        return terminal_cmd(s, "yazi", "yazi")
    return {"thunar": "thunar", "nautilus": "nautilus"}.get(f, f)


def cs2_watcher() -> str:
    p = paths.HOME / ".local/bin/hyprforge-cs2-watcher"
    return str(p) if p.exists() else ""


CS2_CFG = paths.XDG_CONFIG / "cs2translate.json"


def cs2_theme(ctx: "Ctx", dry: bool) -> None:
    """Theme colours + font for the CS2 overlay (only the "theme" key; position etc. stay)."""
    if dry or not (paths.XDG_DATA / "cs2translate").is_dir():
        return
    try:
        cfg = json.loads(CS2_CFG.read_text()) if CS2_CFG.exists() else {}
    except (OSError, ValueError):
        return                                  # broken file → don't touch it
    if not isinstance(cfg, dict) or cfg.get("theme_locked"):
        return
    c, font = ctx.c, ctx.s["theme"]["font"]
    orig = c["overlay"] if contrast(c["overlay"], c["crust"]) >= 3 else c["subtext"]
    new = {"bg": c["crust"], "text": c["text"], "orig": orig, "ct": c["blue"],
           "t": c["yellow"], "all": c["green"], "logo": c["accent"], "font": font, "mono": font}
    if cfg.get("theme") != new:
        cfg["theme"] = new
        CS2_CFG.parent.mkdir(parents=True, exist_ok=True)
        CS2_CFG.write_text(json.dumps(cfg, indent=2) + "\n")


# ── Context ──────────────────────────────────────────────────────────
@dataclass
class Ctx:
    s: dict
    si: SysInfo
    theme: themes.Theme
    c: dict
    wallpaper_kind: str = "image"
    wallpaper_path: str = ""

    @property
    def layout(self) -> layouts.Layout:
        return layouts.get(self.s["bar"]["layout"])

    @property
    def art_name(self) -> str:
        return asc.resolve(self.s, self.theme)

    def _ui(self) -> float:
        try:
            return max(0.2, min(1.0, float(self.s["look"].get("ui_opacity", 1.0))))
        except (TypeError, ValueError):
            return 1.0

    def _ua(self, color: str, alpha: float = 1.0) -> str:
        """Colour with the layout transparency applied (plain colour when untouched)."""
        # island layouts scale here; the others are faded afterwards by fade_css()
        a = round(alpha * (self._ui() if self.layout.id in ("modern", "minimal", "glass", "solid", "sidebar") else 1.0), 2)
        return hx_(color) if a >= 1.0 else rgba(color, a)

    def _on(self, bg: str, pref: str = "#ffffff", need: float = 3.0) -> str:
        """Readable text colour on bg (see readable())."""
        return readable(bg, pref, self.c, need)

    def _uhex(self, alpha: float = 0.93) -> str:
        """Two hex digits of alpha for mako."""
        return f"{round(255 * alpha * self._ui()):02x}"

    def as_dict(self) -> dict:
        keys = []
        repl = {
            "{term}": terminal_cmd(self.s), "{browser}": browser_cmd(self.s),
            "{files}": files_cmd(self.s), "{btop}": btop_cmd(self.s),
            "{settings_page}": settings_cmd(self.s, "@@").replace("@@", ""),
            "{settings}": settings_cmd(self.s), "{sf}": LAUNCHER,
        }
        for _aid, label, key, cmd in settings.keybinds(self.s):
            if not key.strip():
                continue
            for k, v in repl.items():
                cmd = cmd.replace(k, v)
            keys.append((label, key, cmd))
        used_keys = {k for _l, k, _c in keys}
        sections = [x for x in self.s["prompt"]["sections"] if x in settings.PROMPT_SECTIONS]
        if "char" not in sections:
            sections.append("char")
        return dict(
            s=self.s, si=self.si, c=self.c, ansi=self.theme.ansi, dark=self.theme.dark,
            theme=self.theme, keys=keys, used_keys=used_keys, term_cmd=terminal_cmd(self.s), sf=LAUNCHER,
            wallpaper_kind=self.wallpaper_kind, wallpaper_path=self.wallpaper_path,
            outputs=sorted(self.s["display"]["outputs"].items()),
            gen_dir=str(paths.GEN_DIR),
            spaceship_dir=str(paths.SPACESHIP_DIR), p=self.s["prompt"], sections=sections,
            hx=hx, rgba=rgba, mix=mix, ua=self._ua, uhex=self._uhex, on=self._on, ui=self._ui(), mark=MARK, cs2_watcher=cs2_watcher(),
            layout=self.layout.id, bv=bevel(self.c), user=os.environ.get("USER", "user"), font=self.s["theme"]["font"],
            art=asc.art(self.art_name), banner=asc.banner, extras=art_svg.extras(),
            ext_shell=external_shell(self.s),
        )


def external_shell(s: dict) -> str:
    """Command of the desktop shell that replaces hyprforge's bar + notifications, or '' for hyprforge's own."""
    if s["general"].get("shell", "hyprforge") != "noctalia":
        return ""
    return "noctalia" if have("noctalia") or not have("noctalia-shell") else "noctalia-shell"


def make_ctx(s: dict, si: SysInfo | None = None) -> Ctx:
    si = si or detect()
    th = themes.get(s["theme"]["name"])
    return Ctx(s, si, th, th.with_accent(s["theme"].get("accent", "")))


_env = None


def tpl(name: str, d: dict) -> str:
    """Render a template. Jinja is loaded on first use – the many small commands that only need
    a helper from this module (volume keys, the bar, the clipboard) start noticeably faster."""
    global _env
    if _env is None:
        import jinja2
        _env = jinja2.Environment(
            loader=jinja2.FileSystemLoader(str(paths.TEMPLATES)),
            undefined=jinja2.StrictUndefined, trim_blocks=True, lstrip_blocks=True,
            keep_trailing_newline=True,
        )
    return _env.get_template(name).render(**d)


# ── Waybar ───────────────────────────────────────────────────────────
def waybar_config(ctx: Ctx) -> dict:
    s, si, b, lay = ctx.s, ctx.si, ctx.s["bar"], ctx.layout.id
    mine = layouts.custom(b["layout"])                  # your own layout from the maker (or None)
    text_only = mine["text_mode"] == "text" if mine else lay == "wired"
    icons_only = mine["text_mode"] == "icons" if mine else lay == "sidebar"

    metal = lay == "metalheart" and not mine

    def f(icon: str, value: str, word: str = "") -> str:
        """Module format depending on the layout."""
        if metal and word:      # HUD readout: a tiny spaced-out label, then the value
            return f"<span size='small' color='{ctx.c['subtext']}' letter_spacing='1100'>{word.upper()}</span> {value}"
        if text_only:
            return f"[{word} {value}]".replace("[ ", "[") if word else f"[{value}]"
        if icons_only:
            return icon
        return f"{icon}  {value}"

    net_mode = b.get("network", "name")

    def net_fmt(icon: str, value: str) -> str:
        if net_mode == "icon":
            return "[net]" if text_only else icon
        if net_mode == "ip" and value != "offline":
            value = "{ipaddr}"
        return f(icon, value, "net")

    wanted = [
        ("media", "mpris", True), ("gamemode", "custom/gamemode", True),
        ("cpu", "cpu", True), ("gpu", "custom/gpu", bool(si.gpu_busy)),
        ("memory", "memory", True), ("temperature", "temperature", True),
        ("taskmanager", "custom/taskmanager", True), ("network", "network", b.get("network") != "off"),
        ("bluetooth", "bluetooth", si.bluetooth), ("audio", "pulseaudio", True),
        ("mic", "pulseaudio#mic", True), ("backlight", "backlight", si.laptop),
        ("battery", "battery", si.laptop), ("idle_inhibitor", "idle_inhibitor", True),
        ("tray", "tray", True),
    ]
    status = [mod for key, mod, ok in wanted if b.get(key) and ok]
    if lay == "minimal":
        status = [m for m in status if m in ("tray",)]

    ws = "hyprland/workspaces"
    if lay in ("win98", "winxp", "win7"):
        left = ["custom/start", ws, "wlr/taskbar"]
        center: list[str] = []
        right = ["group/status", "custom/power"]
    elif lay == "win11":
        left, center = [ws], ["custom/start", "wlr/taskbar"]
        right = ["group/status", "custom/power"]
    elif lay == "touch":
        left, center = ["custom/start", "custom/osk"], [ws]
        right = ["group/status", "custom/power"]
    elif lay == "minimal":
        left, center, right = [], [ws, "clock"], status + ["custom/power"]
    elif lay == "sidebar":
        left, center, right = [ws], [], status + ["clock", "custom/power"]
    else:
        left = [ws, "hyprland/submap"] + (["hyprland/window"] if b["window_title"] else [])
        center, right = ["clock"], status + ["custom/power"]
        if lay == "cathedral":
            left, center, right = ["custom/orn-l"] + left, ["custom/orn-c1", "clock", "custom/orn-c2"], right + ["custom/orn-r"]
        elif lay == "metalheart":
            left, center, right = ["custom/mh-l"] + left, ["custom/mh-hex", "clock", "custom/mh-c2"], right + ["custom/mh-r"]

    clock_fmt = "  ".join(x for x in (b["date_format"], b["clock_format"]) if x)
    cathedral = lay == "cathedral"
    if cathedral:
        orn = f"<span color='{ctx.c['accent']}'>✠</span>"
        clock = {"format": f"{orn}  {{:{b['clock_format']}}}  {orn}",
                 "format-alt": f"{orn}  {{:%A · %d %B %Y}}  {orn}"}
        orn_mods = {"custom/orn-l": "☩ ❦ †", "custom/orn-r": "† ❦ ☩",
                    "custom/orn-c1": "⚜ ✧ ⚜ ❧", "custom/orn-c2": "❧ ⚜ ✧ ⚜"}
    elif metal:
        tag = f"<span size='small' color='{ctx.c['crust']}' letter_spacing='1100'>T+</span>"
        clock = {"format": f"{tag} {{:{b['clock_format']}}}", "format-alt": f"{tag} {{:{clock_fmt}}}"}
    elif text_only:
        clock = {"format": "[{:%H:%M:%S}]", "interval": 1, "format-alt": f"[{{:{clock_fmt}}}]"}
    elif icons_only:
        clock = {"format": "{:%H\n%M}", "format-alt": "{:%d\n%m}"}
    elif lay in ("win98", "winxp", "win7", "win11", "touch"):
        clock = {"format": f"{{:{b['clock_format']}}}", "format-alt": f"{{:{clock_fmt}}}"}
    else:
        clock = {"format": f"{I['clock']}  {{:{clock_fmt}}}", "format-alt": f"{I['clock']}  {{:{b['clock_format']}}}"}
    clock |= {
        "tooltip-format": "<tt>{calendar}</tt>",
        "calendar": {"mode": "month", "weeks-pos": "left", "on-scroll": 1,
                     "format": {"months": f"<span color='{ctx.c['accent']}'><b>{{}}</b></span>",
                                "weeks": f"<span color='{ctx.c['overlay']}'>W{{}}</span>",
                                "weekdays": f"<span color='{ctx.c['subtext']}'><b>{{}}</b></span>",
                                "today": f"<span color='{ctx.c['red']}'><b><u>{{}}</u></b></span>"}},
        "actions": {"on-scroll-up": "shift_up", "on-scroll-down": "shift_down", "on-click-right": "mode"},
    }

    temp = {"critical-threshold": 85, "format": f(I["temp"], "{temperatureC}°C", "tmp"),
            "interval": 5, "on-click": btop_cmd(s)}
    if si.hwmon_cpu:
        temp |= {"hwmon-path-abs": si.hwmon_cpu, "input-filename": "temp1_input"}

    position = ctx.layout.position
    cfg = {
        "layer": "top", "position": position, "spacing": 0,
        "modules-left": left, "modules-center": center, "modules-right": right,
        ws: {"all-outputs": False,
             "format": "{name}" if not text_only else "[{name}]"} | (
            {"format": "{icon}", "format-icons": {str(i): r for i, r in enumerate(
                ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]) if i} | {"default": "†"}}
            if lay == "cathedral" else
            {"format": "{icon}", "format-icons": {str(i): f"{i:02d}" for i in range(1, 11)} | {"default": "◇"}}
            if metal else {}),
        "hyprland/submap": {"format": "{}" if not text_only else "<{}>", "tooltip": False},
        "hyprland/window": {"max-length": 50, "icon": False, "separate-outputs": True,
                        "format": "▸ {}" if metal else "{}" if not text_only else ":: {}"},
        "clock": clock,
        "cpu": {"format": f(I["cpu"], "{usage}%", "cpu"), "interval": 3, "on-click": btop_cmd(s)},
        "memory": {"format": f(I["mem"], "{percentage}%", "mem"), "interval": 5, "on-click": btop_cmd(s),
                   "tooltip-format": "{used:0.1f} / {total:0.1f} GiB used"},
        "temperature": temp,
        "custom/taskmanager": {"format": "[top]" if text_only else I["tasks"],
                               "tooltip-format": "Task manager (btop)", "on-click": btop_cmd(s)},
        "custom/gamemode": {"exec": f"{LAUNCHER} gamemode status" + (" --text" if text_only else ""),
                            "return-type": "json", "interval": "once", "signal": 8, "format": "{}",
                            "on-click": f"{LAUNCHER} gamemode"},
        "network": {
            "format-wifi": net_fmt(I["wifi"], "{essid}"), "format-ethernet": net_fmt(I["eth"], "{ipaddr}"),
            "format-disconnected": net_fmt(I["offline"], "offline"), "interval": 5,
            "tooltip-format": "{ifname}: {ipaddr}/{cidr}\n↓ {bandwidthDownBytes}  ↑ {bandwidthUpBytes}",
            "on-click": settings_cmd(s, "network"),
            "on-click-right": terminal_cmd(s, "nmtui", "nmtui"),
        },
        "bluetooth": {"format": "[bt]" if text_only else I["bt"],
                      "format-connected": f(I["bt_on"], "{num_connections}", "bt"),
                      "format-off": "[bt off]" if text_only else I["bt_off"],
                      "format-disabled": "[bt off]" if text_only else I["bt_off"],
                      "tooltip-format-connected": "{device_enumerate}",
                      "tooltip-format-enumerate-connected": "{device_alias}",
                      "on-click": settings_cmd(s, "bluetooth"), "on-click-right": "blueman-manager"},
        "pulseaudio": {"format": f("{icon}", "{volume}%", "vol"),
                       "format-muted": f(I["mute"], "muted", "vol"),
                       "format-icons": {"headphone": I["head"], "default": I["vol"]},
                       "scroll-step": 5, "on-click": settings_cmd(s, "audio"),
                       "on-click-right": "wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle",
                       "on-click-middle": "pavucontrol"},
        "pulseaudio#mic": {"format": "{format_source}",
                           "format-source": "[mic]" if text_only else I["mic"],
                           "format-source-muted": "[mic off]" if text_only else I["mic_off"],
                           "tooltip-format": "Microphone: {source_volume}% – click to mute",
                           "on-click": "wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle",
                           "on-scroll-up": f"{LAUNCHER} mic up",       # remembered (Settings → Audio)
                           "on-scroll-down": f"{LAUNCHER} mic down"},
        "backlight": {"format": f(I["light"], "{percent}%", "lit"),
                      "on-scroll-up": "brightnessctl set 5%+", "on-scroll-down": "brightnessctl set 5%-"},
        "battery": {"states": {"warning": 25, "critical": 12},
                    "format": f("{icon}", "{capacity}%", "bat"),
                    "format-charging": f(I["charge"], "{capacity}%", "chg"),
                    "format-icons": I["bat"], "tooltip-format": "{timeTo}"},
        "idle_inhibitor": {"format": "{icon}",
                           "format-icons": {"activated": "[awake]" if text_only else I["awake"],
                                            "deactivated": "[idle]" if text_only else I["sleep"]},
                           "tooltip-format-activated": "Stay awake: on",
                           "tooltip-format-deactivated": "Stay awake: off"},
        "mpris": {"format": f(I["music"], "{title}", "play"), "format-paused": f(I["music"], "⏸ {title}", "pause"),
                  "max-length": 40},
        "tray": {"spacing": 10, "icon-size": 16},
        "custom/power": {"format": "[off]" if text_only else ("☠" if lay in ("cathedral", "dread") else I["power"]),
                         "tooltip-format": "Power menu",
                         "on-click": f"{LAUNCHER} power"},
    }
    if cathedral:
        for k, v in orn_mods.items():
            cfg[k] = {"format": f"<span color='{ctx.c['accent']}'>{v}</span>", "tooltip": False}
    if metal:
        a, dim = ctx.c["accent"], ctx.c["subtext"]
        cfg["custom/mh-l"] = {"format": "◢◤ MH-01", "tooltip-format": "Metalheart · node 01 · depthcore 2001"}
        # a hex code ticking over every two seconds – pure decoration, costs nothing
        cfg["custom/mh-hex"] = {"exec": "sh -c 'while :; do printf \"0x%04X\\n\" $(shuf -i 0-65535 -n 1); sleep 2; done'",
                                "format": f"<span color='{a}'>⟦</span> {{}} <span color='{a}'>⟧</span>", "tooltip": False}
        cfg["custom/mh-c2"] = {"format": f"<span color='{ctx.c['green']}'>●</span> <span color='{dim}'>ONLINE</span>",
                               "tooltip": False}
        cfg["custom/mh-r"] = {"format": f"<span color='{dim}'>▮▯▮▮▯▮▯▮ 2001</span>", "tooltip": False}
    if position == "left":
        cfg["width"] = max(44, b["height"] + 10)
    else:
        cfg["height"] = (max(b["height"], 56) if lay == "touch"
                         else b["height"] + {"win7": 6, "winxp": 2, "win11": 10, "metalheart": 6}.get(lay, 0))
    if si.gpu_busy:
        cfg["custom/gpu"] = {"exec": f"cat {si.gpu_busy}", "interval": 3, "on-click": btop_cmd(s),
                             "format": f(I["gpu"], "{}%", "gpu"), "tooltip-format": "GPU load"}
    if mine:
        _apply_custom(cfg, mine, ctx, status, text_only)
        return cfg
    if lay in ("win98", "winxp", "win7", "win11", "touch"):
        cfg["custom/start"] = {"format": (f"{I['fedora']}  Start" if lay == "win98" else
                                          "\uf17a  start" if lay == "winxp" else I["fedora"]),
                               "tooltip-format": "Start menu – apps (Super+D)",
                               "on-click": f"{LAUNCHER} start", "on-click-right": f"{LAUNCHER} power"}
        cfg["wlr/taskbar"] = {"format": "{icon}  {title:.22}" if lay in ("win98", "winxp") else "{icon}",
                              "icon-size": 16 if lay in ("win98", "winxp") else 32 if lay == "touch" else 24,
                              "tooltip-format": "{title}", "on-click": "activate",
                              "on-click-middle": "close", "on-click-right": "fullscreen"}
        cfg[ws]["persistent-workspaces"] = {}
        if lay == "touch":
            cfg["custom/osk"] = {"format": "\U000f030c", "tooltip-format": "On-screen keyboard (wvkbd)",
                                 "on-click": "sh -c 'pgrep -x wvkbd-mobintl >/dev/null && "
                                             "pkill -RTMIN -x wvkbd-mobintl || exec wvkbd-mobintl -L 300'"}
        cfg["group/status"] = {"orientation": "horizontal", "modules": status + ["clock"]}
    return cfg


def _apply_custom(cfg: dict, mine: dict, ctx: "Ctx", status: list[str], text_only: bool) -> None:
    """Your own layout: arrangement, position, size and workspace style on top of the base look."""
    b, si = ctx.s["bar"], ctx.si
    ok = {"gpu": bool(si.gpu_busy), "battery": si.laptop, "backlight": si.laptop, "bluetooth": si.bluetooth}
    for zone in ("left", "center", "right"):
        cfg[f"modules-{zone}"] = [layouts.MODULES[m][0] for m in mine[zone] if ok.get(m, True)]
    cfg.pop("group/status", None)
    pos = mine["position"]
    cfg["position"] = pos
    cfg.pop("height", None)
    cfg.pop("width", None)
    if pos in ("left", "right"):
        cfg["width"] = max(40, mine["height"] + 10)
    else:
        cfg["height"] = mine["height"]
    if mine["margin"]:
        m = mine["margin"]
        edge = {"top": "bottom", "bottom": "top", "left": "right", "right": "left"}[pos]
        for side in ("top", "bottom", "left", "right"):
            if side != edge:
                cfg[f"margin-{side}"] = m
    used = {x for z in ("left", "center", "right") for x in mine[z]}
    if "start" in used:
        cfg["custom/start"] = {"format": "[start]" if text_only else f"{I['fedora']}  Start" if mine["text_mode"] == "both" else I["fedora"],
                               "tooltip-format": "Start menu – apps", "on-click": f"{LAUNCHER} start",
                               "on-click-right": f"{LAUNCHER} power"}
    if "taskbar" in used:
        cfg["wlr/taskbar"] = {"format": "{icon}  {title:.22}" if mine["text_mode"] == "both" else "{icon}",
                              "icon-size": 18, "tooltip-format": "{title}", "on-click": "activate",
                              "on-click-middle": "close", "on-click-right": "fullscreen"}
    if "keyboard" in used:
        cfg["custom/osk"] = {"format": "[kbd]" if text_only else "\U000f030c", "tooltip-format": "On-screen keyboard (wvkbd)",
                             "on-click": "sh -c 'pgrep -x wvkbd-mobintl >/dev/null && "
                                         "pkill -RTMIN -x wvkbd-mobintl || exec wvkbd-mobintl -L 300'"}
    ws = cfg["hyprland/workspaces"]
    style = mine["ws_style"]
    if style == "roman":
        ws.update({"format": "{icon}", "format-icons": {str(i): r for i, r in enumerate(
            ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]) if i} | {"default": "•"}})
    elif style == "dots":
        ws.update({"format": "{icon}", "format-icons": {"active": "●", "urgent": "◉", "default": "○"}})
    elif style == "brackets":
        ws.update({"format": "[{name}]"})
        ws.pop("format-icons", None)
    else:
        ws.update({"format": "{name}"})
        ws.pop("format-icons", None)
    del b, status


def custom_css(ctx: "Ctx") -> str:
    """CSS for your own layout, appended after the base look (so it wins)."""
    mine = layouts.custom(ctx.s["bar"]["layout"])
    if not mine:
        return ""
    c = ctx.c
    mods = ("#workspaces, #submap, #window, #clock, #cpu, #memory, #temperature, #custom-gpu, #network, #pulseaudio, "
            "#bluetooth, #battery, #backlight, #idle_inhibitor, #mpris, #tray, #custom-power, #custom-taskmanager, "
            "#custom-gamemode, #custom-osk, #custom-start, #taskbar")
    out = [f"\n/* ── your layout: {mine['label']} (look: {mine['base']}) ── */"]
    if mine["font_size"]:
        out.append(f"* {{ font-size: {ctx.s['theme']['font_size'] + 2 + mine['font_size']}px; }}")
    out.append(f"{mods} {{ padding-left: {mine['padding']}px; padding-right: {mine['padding']}px; }}")
    r = mine["radius"]
    islands = mine["base"] in ("modern", "glass", "minimal")
    ui = ctx._ui() if mine["base"] in ("modern", "minimal", "glass", "solid") else 1.0   # the others are faded later
    if islands:
        out.append(f"{mods} {{ background: {rgba(c['base'], mine['opacity'] * ui)}; }}")
        if r >= 0:
            out.append(f"{mods} {{ border-radius: {r}px; }}")
    elif mine["base"] in ("solid", "sidebar", "dread", "wired", "cathedral", "metalheart"):
        out.append(f"window#waybar {{ background: {rgba(c['base'], mine['opacity'] * ui)}; }}")
    if not islands and r >= 0 and mine["margin"]:
        out.append(f"window#waybar {{ border-radius: {r}px; }}")
    if mine["position"] in ("left", "right"):
        out.append("#workspaces button { padding: 4px 0; }")
    return "\n".join(out) + "\n"


# ── Small generated files ────────────────────────────────────────────
def mangohud(ctx: Ctx) -> str:
    c = {k: hx(v) for k, v in ctx.c.items()}
    return f"""# {MARK} – delete this line to take the file over yourself
legacy_layout=false
toggle_hud=Shift_R+F12
position=top-left
round_corners={ctx.s['look']['radius']}
background_alpha=0.6
background_color={c['base']}
text_color={c['text']}
font_size=20
fps
frametime
frame_timing=1
gpu_stats
gpu_temp
gpu_color={c['red']}
cpu_stats
cpu_temp
cpu_color={c['blue']}
ram
ram_color={c['magenta']}
vram
vram_color={c['magenta']}
engine_color={c['accent']}
frametime_color={c['accent']}
"""


def discord_theme_dirs() -> list[tuple[Path, Path]]:
    """(theme folder, client folder) for each Discord mod found. Needs the client folder to exist already."""
    flat = paths.HOME / ".var/app/dev.vencord.Vesktop/config"
    homes = [
        (flat / "vesktop", "themes"), (C / "vesktop", "themes"),
        (flat / "Vencord", "themes"), (C / "Vencord", "themes"),
        (flat / "BetterDiscord", "themes"), (C / "BetterDiscord", "themes"),
    ]
    return [(h / sub, h) for h, sub in homes if h.is_dir()]


def enable_discord_theme(client: Path) -> None:
    """Vesktop/Vencord: switch our theme on in the client's own settings (once – you can turn it off
    again there; we only add it when it was never listed). Read while the client runs, so it may need
    one more client restart."""
    f = client / "settings/settings.json"
    if not f.exists():
        return
    try:
        data = json.loads(f.read_text())
    except (OSError, ValueError):
        return                                   # never touch a file we can't read
    if not isinstance(data, dict):
        return
    themes = data.get("enabledThemes")
    marker = client / "settings/.hyprforge-theme-enabled"
    if marker.exists() or not isinstance(themes, list) and themes is not None:
        return
    themes = themes or []
    if "hyprforge.theme.css" not in themes:
        data["enabledThemes"] = [*themes, "hyprforge.theme.css"]
        try:
            f.write_text(json.dumps(data, indent=4))
        except OSError:
            return
    try:
        marker.write_text("1")
    except OSError:
        pass


def exo_helper_ok(name: str) -> bool:
    """Is an exo helper (helpers.rc TerminalEmulator=NAME) installed and its program present?"""
    if name == "hyprforge-terminal":
        return True
    for d in (paths.XDG_DATA / "xfce4/helpers", Path("/usr/share/xfce4/helpers"), Path("/usr/local/share/xfce4/helpers")):
        f = d / f"{name}.desktop"
        if f.is_file():
            m = re.search(r"^X-XFCE-Binaries=(.*)$", f.read_text(errors="replace"), re.M)
            return bool(m and any(shutil.which(b) for b in m.group(1).split(";") if b))
    return False


def palette_json(ctx: Ctx) -> str:
    """The active look as plain data – wolfforge (LibreWolf) and other tools read this."""
    return json.dumps({
        "theme": ctx.theme.id, "label": ctx.theme.label, "dark": ctx.theme.dark, "colors": ctx.c,
        "ansi": ctx.theme.ansi, "bevel": bevel(ctx.c), "font": ctx.s["theme"]["font"], "font_size": ctx.s["theme"]["font_size"],
        "radius": ctx.s["look"]["radius"], "layout": ctx.s["bar"]["layout"], "art": ctx.art_name,
        "animate": ctx.s["theme"]["animate"], "motion": ctx.s["theme"].get("motion", "wave"),
        "art_lines": asc.art(ctx.art_name),
    }, indent=2, ensure_ascii=False) + "\n"


def fastfetch(ctx: Ctx) -> str:
    c = ctx.c
    cfg = {
        "$schema": "https://github.com/fastfetch-cli/fastfetch/raw/dev/doc/json_schema.json",
        "logo": {"type": "file", "source": str(paths.GEN_DIR / "fastfetch-logo.txt"),
                 "color": {"1": sgr(c["accent"]), "2": sgr(c["accent2"]),
                           "3": sgr(mix(c["accent"], c["base"], 0.45))},
                 "padding": {"top": 1, "right": 3}},
        "display": {"separator": "  ", "color": {"keys": sgr(c["accent"]), "title": sgr(c["accent2"])},
                    "key": {"width": 11}},
        "modules": [
            "title", {"type": "separator", "string": "─"},
            {"type": "os", "key": "\uf30a os"}, {"type": "kernel", "key": " kernel"},
            {"type": "uptime", "key": "\U000f0150 uptime"}, {"type": "packages", "key": "\U000f03d6 pkgs"},
            {"type": "wm", "key": " wm"}, {"type": "terminal", "key": " term"},
            {"type": "shell", "key": " shell"}, {"type": "cpu", "key": " cpu"},
            {"type": "gpu", "key": "\U000f08ae gpu"}, {"type": "memory", "key": "\U000f035b ram"},
            {"type": "disk", "key": "\U000f02ca disk", "folders": "/"},
            {"type": "localip", "key": "\U000f0a5f ip"}, "break",
            {"type": "colors", "symbol": "block"},
        ],
    }
    return f"// {MARK} – delete this line to take the file over yourself\n" + \
        json.dumps(cfg, indent=2, ensure_ascii=False) + "\n"


def cava(ctx: Ctx) -> str:
    c = ctx.c
    return f"""; {MARK} – delete this line to take the file over yourself
[general]
bar_width = 2
bar_spacing = 1

[color]
background = default
gradient = 1
gradient_count = 4
gradient_color_1 = '{c['accent2']}'
gradient_color_2 = '{c['accent']}'
gradient_color_3 = '{c['yellow']}'
gradient_color_4 = '{c['red']}'
"""


def fontconfig(ctx: Ctx) -> str:
    font = ctx.s["theme"]["font"]
    aliases = "\n".join(
        f"  <alias binding=\"same\">\n    <family>{fam}</family>\n    <prefer>\n"
        f"      <family>{font}</family>\n      <family>Noto Color Emoji</family>\n"
        f"    </prefer>\n  </alias>"
        for fam in ("sans-serif", "serif", "monospace", "system-ui"))
    return ("<?xml version=\"1.0\"?>\n<!DOCTYPE fontconfig SYSTEM \"urn:fontconfig:fonts.dtd\">\n"
            f"<!-- {MARK}: makes {font} the default for every app (browser, GTK, Qt …) -->\n"
            f"<fontconfig>\n{aliases}\n</fontconfig>\n")


def gtk_settings(ctx: Ctx, gtk4: bool) -> str:
    t = ctx.s["theme"]
    lines = [f"# {MARK}", "[Settings]",
             f"gtk-application-prefer-dark-theme={'true' if ctx.theme.dark else 'false'}",
             f"gtk-icon-theme-name={icon_theme(ctx)}",
             f"gtk-cursor-theme-name={t['cursor_theme']}",
             f"gtk-cursor-theme-size={t['cursor_size']}",
             f"gtk-font-name={ui_font(ctx)} {t['font_size']}",
             f"gtk-decoration-layout={button_layout(ctx)}"]
    if not gtk4:
        lines.insert(2, f"gtk-theme-name={gtk_theme(ctx)}")
    return "\n".join(lines) + "\n"


def ui_font(ctx: Ctx) -> str:
    return ctx.s["theme"]["font"] if ctx.s["theme"]["font_everywhere"] else "Noto Sans"


def button_layout(ctx: Ctx) -> str:
    return "menu:close" if ctx.s["look"]["gtk_buttons"] else ":"


def gtk_theme(ctx: Ctx) -> str:
    return "adw-gtk3-dark" if ctx.theme.dark else "adw-gtk3"


def icon_theme(ctx: Ctx) -> str:
    it = ctx.s["theme"]["icon_theme"]
    if it == "auto":
        return "Papirus-Dark" if ctx.theme.dark else "Papirus-Light"
    return it


def environment_vars(ctx: Ctx) -> dict[str, str]:
    """Toolkit and cursor variables for every app of the session (Hyprland's hl.env + environment.d)."""
    t = ctx.s["theme"]
    return {
        "QT_QPA_PLATFORM": "wayland;xcb",
        "QT_WAYLAND_DISABLE_WINDOWDECORATION": "1",
        "ELECTRON_OZONE_PLATFORM_HINT": "auto",
        "MOZ_ENABLE_WAYLAND": "1",
        "_JAVA_AWT_WM_NONREPARENTING": "1",
        "XCURSOR_THEME": t["cursor_theme"],
        "XCURSOR_SIZE": str(t["cursor_size"]),
    }


def environment(ctx: Ctx) -> str:
    return f"# {MARK}\n" + "".join(f"{k}={v}\n" for k, v in environment_vars(ctx).items())


# ── Which file is responsible for what? (for the ✎ buttons) ──────────
C = paths.XDG_CONFIG
CONFIG_FILES: dict[str, tuple[str, Path]] = {
    "settings": ("hyprforge settings", paths.SETTINGS_FILE),
    "hypr": ("Hyprland – your additions (Lua)", paths.HYPR_CUSTOM),
    "waybar": ("Waybar – modules & clicks", C / "waybar/config.jsonc"),
    "waybar_css": ("Waybar – look (CSS)", C / "waybar/style.css"),
    "rofi": ("Rofi launcher", C / "rofi/config.rasi"),
    "kitty": ("kitty", C / "kitty/kitty.conf"),
    "alacritty": ("Alacritty", C / "alacritty/alacritty.toml"),
    "zsh": ("zsh", paths.HOME / ".zshrc"),
    "spaceship": ("Spaceship prompt", paths.HOME / ".spaceshiprc.zsh"),
    "fastfetch": ("fastfetch", C / "fastfetch/config.jsonc"),
    "fonts": ("Fonts (fontconfig)", C / "fontconfig/conf.d/90-hyprforge.conf"),
    "mako": ("Notifications (mako)", C / "mako/config"),
    "hyprlock": ("Lock screen (hyprlock)", C / "hypr/hyprlock.conf"),
    "hypridle": ("Idle: lock, screen off (hypridle)", C / "hypr/hypridle.conf"),
    "gtk": ("GTK apps (CSS)", C / "gtk-3.0/gtk.css"),
    "btop": ("btop", C / "btop/btop.conf"),
    "mangohud": ("MangoHud", C / "MangoHud/MangoHud.conf"),
    "cava": ("cava", C / "cava/config"),
    "ascii": ("Your ASCII art folder", paths.CONFIG_DIR / "ascii/README.txt"),
}


def file_for(path: str, s: dict) -> str:
    """Settings path → responsible file (key in CONFIG_FILES)."""
    term = s["general"]["terminal"]
    table = [
        ("look.terminal", term), ("general.terminal", term), ("theme.font", "fonts"),
        ("theme.ascii", "ascii"), ("theme.icon", "gtk"), ("theme.cursor", "hypr"), ("theme.", "settings"),
        ("look.gtk", "gtk"), ("look.", "hypr"),
        ("bar.layout", "waybar_css"), ("bar.height", "waybar"), ("bar.", "waybar"),
        ("input.", "hypr"), ("display.", "hypr"), ("shell.fastfetch", "fastfetch"),
        ("shell.", "zsh"), ("prompt.", "spaceship"), ("general.", "hypr"),
        ("power.", "hypridle"), ("boot.", "settings"), ("login.", "settings"),
    ]
    for prefix, key in table:
        if path.startswith(prefix):
            return key
    return "settings"


# ── Writing with backups ─────────────────────────────────────────────
@dataclass
class Result:
    written: list[str] = field(default_factory=list)
    backups: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    detached: list[str] = field(default_factory=list)
    backup_dir: Path | None = None


class Writer:
    def __init__(self, dry: bool = False):
        self.dry = dry
        self.res = Result()
        self.stamp = time.strftime("%Y%m%d-%H%M%S")
        try:
            self.manifest: set[str] = set(json.loads(MANIFEST.read_text()))
        except (OSError, ValueError):
            self.manifest = set()

    def _backup(self, path: Path) -> None:
        if self.res.backup_dir is None:
            self.res.backup_dir = paths.BACKUP_DIR / self.stamp
        rel = path.relative_to(paths.HOME) if path.is_relative_to(paths.HOME) else Path(path.name)
        dest = self.res.backup_dir / rel
        if not self.dry:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, dest)
        self.res.backups.append(str(rel))

    def owned(self, path: Path, content: str) -> None:
        """File belongs to hyprforge – unless you removed the marker."""
        if path.exists():
            old = path.read_text(errors="replace")
            if old == content:
                self.manifest.add(str(path))
                return
            if not has_mark(old):
                if str(path) in self.manifest:      # you took it over → hands off
                    self.res.detached.append(str(path))
                    return
                self._backup(path)                  # foreign file (old rice) → back up
        if not self.dry:
            atomic_write(path, content)
        self.manifest.add(str(path))
        self.res.written.append(str(path))

    def stub(self, path: Path, content: str, must_contain: str) -> None:
        """File belongs to you: only created when missing or when the include line is missing."""
        if path.exists():
            old = path.read_text(errors="replace")
            if must_contain in old:
                return
            self._backup(path)
            self.res.notes.append(f"{path} replaced (old version in backup)")
        if not self.dry:
            atomic_write(path, content)
        self.res.written.append(str(path))

    def save_manifest(self) -> None:
        if not self.dry:
            MANIFEST.parent.mkdir(parents=True, exist_ok=True)
            atomic_write(MANIFEST, json.dumps(sorted(self.manifest), indent=0))


def prune_backups(keep: int = 15) -> None:
    if not paths.BACKUP_DIR.is_dir():
        return
    dirs = sorted(d for d in paths.BACKUP_DIR.iterdir() if d.is_dir())
    for d in dirs[:-keep]:
        shutil.rmtree(d, ignore_errors=True)


def wallpaper(ctx: Ctx, w: Writer) -> None:
    wp = ctx.s["theme"]["wallpaper"]
    if wp == "solid":
        ctx.wallpaper_kind = "solid"
        return
    if wp not in ("", "theme"):
        p = Path(os.path.expanduser(wp))
        if p.is_file() and livewall.is_video(p):
            ctx.wallpaper_kind, ctx.wallpaper_path = "video", str(p)
            script = (f"#!/bin/sh\n# {MARK} – starts the animated wallpaper (mpvpaper) unless it already plays\n"
                      f"command -v mpvpaper >/dev/null || exit 0\n"
                      f"pgrep -af mpvpaper | grep -qF {shlex.quote(str(p))} && exit 0\n"
                      f"pkill -x mpvpaper; sleep 0.3\n"
                      f"mpvpaper -f -o {shlex.quote(livewall.mpv_options(ctx.s))} ALL {shlex.quote(str(p))}\n"
                      f"pgrep -f '[l]ivewall guard' >/dev/null || nohup {LAUNCHER} livewall guard >/dev/null 2>&1 &\n")
            w.owned(paths.GEN_DIR / "livewall.sh", script)
            return
        if p.is_file():
            ctx.wallpaper_kind, ctx.wallpaper_path = "image", str(p)
            return
        w.res.notes.append(f"Wallpaper {p} not found – using the theme wallpaper")
    svg = paths.GEN_DIR / "wallpaper.svg"
    # the rendered picture lives in the wallpaper folder (visible, pickable, yours to keep),
    # one file per theme; only the SVG source stays in the generated folder
    png = paths.WALLPAPER_DIR / f"hyprforge-{ctx.theme.id}.png"
    style = ctx.theme.wallpaper_style
    content = tpl(f"wallpaper-{style}.svg.j2", ctx.as_dict())
    if not w.dry:
        import hashlib
        svg.parent.mkdir(parents=True, exist_ok=True)
        if not svg.exists() or svg.read_text() != content:
            svg.write_text(content)
        png.parent.mkdir(parents=True, exist_ok=True)
        # Drawing the picture is the slowest part of a theme switch (soft-glow filters). So: only
        # as big as your largest screen, and never again while this theme's picture is up to date.
        width, height = wallpaper_size(ctx.si)
        want = hashlib.sha1(f"{width}x{height}\n{content}".encode()).hexdigest()
        stamp = paths.GEN_DIR / "wallpapers" / f"{ctx.theme.id}.sha"
        fresh = png.exists() and stamp.exists() and stamp.read_text().strip() == want
        if not fresh and have("rsvg-convert"):
            r = run(["rsvg-convert", "-w", str(width), "-h", str(height), "-o", str(png), str(svg)], timeout=60)
            if r.returncode == 0:
                stamp.parent.mkdir(parents=True, exist_ok=True)
                stamp.write_text(want)
    ctx.wallpaper_kind = "image"
    ctx.wallpaper_path = str(png if have("rsvg-convert") else svg)


def wallpaper_size(si: SysInfo) -> tuple[int, int]:
    """Pixels the theme wallpaper needs: your largest screen (16:9 around it), 1920×1080 … 3840×2160."""
    w = h = 0
    for o in si.outputs or []:
        mode = o.get("current_mode") or {}
        w, h = max(w, int(mode.get("width") or 0)), max(h, int(mode.get("height") or 0))
    if not w or not h:
        return 3840, 2160                      # screens unknown (installer, tty): the safe size
    w = max(1920, min(3840, max(w, round(h * 16 / 9))))
    return w, round(w * 9 / 16)


def validate_hypr(content: str) -> str | None:
    """Errors in a generated hyprland.lua, or None. Lua syntax first (luac), then Hyprland's own
    check when it can run here. A check that can't run at all never blocks applying."""
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "hyprland.lua"
        f.write_text(content)
        (Path(d) / "custom.lua").write_text("")
        (Path(d) / "voiceforge.lua").write_text("")
        for luac in ("luac", "luac5.4"):
            if have(luac):
                r = run([luac, "-p", str(f)], timeout=20)
                if r.returncode != 0:
                    return (r.stdout + r.stderr).strip()[-800:]
                break
        if have("Hyprland") and compositor.running():
            try:
                r = run(["Hyprland", "--verify-config", "-c", str(f)], timeout=30)
            except subprocess.TimeoutExpired:
                return None
            if r.returncode != 0:
                errs = [l for l in (r.stdout + r.stderr).splitlines() if "hyprland.lua" in l or "hl." in l]
                if errs:
                    return "\n".join(errs[-12:])
    return None


ASCII_README = """Put your own ASCII art here as <name>.txt (plain text, max ~40 columns wide).
It then appears in hyprforge → Theme → ASCII art, in fastfetch, the boot screen
and the login screen.
"""


def render_all(s: dict | None = None, dry: bool = False, si: SysInfo | None = None) -> Result:
    from . import boot                      # avoid import cycle
    from .cyberdeck import effective
    s = effective(settings.tidy(s) if s else settings.load())   # cyberdeck mode works on a copy of yours
    paths.ensure_dirs()
    ctx = make_ctx(s, si)
    w = Writer(dry)
    wallpaper(ctx, w)
    d = ctx.as_dict()
    seen: dict[str, str] = {}
    for label, key, _cmd in d["keys"]:
        k = key.replace("$mod", s["general"]["mod"]).lower()
        if k in seen:
            w.res.notes.append(f"Duplicate shortcut: {key} ({seen[k]} / {label}) – the later one wins")
        seen[k] = label

    # Hyprland (validated) – plus your own custom.lua that it loads last
    if not dry:
        if not paths.HYPR_CUSTOM.exists():
            paths.HYPR_CUSTOM.parent.mkdir(parents=True, exist_ok=True)
            paths.HYPR_CUSTOM.write_text(hyprconf.CUSTOM_STUB)
        (paths.CONFIG_DIR / "ascii").mkdir(parents=True, exist_ok=True)
        if not (paths.CONFIG_DIR / "ascii/README.txt").exists():
            (paths.CONFIG_DIR / "ascii/README.txt").write_text(ASCII_README)
    hypr = hyprconf.render(ctx)
    err = validate_hypr(hypr)
    if err:
        w.res.errors.append("Hyprland config invalid – not applied:\n" + err)
    else:
        w.owned(C / "hypr/hyprland.lua", hypr)
    w.owned(C / "environment.d/90-hyprforge.conf", environment(ctx))
    w.owned(C / "hypr/hyprpaper.conf", hyprconf.hyprpaper_conf(ctx))
    w.owned(paths.GEN_DIR / "wallpaper.sh", hyprconf.wallpaper_script(ctx))
    w.owned(C / "hypr/hypridle.conf", hypridle_conf(s))
    w.owned(C / "hypr/hyprlock.conf", tpl("hyprlock.conf.j2", d | {"lock_wall": lock_wallpaper(ctx)}))
    if not dry:                                     # hyprlock's art label reads this (pango: & < > escaped)
        art = "\n".join(d["art"]).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        (paths.GEN_DIR / "lock-art.txt").write_text(art + "\n")

    # Screen sharing (Discord/Vesktop, browsers, OBS): Hyprland's own portal, GTK for file pickers
    from .discordshare import PORTALS_CONF, XDPH_CONF
    w.owned(C / "xdg-desktop-portal/hyprland-portals.conf", PORTALS_CONF)
    w.owned(C / "hypr/xdph.conf", XDPH_CONF)

    # Waybar: generated base + your config that includes it (your values win)
    w.owned(C / "waybar/hyprforge.jsonc",
            f"// {MARK} – don't edit, put your own values in config.jsonc\n"
            + json.dumps(waybar_config(ctx), indent=2, ensure_ascii=False) + "\n")
    w.stub(C / "waybar/config.jsonc",
           '// Your Waybar config. Anything you add here wins over hyprforge.jsonc.\n'
           '// Example: "clock": { "format": "{:%H:%M:%S}", "interval": 1 },\n'
           '{\n  "include": ["~/.config/waybar/hyprforge.jsonc"]\n}\n',
           "hyprforge.jsonc")
    w.owned(C / "waybar/hyprforge.css", fade_css(tpl("waybar.css.j2", d) + custom_css(ctx),
                                                 ctx._ui() if ctx.layout.id not in ("modern", "minimal", "glass", "solid") else 1.0))
    w.stub(C / "waybar/style.css",
           '@import "hyprforge.css";\n\n/* Your own Waybar rules below – they override the theme. */\n',
           '@import "hyprforge.css"')

    # Rofi
    w.owned(C / "rofi/themes/hyprforge.rasi", fade_css(tpl("rofi.rasi.j2", d | {"icons": icon_theme(ctx)}), ctx._ui() if ctx.layout.id not in ("modern", "minimal", "glass", "solid", "sidebar") else 1.0, skip=()))
    w.stub(C / "rofi/config.rasi",
           '@theme "hyprforge"\n\n/* Your own Rofi tweaks below, e.g.\n'
           'configuration { modi: "drun,run,window,filebrowser"; }\n*/\n',
           '@theme "hyprforge"')

    # Notifications
    w.owned(C / "mako/config", tpl("mako.j2", d))

    # Terminals (both, so switching just works)
    w.owned(C / "kitty/hyprforge.conf", tpl("kitty.j2", d))
    w.stub(C / "kitty/kitty.conf",
           "include hyprforge.conf\n\n# Your own kitty settings below.\n", "include hyprforge.conf")
    w.owned(C / "alacritty/hyprforge.toml", tpl("alacritty.j2", d))
    w.stub(C / "alacritty/alacritty.toml",
           '[general]\nimport = ["~/.config/alacritty/hyprforge.toml"]\n\n# Your own Alacritty settings below.\n',
           "hyprforge.toml")

    # hyprforge app (graphical settings) in the app launcher
    w.owned(paths.XDG_DATA / "applications/hyprforge-app.desktop",
            f"# {MARK}\n[Desktop Entry]\nType=Application\nName=hyprforge app\n"
            "Comment=All hyprforge settings with live previews of themes and layouts\n"
            f"Exec={LAUNCHER} gui\nIcon=preferences-desktop-theme\nTerminal=false\n"
            "Categories=Settings;DesktopSettings;\nStartupWMClass=hyprforge-app\n")
    old_entry = paths.XDG_DATA / "applications/hyprforge-studio.desktop"      # the app's earlier name
    if not dry and old_entry.exists() and has_mark(old_entry.read_text(errors="replace")):
        old_entry.unlink()

    # Your terminal for other apps: Thunar "Open Terminal Here", text files that open in a
    # terminal editor (GLib/gio asks xdg-terminal-exec), anything that uses exo-open
    term = s["general"]["terminal"]
    desktop_id = {"alacritty": "Alacritty.desktop"}.get(term, f"{term}.desktop")
    w.owned(C / "xdg-terminals.list", f"# {MARK} – your terminal for apps that need one\n{desktop_id}\n")
    # exo (Thunar "Open Terminal Here") only uses a helper whose X-XFCE-Binaries exist – without that
    # line it reports "could not find fallback terminal emulator"
    run_cmd = '%B -e sh -c "%s"' if term == "alacritty" else '%B sh -c "%s"'
    w.owned(paths.XDG_DATA / "xfce4/helpers/hyprforge-terminal.desktop",
            f"# {MARK}\n[Desktop Entry]\nNoDisplay=true\nVersion=1.0\nEncoding=UTF-8\nType=X-XFCE-Helper\n"
            f"X-XFCE-Category=TerminalEmulator\nName={term}\nIcon={term}\n"
            f"X-XFCE-Binaries={term};\nX-XFCE-Commands=%B\nX-XFCE-CommandsWithParameter={run_cmd}\n")
    # GLib (text files that open in nvim, any Terminal=true app) asks xdg-terminal-exec first
    shim = paths.HOME / ".local/bin/xdg-terminal-exec"
    if not dry and not shutil.which("xdg-terminal-exec", path="/usr/bin:/usr/local/bin") and (
            not shim.exists() or has_mark(shim.read_text(errors="replace"))):
        shim.parent.mkdir(parents=True, exist_ok=True)
        flag = "-e " if term == "alacritty" else ""
        shim.write_text(f"#!/bin/sh\n# {MARK} – opens a command in your terminal ({term})\n"
                        f'[ "$1" = "-e" ] && shift\n[ $# -eq 0 ] && exec {term}\nexec {term} {flag}"$@"\n')
        shim.chmod(0o755)
    helpers = C / "xfce4/helpers.rc"
    old = helpers.read_text(errors="replace") if helpers.exists() else ""
    # keep a choice you made in Thunar – unless it points at a terminal that isn't installed
    chosen = re.search(r"^TerminalEmulator=(.*)$", old, re.M)
    usable = chosen and exo_helper_ok(chosen.group(1).strip())
    if not usable and not dry:
        helpers.parent.mkdir(parents=True, exist_ok=True)
        rest = re.sub(r"^TerminalEmulator=.*\n?", "", old, flags=re.M)
        helpers.write_text(rest + ("" if not rest or rest.endswith("\n") else "\n")
                           + "TerminalEmulator=hyprforge-terminal\n")

    # Shell + prompt + fastfetch
    w.owned(paths.GEN_DIR / "zshrc.zsh", tpl("zsh.j2", d))
    w.owned(paths.GEN_DIR / "spaceship.zsh", tpl("spaceship.j2", d))
    if s["shell"]["zsh"]:
        w.stub(paths.HOME / ".zshrc",
               f'source "{paths.GEN_DIR}/zshrc.zsh"\n\n# Your own zsh stuff below.\n',
               "hyprforge/generated/zshrc.zsh")
        w.stub(paths.HOME / ".spaceshiprc.zsh",
               "# Your Spaceship settings – they override hyprforge's.\n"
               "# All options: https://spaceship-prompt.sh/options/\n"
               "# Example:\n#   SPACESHIP_CHAR_SYMBOL=\"λ \"\n#   SPACESHIP_DIR_TRUNC=0\n",
               "Spaceship")
    if not dry:                                     # no marker possible in a logo file
        (paths.GEN_DIR / "fastfetch-logo.txt").write_text(asc.fastfetch_logo(ctx.art_name))
    w.owned(C / "fastfetch/config.jsonc", fastfetch(ctx))
    if not dry:                                     # for wolfforge & other apps that follow the theme
        (paths.GEN_DIR / "palette.json").write_text(palette_json(ctx))

    # One font everywhere
    if s["theme"]["font_everywhere"]:
        w.owned(C / "fontconfig/conf.d/90-hyprforge.conf", fontconfig(ctx))

    # GTK (your gtk.css imports the generated colours)
    w.owned(C / "gtk-3.0/settings.ini", gtk_settings(ctx, gtk4=False))
    w.owned(C / "gtk-4.0/settings.ini", gtk_settings(ctx, gtk4=True))
    gtkcss = tpl("gtk.css.j2", d)
    for v in ("gtk-3.0", "gtk-4.0"):
        w.owned(C / v / "hyprforge.css", gtkcss)
        w.stub(C / v / "gtk.css", '@import url("hyprforge.css");\n\n/* Your own GTK rules below. */\n',
               "hyprforge.css")

    # Discord (Vesktop / Vencord / BetterDiscord) – only where such a client has been started once
    discord_css = tpl("discord.theme.css.j2", d)
    for folder, client in discord_theme_dirs():
        w.owned(folder / "hyprforge.theme.css", discord_css)
        if not dry:
            enable_discord_theme(client)

    # btop, MangoHud, cava
    w.owned(C / "btop/themes/hyprforge.theme", tpl("btop.j2", d))
    btop_conf = C / "btop/btop.conf"
    if btop_conf.exists():
        txt = btop_conf.read_text()
        if 'color_theme = "hyprforge"' not in txt:
            lines = [l for l in txt.splitlines() if not l.startswith("color_theme")]
            if not dry:
                btop_conf.write_text("\n".join(lines + ['color_theme = "hyprforge"']) + "\n")
    elif not dry:
        btop_conf.parent.mkdir(parents=True, exist_ok=True)
        btop_conf.write_text('color_theme = "hyprforge"\ntheme_background = False\nvim_keys = True\n'
                             'rounded_corners = False\n')
    w.owned(C / "MangoHud/MangoHud.conf", mangohud(ctx))
    w.owned(C / "cava/config", cava(ctx))

    # Boot screen + login (only prepared here; applying needs sudo → `hyprforge boot apply`)
    boot.prepare(ctx, w)
    cs2_theme(ctx, dry)

    w.save_manifest()
    if w.res.detached:
        w.res.notes.append(f"{len(w.res.detached)} file(s) taken over by you – hyprforge leaves them alone")
    if not dry:
        prune_backups()
    return w.res


# ── Live reload ──────────────────────────────────────────────────────
def reload(s: dict | None = None) -> list[str]:
    s = s or settings.load()
    done = []
    if compositor.running():
        ok, msg = compositor.reload()           # the config's reload hook restarts Waybar & runs `session`
        done.append("Hyprland" if ok else f"Hyprland error: {msg}")
        errs = compositor.config_errors()
        if errs:
            done.append("Hyprland reports: " + "; ".join(errs[:3]))
    if have("makoctl"):
        run(["makoctl", "reload"])
    run(["pkill", "-USR1", "-x", "kitty"])      # kitty reloads its config (Alacritty does it itself)
    if have("fc-cache"):
        subprocess.Popen(["fc-cache"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not (done and done[0] == "Hyprland"):
        session(s)                 # a reloaded Hyprland runs `hyprforge session` itself (config.reloaded) –
    return done                    # doing it here too would start hypridle twice


def apply_sounds(s: dict, ctx: Ctx) -> None:
    """Generate the sound pack and select it as the desktop's sound theme."""
    from . import sounds
    if not s["sound"]["enabled"]:
        return
    sounds.install(sounds.pack_for(s, ctx.theme.id, ctx.layout.id), float(s["sound"]["volume"]))
    if have("gsettings"):
        run(["gsettings", "set", "org.gnome.desktop.sound", "theme-name", "hyprforge"])
        run(["gsettings", "set", "org.gnome.desktop.sound", "event-sounds", "true"])


_HEX = re.compile(r"#([0-9a-fA-F]{6})\b")
_RGBA = re.compile(r"rgba\((\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\)")


def fade_css(css: str, ui: float, skip: tuple[str, ...] = ("tooltip",)) -> str:
    """Make every background in a stylesheet `ui` times as opaque (text and borders stay)."""
    if ui >= 1.0:
        return css
    def fade(line: str) -> str:
        line = _RGBA.sub(lambda m: f"rgba({m[1]}, {m[2]}, {m[3]}, {round(float(m[4]) * ui, 2)})", line)
        return _HEX.sub(lambda m: rgba("#" + m[1], round(ui, 2)), line)
    out, sel, skipping = [], "", False
    for line in css.split("\n"):
        if line.rstrip().endswith("{"):
            sel = line.strip()
            skipping = sel.startswith(skip)
        elif "{" in line and "}" in line and not skipping:
            head, _, body = line.partition("{")
            if re.search(r"background", body) and not head.strip().startswith(skip):
                body = re.sub(r"(background[\w-]*\s*:[^;]*;)", lambda m: fade(m[1]), body)
                line = head + "{" + body
        elif re.match(r"\s*background[\w-]*\s*:", line) and not skipping:
            line = fade(line)
        if line.strip() == "}":
            skipping = False
        out.append(line)
    return "\n".join(out)


SCREENSHARE_STAMP = paths.STATE_DIR / "portal-config.sha"


def fix_screenshare(force: bool = False) -> None:
    """Screen share fixes that need no root: Flatpak clients run on Wayland with PipeWire access
    (Vesktop, Discord), and the portals restart whenever their config changed."""
    import hashlib
    cfgs = [C / "xdg-desktop-portal/hyprland-portals.conf", C / "hypr/xdph.conf"]
    sha = hashlib.sha1(b"".join(p.read_bytes() for p in cfgs if p.exists())).hexdigest()
    try:
        old = SCREENSHARE_STAMP.read_text().strip()
    except OSError:
        old = ""
    # only inside Hyprland: elsewhere (say, still in Sway while switching) Hyprland's portal can't run
    if (force or sha != old) and have("systemctl") and compositor.running():
        run(["systemctl", "--user", "restart", "xdg-desktop-portal-hyprland", "xdg-desktop-portal"], timeout=20)
        try:
            SCREENSHARE_STAMP.parent.mkdir(parents=True, exist_ok=True)
            SCREENSHARE_STAMP.write_text(sha)
        except OSError:
            pass
    if not have("flatpak"):
        return
    for app in ("dev.vencord.Vesktop", "com.discordapp.Discord"):
        # no `flatpak list` on every session start: look at the folders, and only act once
        installed = any((d / "app" / app).is_dir() for d in (Path("/var/lib/flatpak"), paths.XDG_DATA / "flatpak"))
        try:
            done = "pipewire-0" in (paths.XDG_DATA / "flatpak/overrides" / app).read_text()
        except OSError:
            done = False
        if installed and (force or not done):
            from .discordshare import flatpak_override
            flatpak_override(app)


def screenshare_check(fix: bool = True) -> int:
    """`hyprforge screenshare` – what screen sharing needs, checked one by one (and repaired)."""
    ok_all = True

    def line(ok: bool, text: str, hint: str = "") -> None:
        nonlocal ok_all
        ok_all &= ok
        print(("  ✓ " if ok else "  ✗ ") + text + ("" if ok or not hint else f"\n      → {hint}"))

    print("Screen sharing (Discord/Vesktop, browsers, OBS) on Hyprland:\n")
    env = run(["systemctl", "--user", "show-environment"]).stdout if have("systemctl") else ""
    line("XDG_CURRENT_DESKTOP=Hyprland" in env, "the portals know they run on Hyprland (XDG_CURRENT_DESKTOP)",
         "log out and in again – Hyprland exports it at login")
    line("WAYLAND_DISPLAY=" in env, "the portals can reach Wayland (WAYLAND_DISPLAY)", "log out and in again")
    for pkg in ("xdg-desktop-portal", "xdg-desktop-portal-hyprland", "xdg-desktop-portal-gtk", "pipewire", "wireplumber"):
        line(run(["rpm", "-q", pkg]).returncode == 0, f"{pkg} installed", f"sudo dnf install {pkg}")
    for svc in ("pipewire", "wireplumber"):
        line(run(["systemctl", "--user", "is-active", svc]).stdout.strip() == "active", f"{svc} running",
             f"systemctl --user restart {svc}")
    line((C / "xdg-desktop-portal/hyprland-portals.conf").exists(),
         "screen sharing goes to Hyprland's portal (hyprland-portals.conf)", "hyprforge apply")
    if fix:
        print("\nRestarting the portals and fixing Flatpak permissions …")
        fix_screenshare(force=True)
    for svc in ("xdg-desktop-portal", "xdg-desktop-portal-hyprland"):
        r = run(["systemctl", "--user", "is-active", svc])
        line(r.stdout.strip() == "active", f"{svc} running", f"journalctl --user -u {svc} -n 30   shows why")
    other = [p.name for p in Path("/usr/share/xdg-desktop-portal/portals").glob("*.portal")
             if p.stem in ("gnome", "kde", "wlr", "cosmic", "lxqt")]
    line(not other, "no other desktop's portal competes for screen sharing",
         f"{', '.join(other)} installed – fine as long as hyprland-portals.conf exists (it does after apply)")
    kind = vesktop_kind()
    line(bool(kind), f"Vesktop found ({kind or 'not installed'})", "install it from hyprforge's app list")
    if have("flatpak"):
        apps = run(["flatpak", "list", "--app", "--columns=application"]).stdout.split()
        if "dev.vencord.Vesktop" in apps:
            o = run(["flatpak", "override", "--user", "--show", "dev.vencord.Vesktop"]).stdout
            line("pipewire-0" in o and "wayland" in o, "Vesktop (Flatpak) may use PipeWire and Wayland")
    print("\n" + ("All good. Quit Vesktop/Discord completely (also from the tray) and start it again." if ok_all else
                  "Fix the ✗ lines, then quit Vesktop/Discord completely and start it again."))
    print("\nStill nothing? Test the system part on its own: open\n"
          "  https://mozilla.github.io/webrtc-landing/gum_test.html  in LibreWolf → “Screen”.\n"
          "Works there but not in Vesktop → it's Vesktop; fails there too → it's the portal.\n"
          "`hyprforge screenshare --report` writes everything needed to find the cause into one file.")
    return 0 if ok_all else 1


def vesktop_kind() -> str:
    if have("flatpak") and "dev.vencord.Vesktop" in run(["flatpak", "list", "--app", "--columns=application"]).stdout.split():
        return "Flatpak"
    if run(["rpm", "-q", "vesktop"]).returncode == 0:
        return "RPM"
    if have("vesktop"):
        return "other (" + (shutil.which("vesktop") or "") + ")"
    return ""


def screenshare_report() -> int:
    """`hyprforge screenshare --report` – one text file with everything that decides whether screen
    sharing works. Contains no passwords or tokens (only versions, service logs and config files)."""
    out = paths.HOME / "hyprforge-screenshare-report.txt"
    parts: list[str] = []

    def sec(title: str, cmd: list[str] | None = None, text: str | None = None) -> None:
        if cmd is not None:
            if not have(cmd[0]):
                text = f"({cmd[0]} not installed)"
            else:
                r = run(cmd, timeout=20)
                text = (r.stdout + r.stderr).strip() or f"(no output, exit {r.returncode})"
        parts.append(f"===== {title} =====\n{text}\n")

    sec("versions", ["rpm", "-q", "hyprland", "xdg-desktop-portal", "xdg-desktop-portal-hyprland",
                     "xdg-desktop-portal-gtk", "pipewire", "wireplumber", "vesktop"])
    sec("vesktop install", text=vesktop_kind() or "not found")
    sec("session environment", ["systemctl", "--user", "show-environment"])
    sec("portal backends", text="\n".join(sorted(p.name for p in Path("/usr/share/xdg-desktop-portal/portals").glob("*"))))
    for f in [C / "xdg-desktop-portal/hyprland-portals.conf", C / "xdg-desktop-portal/portals.conf",
              C / "hypr/xdph.conf", Path("/usr/share/xdg-desktop-portal/hyprland-portals.conf")]:
        sec(str(f), text=f.read_text() if f.exists() else "(missing)")
    sec("ScreenCast portal on the bus", ["busctl", "--user", "get-property", "org.freedesktop.portal.Desktop",
                                          "/org/freedesktop/portal/desktop", "org.freedesktop.portal.ScreenCast",
                                          "AvailableSourceTypes"])
    for svc in ("xdg-desktop-portal", "xdg-desktop-portal-hyprland", "xdg-desktop-portal-gtk", "pipewire", "wireplumber"):
        sec(f"journal {svc}", ["journalctl", "--user", "-u", svc, "-n", "40", "--no-pager", "-o", "short"])
    sec("outputs", ["hyprctl", "monitors", "all"])
    if have("flatpak"):
        sec("vesktop flatpak overrides", ["flatpak", "override", "--user", "--show", "dev.vencord.Vesktop"])
        sec("vesktop flatpak permissions", ["flatpak", "info", "--show-permissions", "dev.vencord.Vesktop"])
    for f in (paths.HOME / ".config/vesktop/settings.json",
              paths.HOME / ".var/app/dev.vencord.Vesktop/config/vesktop/settings.json"):
        if f.exists():
            try:                                  # only Vesktop's own switches, nothing personal
                data = json.loads(f.read_text())
                keep = {k: v for k, v in data.items() if not isinstance(v, (dict, list)) and "token" not in k.lower()}
                sec(str(f), text=json.dumps(keep, indent=1))
            except ValueError:
                sec(str(f), text="(unreadable)")
    atomic_write(out, "\n".join(parts))
    print(f"Written: {out}\nSend this file (it holds versions, service logs and config files – no passwords).")
    return 0


def _step(name: str, fn, *args) -> None:
    """One part of the session start; a failure is logged and never stops the others."""
    try:
        fn(*args)
    except Exception as e:                       # noqa: BLE001 – keep the session going
        from . import screensaver
        screensaver.log(f"session: {name} failed: {type(e).__name__}: {e}")


def clear_stale_gamemode() -> None:
    """Gaming mode is per Hyprland session: a flag left over from before a reboot/logout would keep
    the idle/lock/screensaver chain off for good."""
    flag = paths.GEN_DIR / "gamemode"
    if not flag.exists():
        return
    lines = flag.read_text().splitlines()
    sock = compositor.signature()
    if len(lines) < 2 or (sock and lines[1] != sock):
        flag.unlink(missing_ok=True)


def set_gtk(ctx: "Ctx") -> None:
    s = ctx.s
    if not have("gsettings"):
        return
    iface = "org.gnome.desktop.interface"
    font = f"{ui_font(ctx)} {s['theme']['font_size']}"
    cmds = [["gsettings", "set", iface, k, v] for k, v in {
        "gtk-theme": gtk_theme(ctx), "icon-theme": icon_theme(ctx),
        "cursor-theme": s["theme"]["cursor_theme"], "cursor-size": str(s["theme"]["cursor_size"]),
        "font-name": font, "document-font-name": font,
        "monospace-font-name": f"{s['theme']['font']} {s['theme']['font_size']}",
        "color-scheme": "prefer-dark" if ctx.theme.dark else "prefer-light",
    }.items()]
    cmds.append(["gsettings", "set", "org.gnome.desktop.wm.preferences", "button-layout", button_layout(ctx)])
    procs = []                                   # nine settings at once instead of one after another
    for c in cmds:
        try:
            procs.append(subprocess.Popen(c, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        except OSError:
            pass
    for p in procs:
        try:
            p.wait(timeout=5)                    # dconf may still be starting at login
        except subprocess.TimeoutExpired:
            p.kill()


def session(s: dict | None = None) -> None:
    """Runs at Hyprland start, after every reload and after every change. Idle/lock/screensaver come
    first – nothing that follows (GTK settings, portals, sounds) may keep them from starting."""
    s = s or settings.load()
    _step("gaming flag", clear_stale_gamemode)
    _step("hypridle", restart_idle, s)
    ctx = make_ctx(s)
    _step("gtk", set_gtk, ctx)
    _step("screen sharing", fix_screenshare)
    _step("primary output", set_primary_output, s)
    _step("sounds", apply_sounds, s, ctx)
    from . import backup, migrate
    _step("backup", backup.auto_run, s)
    _step("switch from Sway", migrate.offer_finish_switch, s)


def set_primary_output(s: dict) -> None:
    """XWayland only knows one 'primary' monitor – games open there. Point it at the main screen."""
    want = s["display"].get("primary")
    if not want or not have("xrandr") or not compositor.running():
        return
    for o in compositor.outputs():
        ident = " ".join(x for x in (o.get("make"), o.get("model"), o.get("serial")) if x and x != "Unknown")
        if want in (ident, o.get("name"), o.get("description")):
            run(["xrandr", "--output", o["name"], "--primary"])
            return


def hypridle_conf(s: dict) -> str:
    """~/.config/hypr/hypridle.conf from Settings → Power & lock. With a screensaver, the saver starts at
    "lock after" and the first key press / mouse move locks and closes it (see screensaver.py)."""
    p = s["power"]
    lock = "pidof hyprlock || hyprlock"
    out = [f"# {MARK} – Settings → Power & lock",
           "general {",
           f"    lock_cmd = {lock}",
           "    unlock_cmd = pkill -USR1 hyprlock",
           f"    before_sleep_cmd = {'loginctl lock-session' if p['lock_before_sleep'] else ''}",
           "    after_sleep_cmd = hyprctl dispatch 'hl.dsp.dpms({ action = \"on\" })'",
           "    ignore_dbus_inhibit = false",
           "}", ""]
    if p["lock_after"] > 0 and p.get("screensaver", "off") != "off":
        out += ["listener {", f"    timeout = {p['lock_after'] * 60}", f"    on-timeout = {LAUNCHER} screensaver start",
                f"    on-resume = {LAUNCHER} screensaver wake", "}", ""]
    elif p["lock_after"] > 0:
        out += ["listener {", f"    timeout = {p['lock_after'] * 60}", "    on-timeout = loginctl lock-session", "}", ""]
    if p["screen_off_after"] > 0:
        out += ["listener {", f"    timeout = {p['screen_off_after'] * 60}",
                "    on-timeout = hyprctl dispatch 'hl.dsp.dpms({ action = \"off\" })'",
                "    on-resume = hyprctl dispatch 'hl.dsp.dpms({ action = \"on\" })'", "}", ""]
    if p["suspend_after"] > 0:
        out += ["listener {", f"    timeout = {p['suspend_after'] * 60}", "    on-timeout = systemctl suspend", "}", ""]
    return "\n".join(out) + "\n"


def restart_idle(s: dict) -> None:
    """hypridle reads hypridle.conf at start – restart it so changed timeouts apply."""
    if not (compositor.running() and have("hypridle")):
        return
    from . import screensaver
    if (paths.GEN_DIR / "gamemode").exists():
        screensaver.log("hypridle not started: gaming mode is on")
        return                              # no locking in gaming mode
    run(["pkill", "-x", "hypridle"])
    subprocess.Popen(["hypridle"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    screensaver.log("hypridle started (Settings → Power & lock)")


def lock_wallpaper(ctx: "Ctx") -> str:
    """What hyprlock shows behind the clock: the wallpaper picture (blurred), else the theme colour."""
    if ctx.wallpaper_kind == "image" and ctx.wallpaper_path.endswith((".png", ".jpg", ".jpeg", ".webp")):
        return ctx.wallpaper_path
    return ""


def apply(s: dict | None = None, live: bool = True, note: str = "") -> Result:
    s = s or settings.load()
    res = render_all(s)
    if not res.errors:
        try:                                         # keep this version for Undo (never blocks applying)
            from . import history
            history.record(s, note)
        except Exception as e:                       # noqa: BLE001
            res.notes.append(f"history: {e}")
    if live and not res.errors:
        res.notes += [f"reloaded: {x}" for x in reload(s)]
        follow_browser(res)
        sync_scan_timer(s, res)
    return res


def sync_scan_timer(s: dict, res: Result) -> None:
    """Weekly malware scan on/off (systemd user timer) – follows Settings → Security."""
    from . import security
    sec = s.get("security", {})
    want = bool(sec.get("weekly_scan")) and security.have("clamscan")
    timer = security.UNIT_DIR / "hyprforge-scan.timer"
    svc = security.UNIT_DIR / "hyprforge-scan.service"
    target = sec.get("weekly_target", "downloads")
    current = svc.read_text() if svc.exists() else ""
    if want and (not timer.exists() or f"scan {target} " not in current):
        security.set_weekly(True, LAUNCHER, target)
        res.notes.append(f"weekly malware scan on ({target})")
    elif not want and timer.exists():
        security.set_weekly(False, LAUNCHER)
        res.notes.append("weekly malware scan off")


def follow_browser(res: Result) -> None:
    """LibreWolf follows the theme too when wolfforge is installed (applies at its next start)."""
    exe = shutil.which("wolfforge") or str(paths.HOME / ".local/bin/wolfforge")
    if Path(exe).exists() and (paths.XDG_CONFIG / "wolfforge").is_dir():
        subprocess.Popen([exe, "apply", "--quiet"], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        res.notes.append("LibreWolf theme updated (wolfforge)")
