# Security policy (wallpaper-taste)

## Reporting a problem

Please **don't open a public issue** for a security problem. Use GitHub's
private reporting instead: the repository's **Security** tab →
**Report a vulnerability**
(https://github.com/Bobbersonxd/wallpaper-taste/security/advisories/new).

Include what you found, how to reproduce it, your operating system and the
version (`pip show wallpaper-taste`). You should get a first answer within
14 days. This is a small volunteer project: there is no bug bounty.

## Supported versions

Only the latest release gets fixes.

## What to expect

- The only network traffic is to `wallhaven.cc` (search, image details and
  image downloads over https). There is no account, API key or telemetry.
- Ratings, tags and downloaded images stay in your own data folder
  (`wallpaper-taste path` shows where). Nothing is uploaded.
- Only safe-for-work images are requested.
- `wallpaper-taste install` writes one login-startup entry (a `.desktop`
  file, a Startup `.bat`, or a LaunchAgent) and, on KDE Plasma, one window
  rule. `wallpaper-taste uninstall` removes the startup entry.
