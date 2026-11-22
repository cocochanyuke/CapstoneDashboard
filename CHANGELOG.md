# v0.8.2 · Dish timeline and clearer dashed sensor channels

Based on the supplied v0.8.1 DR3 project; all source files included.

## Changes

- **S5–S8:** explicit custom dashed QPen (`[2.0, 5.0]` in pen-width units, flat caps). This provides larger blank gaps and avoids macOS treating default Qt dashes as nearly solid. S1–S4 remain solid; colors remain unchanged.
- **Eight Charts / Charts + 2D Dish:** shared timeline slider directly below the charts. It updates while live, can be dragged to an earlier moment, and works in both layouts.
- **Pause charts / Resume charts / Jump to Live:** pause and scrubbing affect only the Dish-page chart display. The simulated sensor models continue collecting and the experiment can still be saved. Resume jumps to the newest sample.
- **Y-axis visibility:** reserve a fixed left-axis gutter, bottom-axis height and plot margins so tick labels are not clipped by two-column and scroll-area layout.
- No database or CSV schema migration, no hardware/serial changes, no changes to Compare's existing timeline.

## Validation

- `python -m unittest discover -s tests -v`: 11 tests passed.
- `python -m compileall -q .`: passed.
- This environment does not have PySide6/PyQtGraph and cannot reach a package index, so macOS Qt GUI smoke-testing is **not** claimed.

## Suggested checks on your Mac

1. Start Demo Recording → Dish 01 → Eight Charts: Y-axis ticks should be fully visible and all 8 signals move.
2. Drag bottom timeline to an earlier second: charts freeze in that window but Recording Duration still increases.
3. Click Jump to Live: charts immediately return to latest data.
4. Switch to Charts + 2D Dish: same timeline remains; the 2D map continues showing incoming values.
5. S5–S8 should display obvious short-line/long-gap dashes, including in Compare and History.
