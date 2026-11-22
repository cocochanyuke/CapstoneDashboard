import sys
import pyqtgraph as pg
from PySide6.QtWidgets import QApplication
from ui.main_window import MainWindow

def main():
    app = QApplication(sys.argv)
    pg.setConfigOptions(antialias=False)  # avoids 8-chart/high-DPI GPU overhead
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
