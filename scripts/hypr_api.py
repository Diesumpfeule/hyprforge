#!/usr/bin/env python3
"""Extract the Lua config API (option names + types, rule fields, dispatchers, animation leaves …)
from a Hyprland source checkout into tests/data/hyprland-api.json.

The tests run every generated hyprland.lua against a stub `hl` built from this file, so a
misspelled option, an unknown rule effect or a float where Hyprland wants an integer fails in CI –
without a running Hyprland.

  git clone --depth 1 --branch v0.57.2 https://github.com/hyprwm/Hyprland /tmp/Hyprland
  python3 scripts/hypr_api.py /tmp/Hyprland
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tests/data/hyprland-api.json"


def calls(text: str, pattern: str) -> list[str]:
    """Every call matching `pattern` (a regex ending at its opening parenthesis), with its arguments
    up to the balancing parenthesis."""
    out = []
    for m in re.finditer(pattern, text):
        depth, j = 0, m.end() - 1
        while j < len(text):
            ch = text[j]
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    break
            elif ch == '"':                       # skip string literals (descriptions contain parens)
                j += 1
                while j < len(text) and text[j] != '"':
                    j += 2 if text[j] == "\\" else 1
            j += 1
        out.append(text[m.start():j + 1])
    return out


def num(s: str | None):
    if s is None:
        return None
    s = s.strip().rstrip("fF")
    try:
        return int(s) if re.fullmatch(r"-?\d+", s) else float(s)
    except ValueError:
        return None


def options(src: Path) -> dict:
    text = (src / "src/config/values/ConfigValues.cpp").read_text()
    out = {}
    for call in calls(text, r"MS<\w+>\("):
        m = re.match(r'MS<(\w+)>\("([^"]+)"', call.replace("\n", " "))
        if not m:
            continue
        typ, name = m.groups()
        lua = name.replace(":", ".").replace("-", "_")
        rng = {}
        for key in ("min", "max"):
            mm = re.search(r"\." + key + r"\s*=\s*(-?[\d.]+F?)", call)
            if mm:
                rng[key] = num(mm.group(1))
        mp = re.search(r"OptionMap\{(.*?)\}\s*,?\s*\}", call, re.S)
        names = re.findall(r'\{"([^"]+)",', mp.group(1)) if mp else []
        out[lua] = {"type": typ} | rng | ({"map": names} if names else {})
    return out


def names_in(text: str, block_start: str) -> list[str]:
    return list(typed_in(text, block_start))


def typed_in(text: str, block_start: str) -> dict[str, str]:
    """{field: value type} of a Lua field table (e.g. WINDOW_RULE_EFFECT_DESCS) – the type is the
    CLuaConfig<Type> its factory creates (Bool, Int, Float, String, Gradient, CssGap …)."""
    i = text.find(block_start)
    if i < 0:
        return {}
    j = text.find("};", i)
    return {m.group(1): m.group(2) for m in re.finditer(r'\{"([a-z_0-9]+)",[^{]*\{\s*return new CLuaConfig(\w+)', text[i:j])}


def main(src: Path) -> None:
    rules = (src / "src/config/lua/bindings/LuaBindingsConfigRules.cpp").read_text()
    internal = (src / "src/config/lua/bindings/LuaBindingsInternal.hpp").read_text()
    effects = (src / "src/desktop/rule/windowRule/WindowRuleEffectContainer.cpp").read_text()
    rule = (src / "src/desktop/rule/Rule.cpp").read_text()
    dsp = (src / "src/config/lua/bindings/LuaBindingsDispatchers.cpp").read_text()
    tree = (src / "src/config/shared/animation/AnimationTree.cpp").read_text()
    events = set()
    for f in (src / "src").rglob("*.cpp"):
        events |= set(re.findall(r'"((?:hyprland|config|window|workspace|monitor|layer|keybinds|screenshare)\.[a-z_]+)"',
                                 f.read_text(errors="replace")))
    fns = set()
    for f in (src / "src/config/lua/bindings").glob("*.cpp"):
        fns |= set(re.findall(r'set(?:Mgr)?Fn\(L, (?:mgr, )?"([a-z_]+)"', f.read_text()))

    # hl.dsp.<group>.<name>: each group is a block between lua_newtable and lua_setfield
    i = dsp.find("void Internal::registerDispatcherBindings")
    dispatchers: dict[str, list[str]] = {"": []}
    block: list[str] = []
    for line in dsp[i:].splitlines():
        if "lua_newtable(L);" in line:
            block = []
            continue
        m = re.search(r'setDispatcherFn\(L, "([a-z_]+)"', line)
        if m:
            block.append(m.group(1))
            continue
        m = re.search(r'lua_setfield\(L, -2, "([a-z_]+)"\);', line)
        if m and m.group(1) != "dsp":
            dispatchers[m.group(1)] = block
            block = []
    dispatchers[""] = block                         # the top-level ones come after the last group

    api = {
        "source": "Hyprland " + (src / "VERSION").read_text().strip(),
        "functions": sorted(fns),
        "options": options(src),
        # typed effects, plus the dynamic ones Hyprland takes as plain strings
        "window_effects": {k: "String" for k in re.findall(r'^\s+"([a-z_]+)",\s*//', effects, re.M)
                           if not k.startswith("__")} | typed_in(internal, "WINDOW_RULE_EFFECT_DESCS[]"),
        "match_props": sorted(re.findall(r'\{RULE_PROP_\w+, "([a-z_]+)"\}', rule)),
        "layer_effects": typed_in(rules, "LAYER_RULE_EFFECT_DESCS[]"),
        "workspace_rule": typed_in(rules, "WORKSPACE_RULE_FIELDS[]") | {"workspace": "String", "layout_opts": "Table"},
        "monitor": typed_in(rules, "MONITOR_FIELDS[]") | {"output": "String"},
        "device": typed_in(rules, "DEVICE_FIELDS[]") | {"name": "String"},
        "dispatchers": dispatchers,
        "animation_leaves": sorted(set(re.findall(r'createNode\("([A-Za-z]+)"', tree)) - {"__internal_fadeCTM"}),
        "events": sorted(events),
        "bind_flags": ["allow_input_capture", "auto_consuming", "device", "description", "dont_inhibit", "drag",
                       "click", "ignore_mods", "locked", "long_press", "mouse", "non_consuming", "release",
                       "repeating", "submap_universal", "transparent"],
        "modifiers": ["SHIFT", "CAPS", "CTRL", "CONTROL", "ALT", "MOD1", "MOD2", "MOD3", "SUPER", "WIN",
                      "LOGO", "MOD4", "META", "MOD5"],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(api, indent=1, sort_keys=True) + "\n")
    print(f"{OUT}: {len(api['options'])} options, {len(api['window_effects'])} window effects, "
          f"{sum(len(v) for v in dispatchers.values())} dispatchers")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/Hyprland"))
