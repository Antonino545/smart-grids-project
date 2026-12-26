# Smart Grids — Prosumer Community Simulator

A reproducible Python simulator for 150 aggregate building meters: 100 PV-equipped
prosumers (55 battery owners) plus 50 consumer-only buildings. Each of 10 mixed
neighborhoods contains 10 prosumers and 5 consumers. It implements self-balancing, neighborhood P2P trading,
a community aggregator, external-grid settlement, funded regulation and an hourly
Proof-of-Stake blockchain.
Presentation preparation and ZIP packaging are deferred at the user's request.

## Install and run

Python **3.11 or later** is required. The recorded verification used Python 3.14.7.
Run from this project directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

`python main.py` runs scenarios A–D, adds one proof-of-stake block per hour, checks energy and
cash conservation, and writes CSV/JSON outputs and PNG/SVG charts to `results/`.
The first matplotlib run may take longer while its font cache is built.
No network service, GPU, blockchain account, or web interface is required.

```bash
# Include the optional alternative battery strategy, scenarios E and F:
python main.py --include-priority

# Full report run: A-F, fixed demand versus PV-aware demand shifting:
python main.py --include-priority --compare-demand-response

# Run one regulated scenario, or skip charts:
python main.py --scenario B --output results/single_B
python main.py --scenario all --no-charts --output results/numerical_run

# Override defaults using a JSON configuration:
python main.py --config presets/demand_response.json --include-priority

# Simulate 7 days (Monday 11 to Sunday 17 May, schools open), as shown in the slides; about 15 seconds:
python main.py --config presets/week.json --include-priority --output results/week
python scripts/verify_results.py results/week
python scripts/compare_rewards.py  # optional: scenario B with different P2P rewards

# Reproduce the original 100-prosumer community, without the 50 additions:
python main.py --config presets/mixed_100_baseline.json --include-priority --output results/baseline_100
```

Use a separate output directory for each different configuration. The selected
scenario folders and comparison files are replaced on rerun; unselected scenario
folders in that directory are retained. Read `comparison.json` for the scenarios
belonging to the current comparison. Use `python scripts/verify_results.py` to independently verify the exported files.

`requirements.txt` declares compatible dependency ranges. `requirements-lock.txt`
records the exact packages installed on the verified Python/macOS environment;
use the ranged file on other Python versions/platforms because some pinned
versions may require a newer interpreter. For reproducibility on the same
platform, install with `python -m pip install -r requirements-lock.txt`.

## Scenarios

| Scenario | Battery operation | Regulation | Charging priority |
|---|---|---|---|
| A | 55 owners | Off | Self-consumption first |
| B | 55 owners | On | Self-consumption first |
| C | Disabled | Off | Counterfactual |
| D | Disabled | On | Counterfactual |
| E | 55 owners | Off | P2P before charging |
| F | 55 owners | On | P2P before charging |

The community and input data are generated **once**, then reused without mutation.
C/D disable battery operation while retaining original ownership metadata. E/F
are optional. Scenario definitions explicitly select their strategy; they override
the default `simulation.battery.strategy` used by the standalone engine API.
Each hour has a deterministic matching stream, separate from community and data
generation. Same inputs, seed, code and environment reproduce the transaction
journal and block hashes. Stochastic results can change with another seed.

## Building types and dynamic loads

The **100 prosumer buildings** are 56 small houses, 30 apartment blocks,
10 supermarkets and 4 schools. The 50 consumers add 28 houses, 15 blocks,
5 supermarkets and 2 schools, with zero PV and no batteries.
Every group has 10 prosumers and 5 consumers; the mix of types varies by group.
Consumer types are shuffled across groups; every neighborhood contains both roles.
Every block has one roof
and aggregates the consumption of all its flats. Roof area limits PV; floors and
flat count increase residential demand without multiplying roof area.

Houses/blocks follow the ARERA hourly consumption for Turin. Supermarkets have a persistent base
load plus opening-hour activity. Schools have weekday daytime loads and reduced
weekend operation. All types have seeded building-specific values and daily
variation. Battery capacity/power is also configurable by type, with exactly 55
owners. Apart from home consumption, these are **configurable engineering defaults**. See
[the building model](docs/building_model.md) for values, equations and limitations.

Technical CSV/config names such as `household_id` and `household_count` remain for
compatibility. `simulation.household_count` counts the original prosumers;
`buildings.consumer_count` counts additions. Total meters are their sum.
The defaults in `src/config.py` are loaded first, then partial JSON overrides are merged recursively.
The library generator alone retains a zero-addition default unless supplied building settings.
`comparison.json`
explicitly records this unit and the number of homes (flats and houses) it contains.

