"""PyQtGraph helpers: moderate curves, stable live following, axis-anchored wheel zoom.

Normal dish cards ignore wheel events so the parent scroll area can move.
Expanded/live and history plots use *view-centred* axis zoom, never zoom at
an arbitrary pointer position. Their chart data is not modified by zoom.
"""
import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QLabel, QPushButton, QHBoxLayout, QComboBox
from config import DISPLAY_WINDOW_SEC
from data.viewport import live_view_bounds, bounds_from_limits


class AxisZoomPlot(pg.PlotWidget):
    zoom_changed = Signal()
    def __init__(self, parent=None, zoom_enabled=False, **kwargs):
        super().__init__(parent=parent, **kwargs)
        self._zoom_enabled = bool(zoom_enabled)
        self._zoom_mode = 'X'                 # X, Y, or Both
        self._live_follow = False
        self._window_s = DISPLAY_WINDOW_SEC
        self._vertical_zoom = 1.0
        self._last_data = (np.empty(0), np.empty(0))

    def set_zoom_mode(self, mode):
        if mode in ('X', 'Y', 'Both'):
            self._zoom_mode = mode

    def set_live_follow(self, enabled):
        """Pause only rendering/range-follow; producer continues recording."""
        self._live_follow = bool(enabled)
        if enabled:
            self.follow_latest(*self._last_data)

    def wheelEvent(self, event):
        if not self._zoom_enabled:
            event.ignore()  # Let a QScrollArea scroll over small live cards.
            return
        steps = event.angleDelta().y() / 120.0
        if steps == 0:
            event.accept()
            return
        factor = float(np.clip(0.80 ** steps, 0.25, 4.0))
        if self._zoom_mode in ('X', 'Both'):
            self.zoom_axis(0, factor, notify=False)
        if self._zoom_mode in ('Y', 'Both'):
            self.zoom_axis(1, factor, notify=False)
        self.zoom_changed.emit()
        event.accept()

    def zoom_axis(self, axis, factor, notify=True):
        factor = max(0.1, float(factor))
        viewbox = self.getViewBox()
        (x0, x1), (y0, y1) = viewbox.viewRange()
        if axis == 0:
            self._window_s = float(np.clip(self._window_s * factor, .05, 86400.0))
        else:
            self._vertical_zoom = float(np.clip(self._vertical_zoom * factor, .03, 100.0))
        if self._live_follow:
            self.follow_latest(*self._last_data)
        elif axis == 0:
            middle = (x0 + x1) / 2
            half = max((x1 - x0) * factor / 2, 1e-5)
            self.setXRange(middle-half, middle+half, padding=0)
        else:
            middle = (y0 + y1) / 2
            half = max((y1 - y0) * factor / 2, 1e-5)
            self.setYRange(middle-half, middle+half, padding=0)
        if notify:
            self.zoom_changed.emit()

    def show_at(self, center, low, high):
        """Draw a selected time slice (live or paused) on consistent axis scales."""
        xa, xb, ya, yb = bounds_from_limits(
            center, low, high, self._window_s, self._vertical_zoom)
        self.setXRange(xa, xb, padding=0)
        self.setYRange(ya, yb, padding=0)

    def follow_to(self, latest, vmin, vmax):
        """Set a centred time viewport and aggregate Y limits without copying arrays."""
        if not self._live_follow:
            return
        xa, xb, ya, yb = bounds_from_limits(
            latest, vmin, vmax, self._window_s, self._vertical_zoom)
        self.setXRange(xa, xb, padding=0)
        self.setYRange(ya, yb, padding=0)

    def follow_latest(self, x, y):
        """Newest sample stays horizontally centred with half a window ahead."""
        self._last_data = (x, y)
        if not self._live_follow:
            return
        bounds = live_view_bounds(x, y, self._window_s, self._vertical_zoom)
        if bounds is not None:
            xa, xb, ya, yb = bounds
            self.setXRange(xa, xb, padding=0)
            self.setYRange(ya, yb, padding=0)

    def reset_axes(self, x, y):
        self._window_s = DISPLAY_WINDOW_SEC
        self._vertical_zoom = 1.0
        if self._live_follow:
            self.follow_latest(x, y)
        else:
            fit_saved_plot(self, x, y)
        self.zoom_changed.emit()


def sensor_pen(chart_id, color, width=2.7):
    """Consistent sensor identity: S1–S4 solid, S5–S8 dashed.

    Dashed Dish 02 remains supported for any future two-dish configuration.
    Distinct line styles complement colors, especially in overlapping plots.
    """
    import re
    name = str(chart_id)
    match = re.search(r"-S(\d+)(?:\D|$)", name)
    sensor_index = int(match.group(1)) if match else 0
    dashed = (sensor_index >= 5) or name.startswith('D2-')
    if not dashed:
        return pg.mkPen(color, width=width, style=Qt.PenStyle.SolidLine)
    # On macOS Qt's default DashLine has short gaps, looking nearly solid.
    # Custom lengths are multiples of the stroke width: visible ink ~6 px,
    # followed by a clear ~15 px gap for a 3 px pen.
    pen = pg.mkPen(color, width=width, style=Qt.PenStyle.CustomDashLine)
    pen.setDashPattern([2.0, 5.0])
    pen.setCapStyle(Qt.PenCapStyle.FlatCap)
    return pen


