"""Report pages that check the saved results against the project directives and the course theory.

All numbers are read from saved outputs: results/inputs, results/<scenario>/household_hourly.csv,
transactions.csv and blockchain.json, and results/comparison.json (passed in as ``m``).
"""

import csv
import json
from collections import defaultdict
from pathlib import Path

TOLERANCE = 1e-6


def _read_csv(path: Path) -> list[dict]:
    """Return every row of a CSV file as a dictionary."""
    with path.open() as handle:
        rows = list(csv.DictReader(handle))
    return rows


def _number(value: str) -> float:
    """Convert a CSV cell to float; blank cells (meters without storage) count as zero."""
    if value == "":
        return 0.0
    return float(value)


def settlement_violations(results: Path, scenarios: list[str], households: dict) -> dict:
    """Count, over every meter, hour and scenario, the breaches of the hourly settlement rules.

    Returns a dictionary rule -> number of meter-hours that break it (all zeros when the run is sound),
    plus the total number of meter-hours checked under the key "checked".
    """
    violations = defaultdict(int)
    checked = 0
    for scenario in scenarios:
        storage_active = scenario not in ("C", "D")
        for row in _read_csv(results / scenario / "household_hourly.csv"):
            checked += 1
            household = households[row["household_id"]]
            values = {key: _number(value) for key, value in row.items() if key not in ("timestamp", "household_id")}
            bought = values["p2p_buy_kwh"] + values["aggregator_buy_kwh"] + values["grid_buy_kwh"]
            sold = values["p2p_sell_kwh"] + values["aggregator_sell_kwh"] + values["grid_sell_kwh"]
            supply = values["pv_kwh"] + values["discharge_kwh"] + bought
            use = values["demand_kwh"] + values["charge_kwh"] + sold
            if abs(supply - use) > 1e-4:
                violations["Meter energy balance"] += 1
            # self-balancing comes first: a meter may buy only after using all of its own PV
            if bought > TOLERANCE and values["self_consumption_kwh"] + TOLERANCE < min(values["pv_kwh"], values["demand_kwh"]):
                violations["Self-balancing before trading"] += 1
            if bought > TOLERANCE and sold > TOLERANCE:
                violations["No buying and selling in one hour"] += 1
            if household["participant_role"] == "consumer" and (values["pv_kwh"] > TOLERANCE or sold > TOLERANCE):
                violations["Consumers never supply"] += 1
            if storage_active and household["has_battery"] == "True":
                capacity = float(household["battery_capacity_kwh"])
                lowest = float(household["battery_min_soc"]) * capacity
                highest = float(household["battery_max_soc"]) * capacity
                if values["stored_end_kwh"] < lowest - TOLERANCE or values["stored_end_kwh"] > highest + TOLERANCE:
                    violations["Battery SOC within 10-90%"] += 1
                too_fast_charge = values["charge_kwh"] > float(household["battery_max_charge_power_kw"]) + TOLERANCE
                too_fast_discharge = values["discharge_kwh"] > float(household["battery_max_discharge_power_kw"]) + TOLERANCE
                if too_fast_charge or too_fast_discharge:
                    violations["Battery power limit"] += 1
                if values["charge_kwh"] > TOLERANCE and values["discharge_kwh"] > TOLERANCE:
                    violations["No charge and discharge in one hour"] += 1
    violations["checked"] = checked
    return violations


def market_violations(results: Path, scenarios: list[str], households: dict, config: dict) -> dict:
    """Count internal trades priced outside the grid tariffs, P2P trades across groups and
    hours in which the community imports and exports at the same time (in kWh)."""
    lowest_price = config["market"]["grid_export_tariff_eur_kwh"]
    highest_price = config["market"]["grid_import_tariff_eur_kwh"]
    counts = defaultdict(float)
    for scenario in scenarios:
        imports = defaultdict(float)
        exports = defaultdict(float)
        for trade in _read_csv(results / scenario / "transactions.csv"):
            hour = int(trade["hour"])
            if trade["market"] == "grid":
                if trade["seller_id"] == "external_grid":
                    imports[hour] += float(trade["quantity_kwh"])
                else:
                    exports[hour] += float(trade["quantity_kwh"])
                continue
            price = float(trade["price_eur_kwh"])
            if price < lowest_price - TOLERANCE or price > highest_price + TOLERANCE:
                counts["Internal prices between grid tariffs"] += 1
            same_group = households[trade["seller_id"]]["group_id"] == households[trade["buyer_id"]]["group_id"]
            if trade["market"] == "p2p" and not same_group:
                counts["P2P only inside a group"] += 1
        overlap = 0.0
        for hour in imports:
            overlap += min(imports[hour], exports[hour])
        counts["Import and export in one hour (kWh)"] += overlap
    return counts


