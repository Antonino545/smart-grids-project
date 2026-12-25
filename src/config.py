"""All simulator settings and their defaults, in one place."""

from dataclasses import dataclass, field, replace
from math import isfinite
from random import Random


# Proposed engineering defaults; no simulation runs when this module is imported.



@dataclass(frozen=True)
class BatterySettings:
    """Suggested battery specifications, not fixed professor requirements."""

    capacity_kwh: float = 10.0
    max_charge_power_kw: float = 3.0
    max_discharge_power_kw: float = 3.0
    charge_efficiency: float = 0.95
    discharge_efficiency: float = 0.95
    initial_soc: float = 0.20
    min_soc: float = 0.10
    max_soc: float = 0.90
    strategy: str = "self_consumption_first"

    def __post_init__(self) -> None:
        numeric = (self.capacity_kwh, self.max_charge_power_kw, self.max_discharge_power_kw,
                   self.charge_efficiency, self.discharge_efficiency, self.initial_soc, self.min_soc, self.max_soc)
        if not all(isfinite(value) for value in numeric):
            raise ValueError("Battery parameters must be finite.")
        if not self.capacity_kwh > 0:
            raise ValueError("Battery capacity must be positive.")
        if not (self.max_charge_power_kw > 0 and self.max_discharge_power_kw > 0):
            raise ValueError("Battery power limits must be positive.")
        if not (0 < self.charge_efficiency <= 1 and 0 < self.discharge_efficiency <= 1):
            raise ValueError("Battery efficiencies must be in (0, 1].")
        if not (0 <= self.min_soc <= self.initial_soc <= self.max_soc <= 1):
            raise ValueError("SOC must satisfy 0 <= minimum <= initial <= maximum <= 1.")
        if self.strategy not in {"self_consumption_first", "p2p_priority"}:
            raise ValueError("Battery strategy must be self_consumption_first or p2p_priority.")


@dataclass(frozen=True)
class SimulationSettings:
    """Shared experiment configuration; money in EUR, energy in kWh, power in kW."""

    household_count: int = 100
    group_count: int = 10
    battery_household_count: int = 55
    hours: int = 24
    timestep_hours: float = 1.0
    random_seed: int = 42
    log_level: str = "INFO"
    battery: BatterySettings = field(default_factory=BatterySettings)

    def __post_init__(self) -> None:
        integer_fields = (
            self.household_count, self.group_count, self.battery_household_count,
            self.hours, self.random_seed,
        )
        if any(type(value) is not int for value in integer_fields):
            raise ValueError("Community counts, hours and random seed must be integers.")
        if self.household_count <= 0 or self.group_count <= 0:
            raise ValueError("Household and group counts must be positive.")
        if self.household_count % self.group_count:
            raise ValueError("Households must divide evenly into neighborhood groups.")
        if not 0 <= self.battery_household_count <= self.household_count:
            raise ValueError("Battery household count must be between zero and household count.")
        if self.hours <= 0 or not isfinite(self.timestep_hours) or not self.timestep_hours > 0:
            raise ValueError("Simulation duration and time step must be positive.")
        if self.log_level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError("Unsupported logging level.")

    @property
    def households_per_group(self) -> int:
        return self.household_count // self.group_count

    def create_random_generator(self) -> Random:
        """Return a fresh local generator without changing global random state."""
        return Random(self.random_seed)


