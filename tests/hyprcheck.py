"""Run a generated hyprland.lua against a stand-in for Hyprland's `hl` API.

The stand-in knows every option, rule field, dispatcher, animation leaf and event of the Hyprland
version in tests/data/hyprland-api.json (made from the Hyprland sources by scripts/hypr_api.py) and
the value types Hyprland accepts for them – an integer where Hyprland wants one, a colour string it
can parse, a known animation style. It runs the config like Hyprland would (top to bottom), then
calls every bind function and event handler once.

Lua: the `lua5.4`/`lua` program when installed, else liblua5.4 through ctypes; neither → skip.
"""
from __future__ import annotations

import ctypes
import ctypes.util
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

API_FILE = Path(__file__).parent / "data/hyprland-api.json"


def _lua_value(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, str):
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'
    if isinstance(v, list):
        return "{" + ", ".join(_lua_value(x) for x in v) + "}"
    if isinstance(v, dict):
        return "{" + ", ".join(f"[{_lua_value(k)}] = {_lua_value(x)}" for k, x in v.items()) + "}"
    return "nil"


STUB = r'''
local API = HF_API
local errors = {}
local function E(msg)
    local where = ""
    for level = 3, 12 do
        local info = debug.getinfo(level, "Sl")
        if not info then break end
        if info.short_src == "hyprland.lua" then where = "line " .. info.currentline .. ": " break end
    end
    errors[#errors + 1] = where .. msg
end
local function set(list) local s = {} for _, v in ipairs(list) do s[v] = true end return s end
local function is_color(s)
    if type(s) ~= "string" then return false end
    return s:match("^rgba%(%x%x%x%x%x%x%x%x%)$") or s:match("^rgb%(%x%x%x%x%x%x%)$")
        or s:match("^0x%x%x%x%x%x%x%x%x$") or s:match("^rgba%(%s*%d+%s*,%s*%d+%s*,%s*%d+%s*,%s*[%d.]+%s*%)$")
        or s:match("^rgb%(%s*%d+%s*,%s*%d+%s*,%s*%d+%s*%)$")
end

local function check(path, typ, v, opt)
    opt = opt or {}
    local ok
    if typ == "Bool" then ok = type(v) == "boolean" or type(v) == "number"
    elseif typ == "Int" then
        if type(v) == "boolean" then ok = true
        elseif type(v) == "string" then ok = opt.map ~= nil and set(opt.map)[v] ~= nil
        else ok = math.type(v) == "integer"
            and (opt.min == nil or v >= opt.min) and (opt.max == nil or v <= opt.max) end
    elseif typ == "Float" then
        ok = (type(v) == "number" or type(v) == "boolean")
        if ok and type(v) == "number" then ok = (opt.min == nil or v >= opt.min) and (opt.max == nil or v <= opt.max) end
    elseif typ == "String" or typ == "FontWeight" then ok = type(v) == "string" or type(v) == "number"
    elseif typ == "Gradient" then
        if type(v) == "string" then ok = is_color(v)
        elseif type(v) == "table" then
            ok = type(v.colors) == "table" and #v.colors > 0 and (v.angle == nil or type(v.angle) == "number")
            for _, c in ipairs(v.colors or {}) do ok = ok and is_color(c) end
            for k in pairs(v) do ok = ok and (k == "colors" or k == "angle" or k == "whole_monitor") end
        else ok = false end
    elseif typ == "Color" then ok = is_color(v) or math.type(v) == "integer"
    elseif typ == "CssGap" then ok = type(v) == "number" or type(v) == "table"
    elseif typ == "Vec2" or typ == "ExpressionVec2" then
        ok = type(v) == "string" or type(v) == "number" or (type(v) == "table" and #v == 2)
    elseif typ == "Table" then ok = type(v) == "table"
    else ok = true end
    if not ok then E(path .. ": " .. typ .. " expected, got " .. type(v) .. " " .. tostring(v)) end
end

hl = { dsp = {} }

local function walk(prefix, t)
    for k, v in pairs(t) do
        local path = prefix == "" and k or (prefix .. "." .. k)
        local o = API.options[path]
        if o then check(path, o.type, v, o)
        elseif type(v) == "table" then walk(path, v)
        else E("hl.config: unknown option '" .. path .. "'") end
    end
end
function hl.config(t)
    if type(t) ~= "table" then return E("hl.config: table expected") end
    walk("", t)
end

local function fields(fn, t, known, required)
    if type(t) ~= "table" then return E(fn .. ": table expected") end
    for k, v in pairs(t) do
        local typ = known[k]
        if typ == nil then E(fn .. ": unknown field '" .. tostring(k) .. "'") else check(fn .. "." .. k, typ, v) end
    end
    for _, r in ipairs(required or {}) do if t[r] == nil then E(fn .. ": '" .. r .. "' is required") end end
end

local MATCH = set(API.match_props)
local function rule(fn, t, effects, only_ns)
    if type(t) ~= "table" then return E(fn .. ": table expected") end
    local n = 0
    for k, v in pairs(t) do
        if k == "name" then if type(v) ~= "string" then E(fn .. ": name must be a string") end
        elseif k == "enabled" then if type(v) ~= "boolean" then E(fn .. ": enabled must be a bool") end
        elseif k == "match" then
            if type(v) ~= "table" then E(fn .. ": match must be a table") else
                for mk, mv in pairs(v) do
                    if not MATCH[mk] or (only_ns and mk ~= "namespace") then E(fn .. ": unknown match property '" .. mk .. "'") end
                    if type(mv) ~= "string" and type(mv) ~= "boolean" and type(mv) ~= "number" then
                        E(fn .. ": match value for '" .. mk .. "' must be string, bool or number") end
                    if type(mv) == "string" and mv:find("%(%?[!=<]") then E(fn .. ": look-around in '" .. mv .. "' (RE2 has none)") end
                end
            end
        elseif effects[k] then check(fn .. "." .. k, effects[k], v); n = n + 1
        else E(fn .. ": unknown field '" .. k .. "'") end
    end
    if n == 0 then E(fn .. ": no effect") end
    return { set_enabled = function() end, is_enabled = function() return true end }
end
function hl.window_rule(t) return rule("hl.window_rule", t, API.window_effects, false) end
function hl.layer_rule(t) return rule("hl.layer_rule", t, API.layer_effects, true) end
function hl.workspace_rule(t) fields("hl.workspace_rule", t, API.workspace_rule, { "workspace" }) end
function hl.monitor(t) fields("hl.monitor", t, API.monitor, { "output" }) end
function hl.device(t) fields("hl.device", t, API.device, { "name" }) end
function hl.env(k, v) if type(k) ~= "string" or type(v) ~= "string" then E("hl.env: two strings expected") end end

local curves = { default = "bezier" }
function hl.curve(name, def)
    if type(name) ~= "string" or type(def) ~= "table" then return E("hl.curve: name and table expected") end
    if def.type == "bezier" then
        local p = def.points
        if type(p) ~= "table" or #p ~= 2 or type(p[1]) ~= "table" or type(p[2]) ~= "table" or #p[1] ~= 2 or #p[2] ~= 2 then
            E("hl.curve " .. name .. ": points = { {x0, y0}, {x1, y1} } expected") end
        for k in pairs(def) do if k ~= "type" and k ~= "points" then E("hl.curve " .. name .. ": unknown field " .. k) end end
    elseif def.type == "spring" then
        for _, k in ipairs({ "mass", "stiffness", "damping" }) do
            if type(def[k]) ~= "number" then E("hl.curve " .. name .. ": spring needs a number '" .. k .. "'") end end
        for k in pairs(def) do if k ~= "type" and k ~= "mass" and k ~= "stiffness" and k ~= "damping" then
            E("hl.curve " .. name .. ": unknown field " .. k) end end
    else E("hl.curve " .. name .. ": type must be bezier or spring") end
    curves[name] = def.type
end

local LEAVES = set(API.animation_leaves)
local function style_ok(leaf, st)
    local word, rest = st:match("^(%S+)%s*(.*)$")
    if leaf:match("^windows") then
        if word == "slide" then return rest == "" or set({ "left", "right", "top", "bottom" })[rest] end
        if word == "popin" then return rest == "" or rest:match("^%d+%%$") end
        return (word == "gnomed" or word == "gnome") and rest == ""
    elseif leaf:match("^layers") then
        if word == "slide" then return rest == "" or set({ "left", "right", "top", "bottom" })[rest] end
        if word == "popin" then return rest == "" or rest:match("^%d+%%$") end
        return word == "fade" and rest == ""
    elseif leaf:match("^workspaces") or leaf:match("^specialWorkspace") then
        if word == "slide" or word == "slidevert" or word == "fade" then return rest == "" end
        return (word == "slidefade" or word == "slidefadevert") and (rest == "" or rest:match("^%d+%%$"))
    elseif leaf:match("angle$") then return (word == "once" or word == "loop") and rest == ""
    end
    return false
end
function hl.animation(t)
    if type(t) ~= "table" then return E("hl.animation: table expected") end
    for k in pairs(t) do if not set({ "leaf", "enabled", "speed", "bezier", "spring", "curve", "style" })[k] then
        E("hl.animation: unknown field " .. k) end end
    if not LEAVES[t.leaf] then return E("hl.animation: unknown leaf '" .. tostring(t.leaf) .. "'") end
    if t.enabled == false or t.enabled == 0 then return end
    if type(t.speed) ~= "number" or t.speed <= 0 or t.speed > 100 then E("hl.animation " .. t.leaf .. ": speed (0, 100] expected") end
    local n = (t.bezier and 1 or 0) + (t.spring and 1 or 0) + (t.curve and 1 or 0)
    if n ~= 1 then E("hl.animation " .. t.leaf .. ": exactly one of bezier / spring / curve") end
    local c = t.bezier or t.spring or t.curve
    if c and not curves[c] then E("hl.animation " .. t.leaf .. ": curve '" .. tostring(c) .. "' is not defined (yet)") end
    if t.bezier and curves[c] and curves[c] ~= "bezier" then E("hl.animation " .. t.leaf .. ": " .. c .. " is not a bezier") end
    if t.spring and curves[c] and curves[c] ~= "spring" then E("hl.animation " .. t.leaf .. ": " .. c .. " is not a spring") end
    if t.style ~= nil and not style_ok(t.leaf, t.style) then E("hl.animation " .. t.leaf .. ": bad style '" .. tostring(t.style) .. "'") end
end

local handlers = {}
local EVENTS = set(API.events)
function hl.on(ev, fn)
    if not EVENTS[ev] then E("hl.on: unknown event '" .. tostring(ev) .. "'") end
    if type(fn) ~= "function" then return E("hl.on: function expected") end
    handlers[#handlers + 1] = fn
end
function hl.exec_cmd(cmd, rules)
    if type(cmd) ~= "string" or cmd == "" then E("hl.exec_cmd: command expected") end
    if rules ~= nil and type(rules) ~= "table" then E("hl.exec_cmd: rules must be a table") end
end
local in_submap = false
function hl.define_submap(name, fn)
    if type(name) ~= "string" or type(fn) ~= "function" then return E("hl.define_submap: name and function expected") end
    in_submap = true; fn(); in_submap = false
end
local GESTURE_DIR = set({ "swipe", "horizontal", "vertical", "left", "right", "up", "down", "pinch", "pinchin", "pinchout" })
function hl.gesture(t)
    if type(t) ~= "table" then return E("hl.gesture: table expected") end
    if math.type(t.fingers) ~= "integer" or t.fingers < 2 or t.fingers > 9 then E("hl.gesture: fingers 2–9") end
    if not GESTURE_DIR[t.direction] then E("hl.gesture: bad direction") end
    if type(t.action) ~= "string" and type(t.action) ~= "function" then E("hl.gesture: action expected") end
end

-- dispatchers return a marker; hl.bind / hl.dispatch accept only those (or a function)
local function dsp_fn(group, name)
    return function(...)
        local args = { ... }
        local full = (group == "" and "" or group .. ".") .. name
        local strings = set({ "exec_cmd", "exec_raw", "submap", "layout", "event", "global", "workspace.toggle_special" })
        if strings[full] then
            if type(args[1]) ~= "string" or args[1] == "" then E("hl.dsp." .. full .. ": string expected") end
            if full == "exec_cmd" and args[2] ~= nil and type(args[2]) ~= "table" then E("hl.dsp.exec_cmd: rules table expected") end
        elseif args[1] ~= nil and type(args[1]) ~= "table" then
            E("hl.dsp." .. full .. ": table expected")
        end
        if full == "focus" and type(args[1]) == "table" then
            local keys = 0
            for k in pairs(args[1]) do
                if not set({ "direction", "monitor", "workspace", "window", "urgent_or_last", "last", "on_current_monitor" })[k] then
                    E("hl.dsp.focus: unknown field " .. k) end
                keys = keys + 1
            end
            if keys == 0 then E("hl.dsp.focus: nothing to focus") end
        end
        return { __dsp = full }
    end
end
for group, names in pairs(API.dispatchers) do
    local target = hl.dsp
    if group ~= "" then hl.dsp[group] = hl.dsp[group] or {}; target = hl.dsp[group] end
    for _, n in ipairs(names) do target[n] = dsp_fn(group, n) end
end
local function is_dsp(d) return type(d) == "table" and d.__dsp ~= nil end
function hl.dispatch(d) if not is_dsp(d) then E("hl.dispatch: dispatcher expected") end end

local MODS = set(API.modifiers)
local FLAGS = set(API.bind_flags)
local bind_fns = {}
function hl.bind(keys, d, flags)
    if type(keys) ~= "string" or keys == "" then return E("hl.bind: key string expected") end
    local seen = {}
    for tok in (keys .. "+"):gmatch("([^+]*)%+") do
        tok = tok:match("^%s*(.-)%s*$")
        if tok == "" then E("hl.bind '" .. keys .. "': empty key") end
        local up = tok:upper()
        if seen[up] then E("hl.bind '" .. keys .. "': repeated key " .. tok) end
        seen[up] = true
        if MODS[up] and tok ~= up then E("hl.bind '" .. keys .. "': modifier '" .. tok .. "' must be upper case") end
        if not MODS[up] and not (tok:match("^[%w_]+$") or tok:match("^mouse:%d+$") or tok:match("^code:%d+$")) then
            E("hl.bind '" .. keys .. "': odd key '" .. tok .. "'") end
    end
    if type(d) == "function" then bind_fns[#bind_fns + 1] = d
    elseif not is_dsp(d) then E("hl.bind '" .. keys .. "': dispatcher or function expected") end
    if flags ~= nil then
        if type(flags) ~= "table" then E("hl.bind: flags must be a table") else
            for k in pairs(flags) do if not FLAGS[k] then E("hl.bind '" .. keys .. "': unknown flag " .. k) end end end
    end
    return { unbind = function() end, remove = function() end, set_enabled = function() end }
end
function hl.unbind() end
function hl.get_active_window() return { floating = false, class = "kitty", title = "" } end
function hl.get_config(name) return API.options[name] and 1.0 or nil end
function hl.timer() return {} end
hl.notification = { create = function() end }
function require(name) if type(name) ~= "string" then E("require: name expected") end return true end

local src = HF_CONFIG
local f, err = load(src, "=hyprland.lua", "t")
if not f then
    errors[#errors + 1] = "syntax: " .. tostring(err)
else
    local ok, e = pcall(f)
    if not ok then errors[#errors + 1] = "runtime: " .. tostring(e) end
    for _, h in ipairs(handlers) do local ok2, e2 = pcall(h); if not ok2 then errors[#errors + 1] = "handler: " .. tostring(e2) end end
    for _, b in ipairs(bind_fns) do local ok3, e3 = pcall(b); if not ok3 then errors[#errors + 1] = "bind function: " .. tostring(e3) end end
end
HF_RESULT = table.concat(errors, "\n")
if HF_STANDALONE then io.write(HF_RESULT) end
'''


