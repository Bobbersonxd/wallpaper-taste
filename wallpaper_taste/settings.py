"""Settings window (opened from the ⚙ button while the bar is unlocked)."""
from PyQt6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout,
                             QFrame, QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout)

from . import config, paths

TITLE = "Wallpaper Taste settings"


class SettingsDialog(QDialog):
    def __init__(self, parent=None, idle_supported=True, on_preview=None):
        super().__init__(parent)
        self.setWindowTitle(TITLE)
        cfg = config.load()
        lim = config.LIMITS
        form = QFormLayout()

        self.rotate = QDoubleSpinBox()
        self.rotate.setRange(*lim["rotate_hours"])
        self.rotate.setDecimals(2)
        self.rotate.setSingleStep(0.5)
        self.rotate.setSuffix(" hours")
        self.rotate.setValue(cfg["rotate_hours"])
        form.addRow("Change wallpaper every", self.rotate)

        self.fetch = QSpinBox()
        self.fetch.setRange(*lim["fetch_days"])
        self.fetch.setSuffix(" days")
        self.fetch.setValue(cfg["fetch_days"])
        form.addRow("Get new images every", self.fetch)

        self.per_fetch = QSpinBox()
        self.per_fetch.setRange(*lim["images_per_fetch"])
        self.per_fetch.setValue(cfg["images_per_fetch"])
        form.addRow("New images per fetch", self.per_fetch)

        self.max_images = QSpinBox()
        self.max_images.setRange(*lim["max_images"])
        self.max_images.setValue(cfg["max_images"])
        self.max_images.setToolTip("Oldest, lowest-rated pictures are deleted first. "
                                   "What you liked is still remembered.")
        form.addRow("Images to keep stored", self.max_images)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        form.addRow(line)

        self.ss_on = QCheckBox("Show a slideshow when I'm away")
        self.ss_on.setChecked(cfg["screensaver"])
        form.addRow(self.ss_on)
        self.ss_idle = QSpinBox()
        self.ss_idle.setRange(*lim["screensaver_idle_minutes"])
        self.ss_idle.setSuffix(" minutes")
        self.ss_idle.setValue(cfg["screensaver_idle_minutes"])
        form.addRow("Start after being idle for", self.ss_idle)
        self.ss_slide = QSpinBox()
        self.ss_slide.setRange(*lim["screensaver_slide_seconds"])
        self.ss_slide.setSuffix(" seconds")
        self.ss_slide.setValue(cfg["screensaver_slide_seconds"])
        form.addRow("Show each picture for", self.ss_slide)
        note = QLabel("Uses the same taste and ratings as the wallpaper. "
                      "Press 1–5 during the slideshow to rate; anything else ends it."
                      + ("" if idle_supported else
                         "\n⚠ This system can't report idle time, so it won't start by itself. "
                         "Run `wallpaper-taste screensaver` to start it manually."))
        note.setWordWrap(True)
        note.setStyleSheet("color: gray;")
        form.addRow(note)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save |
                                   QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        row = QHBoxLayout()
        if on_preview:
            prev = QPushButton("Preview slideshow")
            prev.clicked.connect(on_preview)
            row.addWidget(prev)
        row.addStretch()
        row.addWidget(buttons)
        where = QLabel(f"Data folder: {paths.data_dir()}")
        where.setStyleSheet("color: gray; font-size: 10px;")
        where.setTextInteractionFlags(where.textInteractionFlags() |
                                      where.textInteractionFlags().TextSelectableByMouse)
        lay = QVBoxLayout(self)
        lay.addLayout(form)
        lay.addLayout(row)
        lay.addWidget(where)

    def values(self):
        return {
            "rotate_hours": self.rotate.value(),
            "fetch_days": self.fetch.value(),
            "images_per_fetch": self.per_fetch.value(),
            "max_images": self.max_images.value(),
            "screensaver": self.ss_on.isChecked(),
            "screensaver_idle_minutes": self.ss_idle.value(),
            "screensaver_slide_seconds": self.ss_slide.value(),
        }
