"""Coming from swayforge: take its settings, own themes, layouts, notes and Sway shortcuts along.

`hyprforge migrate-swayforge` – also run by install.sh on the first install when ~/.config/swayforge
exists, and by swayforge's "Switch to Hyprland". Nothing in ~/.config/swayforge is changed.
"""
from __future__ import annotations

import hashlib
import os
import shlex
import shutil
import subprocess
import time
from pathlib import Path

from . import paths

SOURCE = paths.XDG_CONFIG / "swayforge"
SWAY_CUSTOM = paths.XDG_CONFIG / "sway" / "custom.conf"
STAMP = paths.STATE_DIR / "imported-sway-custom.sha"
# written by swayforge's "Switch to Hyprland": Sway is removed at the first Hyprland login
FINISH_MARK = paths.STATE_DIR / "finish-switch"
SWAYFORGE = paths.HOME / ".local/bin/swayforge"

# your own files that include swayforge's generated ones – they keep your additions and point to
# hyprforge's files instead (otherwise Apply would replace them with fresh ones)
COMPANIONS = [paths.XDG_CONFIG / f for f in (
    "waybar/config.jsonc", "waybar/style.css", "rofi/config.rasi", "kitty/kitty.conf",
    "alacritty/alacritty.toml", "gtk-3.0/gtk.css", "gtk-4.0/gtk.css")] + [paths.HOME / ".zshrc"]
# Sway's bar modules → Hyprland's (same look, other IPC)
WAYBAR_MODULES = [('"sway/workspaces', '"hyprland/workspaces'), ('"sway/window', '"hyprland/window'),
                  ('"sway/mode', '"hyprland/submap'), ("#mode", "#submap"), ("button.focused", "button.active")]


def _copy_tree(src: Path, dst: Path, force: bool) -> tuple[int, int]:
    copied = skipped = 0
    for f in sorted(src.rglob("*")):
        if not f.is_file() or f.is_symlink() or f.name.startswith("settings.toml.broken-"):
            continue
        target = dst / f.relative_to(src)
        if target.exists() and not force:
            skipped += 1
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, target)
        copied += 1
    return copied, skipped


def _has_content(text: str) -> bool:
    return any(l.strip() and not l.lstrip().startswith("#") for l in text.splitlines())


def rewire_companions() -> list[str]:
    changed = []
    stamp = time.strftime("%Y%m%d-%H%M%S")
    for f in COMPANIONS:
        if not f.is_file():
            continue
        old = f.read_text(errors="replace")
        new = old.replace("swayforge", "hyprforge")
        if f.parent.name == "waybar":
            for a, b in WAYBAR_MODULES:
                new = new.replace(a, b)
        if new == old:
            continue
        rel = f.relative_to(paths.HOME) if f.is_relative_to(paths.HOME) else Path(f.name)
        keep = paths.BACKUP_DIR / f"{stamp}-from-swayforge" / rel
        keep.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, keep)
        from .fsutil import atomic_write
        atomic_write(f, new)
        changed.append(str(rel))
    return changed


def from_swayforge(force: bool = False) -> list[str]:
    out: list[str] = []
    if SOURCE.is_dir():
        copied, skipped = _copy_tree(SOURCE, paths.CONFIG_DIR, force)
        out.append(f"settings: {copied} file(s) taken over from ~/.config/swayforge"
                   + (f", {skipped} kept as they were (already in ~/.config/hyprforge)" if skipped else ""))
        if paths.SETTINGS_FILE.exists():
            from . import settings
            s = settings.load()                        # renames swayforge's action ids, drops Sway-only keys
            settings.save(s)
    else:
        out.append("settings: no ~/.config/swayforge – nothing to take over")
    rewired = rewire_companions()
    if rewired:
        out.append("your files: now include hyprforge's instead of swayforge's (your additions stay): "
                   + ", ".join(rewired))
    if SWAY_CUSTOM.exists():
        text = SWAY_CUSTOM.read_text(errors="replace")
        digest = hashlib.sha256(text.encode()).hexdigest()
        done = STAMP.read_text().strip() if STAMP.exists() else ""
        if not _has_content(text):
            out.append("shortcuts: ~/.config/sway/custom.conf is empty – nothing to translate")
        elif digest == done and not force:
            out.append("shortcuts: ~/.config/sway/custom.conf was already translated")
        else:
            from .importer import import_sway_config
            out.append("shortcuts: " + import_sway_config(SWAY_CUSTOM))
            STAMP.parent.mkdir(parents=True, exist_ok=True)
            STAMP.write_text(digest + "\n")
    return out


def offer_finish_switch(s: dict) -> None:
    """Part of `hyprforge session`: you made it into Hyprland after swayforge's "Switch to Hyprland" –
    open a terminal that removes Sway (swayforge does that, once per login until it's done)."""
    if not FINISH_MARK.exists() or not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        return
    if not SWAYFORGE.exists():                     # swayforge is already gone
        FINISH_MARK.unlink(missing_ok=True)
        return
    flag = Path(os.environ.get("XDG_RUNTIME_DIR") or "/tmp") / "hyprforge-finish-switch-offered"
    if flag.exists():
        return
    flag.touch()
    from .render import terminal_cmd
    script = (f"{shlex.quote(str(SWAYFORGE))} switch-hyprland --finish; "
              "echo; read -t 600 -rp 'Press Enter to close ' _")
    cmd = terminal_cmd(s, "hyprforge-settings", "sh -c " + shlex.quote(script))
    subprocess.Popen(shlex.split(cmd), start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

