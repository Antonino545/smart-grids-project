# Code change log

Code changes only (no results, docs or report). Newest first.

## 2026-12-26 — Script for the charts of the team guides

**Files.**
- `scripts/build_report_figures.py` — new: draws the 12 charts of the two team guides from the saved results (day, week and `results/reward_levels.csv`). It does not run simulations.

## 2026-12-26 — Unrewarded trades use the plain guided price; reward comparison script

**Problem.** When a reward is active, sellers' asks are raised so that the reward discount cannot go below the minimum price. If the fund could not pay the reward for a trade, the raised ask was kept without the discount, so trades failed for no reason. This contradicted the rule that an empty fund only removes the reward.

**Files.**
- `src/regulator.py` — `guide()` remembers the ask without the raise; `quote()` uses it when the reward cannot be paid.
- `scripts/compare_rewards.py` — new: runs scenario B over the week with rewards from 0 to EUR 0.08/kWh and writes `results/reward_levels.csv`.

**Checked.** With the default rewards the fund always covers them: all CSV results of the 12 one-day and 6 week scenarios are unchanged, and all pass `scripts/verify_results.py`. With a EUR 0.08 reward the P2P share goes from 48.1% to 60.5%.

## 2026-12-26 — Default day moved to 11 May

**Why.** The default day was 15 June, when lessons in Piedmont are over but the model keeps schools open. It is now Monday 11 May, the first day of the week shown in the slides.

**Files.**
- `src/config.py` — `forecast.start_timestamp` is 2026-05-11. Nothing else in the model changed.

**Checked.** The week results are unchanged. All 12 one-day scenarios (fixed and shifted demand) pass `scripts/verify_results.py`.

## 2026-12-26 — Seven-day runs and faster simulation

**Why.** The slides now show one week. The price forecast was computed once at the start, and long runs were slow because the same records were scanned again and again.

**Files.**
- `presets/week.json` — new. 168 hours, 11-17 May. May instead of June because lessons in Piedmont end around 10 June, while the model keeps schools open on weekdays. No holidays; sunlight close to the May average.
- `src/forecasting.py` — with the price-year file, a new forecast is made every midnight from the previous 14 days.
- `src/output.py`, `src/ledger.py`, `scripts/verify_results.py` — records are grouped once instead of rescanned.
- `src/market.py`, `src/blockchain.py` — records are built directly instead of deep-copied.
- `src/simulator.py` — validators still check every block when it is minted; the whole chain is replayed once at the end instead of every hour.
- `src/experiments.py` — runs longer than one day use one process per scenario.
- `docs/smart_grids_team_guide/main.tex` — new section on the May week; code excerpts and validation text updated.

**Checked.** Week: 212 s to 15 s; its verification: 402 s to 2 s. All numeric outputs are identical to the slow version, and the one-day results are unchanged. All six week scenarios pass `verify_results.py`, which still rejects an altered payment.

**May and June differ.** Without the regulator the P2P share is 39% in the May week and 18% in the June week. In May the midday reference price (0.035-0.048 EUR/kWh) is below the 0.06 floor, so bids and offers meet at the floor. The May week with June prices gives 18% again. With the regulator the share is 66% in May and 63% in June.

## 2026-12-25 — Home consumption and prices from 2025 data

**Why.** Home demand and price history were synthetic. They now come from ARERA (province of Turin) and from the GME day-ahead market (NORD zone).

**Files.**
- `data/raw/arera_torino_2025_domestic_hourly.csv` — new default data; sources in `data/raw/PROVENANCE.md`.
- `scripts/extract_gme_prices.py` — new. Builds the local, git-ignored GME price file, which is the default price source; without it the simulation stops with an explanation.
- `src/reference_data.py` — new. Reads both files; the price year is looked up by month, day and hour.
- `src/building_profiles.py`, `src/households.py` — homes use the ARERA level and shape for the start month; seeded draws keep buildings different and all other building properties unchanged. New `demand_source` per meter.
- `src/forecasting.py`, `src/experiments.py` — price history from the price year; source labels per meter.
- `src/config.py` — new `forecast.price_year_csv`, `buildings.domestic_load_csv` and `supply_class_kw` per building type; `null` restores the synthetic data.

