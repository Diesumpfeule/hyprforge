"""Bring your own Sway lines over: shortcuts, window rules, workspace assignments and autostarts are
translated to Hyprland Lua and appended to ~/.config/hypr/custom.lua. Lines the theme manages
(look, bar, services) are dropped; anything else stays in the file as a comment so nothing is lost.

`hyprforge import-sway ~/.config/sway/custom.conf`  (the switch from swayforge does this for you)
"""
from __future__ import annotations

import re
import shlex
import time
from pathlib import Path

from . import paths
from .hyprconf import key, lua

# Lines hyprforge manages itself (look, bar, services) – left out.
MANAGED = [
    r"^font\s", r"^client\.", r"^gaps\s", r"^smart_gaps", r"^smart_borders", r"^default_border",
    r"^default_floating_border", r"^hide_edge_borders", r"^titlebar_", r"^title_align",
    r"^output\s+\S+\s+(bg|background)\s", r"^seat\s+\S+\s+xcursor_theme",
    r"^include\s", r"^exec(_always)?\s+.*\b(swaybg|waybar|mako|dunst|swayidle|swaync|swaylock)\b",
    r"^exec(_always)?\s+.*\b(nm-applet|blueman-applet|lxqt-policykit|cliphist|hyprforge|swayforge)\b",
    r"^exec(_always)?\s+.*\b(import-environment|dbus-update-activation-environment)\b",
    r"^(corner_radius|shadows|shadow_|blur|layer_effects|default_dim_inactive|smart_corner_radius)",
]
_MANAGED = [re.compile(p) for p in MANAGED]

# sway command → Hyprland dispatcher (Lua)
COMMANDS: list[tuple[str, str]] = [
    (r"^kill$", "hl.dsp.window.close()"),
    (r"^fullscreen( toggle)?$", 'hl.dsp.window.fullscreen({ action = "toggle" })'),
    (r"^floating toggle$", 'hl.dsp.window.float({ action = "toggle" })'),
    (r"^sticky toggle$", 'hl.dsp.window.pin({ action = "toggle" })'),
    (r"^reload$", "hl.dsp.reload_config()"),
    (r"^scratchpad show$", 'hl.dsp.workspace.toggle_special("scratchpad")'),
    (r"^move (container )?(to )?scratchpad$", 'hl.dsp.window.move({ workspace = "special:scratchpad" })'),
    (r"^focus (left|right|up|down)$", 'hl.dsp.focus({{ direction = "{0}" }})'),
    (r"^move (left|right|up|down)( \d+ ?px)?$", 'hl.dsp.window.move({{ direction = "{0}" }})'),
    (r"^workspace (?:number )?(\S+)$", 'hl.dsp.focus({{ workspace = "{0}" }})'),
    (r"^move (?:container )?(?:to )?workspace (?:number )?(\S+)$", 'hl.dsp.window.move({{ workspace = "{0}", follow = false }})'),
    (r"^workspace back_and_forth$", 'hl.dsp.focus({ workspace = "previous" })'),
    (r"^layout (tabbed|stacking)$", "hl.dsp.group.toggle()"),
    (r"^layout toggle split$", 'hl.dsp.layout("togglesplit")'),
    (r"^splith$", 'hl.dsp.layout("preselect r")'),
    (r"^splitv$", 'hl.dsp.layout("preselect d")'),
]


def _criteria(text: str) -> dict | None:
    """'[app_id="mpv" title="x"]' → a Hyprland match table (regexes)."""
    match: dict[str, str] = {}
    for k, v in re.findall(r'(\w+)\s*=\s*"([^"]*)"', text):
        if k in ("app_id", "class", "instance"):
            match["class"] = v if v.startswith("^") else f"^{v}$"
        elif k == "title":
            match["title"] = v if v.startswith(("^", ".")) else f".*{v}.*"
        else:
            return None                                   # con_mark, shell … – no counterpart
    if "(?!" in "".join(match.values()):
        return None                                       # look-aheads: Hyprland's regex engine (RE2) has none
    return match or None


def _command(cmd: str) -> str | None:
    cmd = cmd.strip()
    if cmd.startswith("exec "):
        prog = re.sub(r"^exec\s+(--no-startup-id\s+)?", "", cmd)
        return f"hl.dsp.exec_cmd({lua(prog)})"
    for pat, out in COMMANDS:
        m = re.match(pat, cmd)
        if m:
            return out.format(*m.groups())
    return None


