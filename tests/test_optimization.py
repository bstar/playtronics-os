import importlib.util
import os
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("optimization", Path(__file__).resolve().parents[1] / "distro/optimization.py")
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)


class GamingTests(unittest.TestCase):
    def test_unchanged_by_default(self):
        game = ["game with spaces", "--", "a; b", "$(a)"]
        cmd, env = app.launch(app.DEFAULT, game)
        self.assertEqual(cmd, game)
        self.assertEqual(env, dict(os.environ))

    def test_saved_preferences_and_bad_files(self):
        with tempfile.TemporaryDirectory() as d:
            old = app.SETTINGS
            self.addCleanup(setattr, app, "SETTINGS", old)
            app.SETTINGS = Path(d) / "prefs.json"
            app.save(dict(app.DEFAULT, hud=True, limit=90))
            self.assertEqual(app.load()["limit"], 90)
            for text in ("bad input", '[]', '{"scale":"fake","limit":true,"hud":"yes"}'):
                app.SETTINGS.write_text(text)
                self.assertEqual(app.load(), app.DEFAULT)

    def test_hud_and_limiter(self):
        cmd, env = app.launch(dict(app.DEFAULT, gamemode=True, limit=60), ["game"])
        self.assertEqual(cmd, ["gamemoderun", "mangohud", "game"])
        self.assertEqual(env["MANGOHUD_CONFIG"], "no_display,fps_limit=60")

    def test_nested(self):
        for scale, filter_name, height in (("FSR","fsr","720"), ("NIS","nis","720"), ("Integer","nearest","540")):
            cmd, _ = app.launch(dict(app.DEFAULT, hud=True, scale=scale, fullscreen=True, limit=120), ["game","a b"])
            self.assertEqual(cmd[0], "gamescope")
            self.assertEqual(cmd[cmd.index("-h")+1], height)
            self.assertEqual(cmd[cmd.index("-F")+1], filter_name)
            self.assertIn("--mangoapp", cmd)
            self.assertIn("-f", cmd)
            self.assertEqual(cmd[-3:], ["--", "game", "a b"])