@dataclass(frozen=True)
class HouseholdSettings:
    pv_capacity_min_kw: float = 2.0
    pv_capacity_max_kw: float = 8.0
    daily_demand_min_kwh: float = 8.0
    daily_demand_max_kwh: float = 24.0
    bid_multiplier_min: float = 0.70
    bid_multiplier_max: float = 1.15
    ask_multiplier_min: float = 0.90
    ask_multiplier_max: float = 1.35
    base_demand_weight: float = 0.25
    morning_peak_weight: float = 0.65
    morning_peak_hour: float = 7.0
    morning_peak_width_hours: float = 2.0
    evening_peak_weight: float = 1.1
    evening_peak_hour: float = 19.0
    evening_peak_width_hours: float = 3.0
    profile_shift_max_hours: float = 1.0
    profile_noise_fraction: float = 0.25

    def __post_init__(self) -> None:
        from math import isfinite
        numeric = [getattr(self, name) for name in self.__dataclass_fields__]
        if not all(isfinite(value) and value >= 0 for value in numeric):
            raise ValueError("Household parameters must be finite and nonnegative.")
        if (self.base_demand_weight <= 0 or self.morning_peak_width_hours <= 0
                or self.evening_peak_width_hours <= 0 or self.profile_noise_fraction >= 1):
            raise ValueError("Demand baseline/peak widths must be positive and noise less than one.")
        if max(self.morning_peak_hour, self.evening_peak_hour) >= 24:
            raise ValueError("Peak hours must be in [0, 24).")
        for lower, upper in (
            (self.pv_capacity_min_kw, self.pv_capacity_max_kw),
            (self.daily_demand_min_kwh, self.daily_demand_max_kwh),
            (self.bid_multiplier_min, self.bid_multiplier_max),
            (self.ask_multiplier_min, self.ask_multiplier_max),
        ):
            if not (isfinite(lower) and isfinite(upper) and 0 < lower <= upper):
                raise ValueError("Household parameter ranges must be finite, positive and ordered.")


@dataclass(frozen=True)
class ForecastSettings:
    start_timestamp: str = "2026-06-15T00:00:00+02:00"
    # Site: Turin (Torino), Italy. Values from JRC PVGIS 5.2 for 45.07 N, 7.69 E.
    latitude_deg: float = 45.07
    longitude_deg: float = 7.686
    site_altitude_m: float = 240.0
    clear_sky_transmittance: float = 0.66
    ground_albedo: float = 0.20
    performance_factor: float = 0.75
    historical_days: int = 14
    cloud_factor_min: float = 0.65
    cloud_factor_max: float = 1.0
    # One cloud factor per day, plus at most this much hour-to-hour change (still within min/max).
    cloud_hourly_variation: float = 0.05
    historical_price_noise_eur_kwh: float = 0.01
    price_base_eur_kwh: float = 0.17
    price_amplitude_eur_kwh: float = 0.045
    # Weather source, in order: weather_csv if set, else weather_epw, else (both null) synthetic clouds.
    weather_epw: str | None = "data/raw/Turin_2025_openmeteo.epw"
    weather_csv: str | None = None
    demand_csv: str | None = None
    # Price history, in order: historical_prices_csv if set, else price_year_csv (the historical_days
    # before the start, same calendar days), else (both null) synthetic prices.
    # The GME file is local only (its terms forbid redistribution): scripts/extract_gme_prices.py builds it.
    price_year_csv: str | None = "data/raw/gme_nord_2025_day_ahead_prices.csv"
    historical_prices_csv: str | None = None

    def __post_init__(self) -> None:
        from datetime import datetime
        from math import isfinite
        numeric = (self.latitude_deg, self.longitude_deg, self.site_altitude_m,
                   self.clear_sky_transmittance, self.ground_albedo, self.performance_factor, self.cloud_factor_min, self.cloud_factor_max,
                   self.historical_price_noise_eur_kwh, self.cloud_hourly_variation)
        if not all(isfinite(value) for value in numeric):
            raise ValueError("Forecast parameters must be finite.")
        if not 0 <= self.cloud_factor_min <= self.cloud_factor_max <= 1 or self.historical_price_noise_eur_kwh < 0 or self.cloud_hourly_variation < 0:
            raise ValueError("Invalid cloud factors or price noise.")
        start = datetime.fromisoformat(self.start_timestamp)
        if start.tzinfo is None or start.minute or start.second or start.microsecond:
            raise ValueError("Start must be timezone-aware and aligned to an hour.")
        if not -90 <= self.latitude_deg <= 90 or not -180 <= self.longitude_deg <= 180:
            raise ValueError("Site latitude/longitude out of range.")
        if not 0 < self.clear_sky_transmittance < 1 or not 0 <= self.ground_albedo <= 1:
            raise ValueError("Clear-sky transmittance must be in (0, 1) and albedo in [0, 1].")
        if not 0 < self.performance_factor <= 1:
            raise ValueError("PV performance factor must be in (0, 1].")
        if type(self.historical_days) is not int or self.historical_days < 1:
            raise ValueError("At least one historical day is required.")
        if not all(isfinite(x) for x in (self.price_base_eur_kwh, self.price_amplitude_eur_kwh)):
            raise ValueError("Prices must be finite.")


