"""~/.config/hypr/hyprland.lua from your settings, theme and layout (Hyprland 0.57+, Lua config).

Built from Python data, not a text template: every value goes through lua() so quoting is always
right, and the tests run the result against Hyprland's real option/rule/dispatcher names
(tests/data/hyprland-api.json, made by scripts/hypr_api.py from the Hyprland sources).

What Hyprland adds over a plain tiling setup – all from the theme:
  * transparency: focused/other window opacity, blurred see-through bar, launcher, notifications
  * blur styles (kawase, acrylic, frost …) tinted with the theme colours
  * a motion set per bar layout (calm, classic, aero, terminal, gothic, chrome, playful)
  * gradient borders, shadows and an inner glow that fit the layout
"""
from __future__ import annotations

import re
from typing import Any

from . import layouts, paths, settings

MARK = "hyprforge generated"
CONNECTOR = re.compile(r"^(?:[A-Za-z]+-)+\d+$")          # DP-1, HDMI-A-1, eDP-1 …
TRANSFORMS = ["normal", "90", "180", "270", "flipped", "flipped-90", "flipped-180", "flipped-270"]


# ── Lua values ───────────────────────────────────────────────────────
class Raw(str):
    """Lua code that is inserted as it is (a dispatcher call, a function)."""


_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def lua(v: Any, indent: int = 0) -> str:
    """Python value → Lua literal. Dicts with more than a few entries are spread over lines."""
    pad = "    " * indent
    if isinstance(v, Raw):
        return str(v)
    if v is None:
        return "nil"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return repr(round(v, 4))
    if isinstance(v, str):
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    if isinstance(v, (list, tuple)):
        return "{ " + ", ".join(lua(x, indent) for x in v) + " }" if v else "{}"
    if isinstance(v, dict):
        if not v:
            return "{}"
        parts = [(k if _IDENT.match(k) else f'[{lua(k)}]') + " = " + lua(x, indent + 1) for k, x in v.items()]
        one = "{ " + ", ".join(parts) + " }"
        if len(one) <= 100 and "\n" not in one:
            return one
        return "{\n" + "".join(f"{pad}    {p},\n" for p in parts) + pad + "}"
    raise TypeError(f"no Lua form for {type(v).__name__}")


def col(color: str, alpha: float = 1.0) -> str:
    """'#rrggbb' → Hyprland's 'rgba(rrggbbaa)'."""
    return f"rgba({color.lstrip('#').lower()}{round(max(0.0, min(1.0, alpha)) * 255):02x})"


def hl(fn: str, *args: Any) -> str:
    return f"hl.{fn}(" + ", ".join(lua(a) for a in args) + ")"


# ── Keys ─────────────────────────────────────────────────────────────
MODS = {"mod4": "SUPER", "super": "SUPER", "mod1": "ALT", "alt": "ALT", "shift": "SHIFT",
        "ctrl": "CTRL", "control": "CTRL", "mod5": "MOD5", "mod3": "MOD3", "mod2": "MOD2"}


def key(spec: str, mod: str) -> str:
    """'$mod+Shift+Return' → 'SUPER + SHIFT + Return' (keys as xkb names, modifiers upper case)."""
    out = []
    for part in [p.strip() for p in spec.split("+") if p.strip()]:
        if part == "$mod":
            part = mod
        out.append(MODS.get(part.lower(), part))
    return " + ".join(out)


FOCUS_MODE = Raw("""function()
        local w = hl.get_active_window()
        if w and w.floating then
            hl.dispatch(hl.dsp.window.cycle_next({ tiled = true }))
        else
            hl.dispatch(hl.dsp.window.cycle_next({ floating = true }))
        end
    end""")
ZOOM = Raw("""function()
        local z = hl.get_config("cursor.zoom_factor") or 1
        hl.config({ cursor = { zoom_factor = (z > 1.05) and 1.0 or 2.0 } })
    end""")


def action(cmd: str, repl: dict[str, str]) -> Raw:
    """A KEY_ACTIONS command → what hl.bind gets."""
    for k, v in repl.items():
        cmd = cmd.replace(k, v)
    if cmd.startswith("exec "):
        return Raw(hl("dsp.exec_cmd", cmd[5:].strip()))
    if cmd == "focus_mode":
        return FOCUS_MODE
    if cmd == "zoom":
        return ZOOM
    if cmd.startswith("hl.dsp."):
        return Raw(cmd)
    return Raw(hl("dsp.exec_cmd", cmd))            # a plain command from an older settings file


# ── Motion sets ─────────────────────────────────────────────────────
CURVES: dict[str, dict] = {
    "easeOutQuint": {"type": "bezier", "points": [[0.23, 1.0], [0.32, 1.0]]},
    "easeInOutCubic": {"type": "bezier", "points": [[0.65, 0.05], [0.36, 1.0]]},
    "linear": {"type": "bezier", "points": [[0.0, 0.0], [1.0, 1.0]]},
    "almostLinear": {"type": "bezier", "points": [[0.5, 0.5], [0.75, 1.0]]},
    "quick": {"type": "bezier", "points": [[0.15, 0.0], [0.1, 1.0]]},
    "overshoot": {"type": "bezier", "points": [[0.05, 0.9], [0.1, 1.08]]},
    "glide": {"type": "bezier", "points": [[0.25, 0.75], [0.15, 1.0]]},
    "easy": {"type": "spring", "mass": 1, "stiffness": 238.12, "damping": 24.21},
    "bouncy": {"type": "spring", "mass": 1, "stiffness": 170.0, "damping": 13.0},
}

