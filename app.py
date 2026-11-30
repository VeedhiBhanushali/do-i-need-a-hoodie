"""Tkinter planner for Do I Need a Hoodie?"""

import argparse
import queue
import threading
import tkinter as tk
import webbrowser
from datetime import date, datetime, timedelta
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from zoneinfo import ZoneInfo

from forecast_files import open_forecast, outing_rows, save_forecast
from sample_forecast import demo_forecast
from weather_data import CITIES, get_forecast

DATA_FOLDER = Path(__file__).resolve().parent / "data"
SOURCE_DOCS = "https://open-meteo.com/en/docs"
HOURS = [f"{hour:02d}:00" for hour in range(24)]
TOLERANCES = ("Gets cold easily", "Average", "Usually warm")
UNITS = ("°C", "°F")


def display_temperature(value, unit):
    if value is None:
        return "N/A"
    if unit == "°F":
        value = value * 9 / 5 + 32
    return f"{value:.1f}"


class ForecastApp:
    def __init__(self, root, show_results=None):
        self.root = root
        self.show_results = show_results
        self.forecast = None
        self.loading = False
        self.root.title("Do I Need a Hoodie?")
        self.root.minsize(650, 440)

        self.city = tk.StringVar(value="San Jose")
        self.day = tk.StringVar()
        self.start = tk.StringVar(value="10:00")
        self.end = tk.StringVar(value="16:00")
        self.tolerance = tk.StringVar(value="Average")
        self.unit = tk.StringVar(value="°C")
        self.status = tk.StringVar(value="Choose a city, then get a forecast or load the offline sample.")
        self.file_status = tk.StringVar()
        self.zone_text = tk.StringVar()

        body = ttk.Frame(root, padding=24)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="Do I Need a Hoodie?", font=("TkDefaultFont", 21, "bold")).pack(anchor="w")
        ttk.Label(body, text="Plan an outing using the hourly weather.").pack(anchor="w", pady=(4, 16))

        choices = ttk.LabelFrame(body, text="Your outing", padding=12)
        choices.pack(fill="x")
        choices.columnconfigure(1, weight=1)
        choices.columnconfigure(3, weight=1)
        self.city_box = self.add_choice(choices, 0, 0, "City", self.city, tuple(CITIES))
        self.day_box = self.add_choice(choices, 0, 2, "Date", self.day, ())
        self.add_choice(choices, 1, 0, "Start time", self.start, HOURS)
        self.add_choice(choices, 1, 2, "End time", self.end, HOURS)
        self.add_choice(choices, 2, 0, "Cold tolerance", self.tolerance, TOLERANCES)
        self.add_choice(choices, 2, 2, "Temperature", self.unit, UNITS)
        ttk.Label(choices, textvariable=self.zone_text).grid(
            row=3, column=0, columnspan=4, sticky="w", pady=(8, 1)
        )

        actions = ttk.LabelFrame(body, text="Forecast", padding=12)
        actions.pack(fill="x", pady=(14, 10))
        self.fetch_button = ttk.Button(actions, text="Get forecast", command=self.download)
        self.fetch_button.grid(row=0, column=0, sticky="ew")
        self.open_button = ttk.Button(actions, text="Open saved JSON…", command=self.open_saved)
        self.open_button.grid(row=0, column=1, sticky="ew", padx=5)
        self.save_button = ttk.Button(actions, text="Save JSON + CSV…", command=self.save)
        self.save_button.grid(row=0, column=2, sticky="ew")
        self.sample_button = ttk.Button(actions, text="Load offline sample", command=self.load_sample)
        self.sample_button.grid(row=0, column=3, sticky="ew", padx=(5, 0))
        for col in range(4):
            actions.columnconfigure(col, weight=1)
        ttk.Label(actions, textvariable=self.status, wraplength=550, justify="left").grid(
            row=1, column=0, columnspan=4, sticky="w", pady=(12, 1)
        )
        ttk.Label(actions, textvariable=self.file_status, wraplength=550, justify="left").grid(
            row=2, column=0, columnspan=4, sticky="w",
        )

        bottom = ttk.Frame(body)
        bottom.pack(fill="x", pady=(4, 0))
        ttk.Button(bottom, text="Open-Meteo source", command=lambda: webbrowser.open(SOURCE_DOCS)).pack(side="left")
        self.results_button = ttk.Button(bottom, text="Show recommendation", command=self.open_results)
        if self.show_results is None:
            self.results_button.configure(text="View outing hours")
        self.results_button.pack(side="right")
        self.city_box.bind("<<ComboboxSelected>>", self.change_city)
        self.update_dates()
        self.update_buttons()

    @staticmethod
    def add_choice(frame, row, col, label, variable, values):
        ttk.Label(frame, text=label).grid(row=row, column=col, sticky="w", padx=(0, 8), pady=4)
        box = ttk.Combobox(frame, textvariable=variable, values=values, state="readonly", width=14)
        box.grid(row=row, column=col + 1, sticky="ew", padx=(0, 12), pady=4)
        return box

    def update_dates(self):
        timezone = CITIES[self.city.get()][2]
        if self.forecast is None:
            today = datetime.now(ZoneInfo(timezone)).date()
            days = [(today + timedelta(days=n)).isoformat() for n in range(7)]
        else:
            days = sorted({row["time"][:10] for row in self.forecast["rows"]})
        self.day_box["values"] = days
        if self.day.get() not in days:
            self.day.set(days[0])
        self.zone_text.set(f"Local time: {timezone} • Start and end on the same date.")

    def update_buttons(self):
        lock = "disabled" if self.loading else "normal"
        self.city_box.configure(state="disabled" if self.loading else "readonly")
        for button in (self.fetch_button, self.open_button, self.sample_button):
            button.configure(state=lock)
        data_state = lock if self.forecast is not None else "disabled"
        self.save_button.configure(state=data_state)
        self.results_button.configure(state=data_state)

    def change_city(self, _event=None):
        self.forecast = None
        self.file_status.set("")
        self.update_dates()
        self.update_buttons()
        self.status.set(f"Get a forecast for {self.city.get()} or open a saved forecast.")

    def set_forecast(self, forecast, label):
        self.forecast = forecast
        self.file_status.set("")
        self.city.set(forecast["city"])
        self.update_dates()
        self.update_buttons()
        if forecast["kind"] == "sample":
            self.status.set("Offline sample: practice data for San Jose, not a live forecast.")
        else:
            stamp = datetime.fromisoformat(forecast["downloaded_at"])
            self.status.set(f"{label} • {len(forecast['rows'])} hours • downloaded {stamp:%Y-%m-%d %H:%M} UTC.")

    def download(self):
        self.loading = True
        self.update_buttons()
        city = self.city.get()
        self.status.set(f"Downloading the Open-Meteo forecast for {city}…")
        result = queue.Queue()

        def worker():
            try:
                result.put(get_forecast(city))
            except (ValueError, OSError, OverflowError) as error:
                result.put(error)

        threading.Thread(target=worker, daemon=True).start()
        self.root.after(100, self.check_download, result)

    def check_download(self, result):
        try:
            response = result.get_nowait()
        except queue.Empty:
            self.root.after(100, self.check_download, result)
            return
        self.loading = False
        self.update_buttons()
        if isinstance(response, Exception):
            notice = " Current forecast kept." if self.forecast is not None else ""
            self.status.set(str(response) + notice + " You can also load the offline sample.")
        else:
            self.set_forecast(response, "Live forecast")

    def load_sample(self):
        self.start.set("10:00")
        self.end.set("16:00")
        self.set_forecast(demo_forecast(), "Offline sample")

    def open_saved(self):
        filename = filedialog.askopenfilename(
            parent=self.root, title="Open saved forecast",
            initialdir=DATA_FOLDER if DATA_FOLDER.is_dir() else Path(__file__).resolve().parent,
            filetypes=[("Forecast JSON", "*.json")],
        )
        if not filename:
            return
        try:
            forecast = open_forecast(filename)
        except (ValueError, OSError) as error:
            messagebox.showerror("Could not open forecast", str(error), parent=self.root)
            return
        self.set_forecast(forecast, "Saved forecast (not refreshed)")

    def save(self):
        try:
            DATA_FOLDER.mkdir(exist_ok=True)
            folder = filedialog.askdirectory(
                parent=self.root, title="Choose where to save JSON and CSV", initialdir=DATA_FOLDER,
            )
            if folder:
                json_path, csv_path = save_forecast(self.forecast, folder)
                self.file_status.set(
                    f"Saved {json_path.name} and {csv_path.name}"
                    + (" • offline sample" if self.forecast["kind"] == "sample" else "")
                )
        except (ValueError, OSError) as error:
            messagebox.showerror("Could not save forecast", str(error), parent=self.root)

    def open_results(self):
        try:
            day = date.fromisoformat(self.day.get())
            start, end = int(self.start.get()[:2]), int(self.end.get()[:2])
            rows = outing_rows(self.forecast, day, start, end)
        except ValueError as error:
            messagebox.showerror("Check your outing", str(error), parent=self.root)
            return
        if self.show_results is not None:
            self.show_results(
                self.root, self.forecast, rows, self.tolerance.get(), self.unit.get(),
            )
        else:
            self.show_hourly_table(rows)

    def show_hourly_table(self, rows):
        unit = self.unit.get()
        window = tk.Toplevel(self.root)
        window.title("Outing hours")
        frame = ttk.Frame(window, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=f"{self.city.get()} • {self.day.get()} (local time)").pack(anchor="w")
        if self.forecast["kind"] == "sample":
            ttk.Label(frame, text="Offline practice data, not a live forecast.").pack(anchor="w")
        columns = ("Time", f"Actual ({unit})", f"Feels like ({unit})", "Rain (%)", "Wind (km/h)")
        table = ttk.Treeview(frame, columns=columns, show="headings", height=min(12, len(rows)))
        for column in columns:
            table.heading(column, text=column)
            table.column(column, width=105, anchor="center")
        for row in rows:
            rain = row["precipitation_probability"]
            wind = row["wind_speed_kmh"]
            table.insert("", "end", values=(
                row["time"][-5:], display_temperature(row["temperature_c"], unit),
                display_temperature(row["feels_like_c"], unit),
                "N/A" if rain is None else f"{rain:g}", "N/A" if wind is None else f"{wind:g}",
            ))
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
        table.configure(yscrollcommand=scrollbar.set)
        ttk.Button(frame, text="Close", command=window.destroy).pack(side="bottom", pady=(8, 0))
        scrollbar.pack(side="right", fill="y")
        table.pack(side="left", fill="both", expand=True, pady=(8, 0))


def run(show_results, sample=False, show_sample_results=False):
    root = tk.Tk()
    planner = ForecastApp(root, show_results)
    if sample or show_sample_results:
        planner.load_sample()
    if show_sample_results:
        root.after_idle(planner.open_results)
    root.mainloop()


if __name__ == "__main__":
    from results_window import show_results

    parser = argparse.ArgumentParser(description="Plan an outing with Do I Need a Hoodie?")
    parser.add_argument("--sample", action="store_true", help="start with offline practice data")
    parser.add_argument("--sample-results", action="store_true", help="open the offline results immediately")
    args = parser.parse_args()
    run(show_results, args.sample, args.sample_results)
