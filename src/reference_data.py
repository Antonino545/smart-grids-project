"""Load the 2025 reference data for Turin: household consumption (ARERA) and hourly prices."""

import csv
from datetime import datetime, timedelta, timezone
from math import isfinite
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ITALY_STANDARD_TIME = timezone(timedelta(hours=1))
DAY_TYPES = ("weekday", "saturday", "sunday")


def resolve_data_path(path: str | Path) -> Path:
    """Relative paths are searched in the working directory, then in the project folder."""
    path = Path(path)
    return path if path.is_absolute() or path.exists() else PROJECT_ROOT / path


def load_domestic_profiles(path: str | Path, month: int) -> dict[str, dict[str, tuple[float, ...]]]:
    """Mean kWh per home and hour in one month: {supply class: {"weekday"/"weekend": 24 values}}.

    The weekend is the mean of Saturday and Sunday.
    """
    values: dict[tuple[str, str, int], float] = {}
    with resolve_data_path(path).open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if int(row["month"]) != month:
                continue
            key = (row["supply_class_kw"], row["day_type"], int(row["hour"]))
            value = float(row["kwh_per_home"])
            if key in values or not isfinite(value) or value <= 0:
                raise ValueError(f"Duplicate or invalid domestic consumption: {key}")
            values[key] = value
    classes = {supply_class for supply_class, _, _ in values}
    if not classes or len(values) != len(classes) * len(DAY_TYPES) * 24:
        raise ValueError(f"Domestic consumption must cover 24 hours of every day type in month {month}.")
    return {name: {"weekday": tuple(values[name, "weekday", hour] for hour in range(24)),
                   "weekend": tuple((values[name, "saturday", hour] + values[name, "sunday", hour]) / 2
                                    for hour in range(24))}
            for name in classes}


class PriceYear:
    """One calendar year of hourly prices, looked up by month, day and hour; the year is ignored."""

    def __init__(self, path: str | Path) -> None:
        self._prices: dict[tuple[int, int, int], float] = {}
        with resolve_data_path(path).open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                timestamp = datetime.fromisoformat(row["timestamp"])
                price = float(row["price_eur_kwh"])
                if timestamp.tzinfo is None:
                    raise ValueError("Price timestamps must include a UTC offset.")
                key = self._key(timestamp)
                if key in self._prices or not isfinite(price):
                    raise ValueError(f"Duplicate or invalid price at {row['timestamp']}")
                self._prices[key] = price

    @staticmethod
    def _key(timestamp: datetime) -> tuple[int, int, int]:
        local = timestamp.astimezone(ITALY_STANDARD_TIME)
        return local.month, local.day, local.hour

    def at(self, timestamp: datetime) -> float:
        month, day, hour = self._key(timestamp)
        if (month, day) == (2, 29) and (month, day, hour) not in self._prices:
            day = 28
        if (month, day, hour) not in self._prices:
            raise ValueError(f"Missing price for {timestamp.isoformat()}")
        return self._prices[month, day, hour]