# leaf: (speed in 1/10 s, curve, style)  – a missing leaf inherits from its parent
MOTION: dict[str, dict[str, tuple[float, str, str]]] = {
    "calm": {       # Hyprland's own defaults, slightly quicker
        "global": (8, "easeOutQuint", ""), "border": (5, "easeOutQuint", ""),
        "windows": (4.5, "easy", ""), "windowsIn": (4, "easy", "popin 87%"), "windowsOut": (1.5, "linear", "popin 87%"),
        "fade": (3, "quick", ""), "fadeIn": (1.7, "almostLinear", ""), "fadeOut": (1.4, "almostLinear", ""),
        "layers": (3.8, "easeOutQuint", ""), "layersIn": (3.5, "easeOutQuint", "fade"), "layersOut": (1.5, "linear", "fade"),
        "workspaces": (2, "almostLinear", "fade"),
    },
    "classic": {    # 98/XP: windows simply appear – just enough motion to follow the eye
        "global": (2, "quick", ""), "border": (1, "linear", ""),
        "windows": (1.6, "quick", ""), "windowsIn": (1.4, "quick", "popin 96%"), "windowsOut": (1, "linear", "popin 96%"),
        "fade": (1.2, "quick", ""), "layers": (1.2, "quick", ""), "layersIn": (1.2, "quick", "fade"),
        "layersOut": (0.8, "linear", "fade"), "workspaces": (1.2, "quick", "fade"),
    },
    "aero": {       # glass: windows zoom in softly, workspaces slide and fade
        "global": (6, "easeOutQuint", ""), "border": (4, "easeOutQuint", ""),
        "windows": (5, "easy", ""), "windowsIn": (4.5, "easy", "popin 80%"), "windowsOut": (2.2, "easeInOutCubic", "popin 85%"),
        "windowsMove": (4, "easy", ""),
        "fade": (3, "quick", ""), "fadeIn": (2.2, "almostLinear", ""), "fadeOut": (2, "almostLinear", ""),
        "layersIn": (3.5, "easeOutQuint", "popin 90%"), "layersOut": (1.8, "easeInOutCubic", "fade"),
        "workspaces": (4, "glide", "slidefade 15%"), "specialWorkspace": (3.5, "glide", "slidefadevert 20%"),
    },
    "terminal": {   # Wired: hard, linear cuts
        "global": (2, "linear", ""), "border": (0.6, "linear", ""),
        "windows": (2, "quick", ""), "windowsIn": (1.8, "linear", "slide"), "windowsOut": (1.4, "linear", "slide"),
        "fade": (1, "linear", ""), "layersIn": (1.4, "linear", "slide"), "layersOut": (1, "linear", "slide"),
        "workspaces": (2, "linear", "slide"), "specialWorkspace": (1.8, "linear", "slidevert"),
    },
    "gothic": {     # Cathedral, Dread: slow, heavy fades
        "global": (8, "easeInOutCubic", ""), "border": (8, "easeInOutCubic", ""),
        "windows": (6, "easeOutQuint", ""), "windowsIn": (6, "easeOutQuint", "popin 95%"),
        "windowsOut": (4, "easeInOutCubic", "popin 95%"),
        "fade": (5, "almostLinear", ""), "fadeIn": (5, "almostLinear", ""), "fadeOut": (4, "almostLinear", ""),
        "fadeDim": (6, "almostLinear", ""),
        "layersIn": (5, "easeOutQuint", "fade"), "layersOut": (3, "almostLinear", "fade"),
        "workspaces": (5, "easeInOutCubic", "slidefadevert 20%"),
    },
    "chrome": {     # Metalheart: parts snap in with a little overshoot, chrome border catches the light
        "global": (5, "easeOutQuint", ""), "border": (3, "easeOutQuint", ""), "borderangle": (30, "easeOutQuint", "once"),
        "windows": (4, "bouncy", ""), "windowsIn": (4, "overshoot", "popin 70%"),
        "windowsOut": (2, "easeInOutCubic", "popin 80%"), "windowsMove": (4, "bouncy", ""),
        "fade": (2.5, "quick", ""), "layersIn": (3, "overshoot", "popin 85%"), "layersOut": (1.5, "linear", "fade"),
        "workspaces": (3.5, "overshoot", "slidefade 20%"),
    },
    "playful": {    # windows fold out like GNOME's, everything bounces
        "global": (6, "bouncy", ""), "border": (4, "easeOutQuint", ""),
        "windows": (5, "bouncy", ""), "windowsIn": (5, "bouncy", "gnomed"), "windowsOut": (3, "easeInOutCubic", "gnomed"),
        "fade": (3, "quick", ""), "layersIn": (4, "bouncy", "popin 70%"), "layersOut": (2, "easeInOutCubic", "fade"),
        "workspaces": (5, "bouncy", "slide"), "specialWorkspace": (4, "bouncy", "slidevert"),
    },
}
LAYOUT_MOTION = {
    "modern": "aero", "glass": "aero", "win7": "aero", "win11": "aero",
    "win98": "classic", "winxp": "classic",
    "wired": "terminal", "cathedral": "gothic", "dread": "gothic", "metalheart": "chrome",
    "solid": "calm", "minimal": "calm", "sidebar": "calm", "touch": "calm",
}


