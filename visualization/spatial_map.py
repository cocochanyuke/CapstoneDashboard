"""Eight equally spaced measurement positions on an 8-inch circular test dish.

Geometry mirrors DR3 slide 2. Sensor IDs are clockwise UI labels only; confirm
which ADC input corresponds to each physical patch before hardware integration.
"""
from PySide6.QtCore import Qt, QRectF, Signal
from PySide6.QtGui import QPainter, QColor, QPen, QFont
from PySide6.QtWidgets import QWidget
from config import SENSOR_POSITIONS, DISH_DIAMETER_IN


class SpatialMap(QWidget):
    sensor_clicked = Signal(int)

    def __init__(self, charts):
        super().__init__()
        self.charts = charts
        self.setMinimumSize(300, 370)
        self.setToolTip("8 positions on one circular 8-inch dish. No interpolation. Physical channel-to-position mapping unverified.")
        self._markers = []
        self.selected_index = None

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w * .50, h * .48
        radius = max(90, min(w * .43, h * .40, 255))
        painter.setPen(QPen(QColor("#90AEBF"), 2.2))
        painter.setBrush(QColor("#EEF3F5"))
        painter.drawEllipse(QRectF(cx-radius, cy-radius, 2*radius, 2*radius))
        painter.setPen(QPen(QColor("#B6CBD3"), 1.1))
        painter.setBrush(QColor("#F8FAF8"))
        painter.drawEllipse(QRectF(cx-.82*radius, cy-.82*radius, 1.64*radius, 1.64*radius))
        self._markers = []
        for i, ((dx, dy), chart) in enumerate(zip(SENSOR_POSITIONS, self.charts)):
            x, y = cx + dx*radius, cy + dy*radius
            # Eight short radial adhesive/wire paths, as drawn on slide 2.
            painter.setPen(QPen(QColor("#B3C2C9"), max(5, radius*.038)))
            painter.drawLine(int(x), int(y), int(cx + dx/0.55*.92*radius), int(cy + dy/0.55*.92*radius))
            self._markers.append((x, y))
            color = QColor(chart.color)
            if chart.model.total:
                painter.setPen(Qt.PenStyle.NoPen)
                glow = QColor(color)
                glow.setAlpha(48)
                painter.setBrush(glow)
                painter.drawEllipse(QRectF(x-24, y-24, 48, 48))
            painter.setPen(QPen(color, 2.8 if i == self.selected_index else 1.5))
            painter.setBrush(QColor("#FFFFFF"))
            painter.drawEllipse(QRectF(x-15, y-15, 30, 30))
            painter.setPen(QColor("#203D55"))
            painter.setFont(QFont("Arial", 10, QFont.Weight.Bold))
            painter.drawText(QRectF(x-15, y-15, 30, 30), Qt.AlignmentFlag.AlignCenter, str(i+1))
            value = "—" if not chart.model.total else f"{chart.model.recent_v[-1]:.3f}"
            painter.setFont(QFont("Arial", 9))
            painter.drawText(QRectF(x-35, y+16, 70, 22), Qt.AlignmentFlag.AlignCenter, value)
        painter.setPen(QColor("#244763"))
        painter.setFont(QFont("Arial", 10))
        painter.drawText(QRectF(0, h-53, w, 20), Qt.AlignmentFlag.AlignCenter,
                         f"Ø {DISH_DIAMETER_IN} in · 8 positions · channel labels provisional")
        painter.drawText(QRectF(0, h-31, w, 20), Qt.AlignmentFlag.AlignCenter,
                         "Illustrative positions only; not calibrated force")
        painter.end()

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return super().mousePressEvent(event)
        x,y = event.position().x(), event.position().y()
        near = [(x-mx)**2 + (y-my)**2 for mx,my in self._markers]
        if near and min(near) <= 32**2:
            index = int(near.index(min(near)))
            self.selected_index = index
            self.sensor_clicked.emit(index)
            self.update()
        super().mousePressEvent(event)
