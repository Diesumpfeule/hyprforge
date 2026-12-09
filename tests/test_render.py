"""Every theme × layout (× transparency) renders valid configs."""
import copy
import json
import re
import unittest

import hyprcheck
from helpers import fresh_home, sysinfo


def balanced(text: str) -> bool:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r'"[^"\n]*"', "", text)
    depth = 0
    for ch in text:
        depth += ch == "{"
        depth -= ch == "}"
        if depth < 0:
            return False
    return depth == 0


def rofi_gradients_ok(text: str) -> str | None:
    """Rofi's linear-gradient takes a direction and plain colours – no stop positions ("#fff 12%" breaks rofi)."""
    i = 0
    while (i := text.find("linear-gradient(", i)) >= 0:
        j, depth, args, cur = i + len("linear-gradient("), 1, [], ""
        while depth:
            ch = text[j]
            depth += (ch == "(") - (ch == ")")
            if depth and ch == "," and depth == 1:
                args.append(cur.strip())
                cur = ""
            elif depth:
                cur += ch
            j += 1
        args.append(cur.strip())
        for a in args[1:]:
            if " " in re.sub(r"\([^)]*\)", "", a):
                return f"colour with a position in rofi: {a!r}"
        i = j
    return None


class RenderMatrix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = fresh_home()
        from hyprforge import layouts, render, settings, themes
        cls.render, cls.settings, cls.themes, cls.layouts = render, settings, themes, layouts

    def render_combo(self, theme: str, layout: str, ui: float = 1.0, look: dict | None = None, **si):
        s = copy.deepcopy(self.settings.DEFAULTS)
        s["theme"]["name"], s["bar"]["layout"], s["look"]["ui_opacity"] = theme, layout, ui
        s["look"].update(look or {})
        res = self.render.render_all(s, si=sysinfo(**si))
        self.assertEqual(res.errors, [], f"{theme}/{layout}")
        cfg = self.home / ".config"
        problem = rofi_gradients_ok((cfg / "rofi/themes/hyprforge.rasi").read_text())
        self.assertIsNone(problem, f"{theme}/{layout}: {problem}")
        for f in ("waybar/hyprforge.css", "rofi/themes/hyprforge.rasi", "gtk-3.0/hyprforge.css"):
            t = (cfg / f).read_text()
            self.assertTrue(balanced(t), f"unbalanced braces in {f} ({theme}/{layout}/{ui})")
            self.assertNotIn("{{", t)
            self.assertNotRegex(t, r"(?<![A-Za-z])None(?![A-Za-z])")
        body = "\n".join(l for l in (cfg / "waybar/hyprforge.jsonc").read_text().splitlines() if not l.lstrip().startswith("//"))
        json.loads(body)
        hypr = (cfg / "hypr/hyprland.lua").read_text()
        self.assertIn("hyprforge generated", hypr)
        self.assertNotRegex(hypr, r"(?<![A-Za-z_])None(?![A-Za-z_])")
        if hyprcheck.available():
            self.assertEqual(hyprcheck.check_config(hypr), [], f"{theme}/{layout}")
        return s, hypr

    def test_all_themes_all_layouts(self):
        for tid in self.themes.all_themes():
            for lid in self.layouts.LAYOUTS:
                with self.subTest(theme=tid, layout=lid):
                    self.render_combo(tid, lid)

    def test_transparency(self):
        for lid in self.layouts.LAYOUTS:
            with self.subTest(layout=lid):
                self.render_combo("catppuccin-mocha", lid, ui=0.4)

    def test_desktop_pc(self):
        self.render_combo("rust", "win98", laptop=False, bluetooth=False)

    def test_effects_and_motion(self):
        variants = [
            {"animations": m} for m in ("auto", "off", "calm", "classic", "aero", "terminal", "gothic", "chrome", "playful")
        ] + [
            {"fx_blur_style": b, "fx_blur_strength": n} for b in ("kawase", "acrylic", "aurora", "fluid_jar") for n in (1, 10)
        ] + [
            {"tiling": t} for t in ("dwindle", "master", "scrolling")
        ] + [
            {"window_opacity": 0.3, "window_opacity_inactive": 0.3, "fx_border_spin": True, "fx_wobble": True,
             "fx_motion_blur": True, "fx_glow": False, "fx_border_gradient": False, "fx_blur": False, "anim_speed": 3.0},
            {"tiling_only": True, "shadows": False, "anim_speed": 0.25},
        ]
        for v in variants:
            with self.subTest(**v):
                s, hypr = self.render_combo("dracula", "glass", look=v)
                if v.get("animations") == "off":
                    self.assertRegex(hypr, r"animations = \{[^}]*enabled = false")

    def test_monitors_and_keys(self):
        outs = [{"name": "DP-1", "active": True, "make": "Dell Inc.", "model": "U2720Q", "serial": "AB12",
                 "current_mode": {"width": 3840, "height": 2160}},
                {"name": "eDP-1", "active": True, "current_mode": {"width": 1920, "height": 1200}}]
        s = copy.deepcopy(self.settings.DEFAULTS)
        s["display"]["outputs"] = {"Dell Inc. U2720Q AB12": {"mode": "3840x2160@60", "scale": 1.5, "pos": "0 0",
                                                              "transform": "90", "adaptive_sync": True},
                                   "eDP-1": {"enabled": False}}
        s["display"]["primary"] = "Dell Inc. U2720Q AB12"
        s["keys"] = {"terminal": "$mod+Shift+t", "kill": "$mod+Ctrl+q"}
        res = self.render.render_all(s, si=sysinfo(outputs=outs))
        self.assertEqual(res.errors, [])
        hypr = (self.home / ".config/hypr/hyprland.lua").read_text()
        self.assertIn('desc:Dell Inc. U2720Q AB12', hypr)
        self.assertIn('"SUPER + SHIFT + t"', hypr)
        if hyprcheck.available():
            self.assertEqual(hyprcheck.check_config(hypr), [])

    def test_readable_text_on_accent(self):
        # every theme: text placed on the accent colour must be readable (contrast ≥ 3)
        for tid, t in self.themes.all_themes().items():
            c = dict(t.colors)
            for bg in ("accent", "accent2", "red", "green"):
                fg = self.render.readable(c[bg], "#ffffff", c)
                self.assertGreaterEqual(self.render.contrast(fg, c[bg]), 3.0, f"{tid}: text on {bg}")


