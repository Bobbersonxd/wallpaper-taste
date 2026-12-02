"""Where the app keeps its data (database, images, config), per operating system."""
import os
import sys
from pathlib import Path

APP = "wallpaper-taste"


def data_dir():
    env = os.environ.get("WALLPAPER_TASTE_HOME")  # override, also used by tests
    if env:
        p = Path(env)
    elif sys.platform == "win32":
        p = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / APP
    elif sys.platform == "darwin":
        p = Path.home() / "Library" / "Application Support" / APP
    else:
        p = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / APP
    p.mkdir(parents=True, exist_ok=True)
    return p


def img_dir():
    p = data_dir() / "images"
    p.mkdir(parents=True, exist_ok=True)
    return p
