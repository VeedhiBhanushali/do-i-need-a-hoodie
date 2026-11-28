"""A fixed San Jose sample for running the demo without internet."""

from datetime import datetime
from zoneinfo import ZoneInfo

from weather_data import CITIES, FORECAST_URL, forecast_rows


def demo_forecast():
    city = "San Jose"
    latitude, longitude, timezone = CITIES[city]
    start = int(datetime(2026, 12, 1, 8, tzinfo=ZoneInfo(timezone)).timestamp())
    raw_response = {
        "hourly": {
            "time": [start + 3600 * hour for hour in range(11)],
            "temperature_2m": [9, 11, 13, 15, 17, 18, 18, 17, 16, 14, 12],
            "apparent_temperature": [7, 9, 11, 13, 15, 16, 16, 15, 13, 11, 9],
            "precipitation_probability": [15, 10, 10, 15, 20, 25, 35, 45, 60, 55, 45],
            "wind_speed_10m": [9, 10, 11, 12, 14, 16, 18, 21, 22, 19, 15],
        },
    }
    return {
        "city": city,
        "latitude": latitude,
        "longitude": longitude,
        "timezone": timezone,
        "downloaded_at": "2026-11-27T00:00:00+00:00",
        "source": FORECAST_URL,
        "kind": "sample",
        "rows": forecast_rows(raw_response, timezone),
        "raw_response": raw_response,
    }
