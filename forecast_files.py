"""Save original forecast data as JSON and organized hourly rows as CSV."""

import csv
import json
from datetime import datetime, time
from pathlib import Path

from weather_data import CITIES, FORECAST_URL, forecast_rows

CSV_FIELDS = [
    "city", "latitude", "longitude", "timezone", "time", "temperature_c",
    "feels_like_c", "precipitation_probability", "wind_speed_kmh",
]
UNITS = {
    "temperature_c": "degrees Celsius",
    "feels_like_c": "degrees Celsius",
    "precipitation_probability": "percent",
    "wind_speed_kmh": "kilometers per hour",
}


def save_forecast(forecast, folder):
    """Save a matched JSON/CSV pair and return their paths."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.fromisoformat(forecast["downloaded_at"])
    city_slug = forecast["city"].lower().replace(" ", "-")
    stem = f"{city_slug}-{stamp:%Y%m%dT%H%M%S}Z"
    if forecast["kind"] == "sample":
        stem += "-sample"
    suffix = 1
    filename = stem
    while ((folder / (filename + ".json")).exists()
           or (folder / (filename + ".csv")).exists()):
        suffix += 1
        filename = f"{stem}-{suffix}"
    json_path = folder / (filename + ".json")
    csv_path = folder / (filename + ".csv")

    saved = {key: value for key, value in forecast.items() if key != "rows"}
    saved["format_version"] = 1
    saved["units"] = UNITS
    with json_path.open("w", encoding="utf-8") as file:
        json.dump(saved, file, indent=2, allow_nan=False)
        file.write("\n")
    location = {field: forecast[field] for field in CSV_FIELDS[:4]}
    with csv_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for row in forecast["rows"]:
            writer.writerow({**location, **row})
    return json_path, csv_path


def open_forecast(filename):
    """Rebuild the hourly records from a JSON file created by the app."""
    with Path(filename).open(encoding="utf-8") as file:
        forecast = json.load(file)
    try:
        if forecast["format_version"] != 1 or forecast["units"] != UNITS:
            raise ValueError("Unexpected file format or units.")
        latitude, longitude, timezone = CITIES[forecast["city"]]
        if (forecast["latitude"], forecast["longitude"], forecast["timezone"]) != (
            latitude, longitude, timezone
        ):
            raise ValueError("The saved location does not match its city.")
        downloaded_at = datetime.fromisoformat(forecast["downloaded_at"])
        if (downloaded_at.utcoffset() is None
                or downloaded_at.utcoffset().total_seconds() != 0):
            raise ValueError("The saved timestamp must be in UTC.")
        if forecast["kind"] not in ("live", "sample"):
            raise ValueError("Unknown forecast type.")
        if forecast["source"] != FORECAST_URL:
            raise ValueError("Unknown forecast source.")
        forecast["rows"] = forecast_rows(forecast["raw_response"], timezone)
    except (KeyError, TypeError, ValueError, OverflowError) as error:
        raise ValueError("This is not a valid saved forecast.") from error
    return forecast


def outing_rows(forecast, day, start_hour, end_hour):
    """Find every selected hour, including both endpoints, on one date."""
    if end_hour <= start_hour:
        raise ValueError("End time must be after start time on the same day.")
    by_time = {row["time"]: row for row in forecast["rows"]}
    expected_times = [
        datetime.combine(day, time(hour)).strftime("%Y-%m-%dT%H:%M")
        for hour in range(start_hour, end_hour + 1)
    ]
    if not all(hour in by_time for hour in expected_times):
        raise ValueError("The forecast does not cover all the selected hours.")
    return [by_time[hour] for hour in expected_times]
