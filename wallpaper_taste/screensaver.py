"""Fullscreen slideshow that picks images with the same taste logic as the wallpaper.

Keys 1-5 rate the picture on screen (same ratings as the wallpaper bar); any other key, a click,
or moving the mouse ends it.
"""
import sys

from PyQt6.QtCore import QObject, Qt, QVariantAnimation, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QCursor, QFont, QGuiApplication, QPainter, QPixmap
from PyQt6.QtWidgets import QApplication, QWidget

from . import config, store

TITLE = "Wallpaper Taste screensaver"
FADE_MS = 900


class _Screen(QWidget):
    """One fullscreen window with its own slideshow."""
    closed = pyqtSignal()

    def __init__(self, screen, seconds, recent):
        super().__init__()
        self.setWindowTitle(TITLE)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_NativeWindow)
        self.create()                       # make the native window first, then pick its screen
        self.windowHandle().setScreen(screen)
        self.setGeometry(screen.geometry())
        self.setCursor(QCursor(Qt.CursorShape.BlankCursor))
        self.setMouseTracking(True)
        self.setStyleSheet("background: black;")
        self.recent = recent
        self.cur = self.prev = None   # pixmaps
        self.cur_row = None
        self.alpha = 1.0
        self._origin = None
        self.hint = ""
        self.c = store.db()
        self.fade = QVariantAnimation(self, startValue=0.0, endValue=1.0, duration=FADE_MS)
        self.fade.valueChanged.connect(self._on_fade)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.next_image)
        self.timer.start(int(seconds * 1000))
        self.hint_timer = QTimer(self, singleShot=True, interval=1800)
        self.hint_timer.timeout.connect(self._clear_hint)
        self.next_image()

    def _on_fade(self, v):
        self.alpha = float(v)
        self.update()

    def _clear_hint(self):
        self.hint = ""
        self.update()

    def next_image(self):
        row = store.pick_for_screensaver(self.c, exclude=list(self.recent)[-8:])
        if row is None:
            return
        pm = QPixmap(str(store.image_path(row)))
        if pm.isNull():
            return
        self.recent.append(row["id"])
        self.prev, self.cur, self.cur_row = self.cur, pm, row
        self.fade.stop()
        self.fade.start()
        self.update()

    def _draw(self, p, pm, opacity):
        if pm is None:
            return
        s = pm.scaled(self.size() * self.devicePixelRatio(), Qt.AspectRatioMode.KeepAspectRatio,
                      Qt.TransformationMode.SmoothTransformation)
        s.setDevicePixelRatio(self.devicePixelRatio())
        p.setOpacity(opacity)
        w, h = s.width() / self.devicePixelRatio(), s.height() / self.devicePixelRatio()
        p.drawPixmap(int((self.width() - w) / 2), int((self.height() - h) / 2), s)

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("black"))
        if self.prev is not None and self.alpha < 1.0:
            self._draw(p, self.prev, 1.0)
        self._draw(p, self.cur, self.alpha)
        if self.hint:
            p.setOpacity(0.9)
            p.setPen(QColor("#ffd54a"))
            p.setFont(QFont("sans", 28))
            p.drawText(self.rect().adjusted(0, 0, 0, -40),
                       Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom, self.hint)

    def keyPressEvent(self, e):
        k = e.key()
        if Qt.Key.Key_1 <= k <= Qt.Key.Key_5 and self.cur_row is not None:
            n = k - Qt.Key.Key_0
            store.rate(self.c, self.cur_row["id"], n)
            self.hint = "★" * n + "☆" * (5 - n)
            self.hint_timer.start()
            self.update()
            if n == 1:
                self.next_image()
        else:
            self.closed.emit()

    def mousePressEvent(self, e):
        self.closed.emit()

    def mouseMoveEvent(self, e):
        pos = e.globalPosition().toPoint()
        if self._origin is None:  # ignore the cursor jumping in when the window appears
            self._origin = pos
        elif (pos - self._origin).manhattanLength() > 12:
            self.closed.emit()


class Screensaver(QObject):
    finished = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.windows = []

    @property
    def running(self):
        return bool(self.windows)

    def start(self):
        """Show the slideshow on every screen. Returns False if there's nothing to show."""
        if self.running:
            return True
        c = store.db()
        if store.pick_for_screensaver(c) is None:
            return False
        seconds = config.load()["screensaver_slide_seconds"]
        recent = []
        for scr in QGuiApplication.screens():
            w = _Screen(scr, seconds, recent)
            w.closed.connect(self.stop)
            self.windows.append(w)
            w.showFullScreen()
        return True

    def stop(self):
        wins, self.windows = self.windows, []
        for w in wins:
            w.timer.stop()
            w.close()
        if wins:
            self.finished.emit()


def main():
    """`wallpaper-taste screensaver`: run the slideshow right now (also usable from other tools)."""
    app = QApplication(sys.argv)
    QGuiApplication.setDesktopFileName("wallpaper-taste-screensaver")
    s = Screensaver()
    if not s.start():
        print("No images yet: run `wallpaper-taste fetch` first.")
        return 1
    s.finished.connect(app.quit)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
