# v0.8.1 — Plot colors and stroke readability

- S1–S8 are now blue, orange, violet, teal, red, ochre, graphite, and magenta; the overlapping greens have been removed.
- S1–S4 use solid curves, S5–S8 dashed curves (the existing Dish 02 dashed convention remains supported).
- Live chart strokes: **2.7 px**; expanded and comparison charts: **3.0 px**; history chart strokes increased accordingly.
- No acquisition, timeline, Compare Pause/Resume, SQLite, or CSV behavior has been changed.

The new palette is centralized in `config.py`; the line-style rule lives in `visualization/plot.py`.
