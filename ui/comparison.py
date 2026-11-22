"""DR3 comparison: four independent sources, synchronized timeline, wheel zoom and pause.

No drag/drop, no repeated widgets on every tick. Live updates are throttled;
Edit freezes exactly what was on screen; Pause only freezes the view.
"""
import numpy as np
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtWidgets import (
    QFrame, QDialog, QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QGridLayout, QComboBox
)
from config import COMPARE_REFRESH_MS, DISPLAY_WINDOW_SEC
from data.window import extrema_for_window
from visualization.plot import make_plot, optimized_curve, sensor_pen, NearestPointInspector
from visualization.timeline import TimelineBar


class ComparisonTray(QFrame):
    changed = Signal()
    open_requested = Signal()
    MAX_CHARTS = 4

    def __init__(self, chart_map):
        super().__init__()
        self.chart_map = chart_map
        self.selected = []
        self.setObjectName('comparisonTray')
        self.setToolTip('Choose sensors with + Compare, up to four.')
        bar = QHBoxLayout(self)
        self.label = QLabel()
        bar.addWidget(self.label, 1)
        self.open_btn = QPushButton('Open Compare')
        self.open_btn.clicked.connect(self.open_requested.emit)
        bar.addWidget(self.open_btn)
        self.refresh_label()

    def add_chart(self, chart_id):
        if chart_id not in self.chart_map:
            return
        if chart_id in self.selected:
            self.label.setText(f'{chart_id} already selected · {len(self.selected)} / 4')
            return
        if len(self.selected) >= self.MAX_CHARTS:
            self.label.setText('Maximum four charts · Remove one via Edit')
            return
        self.selected.append(chart_id)
        self.refresh_label()
        self.changed.emit()

    def remove_chart(self, chart_id):
        if chart_id in self.selected:
            self.selected.remove(chart_id)
            self.refresh_label()
            self.changed.emit()

    def clear(self):
        self.selected.clear()
        self.refresh_label()
        self.changed.emit()

    def refresh_label(self):
        names = ', '.join(self.selected) if self.selected else 'Click + Compare on sensor cards'
        self.label.setText(f'{names}     ·     {len(self.selected)} / 4')