@dataclass(frozen=True)
class MarketSettings:
    grid_import_tariff_eur_kwh: float = 0.30
    grid_export_tariff_eur_kwh: float = 0.06
    minimum_offer_eur_kwh: float = 0.06
    maximum_offer_eur_kwh: float = 0.30

    def __post_init__(self) -> None:
        from math import isfinite
        values = (self.grid_import_tariff_eur_kwh, self.grid_export_tariff_eur_kwh,
                  self.minimum_offer_eur_kwh, self.maximum_offer_eur_kwh)
        if not all(isfinite(value) and value >= 0 for value in values):
            raise ValueError("Tariffs and offer limits must be finite and nonnegative.")
        if not (self.grid_export_tariff_eur_kwh <= self.minimum_offer_eur_kwh
                <= self.maximum_offer_eur_kwh <= self.grid_import_tariff_eur_kwh):
            raise ValueError("Offer bounds must lie between grid export and import tariffs.")


@dataclass(frozen=True)
class RegulatorSettings:
    initial_budget_eur: float = 0.0
    grid_fee_eur_kwh: float = 0.01
    lower_tier_budget_eur: float = 1.0
    upper_tier_budget_eur: float = 5.0
    lower_reward_eur_kwh: float = 0.01
    upper_reward_eur_kwh: float = 0.02
    reward_discount_fraction: float = 0.50
    guidance_strength: float = 0.65
    guided_bid_multiplier: float = 1.04
    guided_ask_multiplier: float = 0.96
    # Policy switches. Defaults reproduce the original rules.
    # fee_scope: "all_grid" charges every grid kWh; "missed_local" charges only grid energy
    # that a neighbour in the same group could have traded in the same hour.
    fee_scope: str = "all_grid"
    # reward_mode: "tiered" uses the fixed tier rates; "budget_sized" sets each hour's rate
    # to spend the fund on that hour's possible P2P energy, capped at max_reward_eur_kwh.
    reward_mode: str = "tiered"
    max_reward_eur_kwh: float = 0.10
    # refund_leftover: at the end of each day, return the fund to meters in proportion to
    # the P2P energy each one bought or sold that day.
    refund_leftover: bool = False

    def __post_init__(self) -> None:
        from dataclasses import fields
        from math import isfinite
        numeric = [f.name for f in fields(self) if f.name not in {"fee_scope", "reward_mode", "refund_leftover"}]
        if not all(isinstance(getattr(self, name), (int, float)) and not isinstance(getattr(self, name), bool)
                   and isfinite(getattr(self, name)) and getattr(self, name) >= 0 for name in numeric):
            raise ValueError("Regulator parameters must be finite and nonnegative.")
        if self.fee_scope not in {"all_grid", "missed_local"} or self.reward_mode not in {"tiered", "budget_sized"}:
            raise ValueError("Unknown regulator fee_scope or reward_mode.")
        if type(self.refund_leftover) is not bool:
            raise ValueError("refund_leftover must be true or false.")
        if not 0 < self.lower_tier_budget_eur < self.upper_tier_budget_eur:
            raise ValueError("Reward budget thresholds must be positive and ordered.")
        if not self.lower_reward_eur_kwh <= self.upper_reward_eur_kwh:
            raise ValueError("Reward rates must be ordered.")
        if not 0 <= self.guidance_strength <= 1 or not 0 <= self.reward_discount_fraction <= 1:
            raise ValueError("Guidance and discount fractions must be in [0, 1].")


