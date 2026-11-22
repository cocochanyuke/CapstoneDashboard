# MideaMonitor DR3 v0.8.2 — Full modular project

A Python / PySide6 desktop **demonstration** of the DR3 dishwasher sensor monitoring concept. The software currently generates **synthetic signals at 10 Hz per channel**. It is **not yet connected to STM32 hardware** and does **not** establish real measured force or 8 kS/s/channel performance.

The team DR3 presentation describes a single 8-inch circular test dish with eight planned sensor positions and an ADS8688/STM32 data path. Only one actual physical sensor was connected in the bench preview; displayed channel numbers and 2D sensor numbering remain illustrative pending hardware mapping.

## Run on macOS

Unzip the complete archive. In VS Code, open the directory containing this `main.py` and `ui/` folder. Activate your already-working Python 3.14 virtual environment and run:

```bash
python -m pip install -r requirements.txt
python main.py
```

If your existing virtual environment is in the parent `MideaMonitor` folder:

```bash
source ../.venv/bin/activate
python main.py
```

## Controls

- **Overall:** start/stop and save demo experiments; view, export, delete records in the existing local SQLite database.
- **Dish 01:** eight charts in 2-column grid, or vertical charts alongside the 2D dish map. All eight plots share the **bottom Timeline**. Drag it to inspect past readings; the charts pause but data collection continues. Use **Pause charts**, **Resume charts** or **Jump to Live**. Normal cards do *not* zoom with the scroll wheel; wheel scrolls the page.
- **Expand:** one-sensor view with its own Timeline, Pause/Resume, and mouse wheel to zoom X/Y/Both.
- **Compare:** select up to four channels via **+ Compare**, then Open Compare. The separate workspace still supports its Timeline, wheel zoom, Pause/Resume and Edit. Editing freezes the snapshot; it does not halt acquisition.
- **Line styles:** S1–S4 solid, S5–S8 **spaced custom dashes**; colors distinguish channels.
- **History:** prior recordings, chart inspection, CSV and per-sensor ZIP export.

Sample files are stored in `~/MideaMonitorData/experiments.sqlite3`, unchanged from previous versions. Back up that database before trying a new release. Saving and exporting uses demo values until hardware connection and calibration are added.

## QA

```bash
python -m unittest discover -s tests -v
python -m compileall -q .
```

The 11 headless tests and syntax checks pass. Qt GUI interactions require testing on a machine with PySide6 installed (macOS trackpad behavior not tested in the packaging environment).
