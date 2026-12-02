"""Wallpaper switching and browsing history (shared by the GUI and the command line)."""
import json
import os
import sys
import time

from . import config, setter, store

HIST_MAX = 30


def _state(c):
    hist = json.loads(store.get_meta(c, "history", "[]"))
    pos = int(store.get_meta(c, "pos", "-1"))
    cur = store.get_meta(c, "current")
    if cur in hist:  # the wallpaper actually showing is the source of truth for position
        if not (0 <= pos < len(hist)) or hist[pos] != cur:
            pos = hist.index(cur)
    elif cur:
        hist, pos = hist + [cur], len(hist)
    return hist, pos


def _save(c, hist, pos):
    if len(hist) > HIST_MAX:
        drop = len(hist) - HIST_MAX
        hist, pos = hist[drop:], max(0, pos - drop)
    store.set_meta(c, "history", json.dumps(hist))
    store.set_meta(c, "pos", pos)


def _log(c, what, id_):
    if not config.load()["debug_log"]:
        return
    from . import paths
    hist, pos = _state(c)
    with open(paths.data_dir() / "history.log", "a") as f:
        f.write(f"{time.strftime('%m-%d %H:%M:%S')} {what:8} id={id_} pos={pos}/{len(hist) - 1} "
                f"proc={os.path.basename(sys.argv[0]) or 'gui'}\n")


def _show(c, id_, what="show"):
    row = c.execute("SELECT * FROM images WHERE id=?", (id_,)).fetchone()
    store.set_meta(c, "current", id_)
    setter.set_wallpaper(store.image_path(row))
    _log(c, what, id_)
    return row


def advance(c=None):
    """Show the next unseen wallpaper. Returns its row, or None if the queue is empty."""
    c = c or store.db()
    nxt = store.next_queued(c)
    if nxt is None:
        return None
    c.execute("UPDATE images SET status='shown' WHERE id=?", (nxt["id"],))
    c.commit()
    hist, _ = _state(c)
    hist.append(nxt["id"])
    _save(c, hist, len(hist) - 1)
    _show(c, nxt["id"], "new")
    return nxt


def queue_len(c):
    return c.execute("SELECT COUNT(*) FROM images WHERE status='queued'").fetchone()[0]


def can_back(c):
    return _state(c)[1] > 0


def can_forward(c):
    hist, pos = _state(c)
    return pos < len(hist) - 1


def go_back(c):
    hist, pos = _state(c)
    if pos <= 0:
        return None
    _save(c, hist, pos - 1)
    return _show(c, hist[pos - 1], "back")


def go_forward(c):
    hist, pos = _state(c)
    if pos >= len(hist) - 1:
        return None
    _save(c, hist, pos + 1)
    return _show(c, hist[pos + 1], "forward")


def has_vote(c):
    cur = store.get_meta(c, "current")
    r = c.execute("SELECT rating FROM images WHERE id=?", (cur,)).fetchone() if cur else None
    return bool(r and r["rating"])


def rotate_now():
    """Command-line / timer entry: fetch first if the queue is empty, then switch."""
    c = store.db()
    if queue_len(c) == 0:
        from . import fetch
        fetch.run()
    r = advance(c)
    store.set_meta(c, "last_rotate", time.time())
    return r


def prune(c=None, keep=None):
    """Delete image files beyond the storage limit (taste data is kept).

    Lowest-rated and oldest go first. Never touches the current wallpaper, your back/forward
    history, or images still waiting in the queue."""
    c = c or store.db()
    keep = keep or config.load()["max_images"]
    rows = c.execute("SELECT * FROM images WHERE path != ''").fetchall()
    if len(rows) <= keep:
        return 0
    hist, _ = _state(c)
    protected = set(hist) | {store.get_meta(c, "current")}
    victims = [r for r in rows if r["status"] != "queued" and r["id"] not in protected]
    victims.sort(key=lambda r: (r["rating"] or 3, r["added"]))
    removed = 0
    for r in victims[: len(rows) - keep]:
        try:
            store.image_path(r).unlink()
        except OSError:
            pass
        c.execute("UPDATE images SET path='' WHERE id=?", (r["id"],))
        removed += 1
    c.commit()
    return removed
