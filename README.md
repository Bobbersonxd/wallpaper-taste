<p align="center">
  <img src="docs/readme/header.png" alt="wallpaper-taste: rate your wallpaper, it learns your taste" width="100%">
</p>

<p align="center">
  <a href="https://github.com/Bobbersonxd/wallpaper-taste/releases"><img alt="Release" src="https://img.shields.io/github/v/release/Bobbersonxd/wallpaper-taste?include_prereleases&color=ffd54a&labelColor=141226"></a>
  <a href="https://github.com/Bobbersonxd/wallpaper-taste/actions/workflows/ci.yml"><img alt="Tests" src="https://img.shields.io/github/actions/workflow/status/Bobbersonxd/wallpaper-taste/ci.yml?label=tests&labelColor=141226"></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-7a2e6e?labelColor=141226">
  <img alt="Windows, macOS, Linux" src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-7a2e6e?labelColor=141226">
  <a href="LICENSE"><img alt="MIT licence" src="https://img.shields.io/badge/licence-MIT-7a2e6e?labelColor=141226"></a>
</p>

# wallpaper-taste

A tiny floating star bar on your desktop. Rate each wallpaper 1–5 stars; the app learns which
tags you like and fetches more images like them. Rate something 1 star and the wallpaper changes
right away.

<p align="center">
  <img src="docs/readme/how-it-learns.png" alt="You rate wallpapers with stars; it learns their tags and fetches more of what you like, keeping some random" width="100%">
</p>

Works on **Windows, macOS and Linux**. Wallpapers come from [Wallhaven](https://wallhaven.cc)'s
public API (safe-for-work only; no account or API key needed).

## Install

Requires Python 3.10+.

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
- **⚙ Settings** (appears while the bar is unlocked): how often the wallpaper changes, how often
  new images are fetched, how many images to keep stored, and the screensaver options below.
- By default the wallpaper changes every 8 hours and new images are fetched every 3 days, by the
  voter itself (so keep it running — `wallpaper-taste install` starts it at login).
- **Storage limit** (default 200 images): when it's exceeded, the lowest-rated and oldest pictures
  are deleted first. Your current wallpaper, back/forward history and unseen queue are never
  touched, and what you liked stays remembered even after the file is gone.

## Screensaver (optional)

A fullscreen slideshow that starts after you've been away, using **the same ratings and taste**
as the wallpaper: 5-star pictures come up most, 1-star ones never, and unrated ones are chosen by
how well their tags match what you like. It shows a different picture on each monitor and fades
between them.

- Turn it on in **⚙ Settings → Show a slideshow when I'm away**, or install with
  `wallpaper-taste install --screensaver`. It's **off by default**.
- Set how long you must be idle (default 10 minutes) and how long each picture stays (15 s).
- **While it plays:** press **1–5** to rate the picture on screen (it counts like any other vote);
  any other key, a click, or moving the mouse ends it.
- `wallpaper-taste screensaver` runs it right now, and **Preview slideshow** in Settings does too.

It's an app-driven screensaver: it runs inside the voter (which starts at login), so it doesn't
replace your system's lock screen or power settings. Idle time comes from:

| System | How idle time is detected |
|---|---|
| Windows | `GetLastInputInfo` |
| macOS | IOKit (`ioreg`) |
| KDE Plasma, sway, Hyprland, other Wayland | the compositor's `ext-idle-notify` protocol (via `pywayland`, installed automatically on Linux) |
| GNOME | Mutter's idle monitor over D-Bus |
| X11 | `xprintidle`, or libXss if installed |

If your system can't report idle time, Settings says so and the slideshow won't start by itself,
but `wallpaper-taste screensaver` still works.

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
| `screensaver` | run the slideshow now |
| `install` / `uninstall` | start at login on/off (`--screensaver` also turns the idle slideshow on/off) |
| `path` | show where data is stored |

## Settings

Optional `config.json` in the data folder:

```json
{
  "rotate_hours": 8, "fetch_days": 3, "images_per_fetch": 8, "max_images": 200,
  "screensaver": false, "screensaver_idle_minutes": 10, "screensaver_slide_seconds": 15,
  "debug_log": false
}
```

The ⚙ Settings window edits the same file.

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
