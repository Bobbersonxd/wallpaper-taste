"""Gather new wallpapers from Wallhaven (public API, safe-for-work only), steered by taste."""
import json
import random
import sys
import time
import urllib.parse
import urllib.request

from . import config, paths, store

API = "https://wallhaven.cc/api/v1"
UA = {"User-Agent": "wallpaper-taste/1.0"}
POOL = 30              # candidates inspected per run
SEED_QUERIES = 4       # searches built from 5-star tags (on as soon as you have a 5-star)
SEED_POOL_SHARE = 0.6  # at most this share of the inspected pool comes from those searches


def _get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read()


def _json(url):
    return json.loads(_get(url))


def _search(q, base):
    p = dict(base, q=q) if q else dict(base, sorting=random.choice(["random", "toplist"]))
    try:
        return _json(f"{API}/search?{urllib.parse.urlencode(p)}")["data"]
    except Exception as e:
        print("search failed:", e, file=sys.stderr)
        return []


def candidates(c, weights):
    """Returns (all candidates, ids that came from 5-star-tag searches)."""
    out, seeded = {}, set()
    base = {"categories": "111", "purity": "100", "atleast": "1920x1080",
            "ratios": "16x9,16x10,21x9", "sorting": "random"}
    five = store.five_star_tags(c)
    if five:  # tags shared by more 5-star images are picked more often; pairs sharpen the match
        tags, wts = list(five), list(five.values())
        for _ in range(SEED_QUERIES):
            picked = {random.choices(tags, wts)[0] for _ in range(2)}
            found = _search(" ".join(sorted(picked)), base) or _search(next(iter(picked)), base)
            for d in found:
                out[d["id"]] = d["path"]
                seeded.add(d["id"])
            time.sleep(1.5)
    liked = [t for t, w in sorted(weights.items(), key=lambda kv: -kv[1]) if w > 0.3][:8]
    queries = [random.choice(liked) for _ in range(3)] if liked else []
    for q in queries + [""]:
        for d in _search(q, base):
            out.setdefault(d["id"], d["path"])
        time.sleep(1.5)
    return out, seeded


def run(n=None):
    n = n or config.load()["images_per_fetch"]
    c = store.db()
    st = store.strength(c)
    weights = store.tag_weights(c)  # 5-star weighting applies even below the curation threshold
    seen = store.known_ids(c)
    allc, seeded = candidates(c, weights if st > 0 else {})
    cands = {i: p for i, p in allc.items() if i not in seen}
    seeded = [i for i in seeded if i in cands]
    others = [i for i in cands if i not in set(seeded)]
    k = min(len(seeded), round(POOL * SEED_POOL_SHARE))
    ids = random.sample(seeded, k) + random.sample(others, min(POOL - k, len(others)))
    scored = []
    for i in ids:  # tags only come from the per-image endpoint (45 requests/min limit)
        try:
            d = _json(f"{API}/w/{i}")["data"]
            tags = [t["name"].lower() for t in d.get("tags", [])]
            scored.append((store.score(tags, weights) if st > 0 else random.random(), i, tags))
        except Exception as e:
            print("detail failed:", i, e, file=sys.stderr)
        time.sleep(1.4)
    scored.sort(reverse=True)
    n_explore = round(n * (1 - st))  # random share shrinks as ratings accumulate
    picks = scored[: n - n_explore]
    rest = scored[n - n_explore:]
    picks += random.sample(rest, min(n_explore, len(rest)))
    got = 0
    for _, i, tags in picks:
        url = cands[i]
        name = f"{i}.{url.rsplit('.', 1)[-1]}"
        try:
            (paths.img_dir() / name).write_bytes(_get(url))
            store.add_image(c, i, name, tags)
            got += 1
        except Exception as e:
            print("download failed:", i, e, file=sys.stderr)
    store.set_meta(c, "last_fetch", time.time())
    from . import rotate
    rotate.prune(c)
    print(f"fetched {got} new wallpapers ({store.n_rated(c)} ratings, curation {st:.0%})")
    return got
