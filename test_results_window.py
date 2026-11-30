import math
import os
import tempfile
import time
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from forecast_files import outing_rows
from results_window import clothing_recommendation, format_temperature, outing_summary, show_results
from sample_forecast import demo_forecast


class ResultsTests(unittest.TestCase):
    def setUp(self):
        self.forecast = demo_forecast()
        self.rows = outing_rows(self.forecast, date(2026, 12, 1), 10, 16)

    def test_sample_summary(self):
        result = outing_summary(self.rows)
        self.assertEqual(result["lowest"], 11)
        self.assertAlmostEqual(result["average"], 99 / 7)
        self.assertEqual(result["change"], 2)
        self.assertEqual(result["wind"], 22)
        self.assertEqual(result["rain"], 60)

    def test_layer_cutoffs_and_cold_tolerance(self):
        self.assertEqual(clothing_recommendation(9.9, "Average"), "Bring a warmer jacket")
        self.assertEqual(clothing_recommendation(10, "Average"), "Bring a hoodie")
        self.assertEqual(clothing_recommendation(18, "Average"), "No extra layer may be needed")
        self.assertEqual(clothing_recommendation(11, "Gets cold easily"), "Bring a warmer jacket")
        self.assertEqual(clothing_recommendation(16, "Usually warm"), "No extra layer may be needed")

    def test_fahrenheit_absolute_values_and_differences(self):
        self.assertEqual(format_temperature(11, "°F"), "51.8 °F")
        self.assertEqual(format_temperature(2, "°F", change=True), "3.6 °F")

    def test_all_weather_values_missing(self):
        for row in self.rows:
            for field in ("temperature_c", "feels_like_c", "precipitation_probability", "wind_speed_kmh"):
                row[field] = None
        result = outing_summary(self.rows)
        self.assertTrue(all(math.isnan(value) for value in result.values()))
        self.assertEqual(format_temperature(result["change"], "°F", True), "Unavailable")


@unittest.skipUnless(os.environ.get("HOODIE_TEST_GUI") == "1", "requires Tk and a desktop display")
class ResultsGuiTests(unittest.TestCase):
    def setUp(self):
        import tkinter as tk
        from app import ForecastApp

        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.planner = ForecastApp(self.root, show_results)
        self.planner.sample_button.invoke()

    @staticmethod
    def widgets(parent):
        for widget in parent.winfo_children():
            yield widget
            yield from ResultsGuiTests.widgets(widget)

    def results(self):
        from tkinter import Toplevel

        self.planner.results_button.invoke()
        return next(widget for widget in self.root.winfo_children() if isinstance(widget, Toplevel))

    def test_planner_opens_results_can_toggle_and_export_the_graph(self):
        from tkinter import ttk

        self.planner.unit.set("°F")
        result = self.results()
        labels = [widget["text"] for widget in self.widgets(result) if isinstance(widget, ttk.Label)]
        self.assertIn("Bring a hoodie", labels)
        self.assertIn("Lowest feels-like: 51.8 °F", labels)
        self.assertIn("Highest hourly precipitation probability: 60%", labels)
        self.assertIn("Offline sample: practice data, not a live forecast.", labels)

        buttons = {widget["text"]: widget for widget in self.widgets(result) if isinstance(widget, ttk.Button)}
        result.update_idletasks()
        self.assertGreater(buttons["Export Graph"].winfo_height(), 1)
        button_row = buttons["Export Graph"].master
        self.assertLessEqual(button_row.winfo_y() + button_row.winfo_height(), result.winfo_height())
        toggle = buttons["Hide Graph"]
        toggle.invoke()
        self.assertEqual(toggle["text"], "Show Graph")
        toggle.invoke()
        self.assertEqual(toggle["text"], "Hide Graph")

        with tempfile.TemporaryDirectory() as folder:
            destination = Path(folder) / "forecast.png"
            with patch("results_window.filedialog.asksaveasfilename", return_value=destination):
                with patch("results_window.messagebox.showinfo") as success:
                    buttons["Export Graph"].invoke()
                    success.assert_called_once()
            self.assertEqual(destination.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
        buttons["Close Results"].invoke()
        self.assertFalse(result.winfo_exists())

    def test_missing_data_still_opens_graph_and_withholds_recommendation(self):
        from tkinter import ttk

        self.planner.unit.set("°F")
        for row in self.planner.forecast["rows"]:
            row["feels_like_c"] = None
            row["temperature_c"] = None
            row["precipitation_probability"] = None
            row["wind_speed_kmh"] = None
        result = self.results()
        labels = [widget["text"] for widget in self.widgets(result) if isinstance(widget, ttk.Label)]
        self.assertIn("Insufficient weather data", labels)
        self.assertIn("Lowest available feels-like: Unavailable", labels)
        self.assertIn("Highest hourly precipitation probability: Unavailable", labels)

    @unittest.skipUnless(os.environ.get("HOODIE_TEST_LIVE") == "1", "requires Open-Meteo access")
    def test_live_download_to_results(self):
        from tkinter import ttk

        self.planner.fetch_button.invoke()
        deadline = time.monotonic() + 18
        while self.planner.loading and time.monotonic() < deadline:
            self.root.update()
            time.sleep(0.02)
        self.assertFalse(self.planner.loading)
        self.assertIn("Live forecast", self.planner.status.get())
        self.assertGreaterEqual(len(self.planner.forecast["rows"]), 7 * 23)
        self.planner.day.set(self.planner.day_box["values"][1])
        popup = self.results()
        labels = [widget["text"] for widget in self.widgets(popup) if isinstance(widget, ttk.Label)]
        self.assertTrue(any("10:00 to 16:00 local time" in text for text in labels))
        self.assertNotIn("Offline sample: practice data, not a live forecast.", labels)
