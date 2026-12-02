"""KDE Plasma window rule: keep the voter below normal windows, off the taskbar, and remember
where you put it (Wayland doesn't let apps remember their own position)."""
import re
import subprocess

RULE = "wallpaper-taste"


def _kw(*a):
    subprocess.run(["kwriteconfig6", "--file", "kwinrulesrc", *a], check=True)


def primary_pos():
    """Start 50px inside the top-left of the primary monitor."""
    try:
        out = subprocess.run(["kscreen-doctor", "-o"], capture_output=True, text=True).stdout
    except OSError:
        return "50,50"
    out = re.sub(r"\x1b\[[0-9;]*m", "", out)
    for blk in out.split("Output:")[1:]:
        if "priority 1" in blk:
            m = re.search(r"Geometry: (\d+),(\d+)", blk)
            if m:
                return f"{int(m[1]) + 50},{int(m[2]) + 50}"
    return "50,50"


def install_rule():
    got = subprocess.run(["kreadconfig6", "--file", "kwinrulesrc", "--group", "General",
                          "--key", "Order"], capture_output=True, text=True).stdout.strip()
    rules = [r for r in got.split(",") if r]
    if RULE not in rules:
        rules.append(RULE)
    _kw("--group", "General", "--key", "Order", ",".join(rules))
    _kw("--group", "General", "--key", "count", str(len(rules)))
    for k, v in {"Description": "Wallpaper Taste voter", "wmclass": "wallpaper-taste",
                 "wmclassmatch": "1", "wmclasscomplete": "false",
                 "title": "Wallpaper Taste voter", "titlematch": "1",  # only the bar, not dialogs
                 "below": "true", "belowrule": "2", "above": "false", "aboverule": "2",
                 "skiptaskbar": "true", "skiptaskbarrule": "2",
                 "skippager": "true", "skippagerrule": "2",
                 "positionrule": "4", "position": primary_pos()}.items():  # 4 = remember
        _kw("--group", RULE, "--key", k, v)
    subprocess.run(["qdbus6", "org.kde.KWin", "/KWin", "reconfigure"], check=False)
