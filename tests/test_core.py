import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_tmp = tempfile.mkdtemp()
os.environ["WALLPAPER_TASTE_HOME"] = _tmp

from wallpaper_taste import autostart, paths, rotate, setter, store  # noqa: E402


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


def add(c, id_, tags, status="queued", rating=None):
    store.add_image(c, id_, f"{id_}.jpg", tags)
    c.execute("UPDATE images SET status=?, rating=? WHERE id=?", (status, rating, id_))
    c.commit()


class Taste(unittest.TestCase):
    def test_no_curation_until_enough_ratings(self):
        c = fresh()
        for i in range(19):
            add(c, f"a{i}", ["x"], "rated", 5)
        self.assertEqual(store.strength(c), 0.0)
        add(c, "a19", ["x"], "rated", 5)
        add(c, "a20", ["x"], "rated", 5)
        self.assertGreater(store.strength(c), 0.0)

    def test_curation_capped(self):
        c = fresh()
        for i in range(300):
            add(c, f"a{i}", ["x"], "rated", 5)
        self.assertAlmostEqual(store.strength(c), store.MAX_CURATION)

    def test_rare_tags_ignored_and_five_star_counts_extra(self):
        c = fresh()
        for i in range(3):
            add(c, f"f{i}", ["cats"], "rated", 5)
            add(c, f"d{i}", ["spiders"], "rated", 1)
        add(c, "one", ["rare"], "rated", 5)
        w = store.tag_weights(c)
        self.assertNotIn("rare", w)
        self.assertGreater(w["cats"], 0)
        self.assertLess(w["spiders"], 0)
        self.assertGreater(abs(w["cats"]), abs(w["spiders"]))  # 5-star outweighs 1-star
        self.assertEqual(store.five_star_tags(c)["cats"], 3)


class History(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(setter, "set_wallpaper", return_value=True)
        p.start()
        self.addCleanup(p.stop)

    def test_back_forward_and_vote_gating(self):
        c = fresh()
        for i in "abc":
            add(c, i, ["t"])
        ids = [rotate.advance(c)["id"] for _ in range(3)]
        self.assertTrue(rotate.can_back(c))
        self.assertFalse(rotate.can_forward(c))
        self.assertFalse(rotate.has_vote(c))
        store.rate(c, ids[2], 4)
        self.assertTrue(rotate.has_vote(c))
        self.assertEqual(rotate.go_back(c)["id"], ids[1])
        self.assertEqual(rotate.go_back(c)["id"], ids[0])
        self.assertIsNone(rotate.go_back(c))
        self.assertTrue(rotate.can_forward(c))  # even though ids[0] is unrated
        self.assertEqual(rotate.go_forward(c)["id"], ids[1])
        self.assertEqual(rotate.go_forward(c)["id"], ids[2])
        self.assertIsNone(rotate.go_forward(c))

    def test_empty_queue(self):
        self.assertIsNone(rotate.advance(fresh()))


class Platform(unittest.TestCase):
    def test_images_stored_by_name_inside_data_dir(self):
        c = fresh()
        add(c, "z", ["t"])
        row = c.execute("SELECT * FROM images WHERE id='z'").fetchone()
        self.assertEqual(row["path"], "z.jpg")
        self.assertEqual(store.image_path(row).parent.parent, paths.data_dir())

    def test_linux_setter_picks_desktop_tool(self):
        with mock.patch("sys.platform", "linux"), \
             mock.patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "KDE"}), \
             mock.patch.object(setter, "_run", return_value=True) as run:
            self.assertTrue(setter.set_wallpaper("/tmp/x.jpg"))
            self.assertEqual(run.call_args_list[0][0][0], "plasma-apply-wallpaperimage")

    def test_autostart_writes_and_removes_file(self):
        with tempfile.TemporaryDirectory() as home, \
             mock.patch.object(Path, "home", return_value=Path(home)), \
             mock.patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "GNOME"}, clear=False):
            os.environ.pop("XDG_CONFIG_HOME", None)
            autostart.install()
            f = autostart._paths()
            self.assertTrue(f.exists())
            self.assertIn("wallpaper_taste", f.read_text())
            autostart.uninstall()
            self.assertFalse(f.exists())

    def test_no_personal_paths_in_source(self):
        here = Path(__file__).resolve().parent.parent
        bad = ("/home/", "@gmail")
        for f in list((here / "wallpaper_taste").glob("*.py")) + [here / "README.md"]:
            text = f.read_text()
            for b in bad:
                self.assertNotIn(b, text, f"{b} found in {f.name}")


if __name__ == "__main__":
    unittest.main()
