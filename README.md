# wallpaper-taste

A tiny floating star bar on your desktop. Rate each wallpaper 1–5 stars; the app learns which
tags you like and fetches more images like them. Rate something 1 star and the wallpaper changes
right away.

Works on **Windows, macOS and Linux**. Wallpapers come from [Wallhaven](https://wallhaven.cc)'s
public API (safe-for-work only; no account or API key needed).

## Install

Requires Python 3.9+.

```bash
pip install .            # from a clone of this repo
wallpaper-taste install  # optional: start the voter at login
wallpaper-taste          # run it now
```

(`python -m wallpaper_taste` works too.)

## Using it

- **Stars** rate the current wallpaper (they stay lit once you've voted). **1 star** swaps it
  immediately.
- **◀ / ▶** go back through your last 30 wallpapers, or skip ahead (▶ needs a vote first, unless
  you went back).
- **Drag** the bar anywhere, then click **🔓** to lock it. The dark box only shows while unlocked.
- The bar sits *above the wallpaper and desktop icons but below your windows*.
- The wallpaper changes every 8 hours and new images are fetched every 3 days, by the voter itself
  (so keep it running — `wallpaper-taste install` starts it at login).

## How it learns

- Under **20 ratings**: everything is random. No taste is applied.
- **20 → 100 ratings**: taste steers more and more of each batch, capped at **70%**; at least 30%
  always stays random so it can't lock into one style.
- **5 stars** count extra and always seed the search with tags from your 5-star images (about 60%
  of the candidate pool), even before the 20-rating threshold.
- A tag must appear on at least 3 rated images before it counts.

`wallpaper-taste taste` prints the tags it has learned.

## Commands

| Command | What it does |
|---|---|
| `wallpaper-taste` / `gui` | the star voter |
| `fetch` | download new candidates now |
| `rotate` | change wallpaper now (works from cron / Task Scheduler / launchd) |
| `taste` | show learned tags |
| `install` / `uninstall` | start at login on/off |
| `path` | show where data is stored |

## Settings

Optional `config.json` in the data folder:

```json
{"rotate_hours": 8, "fetch_days": 3, "images_per_fetch": 8, "debug_log": false}
```

## Where your data lives

Ratings, images and the database stay on your machine in:
Windows `%APPDATA%\wallpaper-taste` · macOS `~/Library/Application Support/wallpaper-taste` ·
Linux `~/.local/share/wallpaper-taste` (override with `WALLPAPER_TASTE_HOME`).
Nothing is uploaded anywhere; the only network traffic is requests to wallhaven.cc.

## Supported desktops

| Platform | Wallpaper set via | Notes |
|---|---|---|
| Windows | `SystemParametersInfo` | |
| macOS | AppleScript (System Events) | First run may ask for Automation permission |
| KDE Plasma | `plasma-apply-wallpaperimage` | `install` adds a window rule (Plasma 6) |
| GNOME / Budgie / Pantheon / Unity | `gsettings` | |
| Cinnamon, MATE, XFCE | `gsettings` / `xfconf-query` | |
| sway, Hyprland | `swaymsg` / `swww` / `hyprpaper` | |
| Any other (i3, bspwm, …) | `feh` or `nitrogen` if installed | |

**Wayland note:** apps can't place or pin their own windows on Wayland, so on GNOME/sway/etc. the
bar may open wherever the compositor puts it, and "stay below other windows" isn't guaranteed.
KDE Plasma works fully through the window rule that `install` sets up. On X11, Windows and macOS
the app remembers its position itself.

## Tested on

Developed and tested on Linux (KDE Plasma 6, Wayland). The Windows and macOS code paths follow
each platform's standard APIs but have not been run on real machines yet — reports and fixes welcome.

## License

MIT
