import io
import json
import unittest
from datetime import UTC, datetime
from unittest.mock import patch
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit

from weather_data import forecast_rows, get_forecast, make_hourly_rows


class WeatherDataTests(unittest.TestCase):
    def setUp(self):
        self.sample = {
            "hourly": {
                "time": ["2026-11-13T09:00", "2026-11-13T10:00"],
                "temperature_2m": [15.2, 16.0],
                "apparent_temperature": [14.1, 15.0],
                "precipitation_probability": [20, 30],
                "wind_speed_10m": [8.4, 9.1],
            }
        }

    def test_makes_one_row_for_each_hour(self):
        rows = make_hourly_rows(self.sample)

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["feels_like_c"], 14.1)

    def test_keeps_missing_values_as_none(self):
        self.sample["hourly"]["apparent_temperature"][0] = None

        rows = make_hourly_rows(self.sample)

        self.assertIsNone(rows[0]["feels_like_c"])

    def test_rejects_a_missing_field(self):
        del self.sample["hourly"]["wind_speed_10m"]

        with self.assertRaises(ValueError):
            make_hourly_rows(self.sample)

    def test_rejects_lists_with_different_lengths(self):
        self.sample["hourly"]["temperature_2m"].pop()

        with self.assertRaises(ValueError):
            make_hourly_rows(self.sample)

    def test_fetch_requests_the_correct_city_fields_and_units(self):
        start = int(datetime(2026, 11, 30, 17, tzinfo=UTC).timestamp())
        self.sample["hourly"]["time"] = [start, start + 3600]
        response = io.BytesIO(json.dumps(self.sample).encode())
        with patch("weather_data.urlopen", return_value=response) as open_url:
            forecast = get_forecast("San Jose")

        url = urlsplit(open_url.call_args.args[0])
        params = parse_qs(url.query)
        self.assertEqual(url.hostname, "api.open-meteo.com")
        self.assertEqual(params["latitude"], ["37.3382"])
        self.assertEqual(params["timezone"], ["America/Los_Angeles"])
        self.assertEqual(params["temperature_unit"], ["celsius"])
        self.assertEqual(params["forecast_days"], ["7"])
        self.assertIn("apparent_temperature", params["hourly"][0])
        self.assertEqual(forecast["rows"][0]["time"], "2026-11-30T09:00")
        self.assertEqual(forecast["raw_response"], self.sample)

    def test_reports_network_failure(self):
        with patch("weather_data.urlopen", side_effect=URLError("offline")):
            with self.assertRaisesRegex(ValueError, "saved forecast"):
                get_forecast("San Jose")

    def test_rejects_missing_hour(self):
        self.sample["hourly"]["time"] = [0, 7200]
        with self.assertRaisesRegex(ValueError, "consecutive"):
            forecast_rows(self.sample, "America/Los_Angeles")

    def test_rejects_impossible_rain_probability(self):
        self.sample["hourly"]["time"] = [0, 3600]
        self.sample["hourly"]["precipitation_probability"][0] = 101
        with self.assertRaisesRegex(ValueError, "0 to 100"):
            forecast_rows(self.sample, "America/Los_Angeles")


if __name__ == "__main__":
    unittest.main()