@dataclass(frozen=True)
class BlockchainSettings:
    validator_count: int = 10
    stake_max_eur: float = 100.0
    stake_min_eur: float = 10.0
    slash_fraction: float = 0.5

    def __post_init__(self) -> None:
        from math import isfinite
        # The project directives require at least 10 miners or validators.
        if type(self.validator_count) is not int or self.validator_count < 10:
            raise ValueError("At least 10 validators are required.")
        if not all(isfinite(value) for value in (self.stake_min_eur, self.stake_max_eur, self.slash_fraction)):
            raise ValueError("Stakes and slash fraction must be finite.")
        if not 0 < self.stake_min_eur <= self.stake_max_eur:
            raise ValueError("Stakes must be positive with stake_min_eur <= stake_max_eur.")
        if not 0 < self.slash_fraction <= 1:
            raise ValueError("Slash fraction must be in (0, 1].")


@dataclass(frozen=True)
class DemandResponseSettings:
    enabled: bool = False
    max_shift_hours: int = 6
    max_hourly_increase_fraction: float = 0.5
    flexible_fraction_by_type: dict[str, float] = field(default_factory=lambda: {
        "small_house": 0.20, "apartment_block": 0.15, "supermarket": 0.05, "school": 0.10})
    operating_window_by_type: dict[str, list[int]] = field(default_factory=lambda: {
        "small_house": [6, 23], "apartment_block": [6, 23],
        "supermarket": [7, 22], "school": [8, 17]})

    def __post_init__(self):
        if type(self.enabled) is not bool or type(self.max_shift_hours) is not int or not 0 <= self.max_shift_hours <= 23:
            raise ValueError("Demand response requires a boolean switch and shift distance within 0..23 hours.")
        if not isfinite(self.max_hourly_increase_fraction) or self.max_hourly_increase_fraction < 0:
            raise ValueError("Hourly load increase must be finite and nonnegative.")
        kinds = {"small_house", "apartment_block", "supermarket", "school"}
        if set(self.flexible_fraction_by_type) != kinds or set(self.operating_window_by_type) != kinds:
            raise ValueError("Demand-response settings must cover all four building types.")
        for fraction in self.flexible_fraction_by_type.values():
            if not isfinite(fraction) or not 0 <= fraction <= 1:
                raise ValueError("Flexible load fractions must lie in [0,1].")
        for window in self.operating_window_by_type.values():
            if not isinstance(window, (list, tuple)) or len(window) != 2 or any(type(h) is not int for h in window):
                raise ValueError("Operating windows must contain two integer hours.")
            if not 0 <= window[0] < window[1] <= 24:
                raise ValueError("Operating windows must be ordered within one day.")


# Building archetypes for a Turin (Torino) neighbourhood.
#
# Sources behind the defaults (see docs/building_model.md for detail):
# - PV yield and panel tilt: JRC PVGIS 5.2 for 45.07 N, 7.69 E (optimum fixed tilt 40 deg south;
#   June yield is highest at 10-15 deg). Tiled roofs in northern Italy are pitched at 35-45 %
#   (about 19-24 deg), so house panels lie flush at 20 deg.
# - Home size: ISTAT 2023, occupied homes in Italian cities average 93.5 m2.
# - Home electricity: ARERA reference 2,200-2,700 kWh/year (2-3 people); Piedmont households
#   average 2.1 people.
# Roof ranges, panel coverage and PV limits are chosen so roof x coverage x density never
# exceeds the limit with the default 0.20 kW/m2 modules: the limit is a cap, not the usual size.



