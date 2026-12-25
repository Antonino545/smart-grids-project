"""Deterministic community generation; ownership stays fixed across experiments."""

import csv
import json
from dataclasses import asdict, dataclass
from math import exp
from random import Random

from src.config import BuildingSettings
from src.building_profiles import assign_building_types, building_attributes, load_domestic_load
from pathlib import Path

from src.config import BatterySettings, HouseholdSettings, SimulationSettings


@dataclass(frozen=True)
class Household:
    household_id: str
    group_id: int
    pv_capacity_kw: float
    battery: BatterySettings | None
    demand_profile_kwh: tuple[float, ...]
    bid_multiplier: float
    ask_multiplier: float
    building_type: str = "legacy_house"
    roof_area_m2: float = 0.0
    floors: int = 1
    floor_area_m2: float = 0.0
    homes: int = 1
    usable_roof_fraction: float = 0.0
    panel_tilt_deg: float = 20.0
    panel_azimuth_deg: float = 0.0
    weekend_demand_profile_kwh: tuple[float, ...] | None = None
    daily_variation_fraction: float = 0.0
    participant_role: str = "prosumer"
    demand_source: str = "synthetic_household_profile"

    @property
    def has_battery(self) -> bool:
        return self.battery is not None


def generate_households(
    settings: SimulationSettings, parameters: HouseholdSettings | None = None,
    buildings: BuildingSettings | None = None, month: int = 6,
) -> list[Household]:
    """The month selects the measured domestic consumption."""
    parameters = parameters or HouseholdSettings()
    buildings = buildings or BuildingSettings()
    rng = settings.create_random_generator()
    per_group, remainder = divmod(settings.battery_household_count, settings.group_count)
    extra_groups = set(rng.sample(range(settings.group_count), remainder))
    owners = set()
    for group in range(settings.group_count):
        indices = range(group * settings.households_per_group, (group + 1) * settings.households_per_group)
        owners.update(rng.sample(list(indices), per_group + (group in extra_groups)))
    if buildings.enabled:
        kinds = assign_building_types(settings, buildings)
        domestic_load = load_domestic_load(buildings, month)
        attribute_rng = Random(settings.random_seed + 4000)
        households = []
        for index, kind in enumerate(kinds):
            attrs = building_attributes(kind, buildings, parameters, settings.battery if index in owners else None,
                                        attribute_rng, domestic_load)
            households.append(Household(
                household_id=f"H{index + 1:03d}", group_id=index // settings.households_per_group + 1,
                bid_multiplier=attribute_rng.uniform(parameters.bid_multiplier_min, parameters.bid_multiplier_max),
                ask_multiplier=attribute_rng.uniform(parameters.ask_multiplier_min, parameters.ask_multiplier_max), **attrs))
        return households + generate_consumers(settings, parameters, buildings, domestic_load)
    households = []
    for index in range(settings.household_count):
        daily_demand = rng.uniform(parameters.daily_demand_min_kwh, parameters.daily_demand_max_kwh)
        shift = rng.uniform(-parameters.profile_shift_max_hours, parameters.profile_shift_max_hours)
        weights = [
            (parameters.base_demand_weight
             + parameters.morning_peak_weight * exp(-((hour - parameters.morning_peak_hour - shift)
                                                     / parameters.morning_peak_width_hours) ** 2)
             + parameters.evening_peak_weight * exp(-((hour - parameters.evening_peak_hour - shift)
                                                     / parameters.evening_peak_width_hours) ** 2))
            * rng.uniform(1 - parameters.profile_noise_fraction, 1 + parameters.profile_noise_fraction)
            for hour in range(24)
        ]
        profile = tuple(daily_demand * weight / sum(weights) for weight in weights)
        households.append(Household(
            household_id=f"H{index + 1:03d}",
            group_id=index // settings.households_per_group + 1,
            pv_capacity_kw=rng.uniform(parameters.pv_capacity_min_kw, parameters.pv_capacity_max_kw),
            battery=settings.battery if index in owners else None,
            demand_profile_kwh=profile,
            bid_multiplier=rng.uniform(parameters.bid_multiplier_min, parameters.bid_multiplier_max),
            ask_multiplier=rng.uniform(parameters.ask_multiplier_min, parameters.ask_multiplier_max),
        ))
    return households


def generate_consumers(settings, parameters, buildings, domestic_load=None) -> list[Household]:
    """Append demand-only meters without redrawing any original prosumer property."""
    count = buildings.consumer_count
    if count % settings.group_count:
        raise ValueError("Consumer count must divide evenly among neighborhoods.")
    exact = {kind: spec.share * count for kind, spec in buildings.types.items()}
    counts = {kind: int(value) for kind, value in exact.items()}
    order = sorted(exact, key=lambda kind: (-(exact[kind] - counts[kind]), kind))
    for kind in order[:count - sum(counts.values())]:
        counts[kind] += 1
    kinds = [kind for kind in buildings.types for _ in range(counts[kind])]
    rng = Random(settings.random_seed + 6000)
    rng.shuffle(kinds)
    consumers = []
    for index, kind in enumerate(kinds):
        attrs = building_attributes(kind, buildings, parameters, None, rng, domestic_load)
        attrs["pv_capacity_kw"] = 0.0
        consumers.append(Household(
            household_id=f"H{settings.household_count + index + 1:03d}",
            group_id=index % settings.group_count + 1,
            bid_multiplier=rng.uniform(parameters.bid_multiplier_min, parameters.bid_multiplier_max),
            ask_multiplier=rng.uniform(parameters.ask_multiplier_min, parameters.ask_multiplier_max),
            participant_role="consumer", **attrs))
    return consumers


def export_households(households: list[Household], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for household in households:
        row = {
            "household_id": household.household_id, "group_id": household.group_id,
            "participant_role": household.participant_role,
            "building_type": household.building_type, "roof_area_m2": household.roof_area_m2,
            "floors": household.floors, "floor_area_m2": household.floor_area_m2,
            "demand_source": household.demand_source, "homes": household.homes, "usable_roof_fraction": household.usable_roof_fraction,
            "panel_tilt_deg": household.panel_tilt_deg, "panel_azimuth_deg": household.panel_azimuth_deg,
            "daily_variation_fraction": household.daily_variation_fraction,
            "weekend_demand_profile_kwh": json.dumps(household.weekend_demand_profile_kwh),
            "pv_capacity_kw": household.pv_capacity_kw, "has_battery": household.has_battery,
            "bid_multiplier": household.bid_multiplier, "ask_multiplier": household.ask_multiplier,
            "demand_profile_kwh": json.dumps(household.demand_profile_kwh),
        }
        row.update({f"battery_{key}": value for key, value in asdict(BatterySettings()).items()})
        if household.battery:
            row.update({f"battery_{key}": value for key, value in asdict(household.battery).items()})
        else:
            for key in asdict(BatterySettings()):
                row[f"battery_{key}"] = ""
        rows.append(row)
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
