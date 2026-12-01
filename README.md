# MideaMonitor DR3 v0.8.1.1 — complete modular Python app

A desktop demonstration of the team's DR3 monitoring concept: **one 8-inch test dish, eight planned sensor positions**, real-time simulated curves, a position map, local experiment history and CSV exports. **Only one physical sensor was connected in the team's recorded bench preview.** This ZIP contains a demo, not a connected hardware logger.

## Run on macOS

Unzip the project into a new folder, next to your previous version. From inside the new `MideaMonitor_DR3_v080` directory, where `main.py` is visible:

```bash
# Use the existing virtual environment if it is one level above this folder:
source ../.venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

If the virtual environment is located elsewhere, activate its actual path first. You can check your location with `pwd` and `ls main.py ui/comparison.py`.

## How to use

1. **Overall → Start Demo Recording**. The data are synthetic, at 10 samples/s/channel, not RP sensor force readings.
2. **Dish 01** shows eight channels or a chart + circular 2D map. The small chart cards use vertical page scrolling rather than mouse-wheel zoom.
3. Choose `⛶ Expand`. The **time slider** tracks the latest sample automatically. Drag it left to pause that view and inspect earlier data; the main recording continues. Use the wheel (X, Y or Both mode), X+/X−, Y+/Y− and Reset for zoom. Use **Jump to Live** or **Resume / Jump to Live** to see the newest data again.
4. Add 1–4 sensors using each card's **+ Compare**, then **Open Compare**. In **Overlay** or **Side-by-side**, the time slider is shared across the chosen channels. **Pause view** freezes the Compare display without stopping the experiment; dragging the slider also pauses. Wheel zoom in any panel controls the shared scale. **Resume** jumps to live data. **Edit** is separate and freezes its current frame while you remove or clear selected charts.
5. **Stop & Save** writes an experiment to `~/MideaMonitorData/experiments.sqlite3`. In Overall, select a saved row and **View** to see the history, time slider, sensor panels and expand controls. **Export Selected** defaults to `~/Downloads` (per-sensor CSV ZIP or one CSV with separate sensor columns).

## Changed from v0.7

| Area | v0.8.1 |
|---|---|
| Normal sensor cards | 2.3 px curves; wheel scrolls page |
| Expanded sensor | 2.6 px, time slider, axis-anchored wheel zoom, Pause/Resume |
| Compare | 2.6 px, shared slider, axis zoom, Pause/Resume and independent Edit |
| Historical recordings | Shared time scrubber + expanded/2-run timeline navigation |
| Data rendering | Fetch and draw only the visible time window, preserving local peaks |

## Quality checks

```bash
python -m unittest discover -s tests -v
python -m compileall -q .
```

Tests cover geometry, bounded plotting, follow-axis calculation, time-window selection/decimation, paused timestamp limits, the legacy SQLite schema, delete operations and CSV/ZIP export. GUI click/trackpad behavior needs a macOS Qt runtime verification.

## DR3 alignment

- DR3 slide 2: 8-inch dish, eight sensing patches, provisional numbering.
- Slide 5: ADS8688, STM32F103, USB serial; design goal 8,000 samples/s per input.
- Slide 7: only one real sensor connected during preview; AIN0 logged 3,328 missing samples.
- The user's live demo is **not** a measured force-in-Newton plot. Bench reports sensor voltage; conversion to force awaits calibration.
- Recording-start time alone is not proof that two experimental wash phases are aligned.

## Code layout

```text
main.py                     Entry point
config.py                   Design constants and colors
ui/main_window.py           Overall, recording and history actions
ui/overview.py              Overview panel
ui/dish_detail.py           Eight-channel chart and 2D layouts
ui/comparison.py            Shared timeline, Pause, Edit and Overlay
ui/history.py               Saved data, time navigation and history comparison
ui/styles.py                Qt styles
visualization/sensor_chart.py     Individual chart and expanded view
visualization/plot.py             Axis-anchored zoom and plot helpers
visualization/timeline.py         Reusable time slider
visualization/spatial_map.py      Eight-point circular dish
data/window.py               Windowed extraction and peak-preserving display
 data/series.py             Demo data buffers
 data/viewport.py           Viewport math
 data/database.py           SQLite and CSV export
hardware/README.md          Pending real serial integration
 tests/                     Headless tests
```


### v0.8.1 plot styling
S1–S4 solid; S5–S8 dashed. The eight colors are defined in `config.py`, with 2.7 px live and 3.0 px expanded/Compare strokes.