@dataclass(frozen=True)
class BuildingTypeSettings:
    share: float
    roof_min_m2: float
    roof_max_m2: float
    floors_min: int
    floors_max: int
    home_area_m2_min: float = 70.0
    home_area_m2_max: float = 110.0
    daily_energy_min: float = 7.0
    daily_energy_max: float = 12.0
    energy_basis: str = "per_home"
    profile: str = "residential"
    opening_hour: int = 7
    closing_hour: int = 22
    base_load_weight: float = 0.25
    operating_load_weight: float = 1.0
    weekend_multiplier: float = 1.05
    weekend_open: bool = True
    roof_usable_fraction_min: float = 0.22
    roof_usable_fraction_max: float = 0.35
    pv_limit_kw: float = 10.0
    panel_tilt_deg: float = 20.0
    panel_azimuth_deg: float = 0.0
    battery_scale: float = 1.0
    daily_variation_fraction: float = 0.08
    # Homes only: ARERA contract-power class whose measured consumption is used.
    supply_class_kw: str | None = None

    def __post_init__(self) -> None:
        for name in ("share", "roof_min_m2", "roof_max_m2", "daily_energy_min", "daily_energy_max",
                     "base_load_weight", "operating_load_weight", "weekend_multiplier",
                     "roof_usable_fraction_min", "roof_usable_fraction_max", "pv_limit_kw",
                     "battery_scale", "daily_variation_fraction", "home_area_m2_min", "home_area_m2_max",
                     "panel_tilt_deg"):
            value = getattr(self, name)
            if not isfinite(value) or value < 0:
                raise ValueError(f"Invalid building parameter: {name}")
        for lower, upper in ((self.roof_min_m2, self.roof_max_m2),
                             (self.daily_energy_min, self.daily_energy_max),
                             (self.home_area_m2_min, self.home_area_m2_max)):
            if not 0 < lower <= upper:
                raise ValueError("Building roof/energy/home-size ranges must be positive and ordered.")
        if (type(self.floors_min) is not int or type(self.floors_max) is not int
                or not 1 <= self.floors_min <= self.floors_max):
            raise ValueError("Building floor counts must be positive ordered integers.")
        if not 0 <= self.panel_tilt_deg <= 90 or not -180 <= self.panel_azimuth_deg <= 180:
            raise ValueError("Panel tilt must be 0-90 deg and azimuth -180..180 deg (0 = south).")
        if not 0 < self.roof_usable_fraction_min <= self.roof_usable_fraction_max <= 1:
            raise ValueError("Usable roof fractions must be in (0, 1].")
        if self.energy_basis not in {"per_home", "per_floor_area"}:
            raise ValueError("Unknown building energy basis.")
        if self.profile not in {"residential", "commercial", "school"}:
            raise ValueError("Unknown building profile.")
        if not (type(self.opening_hour) is int and type(self.closing_hour) is int
                and 0 <= self.opening_hour < self.closing_hour <= 24):
            raise ValueError("Opening/closing hours must be ordered hours within a day.")
        if self.base_load_weight <= 0 or self.battery_scale <= 0 or self.pv_limit_kw <= 0:
            raise ValueError("Building base load, battery scale and PV limit must be positive.")
        if self.daily_variation_fraction >= 1 or type(self.weekend_open) is not bool:
            raise ValueError("Daily variation must be below one and weekend_open must be boolean.")


