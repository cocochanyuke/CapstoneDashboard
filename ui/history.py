"""Saved-data viewer: readable large plots, axis-centred mouse-wheel zoom, expand per sensor."""
import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
                               QPushButton, QWidget, QGridLayout, QScrollArea, QFrame)
from config import COLORS, HISTORY_COMPARE_COLORS, DISPLAY_WINDOW_SEC
from data.window import time_window, extrema_for_window
from visualization.timeline import TimelineBar
from visualization.plot import (make_plot, optimized_curve, sensor_pen,
                                NearestPointInspector, add_axis_zoom_controls)


def get_color(chart_id):
    try:
        return COLORS[(int(chart_id.split('-S')[-1])-1) % len(COLORS)]
    except (ValueError, IndexError):
        return COLORS[0]


def fit_sources(plot, sources):
    bounds=[]
    for _name,x,y,_color in sources:
        if x is not None and y is not None and len(x) and len(y):
            x,y=np.asarray(x),np.asarray(y)
            finite=np.isfinite(x)&np.isfinite(y)
            if np.any(finite):
                bounds.append((float(np.min(x[finite])), float(np.max(x[finite])),
                              float(np.min(y[finite])), float(np.max(y[finite]))))
    if not bounds:
        plot.setXRange(0,30,padding=0)
        plot.setYRange(0,1.5,padding=0)
        return
    x0=min(t[0] for t in bounds); x1=max(t[1] for t in bounds)
    y0=min(t[2] for t in bounds); y1=max(t[3] for t in bounds)
    px=max(.05,(x1-x0)*.025); py=max(.04,(y1-y0)*.15)
    plot.setXRange(x0-px,x1+px,padding=0)
    plot.setYRange(y0-py,y1+py,padding=0)


class HistoryExpandedDialog(QDialog):
    """Read-only history: independent timeline and view-centred wheel zoom."""
    def __init__(self, title, sources, parent=None):
        super().__init__(parent)
        self.sources = sources
        self.setWindowTitle(title)
        self.resize(1270, 850)
        root = QVBoxLayout(self)
        heading = QLabel(title)
        heading.setObjectName('pageTitle')
        root.addWidget(heading)
        root.addWidget(QLabel('Drag the timeline to move through the recording; scroll wheel zooms the chosen axis.'))
        self.plot = make_plot(interactive=True, axis_labels=True)
        if len(sources) > 1:
            self.plot.addLegend(offset=(10, 10))
        self.curves = []
        for name, x, y, color in sources:
            curve = optimized_curve(self.plot, sensor_pen(name, color, width=3.0),
                  name=name if len(sources) > 1 else None)
            self.curves.append((curve, (name, x, y, color)))
        root.addWidget(self.plot, 1)
        info = QLabel('Click graph to inspect the nearest visible sample')
        root.addWidget(info)
        self.inspector = NearestPointInspector(
            self.plot, lambda: [(name, *curve.getData(), color)
                        for curve, (name, _x, _y, color) in self.curves], info)
        self.timeline = TimelineBar(self)
        root.addWidget(self.timeline)
        time_limits = [(float(x[0]), float(x[-1])) for _, x, y, _ in sources if len(x)]
        self.first = min((a for a,b in time_limits), default=0.0)
        self.latest = max((b for a,b in time_limits), default=0.0)
        self.center = (self.first + self.latest) * .5
        self.full_window = max(5.0, self.latest - self.first)
        self.plot._window_s = self.full_window
        reset = add_axis_zoom_controls(root, self.plot, lambda: (np.empty(0),np.empty(0)))
        try:
            reset.clicked.disconnect()
        except (RuntimeError, TypeError):
            pass
        reset.clicked.connect(self.reset_zoom)
        self.timeline.position_changed.connect(self.on_scrub)
        self.plot.zoom_changed.connect(self.render)
        self.render()

    def on_scrub(self, seconds):
        self.center = float(seconds)
        self.render()

    def reset_zoom(self):
        self.plot._window_s = self.full_window
        self.plot._vertical_zoom = 1.0
        self.center = (self.first + self.latest) * .5
        self.render()

    def render(self):
        pairs = []
        for curve, (_name, x, y, _color) in self.curves:
            shown = time_window(x, y, self.center, self.plot._window_s)
            curve.setData(*shown)
            pairs.append(shown)
        self.plot.show_at(self.center, *extrema_for_window(pairs))
        self.timeline.set_extent(self.first, self.latest, self.center)


