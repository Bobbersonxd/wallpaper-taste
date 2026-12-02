"""SQLite storage + taste model."""
import json
import math
import random
import sqlite3
import time

from . import paths

# --- how strongly taste steers choices ---
MIN_RATINGS = 20     # below this: pure random, no curation at all
FULL_RATINGS = 100   # at/above this: curation at full (but still capped) strength
MIN_TAG_SAMPLES = 3  # a tag needs this many rated images before it counts
RATING_VALUE = {1: -2, 2: -1, 3: 0, 4: 1, 5: 3}  # a 5-star counts extra
MAX_CURATION = 0.7   # never curate more than 70%; the rest always stays random


def db():
    c = sqlite3.connect(paths.data_dir() / "wallpapers.db")
    c.row_factory = sqlite3.Row
    c.executescript("""
    CREATE TABLE IF NOT EXISTS images(
        id TEXT PRIMARY KEY, path TEXT, tags TEXT, status TEXT DEFAULT 'queued',
        rating INTEGER, added REAL);
    CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
    """)
    return c


def image_path(row):
    """Images are stored by file name so the data folder can be moved."""
    return paths.img_dir() / row["path"]


def has_file(row):
    return bool(row["path"]) and image_path(row).exists()


def get_meta(c, k, default=None):
    r = c.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone()
    return r["v"] if r else default


def set_meta(c, k, v):
    c.execute("INSERT OR REPLACE INTO meta VALUES(?,?)", (k, str(v)))
    c.commit()


def add_image(c, id_, filename, tags):
    c.execute("INSERT OR IGNORE INTO images(id,path,tags,added) VALUES(?,?,?,?)",
              (id_, filename, json.dumps(tags), time.time()))
    c.commit()


def known_ids(c):
    return {r["id"] for r in c.execute("SELECT id FROM images")}


def rate(c, id_, stars):
    c.execute("UPDATE images SET rating=?, status='rated' WHERE id=?", (stars, id_))
    c.commit()


def n_rated(c):
    return c.execute("SELECT COUNT(*) FROM images WHERE rating IS NOT NULL").fetchone()[0]


def strength(c):
    """0 until MIN_RATINGS votes, then ramps up to MAX_CURATION at FULL_RATINGS."""
    ramp = max(0.0, min(1.0, (n_rated(c) - MIN_RATINGS) / (FULL_RATINGS - MIN_RATINGS)))
    return ramp * MAX_CURATION


def five_star_tags(c):
    """tag -> how many of your 5-star images carry it (these seed the search pool)."""
    counts = {}
    for r in c.execute("SELECT tags FROM images WHERE rating=5"):
        for t in json.loads(r["tags"]):
            counts[t] = counts.get(t, 0) + 1
    return counts


def tag_weights(c):
    """Smoothed average rating value per tag. Positive = liked."""
    sums, counts = {}, {}
    for r in c.execute("SELECT tags, rating FROM images WHERE rating IS NOT NULL"):
        for t in json.loads(r["tags"]):
            sums[t] = sums.get(t, 0) + RATING_VALUE[r["rating"]]
            counts[t] = counts.get(t, 0) + 1
    return {t: sums[t] / (counts[t] + 2) for t in sums if counts[t] >= MIN_TAG_SAMPLES}


def score(tags, weights):
    if not tags:
        return 0.0
    return sum(weights.get(t, 0) for t in tags) / math.sqrt(len(tags))


def top_taste(c, n=10):
    s = sorted(tag_weights(c).items(), key=lambda kv: kv[1], reverse=True)
    return s[:n], s[-n:]


def next_queued(c):
    """Next unseen image: random while data is thin, best-scoring as taste firms up."""
    rows = c.execute("SELECT * FROM images WHERE status='queued'").fetchall()
    if not rows:
        return None
    if random.random() >= strength(c):
        return random.choice(rows)
    w = tag_weights(c)
    return max(rows, key=lambda r: score(json.loads(r["tags"]), w))


def pick_for_screensaver(c, exclude=()):
    """Pick one image to show: same taste logic as the wallpaper, over images that have files.

    Rated images count by their vote (5 stars most, 1 star never); unrated ones by how well
    their tags match what you like. The more you've rated, the more it favours your taste."""
    rows = [r for r in c.execute("SELECT * FROM images WHERE path != ''")
            if r["rating"] != 1 and has_file(r)]
    pool = [r for r in rows if r["id"] not in set(exclude)] or rows
    if not pool:
        return None
    w = tag_weights(c)
    k = 0.3 + strength(c)  # even early on, 5-star images are a bit more likely
    weights = []
    for r in pool:
        v = RATING_VALUE[r["rating"]] if r["rating"] else score(json.loads(r["tags"]), w)
        weights.append(math.exp(k * v))
    return random.choices(pool, weights)[0]
