"""Controlled scenario comparison using one immutable community and one input dataset."""

import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

from src.charts import generate_charts
from src.community_map import generate_community_map
from src.building_charts import generate_building_charts
from src.forecasting import export_inputs, generate_inputs, parse_timestamp
from src.households import export_households, generate_households
from src.output import export_result, write_csv, write_json
from src.simulator import run_simulation
from src.config import DemandResponseSettings
from src.demand_response import shift_demand

SCENARIOS = {
    "A": (True, False, "self_consumption_first"),
    "B": (True, True, "self_consumption_first"),
    "C": (False, False, "self_consumption_first"),
    "D": (False, True, "self_consumption_first"),
    "E": (True, False, "p2p_priority"),
    "F": (True, True, "p2p_priority"),
}
PRIORITY_SCENARIOS = ["E", "F"]


def run_scenario(name: str, households: list, inputs: list, config: dict, output: Path):
    """Simulate and export one scenario; returns its result and summary."""
    battery, regulated, strategy = SCENARIOS[name]
    result = run_simulation(
        households, inputs, replace(config["simulation"], household_count=len(households)), config["market"], name,
        batteries_enabled=battery, regulation_enabled=regulated,
        regulator_settings=config["regulator"], blockchain_settings=config["blockchain"],
        battery_strategy=strategy)
    configuration = {key: asdict(value) for key, value in config.items()}
    configuration["experiment"] = {"batteries_enabled": battery, "regulation_enabled": regulated,
                                    "battery_strategy": strategy}
    return result, export_result(result, inputs, output / name, configuration)


def run_experiments(config: dict, output: Path, scenario_names: list[str], charts: bool = True) -> dict:
    settings = config["simulation"]
    households = generate_households(settings, config["households"], config.get("buildings"),
                                     month=parse_timestamp(config["forecast"].start_timestamp).month)
    inputs = generate_inputs(households, settings, config["forecast"])
    response = config.get("demand_response", DemandResponseSettings())
    baseline_inputs = inputs
    inputs, shifts = shift_demand(households, inputs, response, config.get("buildings"))
    if response.enabled:
        export_inputs(baseline_inputs, output / "inputs" / "hourly_inputs_baseline.csv")
        # Always write a header, including a valid zero-shift experiment.
        import csv
        path = output / "inputs" / "demand_shifts.csv"
        with path.open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["household_id", "building_type", "source_hour", "target_hour",
                                                       "source_timestamp", "target_timestamp", "quantity_kwh"])
            writer.writeheader()
            writer.writerows(shifts)
    export_households(households, output / "inputs" / "households.csv")
    export_inputs(inputs, output / "inputs" / "hourly_inputs.csv")
    jobs = [(name, households, inputs, config, output) for name in scenario_names]
    if settings.hours > 24 and len(jobs) > 1:
        # Scenarios are independent and seeded, so long runs use one process each.
        with ProcessPoolExecutor(max_workers=min(len(jobs), max(1, (os.cpu_count() or 2) - 2))) as pool:
            outcomes = list(pool.map(run_scenario, *zip(*jobs)))
    else:
        outcomes = [run_scenario(*job) for job in jobs]
    results = [result for result, _ in outcomes]
    summaries = [summary for _, summary in outcomes]
    if len({s["input_sha256"] for s in summaries}) != 1:
        raise ValueError("Scenarios do not share identical hourly inputs.")
    from collections import Counter
    community = {"participant_unit": "aggregated_building_meter" if config["buildings"].enabled else "household",
                 "participant_count": len(households), "home_count": sum(h.homes for h in households),
                 "building_type_counts": dict(Counter(h.building_type for h in households)),
                 "battery_owner_count": sum(h.has_battery for h in households)}
    community["prosumer_count"] = sum(h.participant_role == "prosumer" for h in households)
    community["consumer_count"] = sum(h.participant_role == "consumer" for h in households)
    comparison = {"community": community, "input_sha256": summaries[0]["input_sha256"], "scenarios": summaries,
                  "demand_response": {"enabled": response.enabled, "shifted_energy_kwh": sum(s["quantity_kwh"] for s in shifts),
                                      "shifted_meter_count": len({s["household_id"] for s in shifts}),
                                      "eligibility": "PV prosumers without battery ownership, unchanged across A-F"},
                  "notes": [f"Input sources: weather {inputs[0].weather_source}, demand "
                            f"{', '.join(sorted({row.demand_source for row in inputs}))}, "
                            f"prices {inputs[0].price_source}. Sources named synthetic are not measurements.",
                            "Building archetypes and parameter ranges are illustrative engineering assumptions.",
                            "C and D retain ownership metadata but disable all battery operations.",
                            "E and F sell PV via P2P before charging remaining owner PV.",
                            "P2P-priority denominator is surplus available before P2P, before deferred charging.",
                            "Costs exclude battery capital/degradation and inventory valuation; initial/final stored energy is reported."]}
    write_json(output / "comparison.json", comparison)
    write_csv(output / "comparison.csv", [{"scenario": s["scenario"], "battery_strategy": s["battery_strategy"],
                                          **s["metrics"]} for s in summaries])
    if charts:
        generate_charts(results, output / "charts")
        generate_community_map(households, output / "charts")
        generate_building_charts(households, inputs, output / "charts")
    write_discussion(comparison, output / "discussion.md")
    return comparison