class HistoryViewer(QDialog):
    """Saved experiment: shared timeline for overlay and eight compact panels."""
    def __init__(self, store, exp_id, parent=None):
        super().__init__(parent)
        self.store, self.exp_id = store, exp_id
        _, started_at, duration, _ = store.experiment(exp_id)
        self.samples = store.load_samples(exp_id)
        self.duration = float(duration)
        extents = [(float(x[0]), float(x[-1])) for x, y in self.samples.values() if len(x)]
        self.first = min((a for a, b in extents), default=0.0)
        self.latest = max((b for a, b in extents), default=0.0)
        self.full_window = max(5.0, self.latest - self.first)
        self.window_s = self.full_window
        self.vertical_zoom = 1.0
        self.center = (self.first + self.latest) / 2
        self.plot_sets = []
        self.inspectors = []
        self.setWindowTitle(f'Experiment #{exp_id} · History')
        self.resize(1260, 880)
        root = QVBoxLayout(self)
        heading = QLabel(f'Experiment #{exp_id} · {started_at.replace("T", " ")} · {duration:.1f}s')
        heading.setObjectName('pageTitle')
        root.addWidget(heading)
        controls = QHBoxLayout()
        controls.addWidget(QLabel('Saved experiment · recording-relative time'))
        controls.addStretch()
        self.mode = QComboBox()
        self.mode.addItems(['Overlay', 'Sensor panels'])
        self.mode.currentIndexChanged.connect(self.build_plots)
        controls.addWidget(self.mode)
        expand = QPushButton('⛶ Expand overlay / sensor')
        expand.setObjectName('expandButton')
        expand.clicked.connect(self.expand_selected)
        controls.addWidget(expand)
        root.addLayout(controls)
        self.graph_host = QWidget()
        self.graph_layout = QVBoxLayout(self.graph_host)
        root.addWidget(self.graph_host, 1)
        self.timeline = TimelineBar(self)
        self.timeline.position_changed.connect(self.on_scrub)
        root.addWidget(self.timeline)
        footer = QHBoxLayout()
        compare = QPushButton('Compare with another saved experiment')
        compare.clicked.connect(self.compare_history)
        footer.addWidget(compare)
        footer.addStretch()
        close = QPushButton('Close')
        close.clicked.connect(self.accept)
        footer.addWidget(close)
        root.addLayout(footer)
        self.build_plots()

    def _sources(self):
        return [(cid, *self.samples[cid], get_color(cid)) for cid in sorted(self.samples)]

    def _open_expanded(self, sources, title):
        dialog = HistoryExpandedDialog(title, sources, self)
        dialog.exec()
        dialog.deleteLater()

    def expand_selected(self):
        if self.samples:
            self._open_expanded(self._sources(), f'Experiment #{self.exp_id} · All sensors')

    def compare_history(self):
        dialog = HistoricalComparison(self.store, self.exp_id, self)
        dialog.exec()
        dialog.deleteLater()

    def _clear(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear(item.layout())

    def on_scrub(self, seconds):
        self.center = float(seconds)
        self.draw_history()

    def on_plot_zoom(self, source_plot):
        self.window_s = source_plot._window_s
        self.vertical_zoom = source_plot._vertical_zoom
        for plot, _entries in self.plot_sets:
            plot._window_s = self.window_s
            plot._vertical_zoom = self.vertical_zoom
        self.draw_history()

    def draw_history(self):
        for plot, entries in self.plot_sets:
            drawn = []
            for _cid, curve, x, y, _color in entries:
                pair = time_window(x, y, self.center, self.window_s)
                curve.setData(*pair)
                drawn.append(pair)
            plot.show_at(self.center, *extrema_for_window(drawn))
        self.timeline.set_extent(self.first, self.latest, self.center)

    def build_plots(self, *_):
        self._clear(self.graph_layout)
        self.inspectors = []
        self.plot_sets = []
        if not self.samples:
            self.graph_layout.addWidget(QLabel('No saved samples.'))
            return
        sources = self._sources()
        if self.mode.currentIndex() == 0:
            plot = make_plot(interactive=True, axis_labels=True)
            plot._window_s, plot._vertical_zoom = self.window_s, self.vertical_zoom
            plot.zoom_changed.connect(lambda p=plot: self.on_plot_zoom(p))
            plot.addLegend()
            self.graph_layout.addWidget(plot, 1)
            entries = []
            for cid, x, y, color in sources:
                curve = optimized_curve(plot, sensor_pen(cid, color, width=2.8), name=cid)
                entries.append((cid, curve, x, y, color))
            self.plot_sets.append((plot, entries))
            info = QLabel('Drag timeline below; wheel zooms X here, or expand for X/Y controls')
            self.graph_layout.addWidget(info)
            self.inspectors.append(NearestPointInspector(
                plot, lambda es=entries: [(cid, *curve.getData(), color)
                        for cid, curve, x, y, color in es], info))
        else:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            host = QWidget()
            grid = QGridLayout(host)
            grid.setSpacing(14)
            for i, (cid, x, y, color) in enumerate(sources):
                panel = QFrame()
                panel.setObjectName('sensorCard')
                vl = QVBoxLayout(panel)
                heading = QHBoxLayout()
                heading.addWidget(QLabel(cid))
                heading.addStretch()
                button = QPushButton('⛶ Expand')
                button.setObjectName('expandButton')
                button.clicked.connect(lambda _checked=False, key=cid, xx=x, yy=y, cc=color:
                     self._open_expanded([(key, xx, yy, cc)], f'Experiment #{self.exp_id} · {key}'))
                heading.addWidget(button)
                vl.addLayout(heading)
                # Small panels do not intercept the vertical scroll wheel.
                plot = make_plot(interactive=False, axis_labels=True)
                plot.setMinimumHeight(235)
                plot._window_s, plot._vertical_zoom = self.window_s, self.vertical_zoom
                curve = optimized_curve(plot, sensor_pen(cid, color, width=2.7))
                self.plot_sets.append((plot, [(cid, curve, x, y, color)]))
                vl.addWidget(plot)
                info = QLabel('Drag timeline to seek · Expand for wheel zoom')
                vl.addWidget(info)
                self.inspectors.append(NearestPointInspector(
                    plot, lambda key=cid, cv=curve, cc=color: [(key, *cv.getData(), cc)], info))
                grid.addWidget(panel, i // 2, i % 2)
            scroll.setWidget(host)
            self.graph_layout.addWidget(scroll, 1)
        self.draw_history()


class HistoricalComparison(QDialog):
    """Compare same sensor across two stored runs on a shared time slider."""
    def __init__(self, store, reference_id, parent=None):
        super().__init__(parent)
        self.store, self.reference_id = store, reference_id
        self.base_data = store.load_samples(reference_id)
        self.compared_data = {}
        self.center = 0.0
        self.first = self.latest = 0.0
        self.full_window = DISPLAY_WINDOW_SEC
        self.setWindowTitle('Historical Experiment Comparison')
        self.resize(1220, 840)
        root = QVBoxLayout(self)
        heading = QLabel('Historical Comparison · Recording-relative time')
        heading.setObjectName('pageTitle')
        root.addWidget(heading)
        controls = QHBoxLayout()
        controls.addWidget(QLabel(f'Reference: #{reference_id}'))
        controls.addWidget(QLabel('Compare with:'))
        self.other = QComboBox()
        for exp_id, started_at, *_ in store.recent():
            if exp_id != reference_id:
                self.other.addItem(f'#{exp_id} · {started_at.replace("T", " ")}', exp_id)
        controls.addWidget(self.other)
        controls.addWidget(QLabel('Sensor:'))
        self.sensor = QComboBox()
        for cid in sorted(self.base_data):
            self.sensor.addItem(cid)
        controls.addWidget(self.sensor)
        root.addLayout(controls)
        self.warning = QLabel('Compare runs from their recording start. Wash phases may not align.')
        root.addWidget(self.warning)
        self.plot = make_plot(interactive=True, axis_labels=True)
        self.plot.addLegend()
        self.ref_curve = optimized_curve(self.plot, pg.mkPen(HISTORY_COMPARE_COLORS[0], width=3.0),
                        name=f'Experiment #{reference_id}')
        self.other_curve = optimized_curve(self.plot, pg.mkPen(HISTORY_COMPARE_COLORS[1], width=3.0,
                        style=Qt.PenStyle.DashLine), name='Compared run')
        root.addWidget(self.plot, 1)
        self.info = QLabel('Click to inspect the nearest visible recorded sample')
        root.addWidget(self.info)
        self.inspector = NearestPointInspector(self.plot,
             lambda: [('Reference', *self.ref_curve.getData(), HISTORY_COMPARE_COLORS[0]),
                      ('Compared', *self.other_curve.getData(), HISTORY_COMPARE_COLORS[1])], self.info)
        self.timeline = TimelineBar(self)
        root.addWidget(self.timeline)
        reset = add_axis_zoom_controls(root, self.plot, lambda: (np.empty(0), np.empty(0)))
        try:
            reset.clicked.disconnect()
        except (RuntimeError, TypeError):
            pass
        reset.clicked.connect(self.reset_zoom)
        self.plot.zoom_changed.connect(self.render)
        self.timeline.position_changed.connect(self.on_scrub)
        self.other.currentIndexChanged.connect(self.refresh)
        self.sensor.currentIndexChanged.connect(self.refresh)
        self.refresh()

    def _selected_pair(self):
        cid = self.sensor.currentText()
        return self.base_data.get(cid), self.compared_data.get(cid)

    def refresh(self, *_):
        other_id = self.other.currentData()
        if other_id is None or not self.sensor.currentText():
            self.warning.setText('Record a second experiment to compare histories.')
            self.ref_curve.setData([], [])
            self.other_curve.setData([], [])
            return
        self.compared_data = self.store.load_samples(other_id)
        a, b = self._selected_pair()
        if a is None or b is None or not len(a[0]) or not len(b[0]):
            self.warning.setText('Selected sensor not present in both recordings.')
            self.ref_curve.setData([], [])
            self.other_curve.setData([], [])
            return
        self.first = min(float(a[0][0]), float(b[0][0]))
        self.latest = max(float(a[0][-1]), float(b[0][-1]))
        self.full_window = max(5.0, self.latest - self.first)
        self.plot._window_s = self.full_window
        self.plot._vertical_zoom = 1.0
        self.center = .5 * (self.first + self.latest)
        self.warning.setText(f'{self.sensor.currentText()}: aligned to recording start, not to actual spray start.')
        self.render()

    def render(self):
        a, b = self._selected_pair()
        if a is None or b is None:
            return
        av = time_window(*a, self.center, self.plot._window_s)
        bv = time_window(*b, self.center, self.plot._window_s)
        self.ref_curve.setData(*av)
        self.other_curve.setData(*bv)
        self.plot.show_at(self.center, *extrema_for_window([av, bv]))
        self.timeline.set_extent(self.first, self.latest, self.center)

    def on_scrub(self, seconds):
        self.center = float(seconds)
        self.render()

    def reset_zoom(self):
        self.plot._window_s = self.full_window
        self.plot._vertical_zoom = 1.0
        self.center = .5 * (self.first + self.latest)
        self.render()
