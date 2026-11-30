# Team Plan

## Work split

Veedhi handled getting the weather data from Open-Meteo, saving and opening
forecast files, and connecting that part to the main Tkinter window.

Joey handled the outing summary, clothing recommendation rules, and the
temperature graph shown in the results window.

The results window accepts the selected hours and preferences from the planner.
See [the integration notes](results_integration.md) for the shared interface.

## Original milestones

1. Download one sample forecast and check the hourly fields we need.
2. Turn the API response into rows that can be saved as JSON and CSV.
3. Add the recommendation rules and test the temperature cutoffs.
4. Build a basic Tkinter window for the user choices.
5. Add the results window and temperature graph.
6. Test bad inputs, missing data, and a failed download.

We will use email and GitHub to share updates and questions.