def motion_name(s: dict, layout_id: str) -> str:
    want = s["look"].get("animations", "auto")
    if want != "auto":
        return want
    mine = layouts.custom(s["bar"]["layout"])
    base = mine["base"] if mine else layout_id
    return LAYOUT_MOTION.get(base, "calm")


# ── The layout's character: border, shadow, glow ───────────────────
def frame(ctx) -> dict:
    """Border gradient, shadow and inner glow for the active layout (from the theme colours)."""
    from .render import bevel, mix
    c, s = ctx.c, ctx.s
    lay = layouts.custom(s["bar"]["layout"])["base"] if layouts.custom(s["bar"]["layout"]) else ctx.layout.id
    grad = s["look"].get("fx_border_gradient", True)
    chrome = mix(c["text"], "#ffffff", 0.6)
    border: Any = {"colors": [col(c["accent"]), col(c["accent2"])], "angle": 45}
    shadow = {"range": 18, "render_power": 3, "color": col(c["crust"], 0.55), "color_inactive": col(c["crust"], 0.3),
              "offset": [0, 4]}
    glow = None
    if lay in ("win98", "winxp"):
        bv = bevel(c)
        border = {"colors": [col(bv["hi"]), col(bv["lo"])], "angle": 135} if lay == "win98" else \
            {"colors": [col(mix(c["accent"], "#ffffff", 0.3)), col(c["accent"])], "angle": 90}
        shadow = {"range": 3, "render_power": 4, "sharp": True, "color": col("#000000", 0.45),
                  "color_inactive": col("#000000", 0.3), "offset": [3, 3]}
    elif lay in ("glass", "win7"):
        border = {"colors": [col(c["text"], 0.55), col(c["accent"], 0.85)], "angle": 120}
        shadow = {"range": 28, "render_power": 2, "color": col(c["crust"], 0.6), "color_inactive": col(c["crust"], 0.35),
                  "offset": [0, 8]}
    elif lay in ("modern", "win11"):
        shadow = {"range": 24, "render_power": 2, "color": col(c["crust"], 0.5), "color_inactive": col(c["crust"], 0.3),
                  "offset": [0, 6]}
    elif lay == "wired":
        border = col(c["accent"])
        shadow = {"range": 12, "render_power": 3, "color": col(c["accent"], 0.3), "color_inactive": col(c["crust"], 0.0),
                  "offset": [0, 0]}
        glow = {"range": 4, "render_power": 3, "color": col(c["accent"], 0.18), "color_inactive": col(c["accent"], 0.0)}
    elif lay == "cathedral":
        border = {"colors": [col(c["accent"]), col(c["accent2"]), col(c["accent"])], "angle": 90}
        shadow = {"range": 24, "render_power": 3, "color": col(c["crust"], 0.8), "color_inactive": col(c["crust"], 0.5),
                  "offset": [0, 6]}
        glow = {"range": 8, "render_power": 3, "color": col(c["accent2"], 0.22), "color_inactive": col(c["accent2"], 0.0)}
    elif lay == "dread":
        border = {"colors": [col(c["red"]), col(mix(c["red"], c["crust"], 0.55))], "angle": 90}
        shadow = {"range": 22, "render_power": 3, "color": col(c["red"], 0.3), "color_inactive": col(c["crust"], 0.6),
                  "offset": [0, 0]}
        glow = {"range": 10, "render_power": 3, "color": col(c["red"], 0.28), "color_inactive": col(c["red"], 0.0)}
    elif lay == "metalheart":
        border = {"colors": [col(chrome), col(c["accent"]), col(chrome)], "angle": 90}
        shadow = {"range": 16, "render_power": 3, "color": col(c["accent"], 0.45), "color_inactive": col(c["crust"], 0.5),
                  "offset": [0, 0]}
        glow = {"range": 6, "render_power": 3, "color": col(c["accent"], 0.35), "color_inactive": col(c["accent"], 0.0)}
    if not grad:
        border = col(c["accent"])
    return {"border": border, "shadow": shadow, "glow": glow, "layout": lay}


# ── Window rules ─────────────────────────────────────────────────────
OPAQUE = "1.0 override 1.0 override 1.0 override"


