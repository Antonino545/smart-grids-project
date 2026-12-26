# Input data formats

All files are UTF-8 CSV with headers and decimal points. Every timestamp must
include an offset, for example `2026-05-11T12:00:00+02:00`. One row represents an
hour beginning at that timestamp. Energy is integrated over that one-hour step.
Relative file paths resolve from the working directory used to run `main.py`.

## Weather year (EPW, default)

`forecast.weather_epw` is an EnergyPlus weather file; the default is
`data/raw/Turin_2025_openmeteo.epw`. A relative path is searched in the working
directory, then in the project folder. Only global horizontal, direct normal and diffuse
horizontal radiation are used. Rows are matched by month, day and hour in the file's
own time zone; the year is ignored and 29 February uses 28 February. Missing values
and a location more than 0.5 deg from the configured site are rejected. Set it to
`null` for synthetic weather.

## Weather CSV

Set `forecast.weather_csv`, which takes precedence over the EPW file:

```csv
timestamp,irradiance_w_m2
2026-05-11T00:00:00+02:00,0
2026-05-11T01:00:00+02:00,0
```

Supply one row for **every simulation hour**. `irradiance_w_m2` is the hourly mean
**horizontal** light (GHI), as weather stations and PVGIS report it; the simulator
moves it onto each building's panel tilt with the clear-sky panel/horizontal ratio.
Irradiance is nonnegative and finite. Duplicate instants and missing hours fail
validation. Light while the sun is below the horizon at the configured site
(`forecast.latitude_deg`, `longitude_deg`; default Turin) is rejected. PV output is capped at installed power times one hour.
Weather rows must represent forecasts available at forecast issuance, or clearly
labeled hindcast inputs. The code cannot determine whether a supplied weather
CSV secretly contains future actual measurements. Record source, retrieval date,
forecast issuance and transformations in `data/raw/PROVENANCE.md` when adding it.

## Demand forecast

Set `forecast.demand_csv`:

```csv
timestamp,household_id,demand_kwh
2026-05-11T00:00:00+02:00,H001,0.45
2026-05-11T00:00:00+02:00,H002,0.60
```

Supply every `(timestamp, household_id)` combination, with IDs matching the
exported meter table (H001 through H150 by default). Each ID now represents an
aggregate building meter, including all flats for a block; provide whole-building
demand rather than per-flat demand. Demand must be finite and
nonnegative. Missing combinations and duplicates fail. Prepare demand forecasts
using observations available before simulation start. The simulator uses the
provided demand forecast directly; it does not fit a demand-learning model.

## Home consumption (default)

`buildings.domestic_load_csv` defaults to `data/raw/arera_torino_2025_domestic_hourly.csv`:
`month,supply_class_kw,day_type,hour,kwh_per_home`, with day types weekday, saturday and
sunday and hours 0-23. The month of `forecast.start_timestamp` is used for the whole run.
`supply_class_kw` of a building type selects the contract class. A `demand_csv` overrides it.

## Price year (default)

`forecast.price_year_csv` defaults to `data/raw/gme_nord_2025_day_ahead_prices.csv`,
with the columns below. This file is local only: create it with
`python scripts/extract_gme_prices.py Anno2025.zip`. If it is missing,
the simulation stops with an error that explains this step. The `historical_days` before the start are looked up by month,
day and hour; the year is ignored. Set it to `null` for synthetic prices.

## Historical electricity prices

Set `forecast.historical_prices_csv`, which takes precedence over the price year:

```csv
timestamp,price_eur_kwh
2026-05-10T00:00:00+02:00,0.15
2026-05-10T01:00:00+02:00,0.14
```

Supply at least one observation for each hour of day **before** the simulation
start. Reference prices are the unweighted mean of earlier observations with the
same clock hour. Negative prices are accepted; non-finite values fail. Convert
EUR/MWh source prices to EUR/kWh by dividing by 1000 before import. Rows at or
after the cutoff cannot influence predictions. Duplicate timestamps are rejected.
Forecasts remain fixed through the experiment rather than updating from future
observations during simulation.

## Example override file

```json
{
  "forecast": {
    "start_timestamp": "2026-05-11T00:00:00+02:00",
    "weather_csv": "data/raw/weather_forecast.csv",
    "demand_csv": "data/raw/demand_forecast.csv",
    "historical_prices_csv": "data/raw/prices.csv"
  }
}
```

The short CSV snippets above illustrate columns only and do not provide complete
coverage. When a CSV path is null, the 2025 reference file is used; when that is also null,
synthetic data is used. Output source labels reveal which fallback was used.
