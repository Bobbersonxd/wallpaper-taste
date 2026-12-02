import argparse
import sys


def main(argv=None):
    ap = argparse.ArgumentParser(prog="wallpaper-taste",
                                 description="A wallpaper changer that learns your taste from star ratings.")
    ap.add_argument("command", nargs="?", default="gui",
                    choices=["gui", "fetch", "rotate", "taste", "screensaver", "install", "uninstall", "path"],
                    help="gui (default): the star voter | fetch: download new candidates | "
                         "rotate: change wallpaper now | taste: show learned tags | "
                         "screensaver: run the slideshow now | install/uninstall: start at login "
                         "(add --screensaver to also turn the idle slideshow on/off) | "
                         "path: where data is stored")
    ap.add_argument("--screensaver", action="store_true",
                    help="with install/uninstall: also enable/disable the idle slideshow")
    args = ap.parse_args(argv)
    if args.command == "gui":
        from .gui import main as gui_main
        gui_main()
    elif args.command == "fetch":
        from . import fetch
        fetch.run()
    elif args.command == "rotate":
        from . import rotate
        r = rotate.rotate_now()
        print("now showing", r["id"] if r else "nothing (fetch failed?)")
    elif args.command == "taste":
        from . import store
        c = store.db()
        liked, disliked = store.top_taste(c)
        print(f"{store.n_rated(c)} ratings (curation starts at {store.MIN_RATINGS})")
        print("liked:   ", ", ".join(f"{t} ({w:+.2f})" for t, w in liked if w > 0) or "-")
        print("disliked:", ", ".join(f"{t} ({w:+.2f})" for t, w in disliked if w < 0) or "-")
    elif args.command == "screensaver":
        from .screensaver import main as saver_main
        return saver_main()
    elif args.command == "install":
        from . import autostart, config
        autostart.install()
        if args.screensaver:
            config.save({"screensaver": True})
            print("screensaver enabled (starts after", config.load()["screensaver_idle_minutes"],
                  "idle minutes; change it in ⚙ Settings)")
    elif args.command == "uninstall":
        from . import autostart, config
        autostart.uninstall()
        if args.screensaver:
            config.save({"screensaver": False})
            print("screensaver disabled")
    elif args.command == "path":
        from . import paths
        print(paths.data_dir())


if __name__ == "__main__":
    sys.exit(main())