class ComparisonDialog(QDialog):
    def __init__(self, tray, chart_map, parent=None):
        super().__init__(parent)
        self.tray, self.chart_map = tray, chart_map
        self.plot_curves = {}
        self.curve_plot = {}
        self.plot_widgets = []
        self.inspectors = []
        self.frozen = {}
        self.paused = False
        self.pause_cutoff = None
        self._center = 0.0
        self._window_s = DISPLAY_WINDOW_SEC
        self._vertical_zoom = 1.0
        self._closed = False
        self.setWindowTitle('DR3 · Comparison Workspace')
        self.resize(1320, 900)
        self.setMinimumSize(920, 640)
        root = QVBoxLayout(self)
        header = QHBoxLayout()
        title = QLabel('Comparison Workspace')
        title.setObjectName('pageTitle')
        header.addWidget(title)
        header.addStretch()
        self.mode = QComboBox()
        self.mode.addItems(['Overlay', 'Side-by-side'])
        self.mode.currentIndexChanged.connect(self.rebuild)
        header.addWidget(self.mode)
        self.edit_btn = QPushButton('Edit')
        self.edit_btn.setCheckable(True)
        self.edit_btn.toggled.connect(self.on_edit_toggled)
        header.addWidget(self.edit_btn)
        exit_btn = QPushButton('Exit (Esc)')
        exit_btn.clicked.connect(self.reject)
        header.addWidget(exit_btn)
        root.addLayout(header)

        self.info = QLabel('LIVE · click + Compare on up to four sensor cards')
        root.addWidget(self.info)
        self.graph_host = QWidget()
        self.graph_layout = QVBoxLayout(self.graph_host)
        self.graph_layout.setContentsMargins(0, 0, 0, 0)
        root.addWidget(self.graph_host, 1)
        self.timeline = TimelineBar(self)
        self.timeline.position_changed.connect(self.on_scrub)
        root.addWidget(self.timeline)

        controls = QHBoxLayout()
        self.pause_button = QPushButton('Pause view')
        self.pause_button.setCheckable(True)
        self.pause_button.toggled.connect(self.toggle_pause)
        controls.addWidget(self.pause_button)
        go_live = QPushButton('Jump to Live')
        go_live.clicked.connect(self.jump_to_live)
        controls.addWidget(go_live)
        controls.addSpacing(12)
        controls.addWidget(QLabel('Wheel zoom:'))
        self.zoom_mode = QComboBox()
        self.zoom_mode.addItems(['X axis', 'Y axis', 'Both axes'])
        self.zoom_mode.currentIndexChanged.connect(self.set_zoom_mode)
        controls.addWidget(self.zoom_mode)
        for label, axis, factor in (
            ('X +', 0, .80), ('X −', 0, 1.25),
            ('Y +', 1, .80), ('Y −', 1, 1.25),
        ):
            button = QPushButton(label)
            button.setFixedWidth(65)
            button.clicked.connect(
                lambda _checked=False, ax=axis, f=factor: self.zoom_all(ax, f))
            controls.addWidget(button)
        reset_btn = QPushButton('Reset zoom')
        reset_btn.clicked.connect(self.reset_zoom)
        controls.addWidget(reset_btn)
        controls.addStretch()
        root.addLayout(controls)

        self.editor = QWidget()
        self.editor_layout = QHBoxLayout(self.editor)
        root.addWidget(self.editor)
        self.tray.changed.connect(self.rebuild)
        self.finished.connect(self.cleanup)
        self.timer = QTimer(self)
        self.timer.setInterval(COMPARE_REFRESH_MS)
        self.timer.timeout.connect(self.refresh_curves)
        self.rebuild()
        self.timer.start()

    def _clear(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear(item.layout())

    def _latest_extent(self):
        extents = [self.chart_map[cid].data_extent() for cid in self.tray.selected
                   if cid in self.chart_map and self.chart_map[cid].model.full_x]
        if not extents:
            return 0.0, 0.0
        return min(t[0] for t in extents), max(t[1] for t in extents)

    def _attach(self, cid, plot):
        chart = self.chart_map[cid]
        curve = optimized_curve(plot, sensor_pen(cid, chart.color, width=3.0),
              name=cid if self.mode.currentIndex() == 0 else None)
        self.plot_curves[cid] = curve
        self.curve_plot[cid] = plot

    def _shown_sources(self, plot):
        result = []
        for cid, curve in self.plot_curves.items():
            if self.curve_plot.get(cid) is not plot:
                continue
            x, y = curve.getData()
            if x is not None and y is not None:
                result.append((cid, x, y, self.chart_map[cid].color))
        return result

    def _create_plot(self):
        plot = make_plot(interactive=True, axis_labels=True)
        plot._window_s = self._window_s
        plot._vertical_zoom = self._vertical_zoom
        plot.set_zoom_mode(('X', 'Y', 'Both')[self.zoom_mode.currentIndex()])
        plot.zoom_changed.connect(lambda p=plot: self.on_plot_zoom(p))
        self.plot_widgets.append(plot)
        return plot

    def rebuild(self, *_):
        self._clear(self.graph_layout)
        self.plot_curves.clear()
        self.curve_plot.clear()
        self.plot_widgets.clear()
        self.inspectors.clear()
        selected = list(self.tray.selected)
        if not selected:
            hint = QLabel('Select up to four sensor cards using + Compare.')
            hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.graph_layout.addWidget(hint)
        elif self.mode.currentIndex() == 0:
            plot = self._create_plot()
            plot.addLegend(offset=(10, 10))
            for cid in selected:
                self._attach(cid, plot)
            self.graph_layout.addWidget(plot, 1)
            inspector_label = QLabel('Click to inspect nearest displayed sample')
            self.graph_layout.addWidget(inspector_label)
            self.inspectors.append(NearestPointInspector(
                plot, lambda p=plot: self._shown_sources(p), inspector_label))
        else:
            grid = QGridLayout()
            for i, cid in enumerate(selected):
                panel = QWidget()
                col = QVBoxLayout(panel)
                col.addWidget(QLabel(cid))
                plot = self._create_plot()
                self._attach(cid, plot)
                col.addWidget(plot, 1)
                inspector_label = QLabel('Click to inspect sample')
                col.addWidget(inspector_label)
                self.inspectors.append(NearestPointInspector(
                    plot, lambda p=plot: self._shown_sources(p), inspector_label))
                columns = 1 if len(selected) == 1 else 2
                grid.addWidget(panel, i // columns, i % columns)
            self.graph_layout.addLayout(grid, 1)
        self._rebuild_editor()
        self.refresh_curves(force=True)

    def _rebuild_editor(self):
        self._clear(self.editor_layout)
        editing = self.edit_btn.isChecked()
        self.editor.setVisible(editing)
        if not editing:
            return
        for cid in self.tray.selected:
            button = QPushButton(f'Remove {cid} ×')
            button.clicked.connect(lambda _checked=False, key=cid: self.tray.remove_chart(key))
            self.editor_layout.addWidget(button)
        clear = QPushButton('Clear All')
        clear.clicked.connect(self.tray.clear)
        self.editor_layout.addWidget(clear)
        self.editor_layout.addStretch()

    def _apply_plot_bounds(self, center):
        for plot in self.plot_widgets:
            ylimits = extrema_for_window([(x, y) for _, x, y, _ in self._shown_sources(plot)])
            plot.show_at(center, *ylimits)

    def refresh_curves(self, force=False):
        if self._closed:
            return
        if self.edit_btn.isChecked():
            if not force:
                return
        elif self.paused and not force:
            return
        first, latest = self._latest_extent()
        if self.paused and self.pause_cutoff is not None:
            latest = min(latest, self.pause_cutoff)
        if not self.edit_btn.isChecked() and not self.paused:
            self._center = latest
        for cid, curve in self.plot_curves.items():
            if self.edit_btn.isChecked():
                x, y = self.frozen.get(cid, (np.empty(0), np.empty(0)))
            else:
                x, y = self.chart_map[cid].get_view_data(
                    self._center, self._window_s, max_time=self.pause_cutoff)
            curve.setData(x, y)
        self._apply_plot_bounds(self._center)
        self.timeline.set_extent(first, latest, self._center)
        text = ('EDIT · static frame' if self.edit_btn.isChecked()
                else 'PAUSED VIEW · acquisition continues' if self.paused
                else 'LIVE · tracking newest sample')
        self.info.setText(f'{text}  ·  Time {self._center:.2f}s  ·  X span {self._window_s:.2f}s')

    def _set_timer_state(self):
        if self.edit_btn.isChecked() or self.paused:
            self.timer.stop()
        elif not self.timer.isActive():
            self.timer.start()

    def toggle_pause(self, frozen):
        self.paused = bool(frozen)
        self.pause_cutoff = self._latest_extent()[1] if frozen else None
        self.pause_button.setText('Resume / Jump to Live' if frozen else 'Pause view')
        if not frozen:
            self._center = self._latest_extent()[1]
        self._set_timer_state()
        self.refresh_curves(force=True)

    def on_scrub(self, seconds):
        if self.edit_btn.isChecked():
            return
        if not self.paused:
            self.pause_button.setChecked(True)
        self._center = float(seconds)
        self.refresh_curves(force=True)

    def jump_to_live(self):
        if self.edit_btn.isChecked():
            return
        if self.paused:
            self.pause_button.setChecked(False)
        else:
            self._center = self._latest_extent()[1]
            self.refresh_curves(force=True)

    def set_zoom_mode(self, index):
        mode = ('X', 'Y', 'Both')[index]
        for plot in self.plot_widgets:
            plot.set_zoom_mode(mode)

    def on_plot_zoom(self, source_plot):
        # Wheel on one compare pane applies the same zoom to all panes.
        self._window_s = source_plot._window_s
        self._vertical_zoom = source_plot._vertical_zoom
        for plot in self.plot_widgets:
            plot._window_s = self._window_s
            plot._vertical_zoom = self._vertical_zoom
        self.refresh_curves(force=True)

    def zoom_all(self, axis, factor):
        for plot in self.plot_widgets:
            plot.zoom_axis(axis, factor, notify=False)
        if self.plot_widgets:
            self._window_s = self.plot_widgets[0]._window_s
            self._vertical_zoom = self.plot_widgets[0]._vertical_zoom
        self.refresh_curves(force=True)

    def reset_zoom(self):
        self._window_s = DISPLAY_WINDOW_SEC
        self._vertical_zoom = 1.0
        for plot in self.plot_widgets:
            plot._window_s = self._window_s
            plot._vertical_zoom = self._vertical_zoom
        self.refresh_curves(force=True)

    def on_edit_toggled(self, editing):
        self.edit_btn.setText('Done' if editing else 'Edit')
        self.timeline.setEnabled(not editing)
        self.pause_button.setEnabled(not editing)
        if editing:
            self.frozen = {}
            for cid, curve in self.plot_curves.items():
                x, y = curve.getData()
                self.frozen[cid] = (
                    np.asarray(x, dtype=float).copy() if x is not None else np.empty(0),
                    np.asarray(y, dtype=float).copy() if y is not None else np.empty(0),
                )
        else:
            self.frozen.clear()
            if not self.paused:
                self._center = self._latest_extent()[1]
        self._set_timer_state()
        self._rebuild_editor()
        self.refresh_curves(force=True)

    def cleanup(self, *_):
        if self._closed:
            return
        self._closed = True
        self.timer.stop()
        try:
            self.tray.changed.disconnect(self.rebuild)
        except (RuntimeError, TypeError):
            pass

    def closeEvent(self, event):
        self.cleanup()
        super().closeEvent(event)