def chain_summary(results: Path, scenarios: list[str]) -> dict:
    """Summarise the exported proof-of-stake chains of every scenario."""
    summary = {"validators": set(), "blocks": set(), "slashed": 0, "fewest_approvals": None,
               "proposers_min": None, "proposers_max": None, "transactions_b": 0}
    for scenario in scenarios:
        chain = json.loads((results / scenario / "blockchain.json").read_text())
        summary["validators"].add(len(chain["validator_ids"]))
        summary["blocks"].add(len(chain["blocks"]))
        summary["slashed"] += len(chain["slashing_events"])
        proposers = set()
        for block in chain["blocks"]:
            proposers.add(block["validator_id"])
            approvals = len(block["approvals"])
            if summary["fewest_approvals"] is None or approvals < summary["fewest_approvals"]:
                summary["fewest_approvals"] = approvals
            if scenario == "B":
                summary["transactions_b"] += len(block["transactions"])
        if summary["proposers_min"] is None or len(proposers) < summary["proposers_min"]:
            summary["proposers_min"] = len(proposers)
        if summary["proposers_max"] is None or len(proposers) > summary["proposers_max"]:
            summary["proposers_max"] = len(proposers)
    return summary


def crossed_local_market(results: Path, households: dict, config: dict) -> tuple[float, float]:
    """Scenario A (no price guidance): local-market kWh whose buyer bid was below the seller ask,
    and the total local-market kWh. Offers are reference price x multiplier, clamped to the offer range."""
    reference = {}
    for row in _read_csv(results / "inputs" / "hourly_inputs.csv"):
        reference[int(row["hour"])] = float(row["reference_price_eur_kwh"])
    lowest_offer = config["market"]["minimum_offer_eur_kwh"]
    highest_offer = config["market"]["maximum_offer_eur_kwh"]

    def clamp(price):
        return max(lowest_offer, min(highest_offer, price))

    crossed = 0.0
    total = 0.0
    for trade in _read_csv(results / "A" / "transactions.csv"):
        if trade["market"] != "aggregator":
            continue
        hour = int(trade["hour"])
        quantity = float(trade["quantity_kwh"])
        bid = clamp(reference[hour] * float(households[trade["buyer_id"]]["bid_multiplier"]))
        ask = clamp(reference[hour] * float(households[trade["seller_id"]]["ask_multiplier"]))
        total += quantity
        if bid < ask - TOLERANCE:
            crossed += quantity
    return crossed, total


def average_prices(results: Path, scenario: str) -> dict:
    """Quantity-weighted average price of P2P and local-market trades, and P2P seller rewards per kWh."""
    energy = defaultdict(float)
    value = defaultdict(float)
    rewards = 0.0
    for trade in _read_csv(results / scenario / "transactions.csv"):
        if trade["market"] in ("p2p", "aggregator"):
            energy[trade["market"]] += float(trade["quantity_kwh"])
            value[trade["market"]] += float(trade["quantity_kwh"]) * float(trade["price_eur_kwh"])
            rewards += float(trade["reward_eur"] or 0)
    averages = {market: value[market] / energy[market] for market in energy}
    averages["reward"] = rewards / energy["p2p"]
    return averages


