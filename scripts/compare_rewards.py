"""Compare P2P reward levels in scenario B: python scripts/compare_rewards.py

Each reward is tried with the normal fund (grid fees only) and with a fund large enough
never to run out. All other settings are those of presets/week.json.
"""

import csv
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from main import load_configuration  # noqa: E402
from src.forecasting import generate_inputs, parse_timestamp  # noqa: E402
from src.households import generate_households  # noqa: E402
from src.simulator import run_simulation  # noqa: E402

REWARDS_EUR_KWH = [0.0, 0.01, 0.02, 0.03, 0.05, 0.08]
FUNDS_EUR = {"fees_only": 0.0, "unlimited": 10_000.0}


def simulate(config: dict, households: list, inputs: list, reward: float, fund: str) -> dict:
    regulator = replace(config["regulator"], lower_reward_eur_kwh=reward, upper_reward_eur_kwh=reward,
                        initial_budget_eur=FUNDS_EUR[fund])
    result = run_simulation(households, inputs, replace(config["simulation"], household_count=len(households)),
                            config["market"], "B", regulation_enabled=True, regulator_settings=regulator,
                            blockchain_settings=config["blockchain"])
    # Most energy that neighbours can trade: min(surplus, shortage) of each group in each hour.
    group_of = {h.household_id: h.group_id for h in households}
    surplus, shortage = defaultdict(float), defaultdict(float)
    for balance in result.balances:
        key = (balance.hour, group_of[balance.household_id])
        surplus[key] += max(0.0, balance.balance_kwh)
        shortage[key] += max(0.0, -balance.balance_kwh)
    possible = sum(min(surplus[key], shortage[key]) for key in surplus)
    p2p = [t for t in result.transactions if t.market == "p2p"]
    traded = sum(t.quantity_kwh for t in p2p)
    return {"fund": fund, "reward_eur_kwh": reward, "p2p_kwh": round(traded, 3),
            "p2p_share_pct": round(100 * traded / result.surplus_available_kwh, 2),
            "maximum_share_pct": round(100 * possible / result.surplus_available_kwh, 2),
            "rewarded_p2p_pct": round(100 * sum(t.quantity_kwh for t in p2p if t.reward_eur > 0) / traded, 2),
            "rewards_paid_eur": round(sum(t.reward_eur for t in p2p), 2)}


def main() -> None:
    config = load_configuration(ROOT / "presets" / "week.json")
    households = generate_households(config["simulation"], config["households"], config["buildings"],
                                     month=parse_timestamp(config["forecast"].start_timestamp).month)
    inputs = generate_inputs(households, config["simulation"], config["forecast"])
    jobs = [(config, households, inputs, reward, fund) for fund in FUNDS_EUR for reward in REWARDS_EUR_KWH]
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(simulate, *zip(*jobs)))
    output = ROOT / "results" / "reward_levels.csv"
    with output.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(output.read_text())


if __name__ == "__main__":
    main()