def make_plot(parent=None, interactive=False, axis_labels=False):
    plot = AxisZoomPlot(parent=parent, zoom_enabled=interactive)
    plot.setBackground('#F8FAF8')
    plot.getPlotItem().layout.setContentsMargins(8, 5, 8, 5)
    for side in ('bottom', 'left'):
        axis = plot.getAxis(side)
        axis.setPen(pg.mkPen('#244763', width=2.2))
        axis.setTextPen(pg.mkPen('#244763'))
        axis.setStyle(tickFont=QFont('Arial', 11), tickTextOffset=7)
    # Reserve a stable left axis gutter. Automatic shrink-to-fit can clip
    # Y tick labels in two-column QScrollArea / QGridLayout cards on macOS.
    plot.getAxis('left').setWidth(74)
    plot.getAxis('bottom').setHeight(37 if not axis_labels else 45)
    if axis_labels:
        plot.setLabel('bottom', 'Elapsed time', units='s')
        plot.setLabel('left', 'Sensor output', units='a.u.')
    plot.showGrid(x=True, y=True, alpha=.12)
    plot.setXRange(0, DISPLAY_WINDOW_SEC, padding=0)
    plot.setYRange(0, 1.5, padding=0)
    plot.setMouseEnabled(x=False, y=False)  # No accidental pan/gesture drift.
    plot.setMenuEnabled(False)
    plot.getPlotItem().hideButtons()
    plot.addItem(pg.InfiniteLine(pos=0, angle=0,
                 pen=pg.mkPen('#9AB1BF', width=1)), ignoreBounds=True)
    return plot


def optimized_curve(plot, pen, name=None):
    curve = plot.plot(pen=pen, name=name)
    curve.setClipToView(True)
    curve.setDownsampling(auto=True, method='peak')
    return curve


def fit_saved_plot(plot, x, y):
    """Fit a saved recording once; subsequent wheel actions preserve zoom."""
    if x is None or not len(x):
        plot.setXRange(0, DISPLAY_WINDOW_SEC, padding=0)
        plot.setYRange(0, 1.5, padding=0)
        return
    a, b = float(np.nanmin(x)), float(np.nanmax(x))
    c, d = float(np.nanmin(y)), float(np.nanmax(y))
    dx = max(.05, (b-a)*.025)
    dy = max(.04, (d-c)*.15)
    plot.setXRange(a-dx, b+dx, padding=0)
    plot.setYRange(c-dy, d+dy, padding=0)


def add_axis_zoom_controls(layout, plot, data_getter):
    bar = QHBoxLayout()
    bar.addWidget(QLabel('Wheel zoom:'))
    mode = QComboBox()
    mode.addItems(['X axis', 'Y axis', 'Both axes'])
    mode.currentIndexChanged.connect(lambda n: plot.set_zoom_mode(('X', 'Y', 'Both')[n]))
    bar.addWidget(mode)
    for label, axis, factor in (('X +', 0, .75), ('X −', 0, 1.33),
                                ('Y +', 1, .75), ('Y −', 1, 1.33)):
        button = QPushButton(label)
        button.setFixedWidth(67)
        button.clicked.connect(lambda _checked=False, a=axis, f=factor: plot.zoom_axis(a, f))
        bar.addWidget(button)
    reset = QPushButton('Reset axes')
    reset.clicked.connect(lambda: plot.reset_axes(*data_getter()))
    bar.addWidget(reset)
    bar.addStretch()
    layout.addLayout(bar)
    return reset


class NearestPointInspector:
    """Inspect an actual sample, vectorized in screen coordinates."""
    def __init__(self, plot, sources, label):
        self.plot, self.sources, self.label = plot, sources, label
        self.marker = pg.ScatterPlotItem(size=11,
                    pen=pg.mkPen('#203D55', width=1.1), brush=pg.mkBrush('#FFFFFF'))
        plot.addItem(self.marker, ignoreBounds=True)
        self.connection = plot.scene().sigMouseClicked.connect(self.clicked)

    def clicked(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        vb = self.plot.getViewBox()
        rect = vb.sceneBoundingRect()
        position = event.scenePos()
        if not rect.contains(position):
            return
        (x0, x1), (y0, y1) = vb.viewRange()
        if x1 <= x0 or y1 <= y0:
            return
        best, best_distance = None, float('inf')
        for name, x, y, color in self.sources():
            if x is None or y is None or len(x) != len(y) or not len(x):
                continue
            xs, ys = np.asarray(x), np.asarray(y)
            valid = np.isfinite(xs) & np.isfinite(ys) & (xs >= x0) & (xs <= x1)
            if not np.any(valid):
                continue
            xv, yv = xs[valid], ys[valid]
            xp = rect.left() + (xv-x0) / (x1-x0) * rect.width()
            yp = rect.bottom() - (yv-y0) / (y1-y0) * rect.height()
            distances = (xp-position.x())**2 + (yp-position.y())**2
            index = int(np.argmin(distances))
            if distances[index] < best_distance:
                best_distance = float(distances[index])
                best = (name, float(xv[index]), float(yv[index]), color)
        if best:
            name, t, v, color = best
            self.marker.setData([t], [v], brush=pg.mkBrush(color))
            self.label.setText(f'{name}  |  t={t:.3f}s  |  output={v:.4f}')
