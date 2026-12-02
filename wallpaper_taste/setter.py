"""Set the desktop wallpaper on Windows, macOS and common Linux desktops."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

_warned = False


def _run(*cmd):
    try:
        return subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              timeout=30).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _windows(path):
    import ctypes
    # SPI_SETDESKWALLPAPER = 20; flags: update ini file + broadcast change
    return bool(ctypes.windll.user32.SystemParametersInfoW(20, 0, path, 3))


def _mac(path):
    esc = path.replace("\\", "\\\\").replace('"', '\\"')
    script = ('tell application "System Events" to tell every desktop '
              f'to set picture to "{esc}"')
    return _run("osascript", "-e", script)


def _gsettings(schema, key, value):
    return shutil.which("gsettings") is not None and _run("gsettings", "set", schema, key, value)


def _xfce(path):
    if not shutil.which("xfconf-query"):
        return False
    out = subprocess.run(["xfconf-query", "-c", "xfce4-desktop", "-l"],
                         capture_output=True, text=True).stdout.split()
    props = [p for p in out if p.endswith("/last-image")]
    return any([_run("xfconf-query", "-c", "xfce4-desktop", "-p", p, "-s", path) for p in props])


def _linux(path):
    desk = (os.environ.get("XDG_CURRENT_DESKTOP") or "").lower()
    uri = "file://" + path
    attempts = []
    if "kde" in desk:
        attempts.append(lambda: _run("plasma-apply-wallpaperimage", path))
    if any(d in desk for d in ("gnome", "unity", "budgie", "pantheon", "ubuntu", "zorin", "pop")):
        attempts.append(lambda: _gsettings("org.gnome.desktop.background", "picture-uri", uri)
                        | _gsettings("org.gnome.desktop.background", "picture-uri-dark", uri))
    if "cinnamon" in desk:
        attempts.append(lambda: _gsettings("org.cinnamon.desktop.background", "picture-uri", uri))
    if "mate" in desk:
        attempts.append(lambda: _gsettings("org.mate.background", "picture-filename", path))
    if "xfce" in desk:
        attempts.append(lambda: _xfce(path))
    if "sway" in desk:
        attempts.append(lambda: _run("swaymsg", "output", "*", "bg", path, "fill"))
    if "hyprland" in desk:
        attempts.append(lambda: _run("swww", "img", path))
        attempts.append(lambda: _run("hyprctl", "hyprpaper", "preload", path) and
                        _run("hyprctl", "hyprpaper", "wallpaper", "," + path))
    # generic fallbacks for window managers / unknown desktops
    attempts.append(lambda: shutil.which("feh") is not None and _run("feh", "--bg-fill", path))
    attempts.append(lambda: shutil.which("nitrogen") is not None and
                    _run("nitrogen", "--set-zoom-fill", "--save", path))
    attempts.append(lambda: shutil.which("swww") is not None and _run("swww", "img", path))
    for attempt in attempts:
        if attempt():
            return True
    return False


def set_wallpaper(path):
    """Returns True if some method worked."""
    global _warned
    path = str(Path(path).resolve())
    if sys.platform == "win32":
        ok = _windows(path)
    elif sys.platform == "darwin":
        ok = _mac(path)
    else:
        ok = _linux(path)
    if not ok and not _warned:
        _warned = True
        print("wallpaper-taste: couldn't set the wallpaper on this desktop. "
              "See the README ('Supported desktops').", file=sys.stderr)
    return ok
