"""Time-window extraction and loss-aware min/max decimation for display only.

Never use plotted/downsampled values as a substitute for raw experiment logging.
Inputs are expected to have ascending timestamps, as emitted by the demo.
"""
from bisect import bisect_left, bisect_right
import numpy as np


def envelope(x, y, limit=1200):
    """Keep important extrema rather than dropping every Nth sample."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if len(x) != len(y):
        raise ValueError('Time and value arrays have different lengths')
    n = len(x)
    if n <= limit:
        return x, y
    if limit < 4:
        raise ValueError('limit must be >= 4')
    # Always include endpoints; select min/max from equally sized bins.
    segments = max(1, (limit - 2) // 2)
    edges = np.linspace(1, n - 1, segments + 1, dtype=int)
    chosen = [0]
    for a, b in zip(edges[:-1], edges[1:]):
        if b <= a:
            continue
        ys = y[a:b]
        lo = a + int(np.argmin(ys))
        hi = a + int(np.argmax(ys))
        chosen.extend((lo, hi))
    chosen.append(n - 1)
    ix = np.unique(np.asarray(chosen, dtype=int))
    return x[ix], y[ix]


def time_window(times, values, center, duration, limit=1200, max_time=None):
    """Retrieve the visible viewport (using index search before array conversion)."""
    if len(times) == 0:
        return np.empty(0), np.empty(0)
    half = max(0.001, float(duration) * 0.5)
    left = bisect_left(times, float(center) - half)
    end_time = float(center) + half
    if max_time is not None:
        end_time = min(end_time, float(max_time))
    right = bisect_right(times, end_time)
    if right <= left:
        return np.empty(0), np.empty(0)
    return envelope(times[left:right], values[left:right], limit=limit)


def extrema_for_window(sources):
    """Return finite Y limits for a collection of (x,y) pairs."""
    lo, hi = float('inf'), float('-inf')
    for _x, y in sources:
        if y is None or len(y) == 0:
            continue
        a = np.asarray(y, dtype=float)
        finite = a[np.isfinite(a)]
        if len(finite):
            lo = min(lo, float(finite.min()))
            hi = max(hi, float(finite.max()))
    if not np.isfinite(lo):
        return 0.0, 1.0
    return lo, hi
