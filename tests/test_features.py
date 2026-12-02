import json
import os
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

_tmp = tempfile.mkdtemp()
os.environ["WALLPAPER_TASTE_HOME"] = _tmp

from wallpaper_taste import config, paths, rotate, setter, store  # noqa: E402


def fresh():
    """Empty the test data folder (tables are cleared rather than the file deleted: Windows
    refuses to delete a SQLite file that's still open)."""
    c = store.db()
    c.executescript("DELETE FROM images; DELETE FROM meta;")
    c.commit()
    for f in paths.img_dir().glob("*"):
        f.unlink()
    cfg = paths.data_dir() / "config.json"
    if cfg.exists():
        cfg.unlink()
    return c


def add(c, id_, tags=("t",), status="queued", rating=None, added=0, file=True):
    store.add_image(c, id_, f"{id_}.jpg", list(tags))
    c.execute("UPDATE images SET status=?, rating=?, added=? WHERE id=?", (status, rating, added, id_))
    c.commit()
    if file:
        (paths.img_dir() / f"{id_}.jpg").write_bytes(b"x")


class Config(unittest.TestCase):
    def test_defaults_clamp_and_ignore_junk(self):
        fresh()
        self.assertEqual(config.load()["rotate_hours"], 8.0)
        cfg = config.save({"rotate_hours": 0, "max_images": 10**9, "fetch_days": "abc", "bogus": 1})
        self.assertEqual(cfg["rotate_hours"], config.LIMITS["rotate_hours"][0])
        self.assertEqual(cfg["max_images"], config.LIMITS["max_images"][1])
        self.assertEqual(cfg["fetch_days"], 3)
        self.assertNotIn("bogus", cfg)
        self.assertEqual(config.load(), cfg)  # persisted

    def test_screensaver_opt_in(self):
        fresh()
        self.assertFalse(config.load()["screensaver"])
        self.assertTrue(config.save({"screensaver": True})["screensaver"])
        config.save({"screensaver": False})


class Prune(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(setter, "set_wallpaper", return_value=True)
        p.start()
        self.addCleanup(p.stop)

    def test_keeps_limit_and_protects_current_history_and_queue(self):
        c = fresh()
        add(c, "low", status="rated", rating=2, added=1)
        add(c, "mid", status="shown", added=2)
        add(c, "high", status="rated", rating=5, added=3)
        add(c, "cur", status="rated", rating=1, added=0)       # oldest + 1 star, but current
        add(c, "q1")
        add(c, "q2")
        store.set_meta(c, "current", "cur")
        store.set_meta(c, "history", json.dumps(["cur"]))
        store.set_meta(c, "pos", "0")
        removed = rotate.prune(c, keep=4)
        self.assertEqual(removed, 2)
        gone = {r["id"] for r in c.execute("SELECT id FROM images WHERE path=''")}
        self.assertEqual(gone, {"low", "mid"})                  # lowest-rated / unrated first
        self.assertFalse((paths.img_dir() / "low.jpg").exists())
        self.assertTrue((paths.img_dir() / "cur.jpg").exists())
        self.assertEqual(c.execute("SELECT COUNT(*) FROM images").fetchone()[0], 6)  # taste data kept

    def test_under_limit_removes_nothing(self):
        c = fresh()
        add(c, "a", status="rated", rating=3)
        self.assertEqual(rotate.prune(c, keep=50), 0)


class ScreensaverPicker(unittest.TestCase):
    def test_never_shows_one_star_or_missing_files(self):
        c = fresh()
        add(c, "bad", status="rated", rating=1)
        add(c, "gone", status="rated", rating=5, file=False)
        add(c, "ok", status="rated", rating=3)
        for _ in range(20):
            self.assertEqual(store.pick_for_screensaver(c)["id"], "ok")

    def test_prefers_high_ratings(self):
        c = fresh()
        add(c, "five", status="rated", rating=5)
        add(c, "three", status="rated", rating=3)
        add(c, "two", status="rated", rating=2)
        n = Counter(store.pick_for_screensaver(c)["id"] for _ in range(1500))
        self.assertGreater(n["five"], n["three"])
        self.assertGreater(n["three"], n["two"])

    def test_avoids_recent_and_handles_empty(self):
        c = fresh()
        self.assertIsNone(store.pick_for_screensaver(c))
        add(c, "a", status="rated", rating=4)
        add(c, "b", status="rated", rating=4)
        for _ in range(20):
            self.assertEqual(store.pick_for_screensaver(c, exclude=["a"])["id"], "b")
        self.assertEqual(store.pick_for_screensaver(c, exclude=["a", "b"]) is not None, True)


@unittest.skipUnless(os.environ.get("QT_QPA_PLATFORM") == "offscreen", "set QT_QPA_PLATFORM=offscreen")
class QtSmoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from PyQt6.QtWidgets import QApplication
        except ImportError:
            raise unittest.SkipTest("PyQt6 not installed")
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        p = mock.patch.object(setter, "set_wallpaper", return_value=True)
        p.start()
        self.addCleanup(p.stop)

    def test_settings_dialog_roundtrip(self):
        from wallpaper_taste.settings import SettingsDialog
        fresh()
        d = SettingsDialog(idle_supported=False)
        d.rotate.setValue(2.5)
        d.max_images.setValue(77)
        d.ss_on.setChecked(True)
        config.save(d.values())
        cfg = config.load()
        self.assertEqual((cfg["rotate_hours"], cfg["max_images"], cfg["screensaver"]), (2.5, 77, True))
        config.save({"screensaver": False})

    def test_screensaver_votes_and_closes(self):
        from PyQt6.QtCore import QEvent, Qt
        from PyQt6.QtGui import QImage, QKeyEvent
        from wallpaper_taste.screensaver import Screensaver
        c = fresh()
        img = QImage(64, 48, QImage.Format.Format_RGB32)
        img.fill(0x336699)
        img.save(str(paths.img_dir() / "p.png"))
        store.add_image(c, "p", "p.png", ["t"])
        s = Screensaver()
        self.assertTrue(s.start())
        w = s.windows[0]
        w.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_5, Qt.KeyboardModifier.NoModifier))
        self.assertEqual(store.db().execute("SELECT rating FROM images WHERE id='p'").fetchone()[0], 5)
        self.assertTrue(s.running)          # rating doesn't end it
        w.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Space, Qt.KeyboardModifier.NoModifier))
        self.assertFalse(s.running)         # any other key does

    def test_bar_gear_only_when_unlocked(self):
        from wallpaper_taste.gui import Voter
        c = fresh()
        add(c, "x")
        store.set_meta(c, "locked", "0")
        v = Voter()
        v.show()
        self.assertFalse(v.gear_btn.isHidden())
        v.toggle_lock()
        self.assertTrue(v.gear_btn.isHidden())
        v.toggle_lock()
        self.assertFalse(v.gear_btn.isHidden())


if __name__ == "__main__":
    unittest.main()
