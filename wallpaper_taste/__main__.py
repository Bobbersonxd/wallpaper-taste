import argparse
import sys


def main(argv=None):
    ap = argparse.ArgumentParser(prog="wallpaper-taste",
                                 description="A wallpaper changer that learns your taste from star ratings.")
    ap.add_argument("command", nargs="?", default="gui",
                    choices=["gui", "fetch", "rotate", "taste", "install", "uninstall", "path"],
                    help="gui (default): the star voter | fetch: download new candidates | "
                         "rotate: change wallpaper now | taste: show learned tags | "
                         "install/uninstall: start at login | path: where data is stored")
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
    elif args.command == "install":
        from . import autostart
        autostart.install()
    elif args.command == "uninstall":
        from . import autostart
        autostart.uninstall()
    elif args.command == "path":
        from . import paths
        print(paths.data_dir())


if __name__ == "__main__":
    sys.exit(main())
