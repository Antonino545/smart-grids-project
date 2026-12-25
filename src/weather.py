"""Read hourly solar radiation from an EnergyPlus weather file (EPW)."""

import csv
from datetime import datetime, timedelta, timezone
from math import isfinite
from pathlib import Path
from typing import NamedTuple

from src.reference_data import resolve_data_path

HEADER_LINES = 8
MISSING = 9999
MAX_SITE_DISTANCE_DEG = 0.5


class Radiation(NamedTuple):
    """Hourly-mean radiation in W/m2."""
    global_horizontal: float
    direct_normal: float
    diffuse_horizontal: float


class EpwWeather:
    """One calendar year of radiation, looked up by month, day and hour.

    EPW rows use local standard time and hour 1 covers 00:00-01:00. The year of the
    file is ignored, so a 2025 file can supply the weather of a 2026 simulation day.
    """

    def __init__(self, path: str | Path) -> None:
        path = resolve_data_path(path)
        with path.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.reader(handle))
        if len(rows) <= HEADER_LINES or rows[0][0] != "LOCATION":
            raise ValueError(f"Not an EPW file: {path}")
        self.latitude_deg, self.longitude_deg = float(rows[0][6]), float(rows[0][7])
        self.timezone = timezone(timedelta(hours=float(rows[0][8])))
        self._hours: dict[tuple[int, int, int], Radiation] = {}
        for row in rows[HEADER_LINES:]:
            if not row:
                continue
            key = (int(row[1]), int(row[2]), int(row[3]) - 1)
            radiation = Radiation(*(float(value) for value in row[13:16]))
            if key in self._hours:
                raise ValueError(f"Duplicate EPW hour (month, day, hour): {key}")
            if not all(isfinite(value) and 0 <= value < MISSING for value in radiation):
                raise ValueError(f"Missing or invalid EPW radiation at (month, day, hour): {key}")
            self._hours[key] = radiation

    def check_site(self, latitude_deg: float, longitude_deg: float) -> None:
        """Reject a file from another place: its light would not match the sun position."""
        if (abs(latitude_deg - self.latitude_deg) > MAX_SITE_DISTANCE_DEG
                or abs(longitude_deg - self.longitude_deg) > MAX_SITE_DISTANCE_DEG):
            raise ValueError("The EPW location does not match forecast.latitude_deg/longitude_deg.")

    def at(self, timestamp: datetime) -> Radiation:
        """Radiation for the hour that starts at this timezone-aware instant."""
        local = timestamp.astimezone(self.timezone)
        key = (local.month, local.day, local.hour)
        if key not in self._hours and key[:2] == (2, 29):
            key = (2, 28, local.hour)  # EPW years have no 29 February
        if key not in self._hours:
            raise ValueError(f"Missing EPW weather for {timestamp.isoformat()}")
        return self._hours[key]