def window_rules(s: dict) -> list[dict]:
    """In order – later rules win. Classes are Wayland app ids (or X11 classes for XWayland apps)."""
    tearing = bool(s["display"].get("allow_tearing"))
    rules: list[dict] = []
    if s["look"]["tiling_only"]:
        rules.append({"name": "hf-tiling-only", "match": {"class": ".*"}, "tile": True})
    else:
        floats = [
            ("hf-start", {"class": "^hyprforge-start$"}, {}),
            ("hf-settings", {"class": "^hyprforge-settings$"}, {"size": [1180, 780], "center": True}),
            ("hf-app", {"class": r"^(org\.hyprforge\.Studio|hyprforge-app|chrome-127\.0\.0\.1.*)$"}, {"size": [1320, 840], "center": True}),
            ("hf-btop", {"class": "^hyprforge-btop$"}, {"size": [1300, 820], "center": True}),
            ("hf-task", {"class": "^hyprforge-task$"}, {"size": [1000, 600], "center": True}),
            ("nmtui", {"class": "^nmtui$"}, {"size": [900, 650], "center": True}),
            ("pavucontrol", {"class": r"^(pavucontrol|org\.pulseaudio\.pavucontrol)$"}, {"size": [900, 600], "center": True}),
            ("nm-editor", {"class": "^nm-connection-editor$"}, {}),
            ("blueman", {"class": "^blueman-manager$"}, {}),
            ("keepassxc-dialogs", {"class": r"^org\.keepassxc\.KeePassXC$", "title": "negative:.*KeePassXC$"}, {}),
            ("imv", {"class": "^imv$"}, {}),
            ("swappy", {"class": "^swappy$"}, {}),
            ("file-dialogs", {"title": "^(Open|Save) (File|Folder|As).*"}, {}),
            ("steam-dialogs", {"class": "^steam$", "title": "negative:^Steam$"}, {}),
        ]
        for name, match, extra in floats:
            rules.append({"name": name, "match": match, "float": True} | extra)
        rules.append({"name": "pip", "match": {"title": "^Picture-in-Picture$"}, "float": True, "pin": True,
                      "keep_aspect_ratio": True})
    # always: the CS2 chat box sits on top of the fullscreen game, the screensaver covers everything
    rules.append({"name": "cs2-chat", "match": {"title": "^CS2 Chat"}, "float": True, "pin": True, "border_size": 0,
                  "no_shadow": True})
    rules.append({"name": "hf-saver", "match": {"class": "^hyprforge-saver$"}, "fullscreen": True, "border_size": 0,
                  "idle_inhibit": "none", "opacity": OPAQUE, "no_anim": True})
    # games and video never turn see-through or blurry; tearing (lower input lag) when allowed
    # steam_app_* = Proton, *.exe = Wine/Lutris/Heroic, Minecraft* = Java Minecraft (Prism …)
    rules.append({"name": "games", "match": {"class": r"^(steam_app_.*|gamescope|cs2|.*\.exe|Minecraft.*|minecraft-launcher)$"},
                  "opacity": OPAQUE,
                  "no_blur": True, "immediate": tearing, "idle_inhibit": "fullscreen"})
    rules.append({"name": "game-content", "match": {"content": "game"}, "opacity": OPAQUE, "immediate": tearing})
    rules.append({"name": "video-content", "match": {"content": "video"}, "opacity": OPAQUE})
    rules.append({"name": "players", "match": {"class": r"^(mpv|vlc|celluloid|io\.github\.celluloid_player\.Celluloid|imv)$"},
                  "opacity": OPAQUE})
    rules.append({"name": "pip-solid", "match": {"title": "^Picture-in-Picture$"}, "opacity": OPAQUE})
    if s["power"].get("inhibit_fullscreen", True):
        rules.append({"name": "no-lock-fullscreen", "match": {"class": ".*"}, "idle_inhibit": "fullscreen"})
        rules.append({"name": "hf-saver-idle", "match": {"class": "^hyprforge-saver$"}, "idle_inhibit": "none"})
    # XWayland drags (Steam, some games): the drag icon must not take focus
    rules.append({"name": "xwayland-drags", "match": {"class": "^$", "title": "^$", "xwayland": True, "float": True,
                                                      "fullscreen": False, "pin": False}, "no_focus": True})
    return rules


