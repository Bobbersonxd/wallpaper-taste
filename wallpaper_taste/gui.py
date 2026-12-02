"""Floating 1-5 star voter. Drag it anywhere, then lock it."""
import sys
import time

from PyQt6.QtCore import QPoint, QProcess, Qt, QTimer
from PyQt6.QtGui import QColor, QGuiApplication
from PyQt6.QtWidgets import (QApplication, QGraphicsDropShadowEffect, QHBoxLayout, QPushButton,
                             QVBoxLayout, QWidget)

from . import config, idle, rotate, store
from .screensaver import Screensaver
from .settings import SettingsDialog

APP_ID = "wallpaper-taste"
STYLE = """
QWidget#root { background: %BG%; border-radius: 12px; }
QPushButton { background: transparent; color: #bbb; font-size: 26px; border: none; padding: 0 2px; }
QPushButton:hover { color: #ffd54a; }
QPushButton#tool { font-size: 13px; color: #ccc; }
QPushButton#tool:disabled { color: #555; }
"""


class Voter(QWidget):
    def __init__(self):
        super().__init__()
        self.c = store.db()
        self.cfg = config.load()
        self.locked = store.get_meta(self.c, "locked", "0") == "1"
        self.cur = store.get_meta(self.c, "current")
        self.fetcher = None
        self.rating = 0
        self.waiting = False
        self._drag = None
        self.setWindowTitle("Wallpaper Taste voter")  # (the KDE rule matches this exactly)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint |
                            Qt.WindowType.WindowStaysOnBottomHint |  # above wallpaper, under windows
                            Qt.WindowType.Tool)                      # no taskbar entry
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        inner = QWidget(self)
        inner.setObjectName("root")
        inner.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.inner = inner
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(inner)
        v = QVBoxLayout(inner)
        v.setContentsMargins(8, 4, 8, 4)
        v.setSpacing(0)
        row = QHBoxLayout()
        row.setSpacing(0)
        self.back_btn = self._tool("◀", "Previous wallpaper", self.go_back, row)
        self.stars = []
        for i in range(1, 6):
            b = QPushButton("★")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _, n=i: self.vote(n))
            b.enterEvent = lambda e, n=i: self.hover(n)
            b.leaveEvent = lambda e: self.hover(0)
            row.addWidget(b)
            self.stars.append(b)
        self.skip_btn = self._tool("▶", "Next wallpaper (after you've voted)", self.skip, row)
        self.gear_btn = self._tool("⚙", "Settings", self.open_settings, row)
        self.lock_btn = self._tool("", "Lock / unlock position", self.toggle_lock, row)
        v.addLayout(row)
        self.refresh_lock()
        if not self.cur:
            self.advance()
            store.set_meta(self.c, "last_rotate", time.time())
        self.refresh_nav()
        self._restore_position()
        self.tick_timer = QTimer(self)  # schedule: no OS scheduler needed, works everywhere
        self.tick_timer.timeout.connect(self.tick)
        self.tick_timer.start(5 * 60 * 1000)
        QTimer.singleShot(3000, self.tick)
        self.saver = Screensaver(self)
        self.idle = idle.IdleWatcher(self)
        self.idle.idled.connect(self.on_idle)
        self.idle.resumed.connect(self.saver.stop)
        self.apply_config()

    def _tool(self, text, tip, slot, row):
        b = QPushButton(text)
        b.setObjectName("tool")
        b.setToolTip(tip)
        b.clicked.connect(slot)
        row.addWidget(b)
        return b

    # --- settings / screensaver ---
    def open_settings(self):
        dlg = SettingsDialog(self, self.idle.supported, on_preview=self.preview_saver)
        if dlg.exec():
            config.save(dlg.values())
            self.apply_config()

    def apply_config(self):
        self.cfg = config.load()
        if self.cfg["screensaver"]:
            self.idle.start(self.cfg["screensaver_idle_minutes"])
        else:
            self.idle.stop()
        self.c = store.db()
        rotate.prune(self.c, self.cfg["max_images"])
        self.refresh_nav()

    def on_idle(self):
        if self.cfg["screensaver"]:
            self.saver.start()

    def preview_saver(self):
        self.saver.start()

    # --- schedule ---
    def tick(self):
        self.c = store.db()
        now = time.time()
        last_rot = float(store.get_meta(self.c, "last_rotate", "0") or 0)
        if now - last_rot >= self.cfg["rotate_hours"] * 3600:
            store.set_meta(self.c, "last_rotate", now)
            if last_rot:  # (not on the very first run, which already showed one)
                self.step_new()
        last_fetch = float(store.get_meta(self.c, "last_fetch", "0") or 0)
        if now - last_fetch >= self.cfg["fetch_days"] * 86400:
            self.start_fetch()

    # --- behavior ---
    def refresh_nav(self):
        self.c = store.db()
        cur = store.get_meta(self.c, "current")
        r = self.c.execute("SELECT rating FROM images WHERE id=?", (cur,)).fetchone() if cur else None
        self.rating = (r["rating"] or 0) if r else 0
        self.hover(0)
        self.back_btn.setEnabled(rotate.can_back(self.c))
        self.skip_btn.setEnabled(rotate.can_forward(self.c) or rotate.has_vote(self.c))

    def hover(self, n):
        n = n or self.rating  # not hovering -> show the saved vote
        for i, b in enumerate(self.stars, 1):
            b.setStyleSheet("color:#ffd54a;" if i <= n else "")

    def go_back(self):
        r = rotate.go_back(self.c)
        if r:
            self.cur = r["id"]
        self.refresh_nav()

    def skip(self):
        if rotate.can_forward(self.c) or rotate.has_vote(self.c):
            self.step()

    def step(self):
        """Forward through history if we went back, else a fresh wallpaper."""
        self.c = store.db()
        if rotate.can_forward(self.c):
            self.cur = rotate.go_forward(self.c)["id"]
            self.refresh_nav()
        else:
            self.advance()

    def step_new(self):
        self.advance()

    def vote(self, n):
        self.c = store.db()
        self.cur = store.get_meta(self.c, "current")  # a timer may have rotated it
        if not self.cur:
            return
        store.rate(self.c, self.cur, n)
        if n == 1:
            self.step()
        self.refresh_nav()

    def advance(self):
        self.c = store.db()
        nxt = rotate.advance(self.c)
        if nxt is None:
            self.waiting = True  # advance as soon as the fetch finishes
            self.start_fetch()
            return
        self.cur = nxt["id"]
        if rotate.queue_len(self.c) < 2:
            self.start_fetch()
        self.refresh_nav()

    def start_fetch(self):
        if self.fetcher and self.fetcher.state() != QProcess.ProcessState.NotRunning:
            return
        self.fetcher = QProcess(self)
        self.fetcher.finished.connect(self.fetched)
        self.fetcher.start(sys.executable, ["-m", "wallpaper_taste", "fetch"])

    def fetched(self, *_):
        self.c = store.db()
        if self.waiting or not self.cur:
            self.waiting = False
            self.advance()
        self.refresh_nav()

    # --- lock / position ---
    def toggle_lock(self):
        self.locked = not self.locked
        store.set_meta(self.c, "locked", "1" if self.locked else "0")
        self.refresh_lock()
        if self.locked:
            self._save_position()

    def refresh_lock(self):
        self.lock_btn.setText("🔒" if self.locked else "🔓")
        self.gear_btn.setVisible(not self.locked)  # settings only while unlocked
        # box only while unlocked; when locked just floating stars with a soft shadow
        bg = "transparent" if self.locked else "rgba(20,20,26,235)"
        self.inner.setStyleSheet(STYLE.replace("%BG%", bg))
        if self.locked:
            fx = QGraphicsDropShadowEffect(self.inner)
            fx.setBlurRadius(8)
            fx.setOffset(0, 1)
            fx.setColor(QColor(0, 0, 0, 230))
            self.inner.setGraphicsEffect(fx)
        else:
            self.inner.setGraphicsEffect(None)
        self.adjustSize()

    def _wayland(self):
        return QGuiApplication.platformName() == "wayland"

    def _save_position(self):
        if not self._wayland():  # Wayland compositors own window placement (see README)
            store.set_meta(self.c, "pos_xy", f"{self.x()},{self.y()}")

    def _restore_position(self):
        if self._wayland():
            return
        saved = store.get_meta(self.c, "pos_xy")
        if saved:
            x, y = (int(v) for v in saved.split(","))
        else:
            g = QGuiApplication.primaryScreen().availableGeometry()
            x, y = g.x() + 50, g.y() + 50
        self.move(x, y)

    def mousePressEvent(self, e):
        if self.locked or e.button() != Qt.MouseButton.LeftButton:
            return
        h = self.windowHandle()
        if h is not None and h.startSystemMove():  # native drag (Wayland, most X11, Windows)
            return
        self._drag = e.globalPosition().toPoint() - self.frameGeometry().topLeft()  # fallback

    def mouseMoveEvent(self, e):
        if self._drag is not None and not self.locked:
            self.move(e.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, e):
        if self._drag is not None:
            self._drag = None
            self._save_position()


def main():
    app = QApplication(sys.argv)
    QGuiApplication.setDesktopFileName(APP_ID)
    app.setApplicationName(APP_ID)
    w = Voter()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
