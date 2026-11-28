# Do I Need a Hoodie?

## Run the app

This branch contains the outing planner, Open-Meteo download, JSON/CSV
storage, and an hourly forecast pop-up. The shared recommendation and graph
are a separate contribution. With no results module installed, the
**View outing hours** button shows the selected rows so you can still run
and verify the forecast workflow.

On macOS, use Python 3.11 or newer with Tkinter. The
[python.org macOS installer](https://www.python.org/downloads/macos/) includes
Tkinter. These commands check that the selected interpreter can open Tk and
then start the app:

```bash
git clone --branch veedhi/project-foundation https://github.com/VeedhiBhanushali/do-i-need-a-hoodie.git
cd do-i-need-a-hoodie
python3 -m tkinter
python3 app.py
```

Close the small Tk test window before running the last command. On macOS, if
your shell selects a different Python without Tk, use the full path to the
python.org installation for both commands (for example,
`/Library/Frameworks/Python.framework/Versions/3.12/bin/python3`). On Linux,
install your distribution's Tkinter package if needed. The planner itself
has no pip dependencies. Live forecasts require an internet connection and
do not require an API key.

1. Choose a city and click **Get forecast**. Once the download finishes,
   choose a date, start time and end time in that city's local time.
2. Choose the temperature units and select **View outing hours**. Both
   endpoints are included. If you want to try without internet, click
   **Load offline sample**, which sets San Jose and a 10:00–16:00 outing.
   The sample is practice data, not an actual weather forecast.
3. Click **Save JSON + CSV…** to write a pair of files. The JSON keeps the
   original API response, location, download time, and units. The spreadsheet-
   friendly CSV has one row per local hour and blanks for missing values.
   Both use Celsius, km/h, and percent regardless of the display unit.
4. To reuse a file, choose **Open saved JSON…**. A saved live forecast shows
   its original download time and is not automatically refreshed. The CSV
   is for inspection or analysis; reopen the JSON in the app.

Run the data tests with `python3 -m unittest -v`. On a machine with a
desktop display, run `HOODIE_TEST_GUI=1 python3 -m unittest -v` to include
Tkinter tests. See [results integration](docs/results_integration.md) for
the agreed input fields.

## Authors

- Veedhi Bhanushali (`@VeedhiBhanushali`)
- Joseph "Joey" Lee (`@JLTheEarthworm`)

## Project Description

This Python app will help users decide what layer to bring when they go out. Users will choose a city, the date and hours they plan to be outside, and how easily they get cold. The app will download hourly weather forecasts from Open-Meteo and save the data so users can open it again later. It will look at the lowest feels-like temperature, the temperature change, wind, and chance of precipitation during the outing to give a simple clothing suggestion. A graph will show the temperature throughout the outing so users can see why the app recommends a hoodie, a warmer jacket, or no extra layer.

## Project Outline and Plan

### Interface Plan

I plan to use Tkinter to build two windows. The main window will let users plan an outing and download or open weather data. The results window will show the recommendation, a short explanation, a weather summary, and a graph.

The first version will use a small city list with stored coordinates, including San Jose, San Francisco, Los Angeles, and New York. Users will choose an outing within the next seven days, using the selected city's local time. For the first version, the start and end times must be on the same day.

Planned interactive widgets:

1. City dropdown.
2. Outing date dropdown.
3. Start hour dropdown.
4. End hour dropdown.
5. Cold tolerance dropdown: gets cold easily, average, or usually warm.
6. Celsius/Fahrenheit dropdown.
7. Get forecast button.
8. Open saved forecast button.
9. Save forecast button.
10. Show recommendation button, which opens the results window.
11. Show graph button in the results window.
12. Export graph button.
13. Close results button.

The app will show a message for missing choices, invalid time ranges, unavailable forecasts, or failed downloads. Opening an old forecast will show its download time so users know it may be outdated.

### Data Collection and Storage Plan - Veedhi's Role

The planner uses Python's standard library to download hourly temperature,
apparent temperature (feels-like temperature), precipitation probability,
and wind speed from Open-Meteo. It requests the selected city's coordinates
and uses its time zone to display and save local times. The program checks
the returned fields and the requested hours before opening the pop-up.

The original response will be saved as JSON, and the hourly records will be organized into CSV files in a `data/` folder. The records will include city, coordinates, local date and time, temperature in Celsius, feels-like temperature in Celsius, precipitation probability in percent, and wind speed in km/h. The JSON will also keep the download time, time zone, source, and units. Filenames will identify the city and download time, and users will be able to reopen a saved forecast.

Data source: [Open-Meteo Forecast API](https://open-meteo.com/en/docs)
([data sources and attribution](https://open-meteo.com/en/features#data_sources)).

The app and README will credit Open-Meteo and its required data providers. Forecasts will be labeled as predictions. Missing values will not be replaced with zero, and an incomplete feels-like series will not produce a confident clothing recommendation.

### Data Analysis and Visualization Plan - Joey's Role

Joey will use pandas to select the hours during the outing and calculate the lowest and average feels-like temperatures, the change from the first hour to the last hour, the highest wind speed, and the highest hourly precipitation probability. The highest hourly probability will be labeled clearly; it is not the probability of precipitation over the entire outing.

The first recommendation rules will use the lowest feels-like temperature in the outing:

- Below 10 degrees Celsius: bring a warmer jacket.
- From 10 to below 18 degrees Celsius: bring a hoodie.
- At least 18 degrees Celsius: an extra layer may not be needed.

For someone who gets cold easily, the temperature cutoffs will increase by 2 degrees Celsius. For someone who usually feels warm, they will decrease by 2 degrees Celsius. A high precipitation probability will add a separate suggestion to bring an umbrella or a rain-resistant layer. Wind will appear in the explanation, but I will not apply another wind-chill adjustment because apparent temperature already accounts for wind and other weather conditions. These are adjustable comfort rules rather than a guarantee of what everyone should wear.

Joey will use Matplotlib to show actual and feels-like temperature across the selected hours. The graph will include the city and outing date, labeled axes with units, a legend, and a horizontal line for the user's hoodie cutoff. Users will be able to save the graph as a PNG. Changing the displayed temperature units will convert the values and cutoff together without changing the recommendation.

### Planned Steps

1. Establish the shared project structure and contribution workflow.
2. Download a sample forecast and organize the saved files.
3. Build the main Tkinter window.
4. Write the weather summaries and recommendation rules.
5. Build the results window and temperature graph.
6. Add file loading, saving, and graph export.
7. Test different cold tolerances, dates, units, missing values, and failed downloads.
8. Finish the README instructions and prepare a short demonstration.

Our current work split and next steps are in
[`docs/team_plan.md`](docs/team_plan.md).

## Planned Tools

- Python
- Tkinter
- Python standard library for the planner and data retrieval
- pandas and Matplotlib for the planned results window

## Current Code

- `app.py`: main Tkinter window and hourly forecast pop-up
- `weather_data.py`: city coordinates, forecast download, and validation
- `forecast_files.py`: JSON/CSV saving, reopening, and outing-hour selection
- `sample_forecast.py`: clearly labeled offline practice data

## Possible Future Improvements

- Add city search instead of a fixed city list.
- Support outings that continue past midnight.
- Let users adjust their own temperature cutoffs.
- Compare two destinations for a day trip.

## License

The project code is licensed under the MIT License. Weather data remains subject to its source licenses and attribution requirements.
