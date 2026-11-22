"""One sensor card; lightweight +Compare selection and independently pausable expanded view."""
from PySide6.QtCore import QTimer, Signal, Qt
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QHBoxLayout, QPushButton, QDialog
import pyqtgraph as pg
from config import DISPLAY_WINDOW_SEC, COMPARE_REFRESH_MS
from data.window import time_window, extrema_for_window
from visualization.timeline import TimelineBar
from data.series import SensorSeries
from visualization.plot import (
    make_plot, sensor_pen, optimized_curve, NearestPointInspector,
    add_axis_zoom_controls,
)


class SensorChart(QFrame):
    add_compare_requested = Signal(str)

    def __init__(self, chart_id, color):
        super().__init__()
        self.chart_id, self.color = chart_id, color
        self.model = SensorSeries()
        self.last_render_revision = -1
        # Optional shared Dish-page timeline. None => live following.
        self._overview_center = None
        self._overview_cutoff = None
        self._view_generation = 0
        self._last_view_generation = -1
        self.setObjectName('sensorCard')
        self.setMinimumHeight(315)
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 13, 18, 13)
        root.setSpacing(9)
        header = QHBoxLayout()
        header.addWidget(QLabel(f'{chart_id} · RP sensor channel'))
        header.addStretch()
        quick_add = QPushButton('+ Compare')
        quick_add.setObjectName('secondaryButton')
        quick_add.setToolTip('Select this sensor for the comparison workspace')
        quick_add.clicked.connect(lambda: self.add_compare_requested.emit(self.chart_id))
        header.addWidget(quick_add)
        expand = QPushButton('⛶ Expand')
        expand.setObjectName('expandButton')
        expand.clicked.connect(self.open_expanded)
        header.addWidget(expand)
        root.addLayout(header)
        axis_note = QLabel('X: elapsed time (s)    ·    Y: simulated output (a.u.)')
        axis_note.setObjectName('axisNote')
        root.addWidget(axis_note)
        self.plot = make_plot()
        self.plot.set_live_follow(True)
        self.plot.setMinimumHeight(165)
        self.curve = optimized_curve(self.plot, sensor_pen(chart_id, color, width=2.7))
        self.current_line = pg.InfiniteLine(pos=0, angle=90,
            pen=pg.mkPen('#AD7C18', width=1.6, style=Qt.PenStyle.DashLine))
        self.plot.addItem(self.current_line, ignoreBounds=True)
        self.current_line.hide()
        root.addWidget(self.plot, 1)
        self.stats = QLabel('Average: —     Peak: —')
        self.stats.setObjectName('chartStats')
        root.addWidget(self.stats)
        self.point_info = QLabel('Click plot to inspect nearest sample')
        self.point_info.setObjectName('pointInfo')
        root.addWidget(self.point_info)
        self.inspector = NearestPointInspector(
            self.plot, lambda: [(self.chart_id, *self.get_plot_data(), self.color)],
            self.point_info)

    @property
    def revision(self):
        return self.model.revision

    @property
    def full_x(self):
        return self.model.full_x

    @property
    def full_y(self):
        return self.model.full_y

    @property
    def x_values(self):
        return self.get_plot_data()[0]

    @property
    def y_values(self):
        return self.get_plot_data()[1]

    def get_plot_data(self):
        return self.model.plot_arrays()

    def append(self, t, value):
        self.model.append(t, value)   # No painting on acquisition path.

    def set_overview_view(self, center=None, cutoff=None):
        """Set the time selected by the shared Eight Charts slider.

        When center is None the card follows the newest sample. Otherwise
        the card only plots data at or before the optional pause cutoff.
        """
        center = None if center is None else float(center)
        cutoff = None if cutoff is None else float(cutoff)
        if (center, cutoff) != (self._overview_center, self._overview_cutoff):
            self._overview_center = center
            self._overview_cutoff = cutoff
            self._view_generation += 1

    def render(self):
        if self._overview_center is None:
            if (self.last_render_revision == self.revision and
                    self._last_view_generation == self._view_generation):
                return
            x, y = self.get_plot_data()
            self.curve.setData(x, y)
            if len(x):
                self.plot.follow_latest(x, y)
        else:
            # Freeze display at the requested moment even as acquisition
            # continues. Scrubbing changes generation to force a single redraw.
            if self._last_view_generation == self._view_generation:
                return
            x, y = self.get_view_data(
                self._overview_center, DISPLAY_WINDOW_SEC,
                max_time=self._overview_cutoff)
            self.curve.setData(x, y)
            lo, hi = extrema_for_window([(x, y)])
            self.plot.show_at(self._overview_center, lo, hi)
        if len(x):
            self.current_line.setPos(float(x[-1]))
            self.current_line.show()
            self.stats.setText(
                f'Average: {self.model.mean:.3f}    Peak: {self.model.maximum:.3f}    (demo a.u.)')
        else:
            self.current_line.hide()
        self.last_render_revision = self.revision
        self._last_view_generation = self._view_generation

    def clear(self):
        self.model.clear()
        self.last_render_revision = -1
        self._overview_center = None
        self._overview_cutoff = None
        self._view_generation += 1
        self._last_view_generation = -1
        self.curve.setData([], [])
        self.current_line.hide()
        self.plot.reset_axes([], [])
        self.stats.setText('Average: —     Peak: —')
        self.point_info.setText('Click plot to inspect nearest sample')
        self.inspector.marker.setData([], [])

    def get_view_data(self, center, span, max_time=None):
        """Return only samples around the chosen time, with peak-preserving thinning."""
        return time_window(self.model.full_x, self.model.full_y, center, span, max_time=max_time)

    def data_extent(self):
        if not self.model.full_x:
            return 0.0, 0.0
        return float(self.model.full_x[0]), float(self.model.full_x[-1])

    def open_expanded(self):
        """Independent, zoomable view that can pause/scrub without pausing acquisition."""
        dialog = QDialog(self)
        dialog.setWindowTitle(f'{self.chart_id} · Expanded Sensor')
        dialog.resize(1220, 840)
        root = QVBoxLayout(dialog)
        root.addWidget(QLabel('Scroll wheel: zoom selected X / Y axis  ·  Timeline: move through recorded data'))
        tools = QHBoxLayout()
        status = QLabel('LIVE · newest reading centred')
        tools.addWidget(status)
        tools.addStretch()
        pause = QPushButton('Pause view')
        pause.setCheckable(True)
        tools.addWidget(pause)
        latest_btn = QPushButton('Jump to Live')
        tools.addWidget(latest_btn)
        root.addLayout(tools)

        plot = make_plot(interactive=True, axis_labels=True)
        curve = optimized_curve(plot, sensor_pen(self.chart_id, self.color, width=3.0))
        marker = pg.InfiniteLine(pos=0, angle=90,
            pen=pg.mkPen('#AD7C18', width=1.6, style=Qt.PenStyle.DashLine))
        plot.addItem(marker, ignoreBounds=True)
        marker.hide()
        root.addWidget(plot, 1)
        info = QLabel('Click plot to inspect the nearest displayed sample')
        root.addWidget(info)
        visible = [(self.get_plot_data())]
        inspector = NearestPointInspector(plot,
            lambda: [(self.chart_id, *visible[0], self.color)], info)
        timeline = TimelineBar(dialog)
        root.addWidget(timeline)
        reset = add_axis_zoom_controls(root, plot, lambda: visible[0])

        current_center = [0.0]
        pause_cutoff = [None]
        seen_revision = [-1]

        def render(force=False):
            if pause.isChecked() and not force:
                return
            if not force and seen_revision[0] == self.revision:
                return
            first, latest = self.data_extent()
            if pause.isChecked() and pause_cutoff[0] is not None:
                latest = min(latest, pause_cutoff[0])
            if not pause.isChecked():
                current_center[0] = latest
            center = current_center[0]
            x, y = self.get_view_data(center, plot._window_s, max_time=pause_cutoff[0])
            visible[0] = (x, y)
            curve.setData(x, y)
            lo, hi = extrema_for_window([(x, y)])
            plot.show_at(center, lo, hi)
            if len(x):
                marker.setPos(float(x[-1]))
                marker.show()
            else:
                marker.hide()
            timeline.set_extent(first, latest, center)
            seen_revision[0] = self.revision
            status.setText(
                ('PAUSED VIEW' if pause.isChecked() else 'LIVE')
                + f'  ·  t = {center:.2f}s  ·  X span = {plot._window_s:.2f}s')

        def toggle_pause(frozen):
            pause_cutoff[0] = self.data_extent()[1] if frozen else None
            pause.setText('Resume / Jump to Live' if frozen else 'Pause view')
            if not frozen:
                current_center[0] = self.data_extent()[1]
            render(force=True)

        def on_scrub(seconds):
            # Only this display freezes; all sensor models keep receiving samples.
            if not pause.isChecked():
                pause.setChecked(True)
            current_center[0] = seconds
            render(force=True)

        def jump_latest():
            if pause.isChecked():
                pause.setChecked(False)
            else:
                current_center[0] = self.data_extent()[1]
                render(force=True)

        def reset_view():
            plot._window_s = DISPLAY_WINDOW_SEC
            plot._vertical_zoom = 1.0
            render(force=True)

        try:
            reset.clicked.disconnect()
        except (RuntimeError, TypeError):
            pass
        reset.clicked.connect(reset_view)
        plot.zoom_changed.connect(lambda: render(force=True))
        timeline.position_changed.connect(on_scrub)
        pause.toggled.connect(toggle_pause)
        latest_btn.clicked.connect(jump_latest)
        render(force=True)
        timer = QTimer(dialog)
        timer.setInterval(COMPARE_REFRESH_MS)
        timer.timeout.connect(render)
        timer.start()
        dialog.exec()
        timer.stop()
        dialog.deleteLater()
        _ = inspector