class Portal(unittest.TestCase):
    def test_screen_picker_config(self):
        fresh_home()
        from hyprforge import render, settings
        render.render_all(copy.deepcopy(settings.DEFAULTS), si=sysinfo())
        from hyprforge import paths
        self.assertIn("ScreenCast=hyprland", (paths.XDG_CONFIG / "xdg-desktop-portal/hyprland-portals.conf").read_text())
        self.assertIn("screencopy", (paths.XDG_CONFIG / "hypr/xdph.conf").read_text())

    def test_lock_and_idle(self):
        fresh_home()
        from hyprforge import paths, render, settings
        render.render_all(copy.deepcopy(settings.DEFAULTS), si=sysinfo())
        lock = (paths.XDG_CONFIG / "hypr/hyprlock.conf").read_text()
        idle = (paths.XDG_CONFIG / "hypr/hypridle.conf").read_text()
        self.assertTrue(balanced(lock) and balanced(idle))
        self.assertIn("input-field", lock)
        self.assertNotIn("{{", lock)
        self.assertIn("lock_cmd", idle)
        self.assertIn("listener", idle)


if __name__ == "__main__":
    unittest.main()


class CustomLayouts(unittest.TestCase):
    def test_sanitize_rejects_junk(self):
        fresh_home()
        from hyprforge import layouts
        c = layouts.sanitize({"label": "x\nevil", "base": "nope", "position": "middle", "left": ["cpu", "cpu", "rm -rf"],
                              "right": "cpu", "height": 999, "opacity": "a", "ws_style": "emoji"})
        self.assertEqual((c["base"], c["position"], c["left"], c["right"], c["height"], c["ws_style"]),
                         ("modern", "top", ["cpu"], [], 72, "numbers"))
        self.assertNotIn("\n", c["label"])
        self.assertFalse(layouts.delete_user("../settings"))

    def test_every_base_and_position_renders(self):
        home = fresh_home()
        from hyprforge import layouts, render, settings
        for base in layouts.LAYOUTS:
            for pos in layouts.POSITIONS:
                with self.subTest(base=base, pos=pos):
                    lid = layouts.save_user({"label": f"T {base} {pos}", "base": base, "position": pos, "margin": 6,
                                             "left": ["start", "workspaces", "taskbar"], "center": ["clock"],
                                             "right": ["gpu", "battery", "keyboard", "tray", "power"],
                                             "ws_style": "roman", "text_mode": "text", "radius": 8})
                    s = copy.deepcopy(settings.DEFAULTS)
                    s["bar"]["layout"] = lid
                    res = render.render_all(s, si=sysinfo())
                    self.assertEqual(res.errors, [])
                    body = "\n".join(l for l in (home / ".config/waybar/hyprforge.jsonc").read_text().splitlines()
                                     if not l.lstrip().startswith("//"))
                    cfg = json.loads(body)
                    self.assertEqual(cfg["position"], pos)
                    self.assertIn("wlr/taskbar", cfg)
                    self.assertIn("custom/start", cfg)
                    css = (home / ".config/waybar/hyprforge.css").read_text()
                    self.assertTrue(balanced(css))
                    self.assertIn("your layout", css)
                    layouts.delete_user(lid)

    def test_deleted_layout_falls_back(self):
        fresh_home()
        from hyprforge import layouts
        self.assertEqual(layouts.get("my-gone").id, "modern")
        self.assertFalse(layouts.exists("my-gone"))
