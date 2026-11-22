"""Single eight-position circular dish; two responsive chart/map layouts."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QGridLayout,QHBoxLayout,QFrame,QLabel,
                               QScrollArea,QComboBox,QStackedWidget,QPushButton)
from config import COLORS, SENSORS_PER_DISH
from visualization.sensor_chart import SensorChart
from visualization.spatial_map import SpatialMap
from visualization.timeline import TimelineBar


class DishPage(QWidget):
    def __init__(self, dish_number=1):
        super().__init__()
        self.charts = [SensorChart(f"D{dish_number}-S{i+1}", COLORS[i % len(COLORS)])
                       for i in range(SENSORS_PER_DISH)]
        root = QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        header = QHBoxLayout()
        title = QLabel(f"Dish {dish_number:02d} — 8 Sensor Positions")
        title.setObjectName("pageTitle")
        header.addWidget(title)
        header.addStretch()
        header.addWidget(QLabel("Layout:"))
        self.layout_selector = QComboBox()
        self.layout_selector.addItems(["Eight Charts", "Charts + 2D Dish"])
        self.layout_selector.setMinimumWidth(175)
        header.addWidget(self.layout_selector)
        root.addLayout(header)
        self.stack = QStackedWidget()
        self.chart_page = QWidget()
        chart_root = QVBoxLayout(self.chart_page)
        chart_root.setContentsMargins(0,0,0,0)
        self.chart_scroll = QScrollArea()
        self.chart_scroll.setWidgetResizable(True)
        self.chart_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.chart_grid_host = QWidget()
        self.chart_grid = QGridLayout(self.chart_grid_host)
        self.chart_grid.setSpacing(14)
        self.chart_grid.setContentsMargins(5,5,5,5)
        for i, chart in enumerate(self.charts):
            self.chart_grid.addWidget(chart, i // 2, i % 2)
        self.chart_scroll.setWidget(self.chart_grid_host)
        chart_root.addWidget(self.chart_scroll)
        self.stack.addWidget(self.chart_page)

        self.map_page = QWidget()
        map_root = QHBoxLayout(self.map_page)
        map_root.setContentsMargins(0,0,0,0)
        map_root.setSpacing(18)
        self.map_charts_host = QWidget()
        self.map_charts = QVBoxLayout(self.map_charts_host)
        self.map_charts.setContentsMargins(4,4,4,4)
        self.map_charts.setSpacing(12)
        self.map_scroll = QScrollArea()
        self.map_scroll.setWidgetResizable(True)
        self.map_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.map_scroll.setWidget(self.map_charts_host)
        map_root.addWidget(self.map_scroll, 3)
        self.map_card = QFrame()
        self.map_card.setObjectName("statCard")
        map_card_layout = QVBoxLayout(self.map_card)
        map_card_layout.addWidget(QLabel("DR3 · Ø8-inch Circular Dish"))
        explanation = QLabel("Eight sensing patches around the dish, as drawn in DR3. "
                             "Click a numbered patch to locate its chart. "
                             "No continuous pressure field is inferred from sparse readings.")
        explanation.setWordWrap(True)
        map_card_layout.addWidget(explanation)
        self.spatial = SpatialMap(self.charts)
        map_card_layout.addWidget(self.spatial, 1)
        map_root.addWidget(self.map_card, 2)
        self.stack.addWidget(self.map_page)
        root.addWidget(self.stack, 1)
        # The same time scrubber controls both Eight Charts and Charts + 2D.
        # It stays outside the scroll area so it is always accessible.
        self._paused = False
        self._freeze_cutoff = None
        self._center = 0.0
        controls = QHBoxLayout()
        self.view_status = QLabel('LIVE · scroll the charts; use the slider to inspect earlier data')
        self.view_status.setObjectName('timelineStatus')
        controls.addWidget(self.view_status, 1)
        self.pause_button = QPushButton('Pause charts')
        self.pause_button.setObjectName('secondaryButton')
        self.pause_button.setCheckable(True)
        self.pause_button.toggled.connect(self.toggle_pause)
        controls.addWidget(self.pause_button)
        self.live_button = QPushButton('Jump to Live')
        self.live_button.clicked.connect(self.jump_live)
        controls.addWidget(self.live_button)
        root.addLayout(controls)
        self.timeline = TimelineBar(self)
        self.timeline.position_changed.connect(self.scrub_to)
        root.addWidget(self.timeline)
        self.spatial.sensor_clicked.connect(self.scroll_to_sensor)
        self.layout_selector.currentIndexChanged.connect(self.switch_layout)
        self.switch_layout(0)

    def scroll_to_sensor(self, index):
        if 0 <= index < len(self.charts):
            self.map_scroll.ensureWidgetVisible(self.charts[index], 15, 15)

    def switch_layout(self, index):
        if index == 0:
            for i, chart in enumerate(self.charts):
                self.map_charts.removeWidget(chart)
                self.chart_grid.addWidget(chart, i // 2, i % 2)
            self.stack.setCurrentIndex(0)
        else:
            for chart in self.charts:
                self.chart_grid.removeWidget(chart)
                self.map_charts.addWidget(chart)
            self.stack.setCurrentIndex(1)
            self.spatial.update()

    def latest_sample_time(self):
        latest = [chart.data_extent()[1] for chart in self.charts
                  if chart.model.full_x]
        return max(latest, default=0.0)

    def reset_view(self):
        """Return shared Dish page timeline to live mode for a new recording."""
        if self.pause_button.isChecked():
            self.pause_button.setChecked(False)
        self._paused = False
        self._freeze_cutoff = None
        self._center = 0.0
        for chart in self.charts:
            chart.set_overview_view(None, None)
        self.timeline.set_extent(0, 0, 0)
        self.view_status.setText('LIVE · waiting for incoming data')

    def toggle_pause(self, checked):
        self._paused = bool(checked)
        if self._paused:
            self._freeze_cutoff = self.latest_sample_time()
            self._center = self._freeze_cutoff
            self.pause_button.setText('Resume charts')
        else:
            self._freeze_cutoff = None
            self._center = self.latest_sample_time()
            self.pause_button.setText('Pause charts')
        self.render()

    def scrub_to(self, seconds):
        # Deliberately pause *only* the eight chart views. Models and data
        # acquisition keep running regardless of how long the user scrubs.
        if not self._paused:
            self.pause_button.setChecked(True)
        self._center = min(float(seconds), self._freeze_cutoff or 0.0)
        self.render()

    def jump_live(self):
        if self.pause_button.isChecked():
            self.pause_button.setChecked(False)
        else:
            self._center = self.latest_sample_time()
            self.render()

    def render(self):
        latest = self.latest_sample_time()
        first = 0.0
        if not self._paused:
            self._center = latest
            cutoff = None
            self.view_status.setText(f'LIVE · t={latest:.2f}s · newest samples centred')
        else:
            cutoff = self._freeze_cutoff
            self.view_status.setText(
                f'PAUSED CHARTS · viewing t={self._center:.2f}s · recording continues')
        for chart in self.charts:
            chart.set_overview_view(self._center if self._paused else None, cutoff)
            chart.render()
        visible_end = cutoff if cutoff is not None else latest
        self.timeline.set_extent(first, visible_end, self._center)
        if self.layout_selector.currentIndex() == 1:
            self.spatial.update()
