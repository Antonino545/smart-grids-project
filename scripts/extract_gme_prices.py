"""Extract the hourly NORD day-ahead prices from a GME yearly archive (AnnoYYYY.zip).

Download the archive by hand from the GME site (MGP > Statistiche > Dati storici) after
accepting its terms. The archive and the extracted CSV are for local use and stay out of git.
Needs openpyxl (pip install openpyxl).

    python scripts/extract_gme_prices.py Anno2025.zip
"""

import argparse
import csv
import io
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ROME = ZoneInfo("Europe/Rome")
STANDARD_TIME = timezone(timedelta(hours=1))


def extract(archive: Path, output: Path) -> int:
    from openpyxl import load_workbook
    with zipfile.ZipFile(archive) as files:
        name = next(n for n in files.namelist() if n.endswith("_60.xlsx"))  # hourly workbook
        workbook = load_workbook(io.BytesIO(files.read(name)), read_only=True)
    rows = workbook["Prezzi-Prices"].iter_rows(values_only=True)
    column = next(rows).index("NORD")
    prices = {}
    for row in rows:
        if row[0] is None:
            continue
        # Hours count from local midnight, so clock-change days have 23 or 25 of them.
        midnight = datetime.strptime(str(int(row[0])), "%Y%m%d").replace(tzinfo=ROME)
        instant = midnight.astimezone(timezone.utc) + timedelta(hours=int(row[1]) - 1)
        if instant in prices:
            raise ValueError(f"Duplicate GME hour: {instant.isoformat()}")
        prices[instant] = float(row[column]) / 1000  # EUR/MWh to EUR/kWh
    with output.open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["timestamp", "price_eur_kwh"])
        writer.writerows([instant.astimezone(STANDARD_TIME).isoformat(), round(price, 8)]
                         for instant, price in sorted(prices.items()))
    return len(prices)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "data" / "raw" / "gme_nord_2025_day_ahead_prices.csv")
    args = parser.parse_args()
    print(f"{extract(args.archive, args.output)} hourly prices written to {args.output}")
