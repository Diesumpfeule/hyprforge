"""Touchpad scrolling: mouse-wheel direction by default; files from before are moved over once."""
import unittest

from helpers import fresh_home


class Touchpad(unittest.TestCase):
    def setUp(self):
        fresh_home()
        from hyprforge import settings
        self.settings = settings

    def test_default_is_mouse_wheel(self):
        s = self.settings.load()
        self.assertFalse(s["input"]["touchpad_natural"])

    def test_old_file_moves_over_once(self):
        st = self.settings
        old = {"input": {"touchpad_natural": True, "touchpad_tap": True}}
        new = st._migrate(old)
        self.assertFalse(new["input"]["touchpad_natural"])
        self.assertTrue(new["input"]["touchpad_scroll_v2"])
        # chosen again afterwards: stays as you set it
        again = st._migrate({"input": {"touchpad_natural": True, "touchpad_scroll_v2": True}})
        self.assertTrue(again["input"]["touchpad_natural"])

    def test_hyprland_config(self):
        from hyprforge import hyprconf, render
        s = self.settings.load()
        conf = hyprconf.render(render.make_ctx(s))
        self.assertRegex(conf, r"touchpad = \{[^}]*natural_scroll = false")
        self.assertRegex(conf, r"touchpad = \{[^}]*tap_to_click = true")


if __name__ == "__main__":
    unittest.main()
