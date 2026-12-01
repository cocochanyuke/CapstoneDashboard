"""DR3 design constants. Positions match the radial eight-patch layout in slide 2.

The physical channel-to-patch numbering is provisional until wiring continuity
is verified; these are UI labels, not asserted measured channel mappings.
"""
APP_VERSION = "0.8.1 DR3"
DISH_COUNT = 1
SENSORS_PER_DISH = 8
DISH_DIAMETER_IN = 8
# Eight intentionally separated hues, with additional line-style encoding
# (S1-S4 solid, S5-S8 dashed) so an overlay is readable without relying on hue alone.
COLORS = [
    "#2063C4",  # S1: vivid blue
    "#DC7300",  # S2: orange
    "#7B42B3",  # S3: violet
    "#008A71",  # S4: teal green
    "#C73941",  # S5: red
    "#9B7500",  # S6: ochre
    "#34414F",  # S7: graphite (replaces olive green)
    "#B52B87",  # S8: magenta (replaces steel blue)
]
HISTORY_COMPARE_COLORS = ("#1565C0", "#D94841")
# Ring layout clockwise from the upper patch. Patch numbering is provisional.
SENSOR_POSITIONS = [
    (0.0, -0.55), (0.39, -0.39), (0.55, 0.0), (0.39, 0.39),
    (0.0, 0.55), (-0.39, 0.39), (-0.55, 0.0), (-0.39, -0.39),
]
# UI refresh rates are intentionally much lower than hardware ADC sample rates.
DEMO_TICK_MS = 100  # 10 Hz per synthetic sensor; NOT the hardware's 8 kS/s.
CHART_FPS_MS = 150
COMPARE_REFRESH_MS = 200
MAX_PLOT_POINTS = 1200
DISPLAY_WINDOW_SEC = 30.0

import os
HARDWARE_MODE = os.environ.get("MIDEA_HARDWARE", "1") == "1"
SERIAL_PORT = os.environ.get("MIDEA_PORT", "/dev/cu.usbserial-2130")
OUTPUT_UNIT = "ADC counts" if HARDWARE_MODE else "a.u."
