import csv
import json
import unittest
from pathlib import Path

from monitor import evaluate

HERE = Path(__file__).resolve().parent


class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.schedule = json.loads((HERE / "schedule.json").read_text(encoding="utf-8-sig"))
        with (HERE / "checkins.csv").open(encoding="utf-8-sig", newline="") as file:
            self.rows = list(csv.DictReader(file))
        self.report = {row["camera"]: row for row in evaluate(self.schedule, self.rows)}

    def test_offline_requires_a_report(self):
        self.assertEqual(len(self.report["Hall"]["offline"]), 2)
        self.assertEqual(len(self.report["Storage"]["offline"]), 0)

    def test_missing_checkins_reduce_coverage(self):
        storage = self.report["Storage"]
        self.assertEqual(len(storage["missing"]), 2)
        self.assertAlmostEqual(storage["coverage"], 4 / 6)
        self.assertEqual(storage["online_share"], 1.0)

    def test_zero_reports_does_not_imply_zero_uptime(self):
        entry = self.report["Entry"]
        self.assertEqual(len(entry["missing"]), 6)
        self.assertEqual(entry["coverage"], 0)
        self.assertIsNone(entry["online_share"])

    def test_duplicate_sample_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            evaluate(self.schedule, self.rows + [self.rows[0]])

    def test_window_end_is_exclusive(self):
        row = {**self.rows[0], "timestamp": self.schedule["end"]}
        with self.assertRaisesRegex(ValueError, "Unexpected camera or time"):
            evaluate(self.schedule, self.rows + [row])


if __name__ == "__main__":
    unittest.main()