# ── The file ─────────────────────────────────────────────────────────
def render(ctx) -> str:
    """The whole hyprland.lua."""
    from .render import LAUNCHER, browser_cmd, btop_cmd, cs2_watcher, environment_vars, files_cmd, \
        settings_cmd, terminal_cmd
    s, c = ctx.s, ctx.c
    look, inp, disp, pw = s["look"], s["input"], s["display"], s["power"]
    mod = MODS.get(s["general"]["mod"].lower(), "SUPER")
    out: list[str] = []
    w = out.append

    w(f"-- {MARK} – changes here are overwritten the next time hyprforge applies.\n"
      "-- Your own tweaks go into ~/.config/hypr/custom.lua (loaded last, so it wins).\n"
      "-- Reload after editing: Super+Shift+C or `hyprctl reload`.")

    # Environment (cursor, toolkits) – before anything starts
    w("\n-- ── Environment ─────────────────────────────────────────────────────")
    for k, v in environment_vars(ctx).items():
        w(hl("env", k, v))

    # Monitors
    w("\n-- ── Screens ─────────────────────────────────────────────────────────")
    deck = s["cyberdeck"]["scale"] if s["cyberdeck"]["enabled"] and s["cyberdeck"]["scale"] else 0
    w(hl("monitor", {"output": "", "mode": "preferred", "position": "auto", "scale": deck or "auto"}))
    for name, o in sorted(disp["outputs"].items()):
        rule: dict[str, Any] = {"output": monitor_selector(name)}
        if not o.get("enabled", True):
            rule["disabled"] = True
        else:
            mode = str(o.get("mode") or "").removesuffix("Hz")
            rule["mode"] = mode or "preferred"
            pos = str(o.get("pos") or "").split()
            rule["position"] = f"{pos[0]}x{pos[1]}" if len(pos) == 2 else "auto"
            rule["scale"] = deck or (float(o["scale"]) if o.get("scale") else "auto")
            t = str(o.get("transform") or "normal")
            if t in TRANSFORMS and t != "normal":
                rule["transform"] = TRANSFORMS.index(t)
            rule["vrr"] = 1 if o.get("adaptive_sync") else 0
        w(hl("monitor", rule))
    if disp.get("primary"):
        w("-- main screen: workspace 1 opens there (games get it as primary via xrandr at login)")
        w(hl("workspace_rule", {"workspace": "1", "monitor": monitor_selector(disp["primary"]), "default": True}))

    # Look
    fr = frame(ctx)
    blur_n = int(look.get("fx_blur_strength", 5))
    blur: dict[str, Any] = {
        "enabled": bool(look["fx_blur"]), "size": 2 + blur_n, "passes": 1 + blur_n // 3,
        "noise": 0.012, "contrast": 0.9, "brightness": 0.85 if ctx.theme.dark else 1.0,
        "vibrancy": 0.3 if fr["layout"] in ("glass", "win7", "modern", "win11") else 0.18,
        "vibrancy_darkness": 0.2, "popups": True, "new_optimizations": True, "xray": False,
        "variant": look.get("fx_blur_style", "kawase"),
    }
    style = blur["variant"]
    if style == "acrylic":
        blur["acrylic"] = {"tint": col(c["accent"], 0.08)}
    elif style == "aurora":
        blur["aurora"] = {"color1": col(c["accent"], 0.16), "color2": col(c["accent2"], 0.48)}
    elif style == "fluid_jar":
        blur["fluid_jar"] = {"color": col(c["accent"], 0.8)}
    shadow = {"enabled": bool(look["fx_shadows"])} | fr["shadow"]
    deco: dict[str, Any] = {
        "rounding": int(look["radius"]), "rounding_power": 2.0,
        "active_opacity": float(look.get("window_opacity", 1.0)),
        "inactive_opacity": float(look.get("window_opacity_inactive", 1.0)),
        "fullscreen_opacity": 1.0,
        "dim_inactive": float(look["fx_dim_inactive"]) > 0, "dim_strength": max(0.05, float(look["fx_dim_inactive"])),
        "dim_special": 0.3,
        "blur": blur, "shadow": shadow,
        "wobble": {"enabled": bool(look.get("fx_wobble"))},
        "motion_blur": {"enabled": bool(look.get("fx_motion_blur"))},
    }
    if fr["glow"]:
        deco["glow"] = {"enabled": bool(look.get("fx_glow", True))} | fr["glow"]
    else:
        deco["glow"] = {"enabled": False}
    motion = motion_name(s, ctx.layout.id)
    general = {
        "gaps_in": int(look["gaps_inner"]), "gaps_out": int(look["gaps_outer"]),
        "border_size": int(look["border"]), "layout": look.get("tiling", "dwindle"),
        "resize_on_border": True, "allow_tearing": bool(disp.get("allow_tearing")),
        "col": {"active_border": fr["border"], "inactive_border": col(c["surface2"], 0.67),
                "nogroup_border": col(c["surface"]), "nogroup_border_active": col(c["red"])},
        "snap": {"enabled": True, "respect_gaps": True},
    }
    group = {
        "col": {"border_active": col(c["accent"]), "border_inactive": col(c["surface2"]),
                "border_locked_active": col(c["red"]), "border_locked_inactive": col(c["surface"])},
        "groupbar": {"font_family": s["theme"]["font"], "font_size": max(8, s["theme"]["font_size"]),
                     "height": max(16, s["theme"]["font_size"] + 8), "gradients": True, "render_titles": True,
                     "rounding": min(int(look["radius"]), 8), "gradient_rounding": min(int(look["radius"]), 8),
                     "text_color": col(ctx._on(c["accent"], c["crust"])), "text_color_inactive": col(c["subtext"]),
                     "col": {"active": col(c["accent"], 0.9), "inactive": col(c["surface"], 0.8),
                             "locked_active": col(c["red"], 0.9), "locked_inactive": col(c["surface"], 0.8)}},
    }
    w("\n-- ── Look ────────────────────────────────────────────────────────────")
    w("hl.config(" + lua({
        "general": general, "decoration": deco, "group": group,
        "animations": {"enabled": motion != "off", "workspace_wraparound": False},
        "dwindle": {"preserve_split": True},
        "master": {"new_status": "slave", "mfact": 0.55},
        "scrolling": {"fullscreen_on_one_column": True},
        "misc": {"disable_hyprland_logo": True, "force_default_wallpaper": 0, "disable_splash_rendering": True,
                 "background_color": col(c["base"]), "font_family": s["theme"]["font"],
                 "disable_autoreload": True,                 # hyprforge reloads when you apply
                 "key_press_enables_dpms": True, "mouse_move_enables_dpms": True,
                 "focus_on_activate": False, "middle_click_paste": True, "enable_swallow": False,
                 "on_focus_under_fullscreen": 2, "vrr": 0},
        "cursor": {"no_warps": True, "warp_on_monitor_change": 2, "hide_on_key_press": False},
        "binds": {"workspace_back_and_forth": 1, "allow_workspace_cycles": False},
        "input": {
            "kb_layout": inp["kb_layout"], "kb_variant": inp["kb_variant"], "kb_options": inp["kb_options"],
            "numlock_by_default": bool(inp["numlock"]),
            "repeat_rate": int(inp["repeat_rate"]), "repeat_delay": int(inp["repeat_delay"]),
            "accel_profile": inp["mouse_accel_profile"], "sensitivity": float(inp["mouse_speed"]),
            "follow_mouse": 1, "float_switch_override_focus": 1,
            "touchpad": {"tap_to_click": bool(inp["touchpad_tap"]), "natural_scroll": bool(inp["touchpad_natural"]),
                         "disable_while_typing": bool(inp["touchpad_dwt"]), "middle_button_emulation": True,
                         "clickfinger_behavior": False},
        },
        "gestures": {"workspace_swipe_create_new": False, "workspace_swipe_cancel_ratio": 0.4},
        "layers": {"allow_new_top_layers_over_existing_fullscreen": True},
        "ecosystem": {"no_update_news": False},
    }) + ")")

    # Motion
    w(f"\n-- ── Motion: {motion} ───────────────────────────────────────────────────")
    if motion != "off":
        speed = max(0.25, min(3.0, float(look.get("anim_speed", 1.0))))
        preset = dict(MOTION.get(motion, MOTION["calm"]))
        if look.get("fx_border_spin") and look.get("fx_border_gradient", True):
            preset["borderangle"] = (60, "linear", "loop")
        used = {v[1] for v in preset.values()}
        for name, curve in CURVES.items():
            if name in used:
                w(hl("curve", name, curve))
        for leaf, (sp, curve, style) in preset.items():
            a: dict[str, Any] = {"leaf": leaf, "enabled": True, "speed": round(max(0.1, min(100.0, sp / speed)), 2)}
            a["spring" if CURVES[curve]["type"] == "spring" else "bezier"] = curve
            if style:
                a["style"] = style
            w(hl("animation", a))

    # Layers: the bar, launcher and notifications get the blur; slurp's selection never animates
    w("\n-- ── Bar, launcher, notifications ────────────────────────────────────")
    if look["fx_blur"]:
        w(hl("layer_rule", {"name": "hf-blur", "match": {"namespace": "^(waybar|rofi|notifications|hyprforge-.*|cs2translate)$"},
                            "blur": True, "blur_popups": True, "ignore_alpha": 0.12}))
    launcher_anim = {"terminal": "slide", "classic": "fade", "gothic": "fade"}.get(motion, "popin 90%")
    w(hl("layer_rule", {"name": "hf-launcher", "match": {"namespace": "^rofi$"}, "animation": launcher_anim}))
    w(hl("layer_rule", {"name": "hf-quiet", "match": {"namespace": "^(selection|hyprpicker|hyprforge-widgets)$"},
                        "no_anim": True}))
    w(hl("layer_rule", {"name": "hf-saver-top", "match": {"namespace": "^hyprforge-saver$"}, "no_anim": True}))

    # Workspaces
    w("\n-- ── Workspaces ──────────────────────────────────────────────────────")
    if look["smart_gaps"]:
        w("-- a single window takes the whole screen: no gaps, no border, square corners")
        w(hl("workspace_rule", {"workspace": "w[tv1]", "gaps_out": 0, "gaps_in": 0}))
        w(hl("workspace_rule", {"workspace": "f[1]", "gaps_out": 0, "gaps_in": 0}))
        w(hl("window_rule", {"name": "hf-solo", "match": {"float": False, "workspace": "w[tv1]"},
                             "border_size": 0, "rounding": 0}))
        w(hl("window_rule", {"name": "hf-solo-max", "match": {"float": False, "workspace": "f[1]"},
                             "border_size": 0, "rounding": 0}))

    # Window rules
    w("\n-- ── Windows ─────────────────────────────────────────────────────────")
    for r in window_rules(s):
        w(hl("window_rule", r))

    # Keys
    w("\n-- ── Shortcuts ───────────────────────────────────────────────────────")
    repl = {"{term}": terminal_cmd(s), "{browser}": browser_cmd(s), "{files}": files_cmd(s), "{btop}": btop_cmd(s),
            "{settings_page}": settings_cmd(s, "@@").replace("@@", ""), "{settings}": settings_cmd(s),
            "{sf}": LAUNCHER}
    used: set[str] = set()
    for _aid, label, spec, cmd in settings.keybinds(s):
        if not spec.strip():
            continue
        k = key(spec, mod)
        used.add(k.upper())
        w(f"-- {label}")
        w(f"hl.bind({lua(k)}, {action(cmd, repl)})")
    w("\n-- move focus / windows: vim keys (h j k l) and the arrow keys")
    for k_, d in [("h", "left"), ("j", "down"), ("k", "up"), ("l", "right"),
                  ("Left", "left"), ("Down", "down"), ("Up", "up"), ("Right", "right")]:
        a, b = key(f"$mod+{k_}", mod), key(f"$mod+Shift+{k_}", mod)
        if a.upper() not in used:
            w(f"hl.bind({lua(a)}, {hl('dsp.focus', {'direction': d})})")
        if b.upper() not in used:
            w(f"hl.bind({lua(b)}, {hl('dsp.window.move', {'direction': d})})")
    w("\n-- workspaces 1–10 (the window moves, you stay)")
    w("for i = 1, 10 do\n"
      f"    hl.bind({lua(mod)} .. \" + \" .. (i % 10), hl.dsp.focus({{ workspace = tostring(i) }}))\n"
      f"    hl.bind({lua(mod)} .. \" + SHIFT + \" .. (i % 10), hl.dsp.window.move({{ workspace = tostring(i), follow = false }}))\n"
      "end")
    w(f"hl.bind({lua(mod + ' + mouse_down')}, hl.dsp.focus({{ workspace = \"e+1\" }}))")
    w(f"hl.bind({lua(mod + ' + mouse_up')}, hl.dsp.focus({{ workspace = \"e-1\" }}))")
    w("\n-- drag windows with the main key held: left button moves, right button resizes")
    w(f"hl.bind({lua(mod + ' + mouse:272')}, hl.dsp.window.drag(), {{ mouse = true }})")
    w(f"hl.bind({lua(mod + ' + mouse:273')}, hl.dsp.window.resize(), {{ mouse = true }})")
    w("\n-- media, volume and brightness keys with on-screen display (they work while locked too)")
    held = {"locked": True, "repeating": True}
    for k_, cmd in [("XF86AudioRaiseVolume", f"{LAUNCHER} osd volume +5"), ("XF86AudioLowerVolume", f"{LAUNCHER} osd volume -5"),
                    ("XF86MonBrightnessUp", f"{LAUNCHER} osd brightness +5"), ("XF86MonBrightnessDown", f"{LAUNCHER} osd brightness -5")]:
        w(f"hl.bind({lua(k_)}, {hl('dsp.exec_cmd', cmd)}, {lua(held)})")
    for k_, cmd in [("XF86AudioMute", f"{LAUNCHER} osd volume mute"), ("XF86AudioMicMute", f"{LAUNCHER} osd mic mute"),
                    ("XF86AudioPlay", "playerctl play-pause"), ("XF86AudioPause", "playerctl play-pause"),
                    ("XF86AudioNext", "playerctl next"), ("XF86AudioPrev", "playerctl previous")]:
        w(f"hl.bind({lua(k_)}, {hl('dsp.exec_cmd', cmd)}, {{ locked = true }})")
    w("\n-- resize mode: h/j/k/l or arrows, Enter/Esc to leave")
    w(f'hl.define_submap("resize", function()')
    for k_, (x, y) in [("h", (-30, 0)), ("l", (30, 0)), ("k", (0, -30)), ("j", (0, 30)),
                       ("Left", (-30, 0)), ("Right", (30, 0)), ("Up", (0, -30)), ("Down", (0, 30))]:
        w(f"    hl.bind({lua(k_)}, hl.dsp.window.resize({{ x = {x}, y = {y}, relative = true }}), {{ repeating = true }})")
    w('    hl.bind("Return", hl.dsp.submap("reset"))\n    hl.bind("Escape", hl.dsp.submap("reset"))\nend)')
    if cs2_watcher():
        w("\n-- CS2 write-back box (needs the launch option -netconport 2121)")
        w(f"hl.bind({lua(key('$mod+Ctrl+t', mod))}, {hl('dsp.exec_cmd', str(paths.HOME / '.local/bin/cs2translate') + ' --write')})")
    w("\n-- touchpad: three fingers sideways switch workspaces")
    w(hl("gesture", {"fingers": 3, "direction": "horizontal", "action": "workspace"}))

    # Autostart
    once, always = autostart(ctx)
    w("\n-- ── Autostart ───────────────────────────────────────────────────────")
    w("-- every start and every reload (each command checks whether it already runs)")
    w("local function hf_session()")
    for cmd in always:
        w(f"    {hl('exec_cmd', cmd)}")
    w("end")
    w('hl.on("hyprland.start", function()')
    for cmd in once:
        w(f"    {hl('exec_cmd', cmd)}")
    w("    hf_session()\nend)")
    w('hl.on("config.reloaded", hf_session)')

    # Yours
    w("\n-- ── Your own tweaks ─────────────────────────────────────────────────")
    w("-- voiceforge hotkeys (Super+Alt+1…9 sounds, +0 stop, +V next voice), once `voiceforge keys` wrote them")
    w('if package.searchpath("voiceforge", package.path) then require("voiceforge") end')
    w('require("custom")')
    return "\n".join(out) + "\n"


