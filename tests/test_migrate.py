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

    def test_your_files_point_to_hyprforge_and_keep_your_lines(self):
        home = fresh_home()
        (home / ".config/waybar").mkdir(parents=True)
        (home / ".config/kitty").mkdir(parents=True)
        (home / ".config/waybar/config.jsonc").write_text(
            '{ "include": ["~/.config/waybar/swayforge.jsonc"], "sway/workspaces": { "all-outputs": true } }\n')
        (home / ".config/waybar/style.css").write_text('@import "swayforge.css";\n#workspaces button.focused { color: red; }\n')
        (home / ".config/kitty/kitty.conf").write_text("include swayforge.conf\nfont_size 13\n")
        (home / ".zshrc").write_text(f'source "{home}/.local/share/swayforge/generated/zshrc.zsh"\nalias ll="ls -l"\n')
        from hyprforge import migrate, paths, render, settings
        import copy
        self.assertEqual(len(migrate.rewire_companions()), 4)
        res = render.render_all(copy.deepcopy(settings.DEFAULTS), si=__import__("helpers").sysinfo())
        self.assertEqual(res.errors, [])
        wb = (home / ".config/waybar/config.jsonc").read_text()
        self.assertIn("hyprforge.jsonc", wb)
        self.assertIn('"hyprland/workspaces": { "all-outputs": true }', wb)
        self.assertIn("button.active { color: red; }", (home / ".config/waybar/style.css").read_text())
        self.assertIn("font_size 13", (home / ".config/kitty/kitty.conf").read_text())
        self.assertIn('alias ll="ls -l"', (home / ".zshrc").read_text())
        self.assertIn("hyprforge/generated/zshrc.zsh", (home / ".zshrc").read_text())
        self.assertEqual(len(list(paths.BACKUP_DIR.rglob("kitty.conf"))), 1)

    def test_sway_removal_offered_only_in_hyprland(self):
        import os
        from unittest import mock
        fresh_home()
        from hyprforge import migrate, settings
        migrate.FINISH_MARK.parent.mkdir(parents=True, exist_ok=True)
        migrate.FINISH_MARK.write_text("")
        with mock.patch.object(migrate.subprocess, "Popen") as po:
            migrate.offer_finish_switch(settings.load())                   # not inside Hyprland
            po.assert_not_called()
            with mock.patch.dict(os.environ, {"HYPRLAND_INSTANCE_SIGNATURE": "x"}):
                migrate.offer_finish_switch(settings.load())               # swayforge not installed
            po.assert_not_called()
        self.assertFalse(migrate.FINISH_MARK.exists())

    def test_nothing_there(self):
        fresh_home()
        from hyprforge import migrate
        self.assertIn("nothing to take over", migrate.from_swayforge()[0])


if __name__ == "__main__":
    unittest.main()