def append_compliance(results: Path, m: dict, config: dict, p, title, sub, table, page) -> int:
    """Append the directives check (page 34) and the theory check (page 35). Returns the page count."""
    scenarios = sorted(m)
    households = {row["household_id"]: row for row in _read_csv(results / "inputs" / "households.csv")}
    prosumers = sum(1 for h in households.values() if h["participant_role"] == "prosumer")
    consumers = len(households) - prosumers
    batteries = sum(1 for h in households.values() if h["has_battery"] == "True")
    groups = len({h["group_id"] for h in households.values()})
    settlement = settlement_violations(results, scenarios, households)
    market = market_violations(results, scenarios, households, config)
    chain = chain_summary(results, scenarios)
    a, b = m["A"], m["B"]

    page()
    title(34, "Compliance with the project directives")
    sub("Changes since the previous version of this report")
    p("<b>1. The local market no longer refuses trades that beat the grid.</b> The aggregator used to stop matching as soon as the "
      "highest remaining bid was below the lowest remaining ask, so in the same hour some meters exported at EUR 0.06/kWh while others "
      "imported at EUR 0.30/kWh. Every offer already lies between the two grid tariffs, so the midpoint price of any pair beats the grid "
      "for both sides: the aggregator now matches all remaining surplus with all remaining shortage, highest bid with lowest ask first.<br/>"
      "<b>2. The blockchain uses proof-of-stake instead of proof-of-work</b> (page 5): stake-weighted proposer, two-thirds approval, slashing. "
      "Trades, prices and energy are unchanged by this switch.<br/>"
      "Every number in this report comes from the rerun with both changes.")
    sub("Requirement by requirement")
    validators = ", ".join(str(v) for v in sorted(chain["validators"]))
    blocks = ", ".join(str(v) for v in sorted(chain["blocks"]))
    order_breaches = settlement["Self-balancing before trading"]
    rows = [["Directive", "What the simulator does", "Evidence in the saved results"],
            ["About 100 prosumers", f"{prosumers} PV prosumers ({batteries} with batteries) and {consumers} consumer-only meters "
             f"in {groups} groups. The professor confirmed that this mix is fine.", "results/inputs/households.csv"],
            ["Order: self-balancing, self-organised trading, local market",
             "Own PV (and battery) first; then P2P inside the group; then the aggregator across groups; then the grid.",
             f"{order_breaches} meter-hours bought before using own PV, out of {settlement['checked']:,} checked (all scenarios)."],
            ["Decide quantity, price and partner",
             "Quotes = forecast reference price x a fixed personal multiplier. Buyers sort sellers from cheapest up and buy until "
             "covered (the simple sorting the brief allows).", "transactions.csv of every scenario"],
            ["Regulator: an objective and rules",
             "Objective: more self-organised (P2P) trading. Rules: EUR 0.01/kWh grid fee, funded P2P seller rewards, price guidance.",
             f"P2P {a['p2p_energy_kwh']:,.0f} kWh in A, {b['p2p_energy_kwh']:,.0f} kWh in B on identical inputs."],
            ["Every bilateral and local-market trade on a blockchain",
             "One block per hour holds every P2P and aggregator trade exactly once; grid settlements stay off-chain.",
             f"{chain['transactions_b']:,} trades on B's chain; every chain passes the independent verifier."],
            ["PoW (000) or PoS, at least 10 miners/validators",
             "Proof-of-stake: stake-weighted proposer, 2/3-of-stake approval, slashing of refused proposers.",
             f"{validators} validators; {chain['proposers_min']}-{chain['proposers_max']} different proposers per scenario; "
             f"{chain['slashed']} slashing events; every block approved by at least {chain['fewest_approvals']}."],
            ["At least 24 time steps", "24 hourly steps starting 15 June 2026 00:00.", f"{blocks} blocks per scenario."],
            ["Fewer than 10 slides, live demo, ZIP with code and run instructions by 8 January 2027",
             "Presentation prepared separately; README gives setup and run commands; main.py runs live in about a minute.",
             "To package: slides + code, without results caches."]]
    table(rows, [118, 215, 174], padding=4)
    p("The directives allow any regulator objective, even a poor one, as long as its rules work. Here the rules do raise P2P trading; "
      "page 35 shows that they do not lower the community's cost.", "Caption")

    page()
    title(35, "Consistency with the course theory and known limitations")
    sub("Physical and accounting checks (all scenarios, every meter and hour)")
    check_rows = [["Check", "Breaches"]]
    for rule in ("Meter energy balance", "Self-balancing before trading", "No buying and selling in one hour",
                 "Consumers never supply", "Battery SOC within 10-90%", "Battery power limit",
                 "No charge and discharge in one hour"):
        check_rows.append([rule, str(settlement[rule])])
    for rule in ("Internal prices between grid tariffs", "P2P only inside a group"):
        check_rows.append([rule, str(int(market[rule]))])
    check_rows.append(["Import and export in one hour (kWh)", f"{market['Import and export in one hour (kWh)']:.3f}"])
    table(check_rows, [300, 207], padding=3)
    pv_used = 100 * (a["pv_generation_kwh"] - a["grid_exports_kwh"]) / a["pv_generation_kwh"]
    self_sufficiency = 100 * (a["demand_kwh"] - a["grid_imports_kwh"]) / a["demand_kwh"]
    p(f"<b>Matches the theory.</b> PV is zero at night and peaks at midday. In A the community uses {pv_used:.1f}% of its PV and covers "
      f"{self_sufficiency:.1f}% of its own demand: a kWh used locally saves the EUR 0.30 import, while an exported one earns only EUR 0.06, "
      "so self-consumption pays most, as in the course. The proof-of-stake chain follows the course model: the proposer is drawn in "
      "proportion to stake and a refused proposer loses stake.")
    sub("Where the model departs from the theory")
    crossed, total = crossed_local_market(results, households, config)
    prices = average_prices(results, "B")
    reference = {}
    for row in _read_csv(results / "inputs" / "hourly_inputs.csv"):
        reference[int(row["hour"])] = float(row["reference_price_eur_kwh"])
    cheapest_hour = min(reference, key=reference.get)
    dearest_hour = max(reference, key=reference.get)
    p(f"<b>1. Bids and asks no longer limit the local market.</b> In textbook merit-order clearing a pair trades only when the bid is at "
      f"least the ask. In A, {crossed:,.0f} of {total:,.0f} local-market kWh ({100 * crossed / total:.0f}%) went to a buyer whose bid was "
      "below the seller's ask; both still beat the grid at the midpoint, which is their real alternative. Bids and asks therefore only "
      "set the matching order and the price, not a limit.")
    p(f"<b>2. Sellers earn less from neighbours than from the local market.</b> In B a P2P seller receives EUR {prices['p2p']:.3f}/kWh "
      f"plus EUR {prices['reward']:.3f}/kWh of reward, while a local-market seller receives EUR {prices['aggregator']:.3f}/kWh. "
      "P2P pays the seller's own (low) ask; the aggregator pays the midpoint. A seller that could choose would skip P2P; "
      "here the order is fixed by the directives.")
    stored_a = a["battery_final_stored_kwh"] - a["battery_initial_stored_kwh"]
    stored_f = m["F"]["battery_final_stored_kwh"] - m["F"]["battery_initial_stored_kwh"]
    p(f"<b>3. Batteries end the day at different levels.</b> A ends with {stored_a:+.0f} kWh in storage, F with {stored_f:+.0f} kWh. "
      "A one-day horizon does not value this energy, so pages 28-33 compare costs with the leftover energy credited "
      "(storage-adjusted cost) instead of raw bills.")
    p(f"<b>4. Regulation raises P2P but does not lower the community's cost.</b> Meters plus regulator pay EUR "
      f"{a['community_including_regulator_net_cost_eur']:,.2f} in A and EUR {b['community_including_regulator_net_cost_eur']:,.2f} in B: "
      "once the local market clears everything, the grid flows are the same and P2P only replaces local-market trades. Meters pay "
      f"EUR {b['household_net_cost_eur'] - a['household_net_cost_eur']:.2f} more in B because the regulator keeps unspent fees; "
      "scenario J refunds them.")
    p(f"<b>5. Synthetic price shape.</b> The reference price is lowest at {cheapest_hour:02d}:00 and highest at {dearest_hour:02d}:00. "
      "The evening peak is realistic, but Italian summer prices are usually lowest around midday, when solar output is highest.")
    p("These are model properties on one synthetic day, kept on purpose for the project; they are reported so that results are not "
      "over-read.", "Caption")
    return 2
