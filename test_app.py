import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

if os.environ.get("HOODIE_TEST_GUI") == "1":
    import tkinter as tk

    from app import ForecastApp


@unittest.skipUnless(os.environ.get("HOODIE_TEST_GUI") == "1", "requires Tk and a desktop display")
class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)

    def test_sample_saves_reopens_and_displays_an_outing(self):
        app = ForecastApp(self.root)
        self.assertTrue(app.results_button.instate(("disabled",)))
        app.sample_button.invoke()
        self.assertIn("not a live forecast", app.status.get())
        self.assertEqual(app.day.get(), "2026-12-01")
        with tempfile.TemporaryDirectory() as folder:
            with patch("app.DATA_FOLDER", Path(folder)):
                with patch("app.filedialog.askdirectory", return_value=folder):
                    app.save_button.invoke()
                json_path, = Path(folder).glob("*.json")
                self.assertTrue(json_path.with_suffix(".csv").exists())
                self.assertIn("not a live forecast", app.status.get())
                app.city.set("New York")
                app.change_city()
                self.assertTrue(app.results_button.instate(("disabled",)))
                with patch("app.filedialog.askopenfilename", return_value=json_path):
                    app.open_button.invoke()
        self.assertEqual(app.city.get(), "San Jose")
        app.unit.set("°F")
        app.results_button.invoke()
        results = [w for w in self.root.winfo_children() if isinstance(w, tk.Toplevel)]
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].title(), "Outing hours")

    def test_result_callback_receives_the_selected_hours_and_preferences(self):
        calls = []
        app = ForecastApp(self.root, lambda *args: calls.append(args))
        app.sample_button.invoke()
        app.start.set("11:00")
        app.end.set("13:00")
        app.tolerance.set("Gets cold easily")
        app.unit.set("°F")
        app.results_button.invoke()
        _, forecast, rows, tolerance, unit = calls[0]
        self.assertEqual(forecast["city"], "San Jose")
        self.assertEqual([row["time"][-5:] for row in rows], ["11:00", "12:00", "13:00"])
        self.assertEqual((tolerance, unit), ("Gets cold easily", "°F"))

    def test_reversed_hours_show_an_error(self):
        app = ForecastApp(self.root)
        app.sample_button.invoke()
        app.end.set("08:00")
        with patch("app.messagebox.showerror") as show_error:
            app.results_button.invoke()
        self.assertIn("End time must be after start time", show_error.call_args.args[1])
