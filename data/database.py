from config import HARDWARE_MODE
import sqlite3
import csv
import io
import zipfile
from datetime import datetime
from pathlib import Path
import numpy as np

class ExperimentStore:
    """SQLite storage in user's home folder; demo records survive restarts."""
    def __init__(self):
        path = Path.home() / "MideaMonitorData"
        path.mkdir(parents=True, exist_ok=True)
        self.database_path = path / ("hardware_adc.sqlite3" if HARDWARE_MODE else "experiments.sqlite3")
        self.db = sqlite3.connect(self.database_path)
        self.db.execute("CREATE TABLE IF NOT EXISTS experiments (id INTEGER PRIMARY KEY AUTOINCREMENT, started_at TEXT NOT NULL, duration REAL NOT NULL, t0 REAL)")
        self.db.execute("CREATE TABLE IF NOT EXISTS samples (experiment_id INTEGER NOT NULL, chart_id TEXT NOT NULL, t REAL NOT NULL, value REAL NOT NULL)")
        self.db.execute("CREATE INDEX IF NOT EXISTS samples_by_experiment ON samples(experiment_id)")
        self.db.commit()

    def save(self, started_at, duration, t0, chart_map):
        with self.db:
            cur = self.db.execute("INSERT INTO experiments(started_at,duration,t0) VALUES(?,?,?)", (started_at, duration, t0))
            exp_id = cur.lastrowid
            rows = ((exp_id, cid, float(t), float(v)) for cid,chart in chart_map.items() for t,v in zip(chart.full_x, chart.full_y))
            self.db.executemany("INSERT INTO samples(experiment_id,chart_id,t,value) VALUES(?,?,?,?)", rows)
        return exp_id

    def recent(self):
        return self.db.execute("SELECT id,started_at,duration,t0 FROM experiments ORDER BY id DESC LIMIT 50").fetchall()

    def count(self):
        return self.db.execute("SELECT COUNT(*) FROM experiments").fetchone()[0]

    def delete_experiments(self, ids):
        """Atomically delete selected experiment headers and their samples."""
        unique_ids = sorted({int(i) for i in ids})
        if not unique_ids:
            return 0
        placeholders = ",".join("?" for _ in unique_ids)
        with self.db:
            found = self.db.execute(
                f"SELECT COUNT(*) FROM experiments WHERE id IN ({placeholders})", unique_ids
            ).fetchone()[0]
            self.db.execute(
                f"DELETE FROM samples WHERE experiment_id IN ({placeholders})", unique_ids
            )
            self.db.execute(
                f"DELETE FROM experiments WHERE id IN ({placeholders})", unique_ids
            )
        return found

    def delete_all(self):
        """Clear stored experiment data, keeping database schema and future ID continuity."""
        with self.db:
            count = self.db.execute("SELECT COUNT(*) FROM experiments").fetchone()[0]
            self.db.execute("DELETE FROM samples")
            self.db.execute("DELETE FROM experiments")
        return count

    def export_csv(self, exp_id, filepath):
        """Legacy long-format export (one row per sensor observation)."""
        rows = self.db.execute(
            "SELECT chart_id,t,value FROM samples WHERE experiment_id=? ORDER BY t,chart_id", (exp_id,)
        )
        with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["sensor_id", "elapsed_time_s", "mean_adc_counts" if HARDWARE_MODE else "raw_output_au"])
            writer.writerows(rows)

    @staticmethod
    def display_id(started_at):
        """Readable experiment name, without changing the database primary key."""
        return datetime.fromisoformat(started_at).strftime("%y/%m/%d_%H:%M:%S")

    def export_name(self, exp_id, suffix=".csv"):
        # macOS file names cannot contain '/', so display IDs and filenames differ.
        _, started_at, _, _ = self.experiment(exp_id)
        return datetime.fromisoformat(started_at).strftime("%y-%m-%d_%H-%M-%S") + suffix

    def wide_csv_text(self, exp_id):
        """Export one time axis + one column per sensor. Samples align by exact timestamp."""
        import re
        groups = self.load_samples(exp_id)
        sensors = sorted(groups, key=lambda k: tuple(int(n) for n in re.findall(r"\d+", k)))
        if not sensors:
            raise ValueError(f"Experiment {exp_id} has no sensor samples")
        readings = {
            sensor: {float(t): float(v) for t, v in zip(*groups[sensor])}
            for sensor in sensors
        }
        times = sorted({t for sensor_rows in readings.values() for t in sensor_rows})
        result = io.StringIO(newline="")
        writer = csv.writer(result)
        writer.writerow(["time_s"] + sensors)
        for t in times:
            writer.writerow([f"{t:.3f}"] + [readings[sensor].get(t, "") for sensor in sensors])
        return result.getvalue()

    def export_wide_csv(self, exp_id, filepath):
        with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
            f.write(self.wide_csv_text(exp_id))

    def export_per_sensor_zip(self, exp_id, zip_path):
        """One simple (time_s, reading) CSV per sensor plus a short information file."""
        groups = self.load_samples(exp_id)
        if not groups:
            raise ValueError("No sensor samples to export.")
        _, started_at, duration, _ = self.experiment(exp_id)
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(
                "README.txt",
                f"Experiment: {exp_id}\nRecorded at: {started_at}\n"
                f"Duration (seconds): {duration:.2f}\n" +
                ("Data source: hardware ADC means (not calibrated pressure).\n" if HARDWARE_MODE else "Data source: simulated sensor readings (not calibrated pressure).\n") +
                "time_s = seconds since Start Recording.\n" +
                ("reading = mean ADC counts; full serial bytes stored separately.\n" if HARDWARE_MODE else "reading = raw simulated sensor output (arbitrary units).\n")
            )
            for sensor, (times, values) in sorted(groups.items()):
                text = io.StringIO()
                writer = csv.writer(text)
                writer.writerow(["time_s", "reading"])
                writer.writerows((float(t), float(v)) for t, v in zip(times, values))
                archive.writestr(f"{sensor}.csv", "\ufeff" + text.getvalue())

    def experiment(self, exp_id):
        row = self.db.execute(
            "SELECT id,started_at,duration,t0 FROM experiments WHERE id=?", (exp_id,)
        ).fetchone()
        if row is None:
            raise ValueError(f"Experiment #{exp_id} was not found")
        return row

    def load_samples(self, exp_id):
        rows = self.db.execute(
            "SELECT chart_id,t,value FROM samples WHERE experiment_id=? ORDER BY chart_id,t", (exp_id,)
        )
        groups = {}
        for cid, t, value in rows:
            bucket = groups.setdefault(cid, [[], []])
            bucket[0].append(float(t))
            bucket[1].append(float(value))
        return {cid: (np.asarray(x), np.asarray(y)) for cid, (x, y) in groups.items()}

    def set_t0(self, exp_id, t0):
        with self.db:
            self.db.execute("UPDATE experiments SET t0=? WHERE id=?", (t0, exp_id))

    def close(self):
        self.db.close()
