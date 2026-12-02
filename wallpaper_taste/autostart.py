"""Start the voter at login (Windows / macOS / Linux) and, on KDE Wayland, install window rules."""
import os
import sys
from pathlib import Path

NAME = "wallpaper-taste"


def _python_cmd():
    exe = sys.executable
    if sys.platform == "win32":  # pythonw has no console window
        w = Path(exe).with_name("pythonw.exe")
        if w.exists():
            exe = str(w)
    return exe


def _paths():
    home = Path.home()
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or home / "AppData" / "Roaming")
        return base / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / f"{NAME}.bat"
    if sys.platform == "darwin":
        return home / "Library" / "LaunchAgents" / f"com.{NAME.replace('-', '')}.plist"
    return Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config") / "autostart" / f"{NAME}.desktop"


def _content():
    exe = _python_cmd()
    if sys.platform == "win32":
        return f'@echo off\r\nstart "" "{exe}" -m wallpaper_taste gui\r\n'
    if sys.platform == "darwin":
        label = f"com.{NAME.replace('-', '')}"
        return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>{label}</string>
<key>ProgramArguments</key><array><string>{exe}</string><string>-m</string><string>wallpaper_taste</string><string>gui</string></array>
<key>RunAtLoad</key><true/>
</dict></plist>
"""
    return f"""[Desktop Entry]
Type=Application
Name=Wallpaper Taste
Exec="{exe}" -m wallpaper_taste gui
X-GNOME-Autostart-enabled=true
"""


def install():
    f = _paths()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(_content())
    print("autostart installed:", f)
    if sys.platform.startswith("linux") and "kde" in (os.environ.get("XDG_CURRENT_DESKTOP") or "").lower():
        try:
            from . import kde
            kde.install_rule()
            print("KDE window rule installed (restart the voter once to apply it)")
        except (OSError, Exception) as e:  # needs Plasma 6 tools; the app still works without it
            print("could not install the KDE window rule:", e)


def uninstall():
    f = _paths()
    if f.exists():
        f.unlink()
        print("autostart removed:", f)
    else:
        print("autostart was not installed")
