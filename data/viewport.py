"""Pure, testable live-view calculations. Does not modify recorded samples."""
import numpy as np


def live_view_bounds(x, y, window_s, vertical_zoom=1.0):
    """Return (x_min,x_max,y_min,y_max) centred at newest measured timestamp.

    The right half is deliberately empty until future samples arrive. Y is
    calculated from samples in the left visible half, not all previous peaks.
    """
    if len(x) == 0 or len(y) == 0:
        return None
    latest = float(x[-1])
    half = max(0.01, float(window_s)/2)
    mask = (x >= latest-half) & (x <= latest) & np.isfinite(y)
    visible = y[mask] if np.any(mask) else y[-1:]
    lo, hi = float(np.min(visible)), float(np.max(visible))
    return bounds_from_limits(latest, lo, hi, window_s, vertical_zoom)


def bounds_from_limits(latest, low, high, window_s, vertical_zoom=1.0):
    """Same centring for overlay comparisons, using aggregated visible limits."""
    half = max(0.01, float(window_s)/2)
    width = max(.10, float(high)-float(low))
    pad = max(.06, width*.14)
    mid = (float(low)+float(high))/2
    half_y = max(.08, (width+2*pad)*float(vertical_zoom)/2)
    return float(latest)-half, float(latest)+half, mid-half_y, mid+half_y
