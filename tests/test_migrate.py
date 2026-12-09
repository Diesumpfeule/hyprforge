"""Coming from swayforge: settings, own files and Sway shortcuts come along, swayforge's folder stays."""
import unittest

from helpers import fresh_home


class FromSwayforge(unittest.TestCase):
    def test_takes_everything_along_once(self):
        home = fresh_home()
        src = home / ".config/swayforge"
        (src / "themes").mkdir(parents=True)
        (src / "settings.toml").write_text('[theme]\nname = "nord"\n[look]\ntitle_bars = true\nradius = 3\n'
                                           '[keys]\nfocus_parent = "$mod+p"\n')
        (src / "themes/mine.toml").write_text('name = "Mine"\n')
        (src / "notes.md").write_text("hello\n")
        sway = home / ".config/sway"
        sway.mkdir(parents=True)
        (sway / "custom.conf").write_text("bindsym $mod+F9 exec pavucontrol\n")
        from hyprforge import migrate, paths, settings
        out = migrate.from_swayforge()
        self.assertIn("3 file(s) taken over", out[0])
        s = settings.load()
        self.assertEqual((s["theme"]["name"], s["look"]["radius"]), ("nord", 3))
        self.assertEqual(s["keys"].get("maximize"), "$mod+p")            # renamed action
        self.assertNotIn("title_bars", s["look"])
        self.assertNotIn("title_bars", paths.SETTINGS_FILE.read_text())
        self.assertTrue((paths.CONFIG_DIR / "themes/mine.toml").exists())
        self.assertIn('hl.bind("SUPER + F9", hl.dsp.exec_cmd("pavucontrol"))', paths.HYPR_CUSTOM.read_text())
        again = migrate.from_swayforge()
        self.assertIn("kept as they were", again[0])
        self.assertIn("already translated", again[1])
        self.assertEqual(paths.HYPR_CUSTOM.read_text().count("F9"), 1)
        self.assertTrue((src / "settings.toml").exists())                # swayforge's folder is left alone

    def test_nothing_there(self):
        fresh_home()
        from hyprforge import migrate
        self.assertIn("nothing to take over", migrate.from_swayforge()[0])


if __name__ == "__main__":
    unittest.main()
