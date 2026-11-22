"""Reusable time scrubber: one axis for navigating sensor and comparison histories.

The bar only reports intentional user moves. Updating its time from a live
refresh is signal-blocked so it never accidentally pauses the recording view.
"""
from PySide6.QtCore import Qt, Signal, QSignalBlocker
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel, QSlider, QVBoxLayout


def format_time(seconds):
    seconds = max(0.0, float(seconds))
    mm, ss = divmod(seconds, 60.0)
    hh, mm = divmod(int(mm), 60)
    return (f'{hh:02d}:{mm:02d}:{ss:05.2f}' if hh
            else f'{mm:02d}:{ss:05.2f}')


class TimelineBar(QWidget):
    position_changed = Signal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('timelineBar')
        self.first_s = 0.0
        self.last_s = 0.0
        main = QVBoxLayout(self)
        main.setContentsMargins(12, 7, 12, 7)
        main.setSpacing(2)
        top = QHBoxLayout()
        heading = QLabel('TIMELINE  ·  Drag to inspect an earlier time')
        heading.setObjectName('timelineHeading')
        top.addWidget(heading)
        top.addStretch()
        self.position_label = QLabel('00:00.00 / 00:00.00')
        self.position_label.setObjectName('timelineReadout')
        top.addWidget(self.position_label)
        main.addLayout(top)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setObjectName('timelineSlider')
        self.slider.setRange(0, 0)
        self.slider.setSingleStep(100)
        self.slider.setPageStep(1000)
        self.slider.valueChanged.connect(lambda v: self.position_changed.emit(v / 1000.0))
        main.addWidget(self.slider)
        bottom = QHBoxLayout()
        self.first_label = QLabel('00:00.00')
        self.last_label = QLabel('00:00.00')
        bottom.addWidget(self.first_label)
        bottom.addStretch()
        bottom.addWidget(self.last_label)
        main.addLayout(bottom)

    def set_extent(self, first, last, position=None):
        first, last = float(first), float(last)
        self.first_s = max(0.0, first)
        self.last_s = max(self.first_s, last)
        if position is None:
            position = self.slider.value() / 1000.0
        with QSignalBlocker(self.slider):
            self.slider.setRange(round(self.first_s * 1000), round(self.last_s * 1000))
            self.slider.setValue(round(max(self.first_s, min(self.last_s, float(position))) * 1000))
        self.first_label.setText(format_time(self.first_s))
        self.last_label.setText(format_time(self.last_s))
        self.position_label.setText(f'{format_time(self.slider.value()/1000)} / {format_time(self.last_s)}')

    def set_position(self, position):
        with QSignalBlocker(self.slider):
            self.slider.setValue(round(max(self.first_s, min(self.last_s, float(position))) * 1000))
        self.position_label.setText(f'{format_time(self.slider.value()/1000)} / {format_time(self.last_s)}')
