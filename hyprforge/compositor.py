"""Talking to Hyprland: queries (hyprctl -j), Lua dispatch/eval and the event socket.

Everything here answers in the shape the rest of hyprforge works with, so the pages, widgets and
helpers stay free of Hyprland details:

  outputs()     [{name, make, model, serial, description, active, focused, scale, transform,
                  rect{x,y,width,height}, current_mode{width,height,refresh}, modes[…], adaptive_sync_status, dpms}]
  workspaces()  [{num, name, output, focused, visible, windows}]
  windows()     [{address, app, title, workspace, output, rect{…}, floating, focused, fullscreen, pid}]

refresh is in mHz (like DRM), transform is a wl_output name ("normal", "90", "flipped-180" …).
Calls go straight to Hyprland's socket (no process start); `hyprctl` is the fallback.
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
from pathlib import Path
from typing import Iterator

from .system import have, run

TRANSFORMS = ["normal", "90", "180", "270", "flipped", "flipped-90", "flipped-180", "flipped-270"]


def signature() -> str:
    return os.environ.get("HYPRLAND_INSTANCE_SIGNATURE", "")


def running() -> bool:
    """Are we inside a Hyprland session?"""
    return bool(signature())


def socket_dir() -> Path:
    runtime = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    return Path(runtime) / "hypr" / signature()


def request(command: str, json_out: bool = False, timeout: float = 5.0) -> str:
    """One request on Hyprland's command socket ("monitors", "dispatch …", "reload" …).
    Returns the reply text ('' when Hyprland can't be reached)."""
    if not running():
        return ""
    msg = ("j/" if json_out else "/") + command
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(timeout)
            s.connect(str(socket_dir() / ".socket.sock"))
            s.sendall(msg.encode())
            chunks = []
            while True:
                part = s.recv(65536)
                if not part:
                    break
                chunks.append(part)
        return b"".join(chunks).decode(errors="replace")
    except OSError:
        pass
    if not have("hyprctl"):
        return ""
    args = ["hyprctl"] + (["-j"] if json_out else []) + command.split(" ", 1)
    try:
        r = run(args, timeout=timeout + 2)
    except subprocess.TimeoutExpired:
        return ""
    return r.stdout


def query(what: str) -> list | dict:
    """JSON query: monitors all, workspaces, clients, activewindow, activeworkspace, layers, devices …"""
    try:
        data = json.loads(request(what, json_out=True) or "null")
    except ValueError:
        return []
    return data if data is not None else []


def dispatch(expr: str) -> tuple[bool, str]:
    """Run a Lua dispatcher, e.g. dispatch('hl.dsp.focus({ workspace = "3" })')."""
    reply = request("dispatch " + expr).strip()
    return reply.startswith("ok") or reply == "", reply


def eval_lua(code: str) -> tuple[bool, str]:
    """Run Lua inside Hyprland (e.g. hl.config({ … }) for a change until the next reload)."""
    reply = request("eval " + code).strip()
    return reply.startswith("ok") or reply == "", reply


def reload() -> tuple[bool, str]:
    reply = request("reload").strip()
    return reply.startswith("ok") or reply == "", reply


def config_errors() -> list[str]:
    data = query("configerrors")
    if isinstance(data, list):
        return [str(x) for x in data if str(x).strip()]
    return []


def version() -> str:
    data = query("version")
    return str(data.get("tag") or data.get("version") or "") if isinstance(data, dict) else ""


# ── Normalised views ──────────────────────────────────────────────────
def _mode(s: str) -> dict | None:
    """'2560x1440@165.00Hz' → {width, height, refresh (mHz)}"""
    try:
        res, hz = s.rstrip("Hz").split("@")
        w, h = res.split("x")
        return {"width": int(w), "height": int(h), "refresh": round(float(hz) * 1000)}
    except ValueError:
        return None


def _monitor(m: dict) -> dict:
    scale = float(m.get("scale") or 1.0)
    w, h = int(m.get("width") or 0), int(m.get("height") or 0)
    t = int(m.get("transform") or 0)
    lw, lh = (h, w) if t % 2 else (w, h)                 # rotated screens swap their sides
    return {
        "name": m.get("name", ""), "id": m.get("id"),
        "make": m.get("make") or "", "model": m.get("model") or "", "serial": m.get("serial") or "",
        "description": m.get("description") or "",
        "active": not m.get("disabled", False), "focused": bool(m.get("focused")),
        "scale": scale, "transform": TRANSFORMS[t] if 0 <= t < 8 else "normal",
        "rect": {"x": int(m.get("x") or 0), "y": int(m.get("y") or 0),
                 "width": round(lw / scale), "height": round(lh / scale)},
        "current_mode": {"width": w, "height": h, "refresh": round(float(m.get("refreshRate") or 0) * 1000)},
        "modes": [x for x in (_mode(s) for s in m.get("availableModes") or []) if x],
        "adaptive_sync_status": "enabled" if m.get("vrr") else "disabled",
        "dpms": bool(m.get("dpmsStatus", True)),
        "workspace": (m.get("activeWorkspace") or {}).get("name", ""),
    }


def outputs() -> list[dict]:
    data = query("monitors all")
    return [_monitor(m) for m in data] if isinstance(data, list) else []


def workspaces() -> list[dict]:
    mons = query("monitors")
    shown = {(m.get("activeWorkspace") or {}).get("id") for m in mons} if isinstance(mons, list) else set()
    focused_mon = next((m for m in mons if m.get("focused")), None) if isinstance(mons, list) else None
    focused = ((focused_mon or {}).get("activeWorkspace") or {}).get("id")
    data = query("workspaces")
    out = []
    for w in data if isinstance(data, list) else []:
        wid = w.get("id")
        if wid is None or int(wid) <= 0:                   # special workspaces (scratchpads) stay out
            continue
        out.append({"num": int(wid), "name": str(w.get("name") or wid), "output": w.get("monitor", ""),
                    "focused": wid == focused, "visible": wid in shown, "windows": int(w.get("windows") or 0)})
    return sorted(out, key=lambda x: x["num"])


def windows() -> list[dict]:
    mons = query("monitors")
    names = {m.get("id"): m.get("name") for m in mons} if isinstance(mons, list) else {}
    active = query("activewindow")
    act = active.get("address") if isinstance(active, dict) else None
    data = query("clients")
    out = []
    for c in data if isinstance(data, list) else []:
        if not c.get("mapped", True) or c.get("hidden"):
            continue
        ws = c.get("workspace") or {}
        x, y = (c.get("at") or [0, 0])[:2]
        w, h = (c.get("size") or [0, 0])[:2]
        out.append({"address": c.get("address", ""), "app": c.get("class") or c.get("initialClass") or "",
                    "title": c.get("title") or "", "workspace": ws.get("name", ""), "workspace_id": ws.get("id"),
                    "output": names.get(c.get("monitor"), ""), "rect": {"x": x, "y": y, "width": w, "height": h},
                    "floating": bool(c.get("floating")), "focused": c.get("address") == act,
                    "fullscreen": bool(c.get("fullscreen")), "pid": c.get("pid")})
    return out


def focused_output() -> str:
    return next((o["name"] for o in outputs() if o["focused"]), "")


def lua_quote(s: str) -> str:
    """A string as a Lua literal (for dispatch/eval)."""
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def focus_workspace(name: str) -> None:
    dispatch(f"hl.dsp.focus({{ workspace = {lua_quote(name)} }})")


def focus_window(address: str) -> None:
    dispatch(f"hl.dsp.focus({{ window = {lua_quote('address:' + address)} }})")


def dpms(on: bool) -> None:
    dispatch('hl.dsp.dpms({ action = "%s" })' % ("on" if on else "off"))


def exit_session() -> None:
    """Leave Hyprland – through hyprshutdown when present (closes apps gracefully first)."""
    if have("hyprshutdown"):
        subprocess.Popen(["hyprshutdown"], start_new_session=True)
    else:
        dispatch("hl.dsp.exit()")


# ── Events ────────────────────────────────────────────────────────────
WINDOW_EVENTS = ("workspace", "workspacev2", "focusedmon", "openwindow", "closewindow", "movewindow",
                 "movewindowv2", "activewindowv2", "changefloatingmode", "fullscreen")


def event_socket() -> socket.socket | None:
    """A connected event socket (for select() loops), or None outside Hyprland."""
    if not running():
        return None
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.connect(str(socket_dir() / ".socket2.sock"))
        return s
    except OSError:
        return None


def read_events(sock: socket.socket, buf: bytes = b"") -> tuple[list[tuple[str, str]], bytes, bool]:
    """Read what is waiting on an event socket → (events, rest of the buffer, still open)."""
    try:
        part = sock.recv(65536)
    except OSError:
        return [], buf, False
    if not part:
        return [], buf, False
    buf += part
    out = []
    while b"\n" in buf:
        line, buf = buf.split(b"\n", 1)
        ev, _, data = line.decode(errors="replace").partition(">>")
        out.append((ev, data))
    return out, buf, True


def events(wanted: tuple[str, ...] = ()) -> Iterator[tuple[str, str]]:
    """Yields (event, data) from Hyprland's event socket – blocks; ends when Hyprland goes away.
    wanted = event names to pass through (empty = all)."""
    if not running():
        return
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.connect(str(socket_dir() / ".socket2.sock"))
    except OSError:
        return
    buf = b""
    with s:
        while True:
            try:
                part = s.recv(4096)
            except OSError:
                return
            if not part:
                return
            buf += part
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                ev, _, data = line.decode(errors="replace").partition(">>")
                if not wanted or ev in wanted:
                    yield ev, data
