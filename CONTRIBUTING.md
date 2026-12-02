# Contributing to wallpaper-taste

wallpaper-taste is a small volunteer project: thank you for helping. Please
follow the [code of conduct](CODE_OF_CONDUCT.md).

## Reporting bugs and ideas

- Bugs and ideas: open an issue at
  https://github.com/Bobbersonxd/wallpaper-taste/issues and fill in the
  template. Include your operating system, desktop (for example KDE, GNOME,
  Windows 11) and `pip show wallpaper-taste`.
- Security problems: not as a public issue, see [SECURITY.md](SECURITY.md).
- Wallpaper didn't change on your desktop? Tell us which desktop you use and
  what `echo $XDG_CURRENT_DESKTOP` prints; adding a desktop is usually one
  small function in `wallpaper_taste/setter.py`.

## Code changes

- Python 3.10+, one dependency (PyQt6). Please don't add more without asking.
- Run the tests before sending a pull request:

  ```bash
  python -m unittest discover -s tests
  ```

- Windows and macOS support is written but not yet tested on real machines;
  fixes from people on those systems are especially welcome.
- Never commit personal data: databases, downloaded images or logs. The
  `.gitignore` blocks them; please keep it that way.
- Contributions are under the MIT license, like the rest of the code.