## Community map

`results/charts/community_map.png` (also SVG) shows the actual community as a
10-row x 15-column schematic by default. Each row is one neighborhood: H001-H010
belong to G1, H011-H020 to G2, and so on, with H101-H150 distributed five per group.
Display columns are shuffled, mixing both roles within each row.
Blue buildings have PV plus a battery (B badge); gold buildings have PV only;
pale green buildings labeled CONSUMER have neither PV nor batteries. HOUSE/BLOCK/SHOP/SCHOOL markers
show the type, meter ID, PV capacity and block floor count. Seeded battery assignment gives
five or six owners per neighborhood, totaling 55 owners, 45 PV-only prosumers and 50 consumers.
The map is generated from the same household objects used by the simulation.
`charts/data/community_layout.csv` exports cell assignments and attributes;
`charts/data/neighborhood_distribution.csv` exports group totals.

The row/column positions are for display only. There are no geographic coordinates,
road distances, electrical feeder geometry or distance-based restrictions in this
model. Membership defines eligible P2P partners, regardless of positions on this
schematic. The layout does not change ownership or the simulation results. Other
configured group sizes render as one row per group and may not form a square.
Regenerate with `python main.py --include-priority` (unless `--no-charts` is used).

## Configuration

`src/config.py` holds every setting and its default value in frozen, validated
dataclasses, including the building type shares, geometry and load archetypes.
`presets/` holds ready-made JSON overrides. Supply a partial JSON object to override
only the fields needed:

```json
{
  "simulation": {"random_seed": 123, "hours": 24},
  "buildings": {"types": {"school": {"weekend_multiplier": 0.1}}},
  "market": {"grid_import_tariff_eur_kwh": 0.30},
  "regulator": {"guidance_strength": 0.65}
}
```

Supported sections are `simulation`, `households`, `forecast`, `market`,
`regulator`, `blockchain`, `buildings` and `demand_response`. Unknown fields/sections and invalid values fail
with an error. `simulation.battery` holds nested battery specifications. Equal
neighborhood sizes are required. Duration is configurable in hourly steps;
non-hourly time steps are explicitly rejected by this first hourly input model.
All prices are EUR/kWh, quantities kWh, power kW and SOC a fraction of capacity.

## Inputs and forecasting

**Weather, home consumption and prices are 2025 data; supermarkets and schools are
estimates.** Every input row carries an explicit source label. Sources and licences are
in [data/raw/PROVENANCE.md](data/raw/PROVENANCE.md):

- weather: Open-Meteo reanalysis for Turin (EPW file);
- houses and flats: ARERA mean hourly consumption, province of Turin, by month and day type;
- prices: day-ahead market, NORD zone (source: Gestore dei Mercati Energetici S.p.A.).
  The GME file is not in the repository: download `Anno2025.zip` from the GME site, then run
  `python scripts/extract_gme_prices.py Anno2025.zip` once (needs `openpyxl`);
- supermarkets and schools: engineering estimates, because no official hourly data was
  found. They are about 85% of the demand on the default day.

The area is **Turin (Torino)**, 45.07 N 7.69 E. The default day is Monday 11 May 2026
with a fixed UTC+02:00 offset. Sunlight comes from
`data/raw/Turin_2025_openmeteo.epw` (Open-Meteo, hourly): the simulator takes the
hour with the same month, day and time, so 11 May 2026 uses the light of 11 May
2025. It is not a forecast for that date, nor a weather-station measurement.

Each hour, the direct and diffuse light of the file is moved onto every panel from
the sun position and the panel tilt (houses 20°, blocks/schools 15°, supermarkets 10°,
all facing south). With `"forecast": {"weather_epw": null}` the simulator uses the
synthetic clear-sky model with a seeded cloud factor instead. PV energy =
installed kW × panel light / 1000 × 0.75 × step hours, capped at installed
capacity. June 2025 gives 4.82 kWh per kW per day at 20° (PVGIS long-term: 4.87),
and the default day (11 May) 4.87. See `docs/building_model.md` for sources.
Supermarket and school demand depends on building type, size, residential units or floor area, opening
hours, weekdays/weekends and seeded daily variation. See the building-model guide.
School holidays and weather-sensitive HVAC demand are not modeled.
Reference prices are averages of **only pre-start historical observations** for
each hour of day: by default the 14 days before the start, from the same days of 2025. At least one
pre-start observation for every hour of day is required; future observations
cannot affect forecasts.