def default_types() -> dict[str, BuildingTypeSettings]:
    return {
        # Detached house (villetta): one home, panels flush on the south pitch of a tiled roof.
        # 80-140 m2 x 16-21 % coverage x 0.20 kW/m2 = 2.6-5.9 kW, mean about 4 kW: typical Italian
        # residential systems are 3-6 kW, sized to the usual 3-6 kW household supply contract.
        "small_house": BuildingTypeSettings(
            .56, 80, 140, 1, 2, daily_energy_min=7, daily_energy_max=12,
            roof_usable_fraction_min=.16, roof_usable_fraction_max=.21, pv_limit_kw=6,
            panel_tilt_deg=20, supply_class_kw="3-4.5"),
        # Condominium: flat roof with lift room and vents; panels on 15 deg racks in rows.
        # 250-500 m2 x 30-45 % x 0.20 = 15-45 kW. Homes per floor = 80 % of footprint / home size.
        "apartment_block": BuildingTypeSettings(
            .30, 250, 500, 4, 8, home_area_m2_min=70, home_area_m2_max=110,
            daily_energy_min=5, daily_energy_max=8, roof_usable_fraction_min=.30,
            roof_usable_fraction_max=.45, pv_limit_kw=50, panel_tilt_deg=15, battery_scale=4,
            supply_class_kw="1.5-3"),
        # Neighbourhood supermarket: large flat roof, low 10 deg racks for dense coverage.
        # 800-1600 m2 x 40-55 % x 0.20 = 64-176 kW. Load 0.8-1.3 kWh/m2/day (~290-475 kWh/m2/yr).
        "supermarket": BuildingTypeSettings(
            .10, 800, 1600, 1, 1, daily_energy_min=.8, daily_energy_max=1.3,
            energy_basis="per_floor_area", profile="commercial", base_load_weight=.45,
            roof_usable_fraction_min=.40, roof_usable_fraction_max=.55, pv_limit_kw=200,
            panel_tilt_deg=10, battery_scale=10, weekend_multiplier=.9),
        # School: flat roof, 15 deg racks. 700-1600 m2 x 30-45 % x 0.20 = 42-144 kW.
        "school": BuildingTypeSettings(
            .04, 700, 1600, 2, 4, daily_energy_min=.08, daily_energy_max=.15,
            energy_basis="per_floor_area", profile="school", opening_hour=8, closing_hour=17,
            base_load_weight=.08, roof_usable_fraction_min=.30, roof_usable_fraction_max=.45,
            pv_limit_kw=150, panel_tilt_deg=15, battery_scale=6,
            weekend_multiplier=.15, weekend_open=False),
    }


@dataclass(frozen=True)
class BuildingSettings:
    enabled: bool = True
    consumer_count: int = 50
    pv_density_kw_m2: float = 0.20
    # Measured consumption per home (ARERA, province of Turin). With it, daily_energy_min/max of the
    # homes only set how much buildings differ from the mean. null uses those values and synthetic peaks.
    domestic_load_csv: str | None = "data/raw/arera_torino_2025_domestic_hourly.csv"
    types: dict[str, BuildingTypeSettings] = field(default_factory=default_types)

    def __post_init__(self) -> None:
        if type(self.consumer_count) is not int or self.consumer_count < 0:
            raise ValueError("Consumer count must be a nonnegative integer.")
        if not self.enabled and self.consumer_count:
            raise ValueError("Consumer additions require the mixed-building model.")
        if type(self.enabled) is not bool or not isfinite(self.pv_density_kw_m2) or self.pv_density_kw_m2 <= 0:
            raise ValueError("Invalid building model switch or PV density.")
        if set(self.types) != set(default_types()):
            raise ValueError("Configure the four supported building types.")
        if not all(isinstance(spec, BuildingTypeSettings) for spec in self.types.values()):
            raise ValueError("Building types must contain BuildingTypeSettings objects.")
        if abs(sum(spec.share for spec in self.types.values()) - 1) > 1e-9:
            raise ValueError("Building type shares must sum to one.")


def load_building_settings(raw: dict) -> BuildingSettings:
    """Partial type overrides retain other defaults and reject misspelled type/field names."""
    raw = dict(raw)
    defaults = default_types()
    overrides = raw.pop("types", {})
    if not isinstance(overrides, dict) or set(overrides) - set(defaults):
        raise ValueError("Unknown building type override.")
    for name, values in overrides.items():
        if not isinstance(values, dict):
            raise ValueError("Building type overrides must be JSON objects.")
        defaults[name] = replace(defaults[name], **values)
    return BuildingSettings(types=defaults, **raw)
