"""Detect when you've been away from the computer.

Windows / macOS / X11 / GNOME: ask the system how long it's been idle, every few seconds.
Other Wayland desktops (KDE Plasma, sway, Hyprland, ...): the compositor's idle-notify protocol
(needs the optional `pywayland` package, installed automatically on Linux).
"""
import ctypes
import ctypes.util
import shutil
import subprocess
import sys

from PyQt6.QtCore import QObject, QSocketNotifier, QTimer, pyqtSignal
from PyQt6.QtGui import QGuiApplication


# ---------- "seconds idle" readers (None = this method isn't available here) ----------
def _windows():
    class LASTINPUTINFO(ctypes.Structure):
        _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]
    info = LASTINPUTINFO()
    info.cbSize = ctypes.sizeof(info)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
        return None
    return ((ctypes.windll.kernel32.GetTickCount() - info.dwTime) & 0xFFFFFFFF) / 1000.0


def _mac():
    out = subprocess.run(["ioreg", "-c", "IOHIDSystem"], capture_output=True, text=True,
                         timeout=5).stdout
    for line in out.splitlines():
        if "HIDIdleTime" in line:
            return int(line.split("=")[-1].strip()) / 1e9
    return None


def _gnome():
    from PyQt6.QtDBus import QDBusConnection, QDBusInterface
    iface = QDBusInterface("org.gnome.Mutter.IdleMonitor", "/org/gnome/Mutter/IdleMonitor/Core",
                           "org.gnome.Mutter.IdleMonitor", QDBusConnection.sessionBus())
    if not iface.isValid():
        return None
    reply = iface.call("GetIdletime")
    args = reply.arguments()
    return int(args[0]) / 1000.0 if args else None


_x11 = {}


def _x11_idle():
    if shutil.which("xprintidle"):
        return int(subprocess.run(["xprintidle"], capture_output=True, text=True,
                                  timeout=5).stdout.strip()) / 1000.0
    if "lib" not in _x11:
        x, xss = ctypes.util.find_library("X11"), ctypes.util.find_library("Xss")
        if not (x and xss):
            _x11["lib"] = None
        else:
            class Info(ctypes.Structure):
                _fields_ = [("window", ctypes.c_ulong), ("state", ctypes.c_int),
                            ("kind", ctypes.c_int), ("til_or_since", ctypes.c_ulong),
                            ("idle", ctypes.c_ulong), ("event_mask", ctypes.c_ulong)]
            X, S = ctypes.CDLL(x), ctypes.CDLL(xss)
            X.XOpenDisplay.restype = ctypes.c_void_p
            X.XDefaultRootWindow.restype = ctypes.c_ulong
            X.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
            S.XScreenSaverAllocInfo.restype = ctypes.POINTER(Info)
            S.XScreenSaverQueryInfo.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p]
            d = X.XOpenDisplay(None)
            _x11["lib"] = (X, S, d, S.XScreenSaverAllocInfo()) if d else None
    if not _x11["lib"]:
        return None
    X, S, d, info = _x11["lib"]
    S.XScreenSaverQueryInfo(d, X.XDefaultRootWindow(d), info)
    return info.contents.idle / 1000.0


def _poll_reader():
    """Pick the 'seconds idle' reader that works on this machine, or None."""
    candidates = []
    if sys.platform == "win32":
        candidates = [_windows]
    elif sys.platform == "darwin":
        candidates = [_mac]
    elif QGuiApplication.platformName() != "wayland":
        candidates = [_x11_idle]
    else:
        candidates = [_gnome]
    for fn in candidates:
        try:
            if fn() is not None:
                return fn
        except Exception:
            pass
    return None


# ---------- Wayland ext-idle-notify-v1 ----------
class _WaylandIdle:
    def __init__(self, on_idle, on_resume):
        from pywayland.client import Display
        from pywayland.protocol.ext_idle_notify_v1 import ExtIdleNotifierV1
        from pywayland.protocol.wayland import WlSeat
        self.on_idle, self.on_resume = on_idle, on_resume
        self.display = Display()
        self.display.connect()
        found = {}

        def on_global(registry, id_, iface, version):
            if iface == "ext_idle_notifier_v1" and "n" not in found:
                found["n"] = registry.bind(id_, ExtIdleNotifierV1, min(version, 2))
                found["nv"] = min(version, 2)
            elif iface == "wl_seat" and "s" not in found:
                found["s"] = registry.bind(id_, WlSeat, 1)

        registry = self.display.get_registry()
        registry.dispatcher["global"] = on_global
        self.display.roundtrip()
        if "n" not in found or "s" not in found:
            raise RuntimeError("compositor has no ext-idle-notify-v1")
        self.notifier, self.seat, self.note = found["n"], found["s"], None
        self.version = found["nv"]
        self.sock = QSocketNotifier(self.display.get_fd(), QSocketNotifier.Type.Read)
        self.sock.activated.connect(self._pump)

    def _pump(self, *_):
        self.display.dispatch(block=True)
        self.display.flush()

    def watch(self, seconds):
        if self.note is not None:
            self.note.destroy()
        # "Input idle" = no keyboard/mouse for N seconds, even if some app asks the system to stay
        # awake (many apps do). Older compositors only have the inhibitor-aware variant.
        ms = int(seconds * 1000)
        if self.version >= 2:
            self.note = self.notifier.get_input_idle_notification(ms, self.seat)
        else:
            self.note = self.notifier.get_idle_notification(ms, self.seat)
        self.note.dispatcher["idled"] = lambda n: self.on_idle()
        self.note.dispatcher["resumed"] = lambda n: self.on_resume()
        self.display.flush()

    def stop(self):
        self.sock.setEnabled(False)
        if self.note is not None:
            self.note.destroy()
            self.note = None
            self.display.flush()


class IdleWatcher(QObject):
    """Emits idled() after `minutes` without input, and resumed() when you come back."""
    idled = pyqtSignal()
    resumed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.supported = False
        self._seconds = 600
        self._is_idle = False
        self._wl = None
        self._reader = None
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._poll)
        if QGuiApplication.platformName() == "wayland":
            try:
                self._wl = _WaylandIdle(self._on_idle, self._on_resume)
                self.supported = True
            except Exception:
                self._wl = None
        if not self.supported:
            self._reader = _poll_reader()
            self.supported = self._reader is not None

    def _on_idle(self):
        if not self._is_idle:
            self._is_idle = True
            self.idled.emit()

    def _on_resume(self):
        if self._is_idle:
            self._is_idle = False
            self.resumed.emit()

    def _poll(self):
        try:
            idle = self._reader()
        except Exception:
            return
        if idle is None:
            return
        if idle >= self._seconds:
            self._on_idle()
        else:
            self._on_resume()

    def start(self, minutes):
        """(Re)start watching. Returns False if this system can't report idle time."""
        self._seconds = max(1, minutes) * 60
        if not self.supported:
            return False
        if self._wl:
            self._wl.watch(self._seconds)
        else:
            self._timer.start(5000)
        return True

    def stop(self):
        self._timer.stop()
        if self._wl:
            self._wl.stop()
        self._is_idle = False
