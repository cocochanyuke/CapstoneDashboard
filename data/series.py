"""Bounded live plotting buffer, separate from original demo recording samples.

GUI curves read <=1200 points per refresh. Real 8k/s device acquisition must
write raw packets to disk on a separate path; this demo's full arrays are not
suitable as a multi-hour high-rate hardware logger.
"""
from collections import deque
from dataclasses import dataclass, field
import numpy as np
from config import MAX_PLOT_POINTS


@dataclass
class SensorSeries:
    # 10 Hz demo for arbitrarily long on-screen use; recent 40k is bounded.
    recent_t: deque = field(default_factory=lambda: deque(maxlen=40000))
    recent_v: deque = field(default_factory=lambda: deque(maxlen=40000))
    full_x: list = field(default_factory=list)
    full_y: list = field(default_factory=list)
    revision: int = 0
    total: int = 0
    total_sum: float = 0.0
    maximum: float = float("-inf")
    _cached_revision: int = -1
    _cached_arrays: tuple = field(default_factory=lambda: (np.empty(0), np.empty(0)))

    def append(self, t, value):
        t, value = float(t), float(value)
        self.recent_t.append(t)
        self.recent_v.append(value)
        self.full_x.append(t)  # demo only; for high-rate hardware use streaming storage.
        self.full_y.append(value)
        self.total += 1
        self.total_sum += value
        self.maximum = max(self.maximum, value)
        self.revision += 1

    def clear(self):
        self.recent_t.clear()
        self.recent_v.clear()
        self.full_x.clear()
        self.full_y.clear()
        self.revision += 1
        self.total = 0
        self.total_sum = 0.0
        self.maximum = float("-inf")
        self._cached_revision = -1
        self._cached_arrays = (np.empty(0), np.empty(0))

    def plot_arrays(self):
        if self._cached_revision == self.revision:
            return self._cached_arrays
        x = np.fromiter(self.recent_t, dtype=np.float64, count=len(self.recent_t))
        y = np.fromiter(self.recent_v, dtype=np.float64, count=len(self.recent_v))
        if len(x) > MAX_PLOT_POINTS:
            # Vectorized min/max envelope: preserves spikes with no per-bin Python loop.
            n = len(x)
            bin_size = max(1, int(np.ceil(n / (MAX_PLOT_POINTS // 2))))
            full_bins = n // bin_size
            trimmed = y[:full_bins * bin_size].reshape(full_bins, bin_size)
            offsets = np.arange(full_bins, dtype=int) * bin_size
            lo = offsets + np.argmin(trimmed, axis=1)
            hi = offsets + np.argmax(trimmed, axis=1)
            tail = np.arange(full_bins * bin_size, n, dtype=int)
            indices = np.unique(np.concatenate((lo, hi, tail, [n-1])))
            if len(indices) > MAX_PLOT_POINTS:
                indices = indices[-MAX_PLOT_POINTS:]
            x, y = x[indices], y[indices]
        self._cached_arrays = (x, y)
        self._cached_revision = self.revision
        return self._cached_arrays

    @property
    def mean(self):
        return self.total_sum / self.total if self.total else float("nan")
