# Changes

## 0.1.0 (pre-release)

First public version.

- Floating star bar: drag it anywhere, lock it in place (dark box only while
  unlocked), kept above the wallpaper and below your windows.
- 1–5 star voting; stars stay lit after a vote; 1 star changes the wallpaper at
  once. Back (last 30 wallpapers) and skip buttons.
- Taste learning from tags: no curation under 20 ratings, then fading in to a
  70% cap; at least 30% stays random. 5 stars count extra and seed the search.
- Wallpapers from Wallhaven (safe-for-work only), changed every 8 hours, new
  candidates every 3 days; both run inside the app on every OS.
- Windows, macOS, KDE, GNOME, Cinnamon, MATE, XFCE, sway, Hyprland, and
  feh/nitrogen wallpaper setting. Start-at-login with `wallpaper-taste install`.
- ⚙ Settings window (while the bar is unlocked): wallpaper and fetch frequency, images per fetch,
  storage limit (lowest-rated and oldest files are deleted first; taste data is kept).
- Optional screensaver: fullscreen slideshow after being idle, on every monitor, using the same
  ratings and taste as the wallpaper; press 1–5 to rate while it plays. Idle detection on
  Windows, macOS, Wayland (ext-idle-notify), GNOME and X11. Off by default;
  `wallpaper-taste install --screensaver` or the Settings checkbox turns it on.
- Tested on Linux (KDE Plasma 6, Wayland). Windows and macOS are untested.
