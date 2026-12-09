"""Coming from swayforge: take its settings, own themes, layouts, notes and Sway shortcuts along.

`hyprforge migrate-swayforge` – also run by install.sh on the first install when ~/.config/swayforge
exists, and by swayforge's "Switch to Hyprland". Nothing in ~/.config/swayforge is changed.
"""
from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

from . import paths

SOURCE = paths.XDG_CONFIG / "swayforge"
SWAY_CUSTOM = paths.XDG_CONFIG / "sway" / "custom.conf"
STAMP = paths.STATE_DIR / "imported-sway-custom.sha"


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