def monitor_selector(name: str) -> str:
    """Settings keep screens as 'Make Model Serial' (stable across ports) or a port name."""
    return name if CONNECTOR.match(name) or name.startswith("desc:") else "desc:" + name


def autostart(ctx) -> tuple[list[str], list[str]]:
    """(once at login, at every start and reload)."""
    from .render import LAUNCHER, cs2_watcher, external_shell
    s = ctx.s
    sf = LAUNCHER
    once = ["sh -c 'systemctl --user start hyprpolkitagent 2>/dev/null || exec lxqt-policykit-agent'",
            "nm-applet --indicator"]
    if ctx.si.bluetooth:
        once.append("blueman-applet")
    if s["sound"]["enabled"] and s["sound"]["login"]:
        once.append('sh -c \'sleep 2; pw-play "$HOME/.local/share/sounds/hyprforge/stereo/desktop-login.wav"\'')
    once += [c for c in s["autostart"]["extra"] if str(c).strip()]
    always = [f"{sf} session"]
    shell = external_shell(s)
    if shell:
        always.append("sh -c 'pkill -x waybar; pkill -x mako; sleep 1; pgrep -x noctalia >/dev/null || "
                      "pgrep -x noctalia-shell >/dev/null || pgrep -f \"^quickshell.*[n]octalia\" >/dev/null || "
                      f"exec {shell}'")
    else:
        always.append("sh -c 'pgrep -x mako >/dev/null || exec mako'")
        always.append("sh -c 'pkill -x waybar; exec waybar'")
    if ctx.wallpaper_kind == "video":
        always.append(f"sh {paths.GEN_DIR}/livewall.sh")
    else:
        always.append(f"sh {paths.GEN_DIR}/wallpaper.sh")
    if s["clipboard"]["enabled"]:
        always.append("sh -c 'pkill -f \"[w]l-paste --type .* --watch .*cliphist\"; "
                      f"pgrep -f \"m [h]yprforge clip watch\" >/dev/null || exec {sf} clip watch'")
    always.append(f"sh -c 'pgrep -f \"m [h]yprforge mic keep\" >/dev/null || exec {sf} mic keep'"
                  if s["audio"]["keep_mic"] else "pkill -f \"m [h]yprforge mic keep\"")
    p = s["power"]
    if p["nightlight"]:
        lt = f"-l {p['location']} -t 6500:{p['nightlight_temp']}"
        always.append(f"sh -c 'pgrep -af \"^gammastep\" | grep -qF -- \"{lt}\" && exit 0; pkill -x gammastep; "
                      f"exec gammastep {lt}'")
    else:
        always.append("pkill -x gammastep")
    always.append(f"sh -c 'pgrep -f \"m [h]yprforge widgets run\" >/dev/null || exec {sf} widgets run'"
                  if s["widgets"]["enabled"] else "pkill -f \"m [h]yprforge widgets run\"")
    w = cs2_watcher()
    if w:
        always.append(w)
    return once, always


