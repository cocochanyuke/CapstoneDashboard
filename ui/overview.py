from config import HARDWARE_MODE, SERIAL_PORT
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QWidget, QVBoxLayout, QGridLayout, QFrame, QLabel, QPushButton, QHBoxLayout, QTableWidget, QHeaderView, QAbstractItemView

class OverviewPage(QWidget):
    start_requested = Signal()
    stop_requested = Signal()

    def __init__(self):
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(13)
        title = QLabel("System Overview")
        title.setObjectName("pageTitle")
        root.addWidget(title)

        grid = QGridLayout()
        grid.setSpacing(13)
        self.duration = QLabel("00:00")
        self.saved_count = QLabel("00")
        fields = [
            ("DR3 Test Dish (Ø8 in)", QLabel("01")),
            ("Planned Sensor Positions", QLabel("08")),
            ("Recording Duration", self.duration),
            ("Saved Experiments", self.saved_count),
        ]
        for idx, (name, value) in enumerate(fields):
            card = QFrame()
            card.setObjectName("statCard")
            area = QVBoxLayout(card)
            area.setContentsMargins(19, 12, 19, 12)
            area.setSpacing(5)
            card.setMinimumHeight(108)
            card.setMaximumHeight(125)
            area.addWidget(QLabel(name))
            value.setObjectName("statValue")
            area.addWidget(value)
            grid.addWidget(card, idx // 2, idx % 2)
        root.addLayout(grid)

        status_card = QFrame()
        status_card.setObjectName("statCard")
        status_layout = QVBoxLayout(status_card)
        status_layout.setContentsMargins(19, 10, 19, 10)
        status_layout.setSpacing(5)
        status_label = QLabel("Current Experiment · Live Hardware" if HARDWARE_MODE else "Current Experiment · Simulation Mode")
        status_label.setObjectName("sectionTitle")
        status_layout.addWidget(status_label)
        self.status = QLabel("Status: Standby")
        status_layout.addWidget(self.status)
        root.addWidget(status_card)
        note = QLabel(f"{SERIAL_PORT} · 1.5 Mbaud · ADC counts, uncalibrated. S1–S8 map to CH0–CH7, not verified physical positions. Raw bytes saved separately; charts show 100 ms mean." if HARDWARE_MODE else "Synthetic data only (10 Hz/channel).")
        note.setWordWrap(True)
        note.setObjectName("axisNote")
        root.addWidget(note)

        controls = QHBoxLayout()
        controls.setSpacing(12)
        self.start_btn = QPushButton("Start Live Recording" if HARDWARE_MODE else "Start Demo Recording")
        self.stop_btn = QPushButton("Stop & Save")
        self.stop_btn.setEnabled(False)
        self.start_btn.clicked.connect(self.start_requested.emit)
        self.stop_btn.clicked.connect(self.stop_requested.emit)
        for button in (self.start_btn, self.stop_btn):
            controls.addWidget(button, 1)
        root.addLayout(controls)

        history_title = QLabel("Experiment History · Stored locally")
        history_title.setObjectName("sectionTitle")
        root.addWidget(history_title)
        self.history = QTableWidget(0, 3)
        self.history.setHorizontalHeaderLabels(["Experiment ID", "Recorded at", "Duration"])
        self.history.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.history.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.history.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.history.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.history.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.history.setMinimumHeight(190)
        root.addWidget(self.history, 1)
        history_actions = QHBoxLayout()
        history_actions.setSpacing(12)
        self.export_btn = QPushButton("Export Selected…")
        self.delete_btn = QPushButton("Delete Selected")
        self.delete_btn.setObjectName("deleteButton")
        self.clear_all_btn = QPushButton("Clear All Local Data")
        self.clear_all_btn.setObjectName("dangerButton")
        self.view_btn = QPushButton("View Selected")
        history_actions.addWidget(self.view_btn, 2)
        history_actions.addWidget(self.export_btn, 3)
        history_actions.addWidget(self.delete_btn, 2)
        history_actions.addWidget(self.clear_all_btn, 2)
        root.addLayout(history_actions)
