"""Headless verification of newest-point following and changing Y limits."""
import unittest
import numpy as np
from data.viewport import live_view_bounds, bounds_from_limits

class TestViewport(unittest.TestCase):
    def test_newest_point_stays_centred(self):
        x=np.arange(0, 51, 0.1)
        y=np.full_like(x, 0.5)
        xa,xb,ya,yb = live_view_bounds(x,y,30.0)
        self.assertAlmostEqual((xa+xb)/2, x[-1])
        self.assertAlmostEqual(xb-xa,30.0)
        self.assertTrue(ya<0.5<yb)

    def test_y_follows_visible_and_ignores_old_spike(self):
        x=np.arange(0,101,0.1)
        y=np.full_like(x,.4)
        y[50] = 200.0  # spike at 5s is outside the last 15s window
        v=live_view_bounds(x,y,30.0)
        self.assertLess(v[3], 5.0)
        y[-1]=1.2
        u=live_view_bounds(x,y,30.0)
        self.assertGreater(u[3],v[3])

    def test_zoom_is_centred(self):
        a=bounds_from_limits(100, 0.1,1.4, 10.0)
        b=bounds_from_limits(100, 0.1,1.4, 4.0)
        self.assertAlmostEqual((a[0]+a[1])/2,100)
        self.assertAlmostEqual((b[0]+b[1])/2,100)
        self.assertAlmostEqual(b[1]-b[0],4.0)

if __name__ == '__main__':unittest.main()
