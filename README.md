# Agriculture Water Consumption Optimizer

A lightweight Streamlit project for estimating crop water demand and comparing irrigation methods. It is designed as an academic / HCL project prototype that can be run locally and uploaded to GitHub.

## Features

- Estimates reference evapotranspiration (ET₀) with the Hargreaves–Samani method.
- Estimates crop evapotranspiration (ETc) from crop and growth-stage coefficients.
- Accounts for a configurable-in-code effective rainfall assumption (default: 80%).
- Calculates net irrigation depth, gross application depth, and litres per day for a farm area.
- Compares drip, sprinkler, and surface/flood irrigation using transparent example efficiencies.
- Shows potential water savings against the surface/flood baseline.
- Exports the current calculation to CSV.
- Includes unit tests for key calculations.

## Project structure

```text
agriculture-water-optimization/
├── app.py
├── irrigation_engine.py
├── requirements.txt
├── README.md
├── .gitignore
├── data/
│   └── crop_coefficients.csv
└── tests/
    └── test_irrigation_engine.py
```

## Requirements

- Python 3.10 or newer
- Internet access only to install the Python packages (the app itself does not call an external API)

## Run on Windows

Open Command Prompt or the VS Code terminal in this project folder and run:

```bash
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Streamlit will print a local URL, normally `http://localhost:8501`, which you can open in your browser.

If `py` is not recognised, try `python` in place of `py`. If your computer has limited RAM, close other applications while installing and running the app.

## Quick start on Windows

You can also double-click `run_windows.bat`. On its first run it creates a virtual environment, installs the requirements, and starts the app.

## Upload to GitHub

1. Extract the ZIP file.
2. Create a new empty repository on GitHub, for example `agriculture-water-optimization`.
3. Open a terminal inside the extracted project folder and run (replace the URL with your own repository URL):

```bash
git init
git add .
git commit -m "Initial commit: Agriculture Water Consumption Optimizer"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/agriculture-water-optimization.git
git push -u origin main
```

You can also create the repository on GitHub and use **Add file → Upload files** to upload the extracted project files and folders. Do not upload the ZIP file as the repository's only file if the evaluator needs to view the source code.

## Run tests

```bash
python -m unittest discover -s tests -v
```

## Calculation overview

1. `ET₀` is estimated with the Hargreaves–Samani equation using maximum/minimum temperature, latitude, and day of year.
2. `ETc = ET₀ × Kc`, where the bundled CSV provides an indicative crop coefficient for the selected growth stage.
3. Effective rainfall is assumed to be 80% of the entered rainfall.
4. `Net irrigation = max(ETc − effective rainfall, 0)`.
5. `Gross irrigation = net irrigation / application efficiency`.
6. `Litres/day = gross depth (mm) × area (hectares) × 10,000`.

The bundled example application efficiencies are Drip 90%, Sprinkler 75%, and Surface/Flood 60%. These are simplified comparison assumptions, not guaranteed performance figures.

## Important model limitations

This is an educational decision-support prototype, not a production irrigation controller or a guaranteed field recommendation. It does not currently model root-zone soil-water storage, soil moisture sensor readings, runoff, deep percolation, salinity, irrigation intervals, or the special water balance of flooded rice. Crop coefficients and irrigation efficiencies are indicative starting values and must be checked against local crop, climate, soil, and equipment conditions. Hargreaves–Samani is an estimate; FAO Penman–Monteith is preferred where complete weather data are available.

Before using the output for a real farm, consult local agricultural extension guidance and replace the bundled example coefficients with locally validated data.

## Suggested future improvements

- Connect a local weather station or trusted weather API.
- Add soil-moisture sensor input and root-zone water balance.
- Add farm-specific soil texture, rooting depth, and irrigation interval settings.
- Calibrate crop coefficients and efficiencies with field data.
- Add user accounts and a database if the project is extended beyond a local demo.

## Academic reference

Allen, R. G., Pereira, L. S., Raes, D., & Smith, M. (1998). *Crop Evapotranspiration: Guidelines for Computing Crop Water Requirements*. FAO Irrigation and Drainage Paper 56. The project uses a simplified approach for demonstration and should not be presented as a full FAO-56 implementation.
