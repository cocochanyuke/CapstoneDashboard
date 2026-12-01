import time
from datetime import datetime
from pathlib import Path
import zipfile
import numpy as np
from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QFrame,
    QLabel, QStackedWidget, QPushButton, QMessageBox, QTableWidgetItem, QFileDialog)
from config import APP_VERSION, DEMO_TICK_MS, CHART_FPS_MS, HARDWARE_MODE, SERIAL_PORT
from hardware.serial_reader import SerialReader
from data.database import ExperimentStore
from ui.overview import OverviewPage
from ui.dish_detail import DishPage
from ui.comparison import ComparisonTray, ComparisonDialog
from ui.history import HistoryViewer
from ui.styles import STYLES


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"MIDEA | Dishwasher Monitoring & Evaluation · {APP_VERSION}")
        self.resize(1550, 980)
        self.setMinimumSize(1080, 700)
        self.reader = None
        self.recording = False
        self.record_start = None
        self.started_at = None
        self.comparison = None
        self.rng = np.random.default_rng()
        self.store = ExperimentStore()
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(245)
        left = QVBoxLayout(sidebar)
        left.setContentsMargins(20, 30, 20, 22)
        left.setSpacing(13)
        brand = QLabel("MIDEA")
        brand.setObjectName("brand")
        left.addWidget(brand)
        left.addWidget(QLabel("MONITORING SYSTEM"))
        left.addSpacing(30)
        self.pages = QStackedWidget()
        self.overview = OverviewPage()
        self.dish1 = DishPage(1)
        self.pages.addWidget(self.overview)
        self.pages.addWidget(self.dish1)
        self.chart_map = {chart.chart_id: chart for chart in self.dish1.charts}
        for index,label in enumerate(("Overall", "Dish 01 · 8 positions")):
            button = QPushButton(label)
            button.setObjectName("navButton")
            button.clicked.connect(lambda checked=False,i=index: self.change_page(i))
            left.addWidget(button)
        left.addStretch()
        left.addWidget(QLabel(f"{APP_VERSION} · " + ("LIVE ADC" if HARDWARE_MODE else "DEMO")))
        root.addWidget(sidebar)
        workspace = QWidget()
        right = QVBoxLayout(workspace)
        right.setContentsMargins(28, 26, 28, 18)
        right.setSpacing(12)
        right.addWidget(self.pages, 1)
        self.tray = ComparisonTray(self.chart_map)
        self.tray.open_requested.connect(self.open_comparison)
        for chart in self.chart_map.values():
            chart.add_compare_requested.connect(self.tray.add_chart)
        right.addWidget(self.tray)
        root.addWidget(workspace, 1)

        self.overview.start_requested.connect(self.start_recording)
        self.overview.stop_requested.connect(self.stop_recording)
        self.overview.view_btn.clicked.connect(self.view_selected_history)
        self.overview.history.cellDoubleClicked.connect(lambda row,col: self.view_selected_history())
        self.overview.export_btn.clicked.connect(self.export_selected)
        self.overview.delete_btn.clicked.connect(self.delete_selected)
        self.overview.clear_all_btn.clicked.connect(self.clear_all_history)
        self.refresh_history()
        self.sim_timer = QTimer(self)
        self.sim_timer.setInterval(DEMO_TICK_MS)
        self.sim_timer.timeout.connect(self.update_demo)
        self.sim_timer.start()
        self.draw_timer = QTimer(self)
        self.draw_timer.setInterval(CHART_FPS_MS)
        self.draw_timer.timeout.connect(self.refresh_visible)
        self.draw_timer.start()
        self.setStyleSheet(STYLES)

    def change_page(self,index):
        self.pages.setCurrentIndex(index)
        self.refresh_visible()

    def start_recording(self):
        for chart in self.chart_map.values():
            chart.clear()
        if HARDWARE_MODE:
            try:
                directory = Path.home()/"MideaMonitorData"/"raw"
                directory.mkdir(parents=True, exist_ok=True)
                self.reader = SerialReader(SERIAL_PORT, directory/(datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".bin"))
            except Exception as error:
                QMessageBox.critical(self,"Serial error",str(error)); return
        self.recording = True
        self.record_start = time.monotonic()
        self.started_at = datetime.now().isoformat(timespec="seconds")
        self.overview.duration.setText("00:00")
        self.overview.status.setText("Status: Waiting for CSF2 frames…" if HARDWARE_MODE else "Status: Recording synthetic data")
        self.overview.start_btn.setEnabled(False)
        self.overview.stop_btn.setEnabled(True)

    def stop_recording(self):
        if not self.recording:
            return True
        self.recording = False
        duration = time.monotonic()-self.record_start
        raw_path = None
        if self.reader:
            self.reader.close()
            raw_path = self.reader.path
            self.reader = None
        try:
            # t0 kept NULL for backward-compatible DB schema; no manual T0 UI.
            exp_id = self.store.save(self.started_at,duration,None,self.chart_map)
        except Exception as error:
            QMessageBox.critical(self,"Storage error",f"Could not save experiment:\n{error}")
            self.overview.status.setText("Status: SAVE FAILED")
            self.overview.start_btn.setEnabled(True)
            self.overview.stop_btn.setEnabled(False)
            return False
        self.overview.status.setText(f"Saved #{exp_id}; raw: {raw_path.name}" if raw_path else f"Saved demo experiment #{exp_id}")
        self.overview.start_btn.setEnabled(True)
        self.overview.stop_btn.setEnabled(False)
        self.refresh_history()
        return True

    def update_demo(self):
        if not self.recording:
            return
        elapsed = time.monotonic()-self.record_start
        minutes,seconds = divmod(int(elapsed),60)
        self.overview.duration.setText(f"{minutes:02d}:{seconds:02d}")
        if HARDWARE_MODE:
            values, frames, nbytes, sat = self.reader.drain()
            for i,v in values.items():
                self.dish1.charts[i].append(elapsed,v)
            self.overview.status.setText(f"Frames: {frames} | Bytes: {nbytes} | Full-scale codes: {sat}" + (f" | ERROR: {self.reader.error}" if self.reader.error else ""))
            return
        # All eight generated signals are explicitly synthetic, at 10Hz/channel.
        for i,chart in enumerate(self.dish1.charts):
            base = 0.35 + 0.13*np.sin(elapsed*2.0+i*.8)
            impulse = self.rng.uniform(.25,.85) if self.rng.random() < .09 else 0.0
            v = max(0.0,base+self.rng.normal(0,.027)+impulse)
            chart.append(elapsed,v)  # no graphics/NumPy buffer copy here

    def refresh_visible(self):
        # Do not redraw underlying chart widgets while the modal Compare dialog
        # renders their data. Also skip hidden Overview/Dish widgets entirely.
        if self.comparison is not None:
            return
        if self.pages.currentWidget() is self.dish1:
            for chart in self.dish1.charts:
                chart.render()
            if self.dish1.layout_selector.currentIndex() == 1:
                self.dish1.spatial.update()

    def open_comparison(self):
        if not self.tray.selected:
            QMessageBox.information(self,"Compare","Click + Compare on one or more sensors first.")
            return
        self.comparison = ComparisonDialog(self.tray,self.chart_map,self)
        try:
            self.comparison.exec()
        finally:
            self.comparison.deleteLater()  # release plots, scene connections, timers
            self.comparison = None
            self.refresh_visible()

    def refresh_history(self):
        records = self.store.recent()
        self.overview.saved_count.setText(str(self.store.count()).zfill(2))
        table = self.overview.history
        table.setRowCount(len(records))
        for row,(exp_id,started_at,duration,t0) in enumerate(records):
            values = (self.store.display_id(started_at),started_at.replace("T"," "),f"{duration:.1f}s")
            for col,value in enumerate(values):
                item = QTableWidgetItem(value)
                if col == 0:
                    item.setData(Qt.ItemDataRole.UserRole,exp_id)
                table.setItem(row,col,item)

    def selected_history_ids(self):
        table = self.overview.history
        if table.selectionModel() is None:
            return []
        ids=[]
        for row in table.selectionModel().selectedRows():
            item=table.item(row.row(),0)
            if item is not None:
                ids.append(int(item.data(Qt.ItemDataRole.UserRole)))
        return sorted(set(ids))

    def delete_selected(self):
        ids=self.selected_history_ids()
        if not ids:
            QMessageBox.information(self,"Delete","Select one or more experiment rows first (Cmd/Shift).");return
        answer=QMessageBox.warning(self,"Delete selected experiments",
            f"Permanently delete {len(ids)} experiment(s) and all corresponding samples?\nCannot be undone.",
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel)
        if answer==QMessageBox.StandardButton.Yes:
            self.store.delete_experiments(ids)
            self.refresh_history()

    def clear_all_history(self):
        count=self.store.count()
        if not count:
            QMessageBox.information(self,"Clear","No saved experiments.");return
        answer=QMessageBox.warning(self,"Clear ALL local data",
            f"Delete all {count} saved experiments and their samples?\nCurrently recording data is unaffected.\nExported CSVs are unaffected.\nCannot be undone.",
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel)
        if answer==QMessageBox.StandardButton.Yes:
            self.store.delete_all()
            self.refresh_history()

    def view_selected_history(self):
        ids=self.selected_history_ids()
        if not ids:
            QMessageBox.information(self,"History","Select an experiment first.");return
        try:
            viewer = HistoryViewer(self.store,ids[0],self)
            viewer.exec()
            viewer.deleteLater()
        except Exception as e:
            QMessageBox.critical(self,"History error",str(e))

    def export_selected(self):
        ids=self.selected_history_ids()
        if not ids:
            QMessageBox.information(self,"Export","Select one or more experiments first.");return
        downloads=Path.home()/"Downloads"
        downloads.mkdir(parents=True,exist_ok=True)
        try:
            if len(ids)>1:
                name=self.store.export_name(ids[0],suffix=f"_{len(ids)}_experiments.zip")
                path,_=QFileDialog.getSaveFileName(self,"Export multiple experiments",str(downloads/name),"ZIP (*.zip)")
                if not path:return
                with zipfile.ZipFile(path,"w",compression=zipfile.ZIP_DEFLATED) as archive:
                    for exp_id in ids:
                        label=self.store.export_name(exp_id,suffix=".csv")
                        archive.writestr(f"{Path(label).stem}_run{exp_id}.csv","\ufeff"+self.store.wide_csv_text(exp_id))
            else:
                exp_id=ids[0]
                choice=QMessageBox.question(self,"Export sensor data",
                    "Yes: one CSV with one column per sensor.\nNo: ZIP containing one CSV per sensor.",
                    QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No|QMessageBox.StandardButton.Cancel,
                    QMessageBox.StandardButton.Yes)
                if choice==QMessageBox.StandardButton.Cancel:return
                if choice==QMessageBox.StandardButton.Yes:
                    path,_=QFileDialog.getSaveFileName(self,"Export wide CSV",str(downloads/self.store.export_name(exp_id,".csv")),"CSV (*.csv)")
                    if not path:return
                    self.store.export_wide_csv(exp_id,path)
                else:
                    path,_=QFileDialog.getSaveFileName(self,"Export sensor files",str(downloads/self.store.export_name(exp_id,"_sensors.zip")),"ZIP (*.zip)")
                    if not path:return
                    self.store.export_per_sensor_zip(exp_id,path)
            QMessageBox.information(self,"Export complete",f"Saved to:\n{path}")
        except Exception as error:
            QMessageBox.critical(self,"Export failed",str(error))

    def closeEvent(self,event):
        if self.recording:
            answer=QMessageBox.question(self,"Recording active","Save the recording before quitting?",
                QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No|QMessageBox.StandardButton.Cancel)
            if answer==QMessageBox.StandardButton.Cancel:
                event.ignore();return
            if answer==QMessageBox.StandardButton.Yes and not self.stop_recording():
                event.ignore();return
        if self.reader:
            self.reader.close()
            self.reader = None
        self.sim_timer.stop()
        self.draw_timer.stop()
        self.store.close()
        super().closeEvent(event)
