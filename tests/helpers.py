"""Shared test helpers: every test runs against a throw-away HOME, never your real one."""
from __future__ import annotations

import importlib
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def fresh_home() -> Path:
    """New empty HOME + reloaded path modules (paths are computed at import time)."""
    home = Path(tempfile.mkdtemp(prefix="hyprforge-test-"))
    os.environ["HOME"] = str(home)
    for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME", "HYPRLAND_INSTANCE_SIGNATURE", "WAYLAND_DISPLAY"):
        os.environ.pop(k, None)
    import hyprforge.paths as p
    importlib.reload(p)
    for name in ("settings", "themes", "hyprconf", "render", "screensaver", "livewall", "update", "security", "tools",
                 "widgets", "gamecfg", "importer", "migrate"):
        mod = sys.modules.get(f"hyprforge.{name}")
        if mod:
            importlib.reload(mod)
    return home


def sysinfo(**kw):
    from hyprforge import system
    base = dict(distro="Fedora", fedora=43, user="tester", amd_gpu=True, laptop=True, bluetooth=True,
                hwmon_cpu="/x", gpu_busy="/y",
                outputs=[{"name": "DP-1", "active": True, "current_mode": {"width": 1920, "height": 1080}}])
    base.update(kw)
    return system.SysInfo(**base)
