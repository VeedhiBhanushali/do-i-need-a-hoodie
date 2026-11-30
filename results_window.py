
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


def temperature_cutoffs(tolerance):
    jacket_cutoff = 10
    hoodie_cutoff = 18

    if tolerance == "Gets cold easily":
        jacket_cutoff += 2
        hoodie_cutoff += 2
    elif tolerance == "Usually warm":
        jacket_cutoff -= 2
        hoodie_cutoff -= 2

    return jacket_cutoff, hoodie_cutoff


def clothing_recommendation(lowest_temp, tolerance):
    jacket_cutoff, hoodie_cutoff = temperature_cutoffs(tolerance)

    if lowest_temp < jacket_cutoff:
        return "Bring a warmer jacket"
    elif lowest_temp < hoodie_cutoff:
        return "Bring a hoodie"
    else:
        return "No extra layer may be needed"


def outing_summary(rows):
    data = pd.DataFrame(rows)
    feels_like = data["feels_like_c"]

    return {
        "lowest": feels_like.min(),
        "average": feels_like.mean(),
        "change": feels_like.iloc[-1] - feels_like.iloc[0],
        "wind": data["wind_speed_kmh"].max(),
        "rain": data["precipitation_probability"].max()
    }


def convert_temperature(temp, unit):
    if unit == "°F":
        return temp * 9 / 5 + 32
    return temp


def format_temperature(temp, unit, change=False):
    if pd.isna(temp):
        return "Unavailable"

    if change:
        if unit == "°F":
            temp = temp * 9 / 5
    else:
        temp = convert_temperature(temp, unit)

    return f"{temp:.1f} {unit}"


def show_results(parent, forecast, rows, tolerance, unit):
    if not rows:
        messagebox.showerror("Error", "No weather data available.")
        return

    data = pd.DataFrame(rows)
    summary = outing_summary(rows)

    if data["feels_like_c"].isna().any():
        recommendation = "Insufficient weather data"
        explanation = "Some feels-like temperatures are missing."
    else:
        recommendation = clothing_recommendation(
            summary["lowest"], tolerance
        )
        explanation = (
            "This recommendation is based on the lowest "
            "feels-like temperature and your cold tolerance."
        )

    if summary["rain"] >= 50:
        explanation += (
            "\nConsider bringing an umbrella or rain-resistant clothing."
        )

    window = tk.Toplevel(parent)
    window.title("Do I Need a Hoodie? - Results")
    window.geometry("800x700")

    city = forecast["city"]
    date = rows[0]["time"][:10]

    ttk.Label(
        window,
        text=f"Outing Results - {city}",
        font=("Arial", 18, "bold")
    ).pack(pady=10)

    ttk.Label(window, text=f"Date: {date}").pack()

    if forecast.get("kind") == "sample":
        ttk.Label(
            window,
            text="Offline sample forecast"
        ).pack(pady=3)

    ttk.Label(
        window,
        text=recommendation,
        font=("Arial", 16, "bold")
    ).pack(pady=10)

    ttk.Label(
        window,
        text=explanation,
        wraplength=700,
        justify="center"
    ).pack(pady=5)

    summary_frame = ttk.LabelFrame(window, text="Weather Summary")
    summary_frame.pack(fill="x", padx=20, pady=10)

    wind = summary["wind"]
    rain = summary["rain"]

    wind_text = "Unavailable" if pd.isna(wind) else f"{wind:.1f} km/h"
    rain_text = "Unavailable" if pd.isna(rain) else f"{rain:.0f}%"

    summary_lines = [
        f"Cold tolerance: {tolerance}",
        f"Lowest feels-like: {format_temperature(summary['lowest'], unit)}",
        f"Average feels-like: {format_temperature(summary['average'], unit)}",
        f"Feels-like temperature change: {format_temperature(summary['change'], unit, True)}",
        f"Highest wind speed: {wind_text}",
        f"Highest hourly precipitation probability: {rain_text}"
    ]

    for line in summary_lines:
        ttk.Label(summary_frame, text=line).pack(anchor="w", padx=10)

    figure = Figure(figsize=(7, 3), dpi=100)
    ax = figure.add_subplot(111)

    hours = [row["time"][11:16] for row in rows]

    actual = convert_temperature(data["temperature_c"], unit)
    feels_like = convert_temperature(data["feels_like_c"], unit)

    jacket_cutoff, hoodie_cutoff = temperature_cutoffs(tolerance)
    hoodie_cutoff = convert_temperature(hoodie_cutoff, unit)

    ax.plot(hours, actual, marker="o", label="Actual temperature")
    ax.plot(hours, feels_like, marker="o", label="Feels-like temperature")

    ax.axhline(
        hoodie_cutoff,
        color="green",
        linestyle="--",
        label="Hoodie cutoff"
    )

    ax.set_title(f"Temperature Forecast - {city}, {date}")
    ax.set_xlabel("Local Time")
    ax.set_ylabel(f"Temperature ({unit})")
    ax.grid(True, alpha=0.3)
    ax.legend()
    figure.tight_layout()

    graph_frame = ttk.Frame(window)
    graph_frame.pack(fill="both", expand=True, padx=10)

    canvas = FigureCanvasTkAgg(figure, master=graph_frame)

    def show_graph():
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def export_graph():
        filename = filedialog.asksaveasfilename(
            parent=window,
            defaultextension=".png",
            filetypes=[("PNG Image", "*.png")]
        )

        if filename:
            try:
                figure.savefig(filename, dpi=150)
                messagebox.showinfo(
                    "Success", "Graph saved successfully.", parent=window
                )
            except OSError as error:
                messagebox.showerror("Export error", str(error), parent=window)

    button_frame = ttk.Frame(window)
    button_frame.pack(pady=10)

    ttk.Button(
        button_frame,
        text="Show Graph",
        command=show_graph
    ).pack(side="left", padx=5)

    ttk.Button(
        button_frame,
        text="Export Graph",
        command=export_graph
    ).pack(side="left", padx=5)

    ttk.Button(
        button_frame,
        text="Close Results",
        command=window.destroy
    ).pack(side="left", padx=5)

    show_graph()
