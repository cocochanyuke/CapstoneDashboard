import unittest
import numpy as np
from data.window import envelope, time_window, extrema_for_window

class TestWindow(unittest.TestCase):
    def test_envelope_keeps_peak_and_endpoints(self):
        x=np.linspace(0, 300, 30001)
        y=np.full(len(x),.4)
        y[14919]=123.0
        ax,ay=envelope(x,y,1200)
        self.assertLessEqual(len(ax),1200)
        self.assertEqual(ax[0],x[0])
        self.assertEqual(ax[-1],x[-1])
        self.assertIn(123.0,ay)

    def test_slice_and_edges(self):
        x=list(np.arange(0,100.01,.01))
        y=list(np.arange(len(x)))
        a,b=time_window(x,y,25,4,1200)
        self.assertGreaterEqual(a[0],23.0)
        self.assertLessEqual(a[-1],27.0)
        self.assertEqual(len(a),len(b))
        self.assertEqual(len(time_window(x,y,-10,4)[0]),0)

    def test_paused_cutoff(self):
        x=list(np.arange(0, 30.01, .01))
        y=list(np.arange(len(x)))
        shown,_ = time_window(x,y,22,20,max_time=19.5)
        self.assertLessEqual(shown[-1],19.5)
        self.assertTrue(len(shown)>0)

    def test_extrema(self):
        self.assertEqual(extrema_for_window([]),(0.0,1.0))
        lo,hi=extrema_for_window([(None,[-1,8]),(None,[3,4])])
        self.assertEqual((lo,hi),(-1.0,8.0))

if __name__=='__main__':unittest.main()
