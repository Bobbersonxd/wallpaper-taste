"""Optional settings: <data dir>/config.json. Missing keys use the defaults below."""
import json
from . import paths

DEFAULTS = {
    "rotate_hours": 8,       # change wallpaper this often
    "fetch_days": 3,         # download new candidates this often
    "images_per_fetch": 8,
    "debug_log": False,      # write navigation events to history.log
}


def load():
    cfg = dict(DEFAULTS)
    f = paths.data_dir() / "config.json"
    try:
        cfg.update(json.loads(f.read_text()))
    except (OSError, ValueError):
        pass
    return cfg