**Checked.** With both paths set to `null` the inputs are identical to the previous version (same SHA-256). All 12 scenarios pass `scripts/verify_results.py`.

## 2026-12-25 — Weather from the Turin 2025 EPW file

**Why.** Sunlight was synthetic (clear sky times a random cloud factor). It now comes from hourly 2025 data for Turin.

**Files.**
- `data/raw/Turin_2025_openmeteo.epw` — new default weather; source in `data/raw/PROVENANCE.md`.
- `src/weather.py` — new. Reads the EPW radiation and finds the hour by month, day and time.
- `src/solar.py` — `hourly_plane_from_radiation` moves direct and diffuse light onto a tilted panel.
- `src/forecasting.py` — uses the EPW by default (`weather_source = epw_weather_year`); a weather CSV still takes precedence.
- `src/config.py` — new `forecast.weather_epw`; `null` restores the synthetic weather.
- `src/experiments.py`, `src/building_charts.py` — notes no longer call the weather synthetic.

## 2026-12-21 — Settings merged into `src/config.py`, tests removed

**Files.** (commit `0b85945`)
- `src/config.py` — new home of all settings and defaults, from `config/settings.py`, `config/buildings.py`, `config/demand_response.py` and `config/default.json`, which were removed.
- `presets/` — the three JSON presets moved here from `config/`.
- `main.py` — builds the defaults from the dataclasses, then merges the optional JSON override.
- `tests/` — removed, so the test files named in older entries no longer exist.

## 2026-12-20/21 — Scenarios G–L removed

**Files.** Only scenarios A–F remain in `src/experiments.py` (commits `3311b00`, `4126d69`, `c1ebf8c`). Older entries that mention G–L describe the code before this change.

## 2026-12-04 — Stale comment in experiments.py corrected

**Files.** `src/experiments.py` — the comment above `REGULATOR_OVERRIDES` gave B's grid energy as 17,959 kWh; after the local-market change it is 15,307 kWh (15,121 imported + 186 exported). Comment only; no behaviour change.

## 2026-12-04 — Report generator updated for the new results

**Why.** The results were regenerated after the aggregator fix and the proof-of-stake switch. Some report text was no longer true, and the report had no check against the project directives or the course theory.

**Files.**
- `scripts/report_compliance.py` — new. Adds page 34 (what changed since the previous report; each directive with its evidence from the saved results) and page 35 (per-meter and per-trade checks over all scenarios; where the model departs from the course theory). Every number is read from `results/`.
- `scripts/create_report.py` — calls the new pages; aggregator description now says it clears all remaining surplus against all remaining shortage; page 26 text for scenario I handles zero fees; Python version read from the validation record; page 1 guide mentions pages 34–35.
- `scripts/report_scenario_l.py` — the robustness reading now uses the computed win rates instead of a fixed sentence ("change sign between seeds" was no longer true for P2P).

**Checked.** Report builds at 35 pages with no overflow, in PDF and LaTeX. `tests/test_report_parameters.py` passes. `docs/current_validation.json` re-recorded: 115 tests passed, all 12 fixed-demand and 12 demand-response scenarios verified.

## 2026-12-04 — Blockchain switched from proof-of-work to proof-of-stake

**Why.** In the old proof-of-work chain the 10 miners did not compete: one loop tried nonces and the winner was simply `nonce % 10`, and no other miner checked the block. The team chose proof-of-stake, which the project directives allow, instead of fixing the miner competition.

