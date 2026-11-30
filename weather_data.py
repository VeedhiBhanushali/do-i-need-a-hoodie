"""Download and validate hourly forecasts from Open-Meteo."""

from datetime import UTC, datetime
from json import load
from math import isfinite
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen
from zoneinfo import ZoneInfo

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
CITIES = {
    "San Jose": (37.3382, -121.8863, "America/Los_Angeles"),
    "San Francisco": (37.7749, -122.4194, "America/Los_Angeles"),
    "Los Angeles": (34.0522, -118.2437, "America/Los_Angeles"),
    "New York": (40.7128, -74.0060, "America/New_York"),
}

HOURLY_FIELDS = [
    "time",
    "temperature_2m",
    "apparent_temperature",
    "precipitation_probability",
    "wind_speed_10m",
]


def make_hourly_rows(api_response):
    """Turn Open-Meteo's hourly lists into one dictionary per hour."""

    hourly = api_response.get("hourly") if isinstance(api_response, dict) else None
    if not isinstance(hourly, dict) or not hourly:
        raise ValueError("The response does not have hourly weather data.")

    missing = [field for field in HOURLY_FIELDS if field not in hourly]
    if missing:
        raise ValueError(f"Missing hourly field: {missing[0]}")

    if not all(isinstance(hourly[field], list) for field in HOURLY_FIELDS):
        raise ValueError("The hourly weather fields must be lists.")
    lengths = [len(hourly[field]) for field in HOURLY_FIELDS]
    if len(set(lengths)) != 1:
        raise ValueError("The hourly weather lists are not the same length.")
    if lengths[0] == 0:
        raise ValueError("The response does not contain any forecast hours.")

    rows = []
    for index in range(lengths[0]):
        row = {
                "time": hourly["time"][index],
                "temperature_c": hourly["temperature_2m"][index],
                "feels_like_c": hourly["apparent_temperature"][index],
                "precipitation_probability": hourly["precipitation_probability"][index],
                "wind_speed_kmh": hourly["wind_speed_10m"][index],
        }
        rows.append(row)

    return rows


def forecast_rows(api_response, timezone):
    """Convert API times to city-local hours and check the values."""
    zone = ZoneInfo(timezone)
    rows = make_hourly_rows(api_response)
    hours = {}
    previous_time = None
    for row in rows:
        timestamp = row["time"]
        if type(timestamp) is not int:
            raise ValueError("Expected an integer timestamp from Open-Meteo.")
        if previous_time is not None and timestamp != previous_time + 3600:
            raise ValueError("The response does not contain consecutive hours.")
        previous_time = timestamp
        local_time = datetime.fromtimestamp(timestamp, zone)
        if local_time.minute != 0 or local_time.second != 0:
            raise ValueError("Expected times on the hour.")
        row["time"] = local_time.strftime("%Y-%m-%dT%H:%M")

        for field in ("temperature_c", "feels_like_c",
                      "precipitation_probability", "wind_speed_kmh"):
            value = row[field]
            if value is not None and (
                type(value) not in (int, float) or not isfinite(value)
            ):
                raise ValueError(f"Invalid forecast value: {field}.")
        rain = row["precipitation_probability"]
        if rain is not None and not 0 <= rain <= 100:
            raise ValueError("Precipitation probability must be 0 to 100 percent.")
        wind = row["wind_speed_kmh"]
        if wind is not None and wind < 0:
            raise ValueError("Wind speed cannot be negative.")

        # When clocks turn back, keep the first occurrence of a repeated hour.
        hours.setdefault(row["time"], row)
    return list(hours.values())


def get_forecast(city):
    """Fetch seven days of data for a city and keep the original response."""
    if city not in CITIES:
        raise ValueError("Select a city from the list.")
    latitude, longitude, timezone = CITIES[city]
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "timezone": timezone,
        "forecast_days": 7,
        "timeformat": "unixtime",
        "temperature_unit": "celsius",
        "wind_speed_unit": "kmh",
        "hourly": ",".join(HOURLY_FIELDS[1:]),
    }
    try:
        with urlopen(f"{FORECAST_URL}?{urlencode(params)}", timeout=12) as response:
            api_response = load(response)
    except (URLError, OSError) as error:
        raise ValueError("Could not download from Open-Meteo. Try opening a saved forecast.") from error
    except ValueError as error:
        raise ValueError("Open-Meteo did not return a valid JSON forecast.") from error
    rows = forecast_rows(api_response, timezone)
    return {
        "city": city,
        "latitude": latitude,
        "longitude": longitude,
        "timezone": timezone,
        "downloaded_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "source": FORECAST_URL,
        "kind": "live",
        "rows": rows,
        "raw_response": api_response,
    }
