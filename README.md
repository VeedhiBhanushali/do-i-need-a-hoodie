# Do I Need a Hoodie?

A Python desktop app for deciding what layer to bring on an outing. Choose a city,
date, and hours. The planner downloads hourly weather, and the results window
shows how the forecast and your cold tolerance affect the recommendation.

## Install and run

Use Python 3.11 or later with Tkinter. On macOS, the
[python.org installer](https://www.python.org/downloads/macos/) includes Tkinter.
Run `python3 -m tkinter` if you need to check your interpreter; close the test
window before continuing.

```bash
git clone https://github.com/VeedhiBhanushali/do-i-need-a-hoodie.git
cd do-i-need-a-hoodie
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

If the default `python3` on a Mac lacks Tkinter, use the full path to the
python.org interpreter for the venv command, for example
`/Library/Frameworks/Python.framework/Versions/3.12/bin/python3`.
Linux users may need their distribution's Tkinter package. On Windows, use
`.venv\Scripts\python.exe` in place of `.venv/bin/python`.

## Use the app

1. Select a city and click **Get forecast** to retrieve up to seven days from
   [Open-Meteo](https://open-meteo.com/en/docs). No API key is needed for this
   school project. Without internet, click **Load offline sample**. This uses
   fixed practice data for a San Jose outing from 10:00 to 16:00.
2. Choose a date, start and end hours, cold tolerance, and temperature unit.
   Times are local to the selected city, both endpoints are included, and an
   outing must start and end on the same day.
3. Click **Show recommendation**. The results window shows a layer suggestion,
   weather summary, and a chart of actual versus feels-like temperature. The
   dashed line marks the hoodie cutoff. **Hide Graph** toggles the view;
   **Export Graph** saves a PNG.
4. **Save JSON + CSV** saves two matching files. The JSON keeps the original
   response, source, location, units, and download timestamp. The CSV contains
   one row per local hour with temperature in degrees Celsius, wind in km/h,
   and precipitation probability in percent. Missing readings are left blank.
   Reopen the JSON with **Open saved JSON**; it keeps the original download
   time and does not make a new request.

For a no-network smoke test, run `.venv/bin/python app.py --sample-results`.
At the default tolerance, the sample recommends a hoodie (lowest feels-like:
11 °C). Choose **Gets cold easily** and reopen the results to see it recommend
a warmer jacket.

## What drives the recommendation?

At the average setting, a lowest feels-like value below 10 °C recommends a
warmer jacket, from 10 °C up to but not including 18 °C recommends a hoodie,
and 18 °C or higher may not need an extra layer. The two cutoffs move up 2 °C
for people who get cold easily and down 2 °C for people who usually feel warm.
A highest hourly precipitation probability of at least 50% also suggests an
umbrella or rain-resistant layer. This is a maximum for one hour, not a
probability for the entire outing. A missing feels-like reading prevents a
clothing recommendation. Celsius/Fahrenheit alters the display, not the rule.

## Tests

```bash
.venv/bin/python -m unittest -v
HOODIE_TEST_GUI=1 .venv/bin/python -m unittest -v
```

The second command requires a desktop display and checks the actual Tkinter
windows, file controls, results, and PNG export.

## Contributions and future work

- Veedhi Bhanushali: main Tkinter planner, forecast retrieval, JSON/CSV
  organization and reopening, and the integration and setup checks.
- Joseph (Joey) Lee: outing summary, recommendation rules, results window,
  and Matplotlib visualization and PNG export.

Possible extensions: city search, overnight outings, user-adjustable comfort
cutoffs, and a side-by-side forecast comparison for two cities.

Weather forecast data: [Open-Meteo](https://open-meteo.com/) and its
[weather model providers](https://open-meteo.com/en/docs). Forecasts are
predictions, and the bundled offline sample is synthetic. Project code: MIT.