def write_discussion(comparison: dict, path: Path) -> None:
    metrics = {s["scenario"]: s["metrics"] for s in comparison["scenarios"]}
    hours = comparison["scenarios"][0]["configuration"]["simulation"]["hours"]
    period = "day" if hours == 24 else f"run of {hours} hours"
    lines = ["# Experiment discussion", "", "These are model outputs for the recorded inputs and assumptions, not evidence of real-world performance.", "",
             "| Scenario | P2P kWh | P2P share % | Imports kWh | Exports kWh | Household net cost EUR |", 
             "|---|---:|---:|---:|---:|---:|"]
    for name, metric in metrics.items():
        share = f'{metric["p2p_share_pct"]:.3f}' if metric["p2p_share_pct"] is not None else "undefined"
        lines.append(f'| {name} | {metric["p2p_energy_kwh"]:.3f} | {share} | {metric["grid_imports_kwh"]:.3f} | {metric["grid_exports_kwh"]:.3f} | {metric["household_net_cost_eur"]:.3f} |')
    lines += ["", "## Regulation comparisons"]
    for base, regulated in (("A", "B"), ("C", "D"), ("E", "F")):
        if base in metrics and regulated in metrics:
            delta = metrics[regulated]["p2p_energy_kwh"] - metrics[base]["p2p_energy_kwh"]
            direction = "increased" if delta > 1e-9 else "decreased" if delta < -1e-9 else "did not change"
            lines.append(f"- {regulated} versus {base}: regulation {direction} P2P energy (difference {delta:+.3f} kWh).")
    lines += ["", "Price guidance and funded discounts can make more offers compatible. A reward cannot create PV surplus or demand, and does not guarantee improvement for other seeds or inputs.",
              "", "## Battery interpretation", "",
              "Self-consumption-first batteries remove PV surplus before trading and reduce later demand. Compare absolute P2P energy alongside its changing denominator. E/F defer charging until after P2P, so their offered-surplus denominator includes PV subsequently stored. Compare raw PV surplus as well.",
              "", "Initial stored battery energy is an exogenous inventory. Final stored energy can differ between strategies. Costs exclude inventory valuation, battery investment, degradation, taxes and network charges other than the modeled regulator fee.",
              "", "## Accounting and limits", "",
              "Internal payments transfer money between households. Fees transfer money to the regulator, and rewards transfer it back. Household net costs include these transfers. Household-plus-regulator net costs equal net external-grid payments. Every summary reports numerical energy and financial reconciliation errors.",
              "", "The model uses copper-plate energy settlement without feeder limits, voltage, power flow, battery aging or strategic learning. A single deterministic "
              f"{period} supports a demonstration, not a statistical claim. No improvement is forced."]
    path.write_text("\n".join(lines) + "\n")