**How it works now.**
- 10 validators (`validator-01` … `validator-10`) with stakes decreasing linearly from EUR 100 to EUR 10.
- Each hour a proposer is drawn with probability proportional to stake. The draw is seeded by the previous block hash, the hour and the attempt number, so any validator can recompute it.
- The other validators check the proposal: right proposer, link to the previous block, SHA-256 hash, and that the block contains exactly the hour's agreed P2P and aggregator trades.
- The block is added when validators holding at least 2/3 of the total stake approve.
- If the proposal is refused, the proposer loses `slash_fraction` (50%) of its stake and a new proposer is drawn for the same hour.
- `validate()` replays all of it: proposer draws, slashing events, approvals, hashes, links, timestamps and journal coverage.
- Stakes are validator deposits only: they never enter the cash ledger and do not change trades, prices or energy.

**Files.**
- `src/blockchain.py` — rewritten for proof-of-stake: `Block` now has `validator_id`, `attempt` and `approvals` instead of `miner_id` and `nonce`; `mine_hour` replaced by `mint_hour`; new `select_validator`, `propose`, `verify_proposal`; `as_dict` exports validators, initial/final stakes and slashing events.
- `config/settings.py` — `BlockchainSettings` fields `miner_count`, `hash_prefix`, `max_nonce_attempts` replaced by `validator_count` (minimum 10, as the directives require), `stake_max_eur`, `stake_min_eur`, `slash_fraction`.
- `config/default.json` — `blockchain` section updated to the new fields.
- `src/simulator.py` — calls `mint_hour` instead of `mine_hour`.
- `scripts/verify_results.py` — loads slashing events and checks validator IDs and stakes instead of miner IDs.
- `scripts/report_parameters.py` — parameter guide documents the four new fields (total documented parameters 181 → 182).
- `scripts/create_report.py` — report text describes proof-of-stake instead of proof-of-work.
- `tests/test_blockchain.py` — rewritten: 10 validators, linkage, coverage, tampering, wrong proposer, too few approvals, stake-weighted draw, 24-hour chain, slashing of a dishonest proposer.
- `tests/test_report_parameters.py` — expected parameter count 181 → 182.

**Checked.** 115 tests pass. Full A–L run: every chain valid, no slashing (all validators are honest), all 10 validators approve every block; trades and costs are identical to the run before this change. `scripts/verify_results.py` passes on the exported files. Saved `results/` and the PDF report still describe proof-of-work until regenerated, and the report build will fail until `results/` is regenerated (the saved configuration still has the old blockchain fields).

## 2026-12-04 — Local market no longer refuses trades that beat the grid

**Problem.** The aggregator matched a buyer and a seller only if the buyer's bid was at least the seller's ask. Bids and asks come from fixed multipliers (bid 0.7–1.15 × reference, ask 0.9–1.35 × reference), so many pairs never matched. Both sides then went to the grid: the seller exported at EUR 0.06/kWh while the buyer imported at EUR 0.30/kWh in the same hour. In scenario A, 2,257 of the 2,443 kWh exported were sold in hours when other members were importing.

**Fix.** The local market is the last step before the grid, and `MarketSettings` already forces every offer to lie between the export and import tariffs. So the midpoint price of any pair pays the seller at least the export tariff and costs the buyer at most the import tariff: every match beats the grid for both. The aggregator now matches all remaining surplus with all remaining shortage. Bids and asks still set the matching order (highest bid first, lowest ask first) and the midpoint price.

**Files.**
- `src/aggregator.py` — removed the `bid < ask` stop condition; added a docstring explaining why.
- `tests/test_settlement.py` — updated `test_aggregator_priorities_midpoint_and_cross_group` (B2 now buys 2 kWh from S2 at EUR 0.21 instead of both using the grid); added `test_aggregator_never_leaves_import_and_export_in_the_same_hour`.

**Note.** The removed rule was a deliberate team design from the first commit (`c3055af`): bid/ask mismatches were the problem the regulator's price guidance was meant to solve. The change was kept on 2026-12-04 by decision of the user; the team should agree with it, since it changes the project's main conclusion.

**Checked.** 112 tests pass. Scenario A: grid exports 2,443 → 186 kWh, same-hour import/export overlap 2,257 → 0 kWh. Saved `results/`, README numbers and the PDF report were not regenerated and still show the old behaviour.
