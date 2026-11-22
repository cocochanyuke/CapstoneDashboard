"""Headless tests; run with: python -m unittest discover -s tests -v"""
import csv
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import zipfile
import numpy as np
from config import SENSOR_POSITIONS, SENSORS_PER_DISH, DISH_DIAMETER_IN, COLORS
from data.series import SensorSeries
from data.database import ExperimentStore


class TestDR3Config(unittest.TestCase):
    def test_eight_positions(self):
        self.assertEqual(SENSORS_PER_DISH, 8)
        self.assertEqual(DISH_DIAMETER_IN, 8)
        self.assertEqual(len(SENSOR_POSITIONS), 8)
        self.assertEqual(len(COLORS), 8)
        self.assertEqual(len(set(COLORS)), 8)


class TestBuffers(unittest.TestCase):
    def test_plot_is_bounded_and_preserves_peak(self):
        series = SensorSeries()
        for i in range(24000):
            series.append(i / 1000, 50.0 if i == 11700 else .4)
        x,y = series.plot_arrays()
        self.assertLessEqual(len(x), 1200)
        self.assertEqual(len(x), len(y))
        self.assertAlmostEqual(float(np.max(y)), 50.0)
        self.assertTrue(np.all(np.diff(x) >= 0))
        self.assertEqual(len(series.full_y), 24000)
        self.assertAlmostEqual(series.maximum, 50.0)
        self.assertEqual(id(series.plot_arrays()[0]), id(x))  # revision cache
        series.clear()
        self.assertEqual(series.total, 0)
        self.assertEqual(len(series.plot_arrays()[0]), 0)


class TestStorage(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.home = Path(self.temp.name)
        self.patcher = patch.object(Path, "home", return_value=self.home)
        self.patcher.start()
        self.store = ExperimentStore()

    def tearDown(self):
        self.store.close()
        self.patcher.stop()
        self.temp.cleanup()

    def make_run(self, timestamp="2026-11-22T22:00:00"):
        fake = {}
        for i in range(1,9):
            fake[f"D1-S{i}"] = SimpleNamespace(full_x=[0.0,.1,.2],full_y=[i*.1,i*.2,i*.3])
        return self.store.save(timestamp,.3,None,fake)

    def test_wide_csv_and_individual_zip(self):
        exp_id = self.make_run()
        rows = list(csv.reader(io.StringIO(self.store.wide_csv_text(exp_id))))
        self.assertEqual(rows[0], ["time_s"] + [f"D1-S{i}" for i in range(1,9)])
        self.assertEqual(len(rows), 4)
        self.assertEqual(len(self.store.load_samples(exp_id)),8)
        filepath = self.home / "one.zip"
        self.store.export_per_sensor_zip(exp_id,filepath)
        with zipfile.ZipFile(filepath) as z:
            names = z.namelist()
            self.assertIn("README.txt", names)
            for i in range(1,9):
                self.assertIn(f"D1-S{i}.csv", names)
        self.assertTrue(self.store.export_name(exp_id).startswith("26-11-22_22-00-00"))

    def test_prior_schema_unchanged_and_deletions(self):
        id1 = self.make_run()
        id2 = self.make_run("2026-11-22T22:02:00")
        self.assertEqual(self.store.count(),2)
        self.assertEqual(self.store.delete_experiments([id1]),1)
        self.assertEqual(self.store.count(),1)
        self.assertEqual(self.store.delete_all(),1)
        self.assertEqual(self.store.count(),0)
        self.assertEqual(self.store.db.execute("select count(*) from samples").fetchone()[0],0)


if __name__ == "__main__":
    unittest.main()
