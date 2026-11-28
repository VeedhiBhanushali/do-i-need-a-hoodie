# Connect the results window

The planner can run on its own. When the shared results page is ready, add
`results_window.py` with a function named:

```python
def show_results(parent, forecast, rows, tolerance, unit):
    # Open a tk.Toplevel(parent) for the results page.
    ...
```

The app detects that file when started with `python3 app.py` and uses
**Show recommendation** in place of the hourly table button. It passes:

- `parent`: the existing Tk root. Use a `Toplevel`; do not start a second
  main loop.
- `forecast`: mapping with city, latitude, longitude, timezone, download
  time (`downloaded_at`, UTC), source, and `kind` (`live` or `sample`).
  An offline sample should be labeled on the results page.
- `rows`: chronologically ordered dictionaries covering the selected start
  and end hours, inclusive. Each has `time` (city-local ISO date and time),
  `temperature_c`, `feels_like_c`, `precipitation_probability` (0–100 percent),
  and `wind_speed_kmh`. Missing measurements are `None`.
- `tolerance`: `Gets cold easily`, `Average`, or `Usually warm`.
- `unit`: `°C` or `°F`. Keep decisions in Celsius; convert values, changes,
  and chart thresholds for display only.

For a first joint check, load the offline San Jose sample. The default
10:00–16:00 outing has seven rows and a low feels-like temperature of 11 °C.
Then switch units and confirm only the display changes. Try an invalid time
range, a saved forecast, and a row with a missing feels-like value.
Keep any new results dependencies in the install instructions.
