import csv
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from forecast_files import open_forecast, outing_rows, save_forecast
from sample_forecast import demo_forecast


class ForecastFilesTests(unittest.TestCase):
    def test_saves_original_json_and_one_csv_row_per_hour(self):
        forecast = demo_forecast()
        forecast["raw_response"]["hourly"]["temperature_2m"][0] = None
        forecast["rows"][0]["temperature_c"] = None
        with tempfile.TemporaryDirectory() as folder:
            json_path, csv_path = save_forecast(forecast, folder)
            self.assertEqual(json_path.stem, csv_path.stem)
            stored = json.loads(json_path.read_text())
            self.assertEqual(stored["raw_response"], forecast["raw_response"])
            self.assertEqual(stored["units"]["temperature_c"], "degrees Celsius")
            self.assertEqual(open_forecast(json_path)["rows"], forecast["rows"])
            with csv_path.open(newline="") as file:
                csv_rows = list(csv.DictReader(file))
            self.assertEqual(len(csv_rows), 11)
            self.assertEqual(csv_rows[0]["temperature_c"], "")
            self.assertEqual(csv_rows[0]["city"], "San Jose")
            self.assertEqual(csv_rows[0]["time"], "2026-12-01T08:00")
            other_json, _ = save_forecast(forecast, folder)
            self.assertNotEqual(other_json, json_path)

    def test_rejects_unrelated_json(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "invalid.json"
            path.write_text("{}")
            with self.assertRaisesRegex(ValueError, "not a valid"):
                open_forecast(path)

    def test_hour_selection_includes_both_endpoints(self):
        rows = outing_rows(demo_forecast(), date(2026, 12, 1), 10, 16)
        self.assertEqual(len(rows), 7)
        self.assertTrue(rows[0]["time"].endswith("10:00"))
        self.assertTrue(rows[-1]["time"].endswith("16:00"))

    def test_rejects_reversed_and_uncovered_hours(self):
        forecast = demo_forecast()
        with self.assertRaisesRegex(ValueError, "after start"):
            outing_rows(forecast, date(2026, 12, 1), 16, 10)
        with self.assertRaisesRegex(ValueError, "cover"):
            outing_rows(forecast, date(2026, 12, 1), 7, 10)