def _long_string(text: str) -> str:
    n = 1
    while f"]{'=' * n}]" in text:
        n += 1
    return f"[{'=' * n}[\n{text}]{'=' * n}]"


def program(config: str, standalone: bool) -> str:
    api = json.loads(API_FILE.read_text())
    return (f"HF_STANDALONE = {'true' if standalone else 'false'}\n"
            f"HF_API = {_lua_value(api)}\n"
            f"HF_CONFIG = {_long_string(config)}\n" + STUB)


def _lua_binary() -> str | None:
    for name in ("lua5.4", "lua54", "lua"):
        p = shutil.which(name)
        if p:
            return p
    return None


def _liblua():
    for name in ("liblua5.4.so.0", "liblua5.4.so", "liblua.so.5.4", ctypes.util.find_library("lua5.4") or ""):
        if not name:
            continue
        try:
            return ctypes.CDLL(name)
        except OSError:
            continue
    return None


def available() -> bool:
    return bool(_lua_binary() or _liblua())


def check_config(config: str) -> list[str]:
    """Problems Hyprland would report (empty = fine)."""
    exe = _lua_binary()
    if exe:
        with tempfile.NamedTemporaryFile("w", suffix=".lua", delete=False) as f:
            f.write(program(config, True))
        try:
            r = subprocess.run([exe, f.name], capture_output=True, text=True, timeout=60)
        finally:
            Path(f.name).unlink()
        out = (r.stdout + (r.stderr if r.returncode else "")).strip()
        return [l for l in out.splitlines() if l.strip()]
    lib = _liblua()
    if lib is None:
        raise RuntimeError("no Lua available")
    lib.luaL_newstate.restype = ctypes.c_void_p
    lib.luaL_openlibs.argtypes = [ctypes.c_void_p]
    lib.luaL_loadbufferx.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_char_p]
    lib.lua_pcallk.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p]
    lib.lua_getglobal.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    lib.lua_tolstring.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
    lib.lua_tolstring.restype = ctypes.c_char_p
    lib.lua_close.argtypes = [ctypes.c_void_p]
    L = lib.luaL_newstate()
    try:
        lib.luaL_openlibs(L)
        code = program(config, False).encode()
        if lib.luaL_loadbufferx(L, code, len(code), b"=harness", None) != 0:
            return ["harness: " + (lib.lua_tolstring(L, -1, None) or b"?").decode()]
        if lib.lua_pcallk(L, 0, 0, 0, None, None) != 0:
            return ["harness: " + (lib.lua_tolstring(L, -1, None) or b"?").decode()]
        lib.lua_getglobal(L, b"HF_RESULT")
        out = (lib.lua_tolstring(L, -1, None) or b"").decode()
        return [l for l in out.splitlines() if l.strip()]
    finally:
        lib.lua_close(L)
