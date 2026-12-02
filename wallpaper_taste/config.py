"""Settings: <data dir>/config.json. Missing keys use the defaults below."""
import json

from . import paths

DEFAULTS = {
    "rotate_hours": 8.0,                # change wallpaper this often
    "fetch_days": 3,                    # download new candidates this often
    "images_per_fetch": 8,
    "max_images": 200,                  # image files kept on disk (taste data is always kept)
    "screensaver": False,               # slideshow when you've been idle (opt-in)
    "screensaver_idle_minutes": 10,
    "screensaver_slide_seconds": 15,
    "debug_log": False,                 # write navigation events to history.log
}

# (minimum, maximum) for the numeric settings
LIMITS = {
    "rotate_hours": (0.25, 168),
    "fetch_days": (1, 30),
    "images_per_fetch": (1, 30),
    "max_images": (20, 5000),
    "screensaver_idle_minutes": (1, 240),
    "screensaver_slide_seconds": (3, 600),
}


def _clean(cfg):
    out = dict(DEFAULTS)
    for k, default in DEFAULTS.items():
        if k not in cfg:
            continue
        v = cfg[k]
        try:
            if isinstance(default, bool):
                out[k] = bool(v)
            elif k in LIMITS:
                lo, hi = LIMITS[k]
                out[k] = max(lo, min(hi, type(default)(v)))
            else:
                out[k] = v
        except (TypeError, ValueError):
            pass
    return out


def load():
    try:
        raw = json.loads((paths.data_dir() / "config.json").read_text())
    except (OSError, ValueError):
        raw = {}
    return _clean(raw if isinstance(raw, dict) else {})


def save(changes):
    """Merge `changes` into the saved settings and return the cleaned result."""
    cfg = _clean(dict(load(), **changes))
    (paths.data_dir() / "config.json").write_text(json.dumps(cfg, indent=2) + "\n")
    return cfg