To use other data, supply `forecast.weather_epw` or `forecast.weather_csv`, `forecast.demand_csv`, and/or
`forecast.historical_prices_csv`. Mixed real/synthetic inputs keep separate source
labels. See [input formats](docs/input_formats.md) for columns, units, coverage and
forecast provenance requirements. This version does not automatically download
or calibrate historical datasets. Timestamps include a UTC offset; use one
consistent fixed offset per experiment. Seasonal daylight and named-zone DST
calendars are not inferred automatically.

## Battery and market assumptions

The original brief described 100 households. The accepted extension uses 100
prosumer meters plus 50 consumer meters while retaining 10 equal groups, 55 battery owners,
24 hourly steps, funded P2P rewards and 10 proof-of-stake validators. Building-type
composition and sizing are modeling assumptions, configurable for sensitivity tests.
Suggested battery values and the following behavioral defaults are engineering
choices, not separately verified professor requirements.

- Battery defaults: 10 kWh, 3 kW charge/discharge, 95% efficiency each way,
  initial SOC 20%, allowed SOC 10–90%. Type scales of 1/4/10/6 for house/block/shop/school
  multiply both base capacity and power; these are engineering defaults.
- Stored energy changes by `charge × efficiency − discharge / efficiency`.
  Charge/discharge columns are measured on the household AC side. Losses are
  exported separately. Charging uses only the owner's remaining PV; discharge
  only covers the owner's current demand. No simultaneous charge/discharge,
  grid charging, P2P charging, or stored-energy sales are allowed.
- In A/B, surplus charges before P2P. In E/F, surplus is offered to P2P first,
  then unsold owner PV charges before the aggregator. Initial battery energy is
  an exogenous inventory. Compare final inventory as well as electricity costs.
- Original offers multiply the reference forecast by each household's fixed
  bid/ask parameter, clipped to configurable limits. Default offer bounds are
  EUR 0.06–0.30/kWh, equal to external export/import tariffs. Negative historical
  reference prices are valid inputs but behavioral offers remain within bounds.
- Neighborhood buyers take turns in seeded random order. Each buyer buys from the
  cheapest seller in its group first, then the next cheapest, until its need is met
  or the next ask is above its bid (simple price sorting, as suggested in the brief).
  P2P pays the seller ask. The aggregator
  sorts ascending asks and descending bids, with household ID as a tie-breaker,
  and pays the midpoint. Remaining balances settle with the grid.
- The regulator blends original offers toward `1.04 × reference` for bids and
  `0.96 × reference` for asks, with default guidance strength 0.65. Guidance
  affects P2P only; the aggregator uses original offers. This fixed heuristic
  encourages compatible offers and is not a global optimization guarantee.
- Opening funds below EUR 1 give no reward; EUR 1 to below EUR 5 give EUR 0.01/kWh;
  EUR 5 or above give EUR 0.02/kWh. The tier stays fixed for the hour. A full
  reward for the proposed feasible quantity must be reserved before a discounted
  quote. The adjusted ask equals guided ask minus 50% of the rate; the seller
  receives trade payment plus the full reward. Guidance leaves price headroom
  for the discount. Unfunded proposals keep the guided prices without a reward;
  there are no partial-quantity subsidies. Rejected proposals release funds.
- Grid imports and exports each incur EUR 0.01/kWh when regulated. There are no
  internal-market fees. Fees enter the fund after settlement and become usable
  in the next hour. Initial fund is EUR 0. Only P2P sellers receive rewards.
- Three optional regulator rules are off by default: `fee_scope: "missed_local"`
  charges only grid energy a neighbor could have traded that hour;
  `reward_mode: "budget_sized"` sets the rate from the fund and the P2P energy
  possible that hour, up to `max_reward_eur_kwh`; `refund_leftover: true` returns
  the fund to P2P traders at the end of each day.
- Household cash accounts may pay for electricity without a starting-cash limit.
  Every movement has a payer/payee. EUR calculations use floating point without
  per-trade cent rounding, with conservation checks at numerical tolerance.
- Batteries have no capital/degradation cost in this version. The model excludes
  power flow, feeder constraints, tax, strategic learning and physical networking.
  The blockchain logs trades independently and does not set quantities or prices.

## KPIs and accounting

Primary KPI: `100 × P2P kWh / surplus available after self-balancing`.
A zero denominator is JSON `null`, not a fabricated zero. For P2P-priority charging,
the denominator is surplus offered before P2P and before deferred charging.
Always compare P2P kWh and **PV surplus before battery charging** alongside shares.
`p2p_to_grid_exports_ratio` is dimensionless and is also null for zero exports.

