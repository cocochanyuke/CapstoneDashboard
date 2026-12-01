"""Single eight-position circular dish; two responsive chart/map layouts."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QGridLayout,QHBoxLayout,QFrame,QLabel,
                               QScrollArea,QComboBox,QStackedWidget)
from config import COLORS, SENSORS_PER_DISH
from visualization.sensor_chart import SensorChart
from visualization.spatial_map import SpatialMap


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
