# Input data provenance

## Turin_2025_openmeteo.epw

- Content: hourly weather for Turin (45.07 N, 7.69 E, 239 m), 1 January - 31 December 2025, UTC+1.
- Source: Open-Meteo (open-meteo.com), model `best_match`, licence CC BY 4.0; contains
  modified Copernicus Climate Change Service information. Exported by the Smart Building
  Educational Platform, as stated in the file header.
- Added to the project: 25 December 2026, unmodified.
- Nature: reanalysis, not a weather station and not a forecast. The simulator reuses the
  2025 calendar day as the weather of the same day in the simulated year.
- Used columns: global horizontal, direct normal and diffuse horizontal radiation.

## arera_torino_2025_domestic_hourly.csv

- Content: mean hourly electricity taken from the grid per domestic customer, province of
  Turin, resident customers, all markets, by month, contract power class and day type, 2025.
- Source: ARERA, "Analisi dei consumi dei clienti domestici"
  (https://www.arera.it/dati-e-statistiche/dettaglio/analisi-dei-consumi-dei-clienti-domestici),
  files `Dati_provincia_2025_-_Parte_IV.zip` and `..._Parte_VI.zip`, downloaded 25 December 2026.
- Changes: only the Turin rows for residents were kept; hours renumbered from 1-24 to 0-23;
  values rounded to 6 decimals; labels translated.
- Limits: a mean over customers with hourly meters, not single homes. Self-consumed PV is not included.

## gme_nord_2025_day_ahead_prices.csv (local only, not in git)

- Content: hourly day-ahead price of the NORD zone (Turin is in this zone), 2025, EUR/kWh.
- Source: Gestore dei Mercati Energetici S.p.A., `Anno2025.zip`, workbook `Anno 2025_12_60.xlsx`,
  sheet `Prezzi-Prices`. From October 2025 GME computes hourly values from 15-minute prices.
- Changes: `scripts/extract_gme_prices.py` keeps the NORD column, divides EUR/MWh by 1000 and
  writes timestamps in UTC+1.
- Terms: personal, non-commercial use only, naming the source. Neither the archive nor this file
  is distributed with the project.