def translate(text: str, mod: str = "SUPER") -> tuple[list[str], int, int, int]:
    """Sway config text → (Lua lines, translated, left out, kept as comment)."""
    variables: dict[str, str] = {}
    out: list[str] = []
    done = dropped = commented = 0
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        raw = lines[i]
        i += 1
        line = raw.strip()
        while line.endswith("\\") and i < len(lines):         # continued lines
            line = line[:-1] + " " + lines[i].strip()
            i += 1
        if not line or line.startswith("#"):
            continue
        if line.endswith("{"):                                 # blocks (bar, input, output, mode …): not translated
            depth, block = line.count("{") - line.count("}"), [raw]
            while depth > 0 and i < len(lines):
                block.append(lines[i])
                depth += lines[i].count("{") - lines[i].count("}")
                i += 1
            if re.match(r"^bar\b", line):
                dropped += 1
            else:
                out += ["-- [not translated] " + b for b in block]
                commented += 1
            continue
        m = re.match(r"^set\s+(\$\w+)\s+(.+)$", line)
        if m:
            variables[m.group(1)] = m.group(2).strip()
            continue
        for k in sorted(variables, key=len, reverse=True):
            line = line.replace(k, variables[k])
        if any(p.search(line) for p in _MANAGED):
            dropped += 1
            continue
        m = re.match(r"^bind(?:sym|code)\s+((?:--[\w-]+\s+)*)(\S+)\s+(.+)$", line)
        if m:
            flags, keys, cmd = m.groups()
            dsp = _command(cmd)
            if dsp and line.startswith("bindsym"):
                opts = ", { locked = true }" if "--locked" in flags else ""
                out.append(f"hl.bind({lua(key(keys, mod))}, {dsp}{opts})")
                done += 1
            else:
                out.append("-- [not translated] " + raw.strip())
                commented += 1
            continue
        m = re.match(r"^for_window\s+(\[[^\]]*\])\s+(.+)$", line)
        if m:
            match = _criteria(m.group(1))
            effects: dict[str, object] = {}
            for part in [p.strip() for p in m.group(2).split(",")]:
                if part == "floating enable":
                    effects["float"] = True
                elif part == "floating disable":
                    effects["tile"] = True
                elif part in ("sticky enable",):
                    effects["pin"] = True
                elif part == "fullscreen enable":
                    effects["fullscreen"] = True
                elif re.match(r"^border (none|pixel 0)$", part):
                    effects["border_size"] = 0
                elif mm := re.match(r"^resize set (?:width )?(\d+)(?: px)? (?:height )?(\d+)(?: px)?$", part):
                    effects["size"] = [int(mm.group(1)), int(mm.group(2))]
                elif part in ("move position center", "move position centre"):
                    effects["center"] = True
                elif mm := re.match(r"^opacity ([\d.]+)$", part):
                    effects["opacity"] = f"{float(mm.group(1))} override"
            if match and effects:
                out.append("hl.window_rule(" + lua({"match": match} | effects) + ")")
                done += 1
            else:
                out.append("-- [not translated] " + raw.strip())
                commented += 1
            continue
        m = re.match(r"^assign\s+(\[[^\]]*\])\s+(?:→\s*)?workspace\s+(?:number\s+)?(\S+)$", line)
        if m and _criteria(m.group(1)):
            out.append("hl.window_rule(" + lua({"match": _criteria(m.group(1)), "workspace": f"{m.group(2)} silent"}) + ")")
            done += 1
            continue
        m = re.match(r"^(exec|exec_always)\s+(?:--no-startup-id\s+)?(.+)$", line)
        if m:
            event = "hyprland.start" if m.group(1) == "exec" else "config.reloaded"
            try:
                shlex.split(m.group(2))
            except ValueError:
                out.append("-- [not translated] " + raw.strip())
                commented += 1
                continue
            out.append(f'hl.on("{event}", function() hl.exec_cmd({lua(m.group(2))}) end)')
            if event == "config.reloaded":                   # exec_always also ran at login
                out.append(f'hl.on("hyprland.start", function() hl.exec_cmd({lua(m.group(2))}) end)')
            done += 1
            continue
        out.append("-- [not translated] " + raw.strip())
        commented += 1
    return out, done, dropped, commented


def import_sway_config(src: Path) -> str:
    if not src.is_file():
        raise ValueError(f"File not found: {src}")
    from . import settings
    from .hyprconf import MODS
    mod = MODS.get(settings.load()["general"]["mod"].lower(), "SUPER")
    lines, done, dropped, commented = translate(src.read_text(errors="replace"), mod)
    if not lines:
        return f"Nothing to bring over from {src} ({dropped} lines are handled by the theme)."
    custom = paths.HYPR_CUSTOM
    old = custom.read_text() if custom.exists() else ""
    if old:
        bdir = paths.BACKUP_DIR / time.strftime("%Y%m%d-%H%M%S-custom")
        bdir.mkdir(parents=True, exist_ok=True)
        (bdir / "custom.lua").write_text(old)
    if not old:
        from .hyprconf import CUSTOM_STUB
        old = CUSTOM_STUB
    block = (f"\n-- ── imported from {src} on {time.strftime('%Y-%m-%d %H:%M')} ──\n"
             "-- [not translated] lines are kept as comments – rewrite them in Lua if you still need them.\n"
             + "\n".join(lines) + "\n")
    custom.parent.mkdir(parents=True, exist_ok=True)
    custom.write_text(old.rstrip("\n") + "\n" + block)
    return (f"Imported into {custom}: {done} lines translated, {commented} kept as comments, "
            f"{dropped} left to the theme. Reload Hyprland (Super+Shift+C) to use them.")