Household net cost is purchases minus sale revenue, plus fees minus rewards.
Internal P2P/aggregator payments cancel when aggregated over households.
Household-plus-regulator net cost subtracts the change in regulator funds from
household cost and equals net external-grid payments. A growing regulator fund
therefore increases households' payments without constituting money destruction.
Initial/final battery inventory and all conversion losses are explicitly reported.
No monetary value is assigned to that inventory.

The simulator checks each household hourly:
`PV + battery discharge + purchases = demand + battery charge + sales`.
Storage changes reconcile with charging/discharging losses. Community totals obey
`PV + grid imports + initial stored = demand + grid exports + final stored + losses`.
Both household flows and full cash movements must reconcile before outputs pass.

## Output files

- `inputs/households.csv`: aggregate meter identities, building types, roof/floor
  geometry, home counts, panel tilt, groups, PV, ownership, type-specific battery specs,
  weekday/weekend profiles and offer parameters.
- `inputs/hourly_inputs.csv`: all building-hour records and source labels.
- `charts/building_type_profiles.png/.svg`: mean hourly demand and PV per building
  type, backed by `charts/data/building_type_hourly.csv` and `building_type_summary.csv`.
- `comparison.csv` / `comparison.json`: scenario KPIs and shared input hash.
- `discussion.md`: computed comparisons and limitations, without forced improvement.
- `charts/*.png` / `*.svg`: P2P, grid/aggregator, costs, fund, storage/surplus and SOC.
  Additional views show hourly PV/demand and P2P, surplus destinations, household
  cost distributions, regulation differences, battery flows and transaction prices.
  `charts/data/*.csv` contains the exact data behind these additional charts.
  Surplus destinations include deferred battery charging for E/F; their stacked
  totals equal the surplus offered before P2P. Regulation differences are shown
  only when both members of a scenario pair were run. Household box plots show
  medians/quartiles with 1.5-IQR whiskers. Transaction prices exclude rewards.
  Regenerate every chart with `python main.py --include-priority`.
- Each scenario folder contains `summary.json`, `household_hourly.csv`,
  `household_costs.csv`, `community_hourly.csv`, `transactions.csv`,
  `cash_ledger.csv`, `regulator_hourly.csv`, `reward_reservations.json`, and
  `blockchain.json`. `summary.json` records exact configuration and provenance.
- `blockchain.json` contains validators, initial and final stakes, slashing events
  and all hourly blocks. The first block references 64 zero characters, without an
  extra genesis block. Proof-of-stake: 10 validators with stakes from EUR 100 down
  to EUR 10. Each hour a proposer is drawn with probability proportional to stake,
  seeded by the previous block hash so anyone can recompute the draw. The other
  validators check the proposer, link, hash and the hour's agreed trades; a block
  is added when validators holding at least 2/3 of the stake approve. A refused
  proposer loses `slash_fraction` (50%) of its stake and a new proposer is drawn.
  This is not a physical network or a cryptocurrency, and stakes never enter the
  cash ledger.

## Team guides

Two PDFs in `docs/smart_grids_team_guide/`, **for the team only: leave them out of the delivery ZIP**.

- `system_guide.pdf`: architecture, rules, results, weak points, questions the professor may ask.
- `code_guide.pdf`: which file does what, one hour in the code, output files, every setting.

They share `guide_style.tex`; the settings tables are in `settings_reference.tex`. Rebuild the
charts (from the saved results, day and week) and the PDFs with:

```bash
python scripts/build_report_figures.py
cd docs/smart_grids_team_guide && latexmk -pdf system_guide.tex code_guide.tex
```

Numbers in the text do not update by themselves: after a new run, correct them by hand.
After a code change, check the code excerpts and their line numbers too.

## Project structure

`src/` holds the settings and one module per simulation concern; `presets/` holds JSON overrides;
`data/` reserves raw/processed datasets; `results/`
holds actual runs; `docs/` explains the models and input formats and holds the team guides; `scripts/` independently
verifies exported results. `main.py` is the command-line entry point. No placeholder
simulation modules remain.

## Submission

The supplied brief specifies ZIP submission by **8 January 2027**, with a live
presentation after the Christmas break on a date to be confirmed by the professor.
Runnable source, dependencies, configuration, documentation and current
results remain in the project folder. ZIP packaging and presentation work are
deferred. No submission is sent automatically.