def wallpaper_script(ctx) -> str:
    """Shows the still wallpaper (hyprpaper) – or the theme colour – and stops a video one."""
    from .render import MARK as RMARK
    head = f"#!/bin/sh\n# {RMARK} – the still wallpaper (hyprpaper)\npkill -x mpvpaper; pkill -f '[l]ivewall guard'\n"
    if ctx.wallpaper_kind == "solid":
        return head + "pkill -x hyprpaper\nexit 0\n"
    path = ctx.wallpaper_path.replace("'", "")
    return head + (f"if pgrep -x hyprpaper >/dev/null; then\n"
                   f"  hyprctl hyprpaper wallpaper ',{path},cover' >/dev/null 2>&1 && exit 0\n"
                   f"  pkill -x hyprpaper; sleep 0.2\nfi\n"
                   f"exec hyprpaper\n")


def hyprpaper_conf(ctx) -> str:
    from .render import MARK as RMARK
    if ctx.wallpaper_kind != "image":
        return f"# {RMARK}\nsplash = false\n"
    return (f"# {RMARK} – the wallpaper; pick another one in hyprforge → Wallpapers\n"
            f"splash = false\nipc = true\n\nwallpaper {{\n    monitor =\n    path = {ctx.wallpaper_path}\n"
            f"    fit_mode = cover\n}}\n")


CUSTOM_STUB = """-- Your own Hyprland settings (Lua). This file belongs to you – hyprforge never
-- overwrites it. It is loaded last, so it can change anything in hyprland.lua.
-- Reload after editing: Super+Shift+C (or `hyprctl reload`). Errors show at the top of the screen.
--
-- Examples:
--   hl.bind("SUPER + P", hl.dsp.exec_cmd("keepassxc"))
--   hl.window_rule({ match = { class = "^mpv$" }, float = true })
--   hl.workspace_rule({ workspace = "9", default_name = "games" })
--   hl.config({ general = { gaps_in = 12 }, decoration = { blur = { size = 10 } } })
--   hl.config({ input = { kb_options = "caps:escape" } })
"""
