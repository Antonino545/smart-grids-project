"""Draw the charts of the two PDF guides from the saved results (no simulation is run).

Needs results/ (python main.py --include-priority --compare-demand-response),
results/week (presets/week.json) and results/reward_levels.csv (scripts/compare_rewards.py).

    python scripts/build_report_figures.py
"""

import csv
import json
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
TARGET = ROOT / "docs" / "smart_grids_team_guide" / "images"

# One colour per entity, the same as in the LaTeX diagrams (guide_style.tex).
PV, BATTERY, P2P, MARKET, GRID = "#E3A008", "#0F9D8A", "#2563C4", "#D1477A", "#B8C1CB"
REGULATOR, INK, MUTED, RULE = "#7C4FB0", "#1F2D3A", "#5B6875", "#DDE3E9"
LIGHT_P2P = "#A9C1EA"
WIDTH = 6.4  # text width in inches
TYPES = {"small_house": "Small house", "apartment_block": "Apartment block",
         "supermarket": "Supermarket", "school": "School"}

# The font of the guides, when a TeX installation is present; otherwise a similar one shipped with matplotlib.
for font in Path("/usr/local/texlive").glob("*/texmf-dist/fonts/opentype/public/lm/lmroman*-*.otf"):
    if font.name in ("lmroman9-regular.otf", "lmroman9-bold.otf"):
        font_manager.fontManager.addfont(font)

plt.rcParams.update({
    "font.family": ["Latin Modern Roman", "STIXGeneral"], "font.size": 9,
    "axes.titlesize": 9, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlecolor": INK,
    "axes.labelcolor": MUTED, "axes.edgecolor": "#AEB8C2", "axes.linewidth": 0.7,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.grid.axis": "y",
    "axes.axisbelow": True, "grid.color": RULE, "grid.linewidth": 0.6, "text.color": INK,
    "xtick.color": MUTED, "ytick.color": MUTED, "xtick.major.size": 0, "ytick.major.size": 0,
    "legend.frameon": False, "legend.fontsize": 8, "lines.linewidth": 1.8, "pdf.fonttype": 3})


def rows(path):
    with (RESULTS / path).open() as handle:
        return list(csv.DictReader(handle))


def metrics(folder=""):
    data = json.loads((RESULTS / folder / "comparison.json").read_text())
    return {s["scenario"]: s["metrics"] for s in data["scenarios"]}


def save(fig, name):
    fig.savefig(TARGET / f"{name}.pdf", bbox_inches="tight", pad_inches=0.03, metadata={"CreationDate": None})
    plt.close(fig)


def hours_axis(axis, last=24):
    axis.set_xticks(range(0, last + 1, 4), [f"{h:02d}:00" for h in range(0, last + 1, 4)])
    axis.set_xlim(0, last)


def day_of_community():
    """Where the demand of each hour comes from (scenario B), above the reference price."""
    parts = {name: np.zeros(24) for name in ("Own PV", "Own battery", "P2P neighbours", "Local market", "Grid")}
    for r in rows("B/household_hourly.csv"):
        h = int(r["hour"])
        bought = [float(r[f"{m}_buy_kwh"]) for m in ("p2p", "aggregator", "grid")]
        battery = float(r["discharge_kwh"])
        parts["Own battery"][h] += battery
        for name, value in zip(("P2P neighbours", "Local market", "Grid"), bought):
            parts[name][h] += value
        parts["Own PV"][h] += float(r["demand_kwh"]) - battery - sum(bought)
    prices = [float(r["reference_price_eur_kwh"]) for r in rows("inputs/hourly_inputs.csv") if r["household_id"] == "H001"]
    fig, (top, low) = plt.subplots(2, 1, figsize=(WIDTH, 4.3), height_ratios=(2.5, 1), sharex=True)
    base, x = np.zeros(24), np.arange(24) + 0.5
    for (name, values), color in zip(parts.items(), (PV, BATTERY, P2P, MARKET, GRID)):
        top.bar(x, values, 0.86, bottom=base, color=color, label=name, edgecolor="white", linewidth=0.5)
        base += values
    top.set_title("Source of the electricity used in each hour (kWh)")
    top.set_ylim(0, base.max() * 1.22)
    top.yaxis.set_major_formatter("{x:,.0f}")
    top.legend(ncols=5, loc="upper left", columnspacing=1.2, handlelength=1, handleheight=1)
    low.step(range(25), prices + prices[-1:], where="post", color=INK)
    low.axhline(0.06, color=MUTED, linewidth=1, linestyle=(0, (4, 2)))
    low.text(0.2, 0.052, "minimum offer 0.06", va="top", color=MUTED, fontsize=8)
    low.set_title("Reference price (EUR/kWh)")
    low.set_ylim(0, 0.16)
    low.set_yticks([0, 0.05, 0.10, 0.15], ["0", "0.05", "0.10", "0.15"])
    hours_axis(low)
    fig.tight_layout(h_pad=1.2)
    save(fig, "day_of_community")


def building_profiles():
    data = defaultdict(lambda: ([], [], []))
    for r in rows("charts/data/building_type_hourly.csv"):
        demand, pv, count = data[r["building_type"]]
        demand.append(float(r["mean_demand_kwh"]))
        pv.append(float(r["mean_pv_kwh"]))
        count.append(r["building_count"])
    fig, axes = plt.subplots(2, 2, figsize=(WIDTH, 3.7), sharex=True)
    x = np.arange(24) + 0.5
    for axis, (key, label) in zip(axes.flat, TYPES.items()):
        demand, pv, count = data[key]
        axis.fill_between(x, pv, color=PV, alpha=0.25, linewidth=0)
        axis.plot(x, pv, color=PV, label="PV")
        axis.plot(x, demand, color=INK, label="Demand")
        axis.set_title(f"{label} ({count[0]} buildings)")
        axis.set_ylim(0, None)
        hours_axis(axis)
        axis.set_xticks(range(0, 25, 6), [f"{h:02d}:00" for h in range(0, 25, 6)])
    for axis in axes[:, 0]:
        axis.set_ylabel("kWh per building")
    axes[0, 0].legend(loc="upper left", handlelength=1.4)
    fig.tight_layout(w_pad=1.6, h_pad=1.2)
    save(fig, "building_profiles")


PAIRS = (("A", "B"), ("C", "D"), ("E", "F"))
STORAGE = ("A / B\nbattery first", "C / D\nno battery", "E / F\nP2P first")


def paired_bars(axis, values, form, title, top):
    for i, pair in enumerate(PAIRS):
        for j, (name, color) in enumerate(zip(pair, (LIGHT_P2P, P2P))):
            place = i + (j - 0.5) * 0.36
            axis.bar(place, values[name], 0.33, color=color)
            axis.text(place, values[name], form.format(values[name]), ha="center", va="bottom", fontsize=8)
    axis.set_xticks(range(3), STORAGE)
    axis.set_title(title)
    axis.set_ylim(0, top)


def p2p_result():
    m = metrics()
    fig, (left, right) = plt.subplots(1, 2, figsize=(WIDTH, 2.75))
    paired_bars(left, {k: v["p2p_share_pct"] for k, v in m.items()}, "{:.1f}%", "P2P share of the surplus offered", 80)
    paired_bars(right, {k: v["p2p_energy_kwh"] for k, v in m.items()}, "{:,.0f}", "P2P energy (kWh)", 3900)
    left.yaxis.set_major_formatter("{x:.0f}%")
    right.yaxis.set_major_formatter("{x:,.0f}")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (LIGHT_P2P, P2P)]
    fig.legend(handles, ["Without regulator (A, C, E)", "With regulator (B, D, F)"], loc="upper left",
               bbox_to_anchor=(0.03, 1.06), ncols=2, handlelength=1, handleheight=1)
    fig.tight_layout(w_pad=2)
    save(fig, "p2p_result")


def surplus_destinations():
    data = rows("charts/data/surplus_destinations.csv")
    fig, axis = plt.subplots(figsize=(WIDTH, 2.5))
    y, left = np.arange(len(data)), np.zeros(len(data))
    for key, label, color in (("deferred_charge_kwh", "Stored after P2P", BATTERY), ("p2p_kwh", "P2P", P2P),
                              ("aggregator_kwh", "Local market", MARKET), ("grid_exports_kwh", "Exported", GRID)):
        values = np.array([float(r[key]) for r in data])
        axis.barh(y, values, 0.68, left=left, color=color, label=label, edgecolor="white", linewidth=1)
        for i, value in enumerate(values):
            if value > 330:
                axis.text(left[i] + value / 2, i, f"{value:,.0f}", ha="center", va="center", color="white", fontsize=8,
                          fontweight="bold")
        left += values
    axis.set_yticks(y, [r["scenario"] for r in data], fontsize=9, color=INK)
    axis.invert_yaxis()
    axis.grid(axis="x"), axis.grid(axis="y", visible=False)
    axis.xaxis.set_major_formatter("{x:,.0f}")
    axis.set_xlabel("kWh offered after self-balancing")
    axis.legend(ncols=4, loc="lower left", bbox_to_anchor=(0, 1), handlelength=1, handleheight=1)
    save(fig, "surplus_destinations")


def costs():
    m = metrics()
    fig, axis = plt.subplots(figsize=(WIDTH, 2.3))
    for i, (name, v) in enumerate(m.items()):
        meters, whole = v["household_net_cost_eur"], v["community_including_regulator_net_cost_eur"]
        axis.plot([whole, meters], [i, i], color=REGULATOR, linewidth=2.2, alpha=0.45, solid_capstyle="round", zorder=2)
        axis.scatter(meters, i, s=46, color="white", edgecolor=INK, linewidth=1.5, zorder=3,
                     label="Building meters" if not i else None)
        axis.scatter(whole, i, s=24, color=INK, zorder=4, label="Meters + regulator" if not i else None)
        kept = f"{whole:,.0f}" if meters - whole < 1 else f"{whole:,.0f} / {meters:,.0f}"
        axis.text(max(meters, whole) + 7, i, kept, va="center", fontsize=8)
    axis.set_yticks(range(6), list(m), fontsize=9, color=INK)
    axis.invert_yaxis()
    axis.set_xlim(4060, 4330)
    axis.grid(axis="x"), axis.grid(axis="y", visible=False)
    axis.xaxis.set_major_formatter("{x:,.0f}")
    axis.set_xlabel("Net cost of the day (EUR). The axis starts at 4,060, not at zero.")
    axis.legend(ncols=2, loc="lower left", bbox_to_anchor=(0, 1), handletextpad=0.3)
    save(fig, "costs")


def battery_energy():
    fig, (left, right) = plt.subplots(1, 2, figsize=(WIDTH, 2.8), width_ratios=(1, 1.15))
    start = metrics()["A"]["battery_initial_stored_kwh"]
    for name, label, color, style in (("A", "A, B: battery first", BATTERY, "-"),
                                      ("E", "E: P2P first, no regulator", LIGHT_P2P, "-"),
                                      ("F", "F: P2P first, regulator", P2P, "-")):
        values = [start] + [float(r["stored_end_kwh"]) for r in rows(f"{name}/community_hourly.csv")]
        left.plot(range(25), values, style, color=color, label=label)
    left.set_title("Energy stored by the 55 batteries (kWh)")
    left.yaxis.set_major_formatter("{x:,.0f}")
    left.set_ylim(0, 1550)
    left.legend(loc="upper left", handlelength=1.4, labelspacing=0.25)
    hours_axis(left)
    left.set_xticks(range(0, 25, 6), [f"{h:02d}:00" for h in range(0, 25, 6)])
    soc = defaultdict(dict)
    owners = {r["household_id"] for r in rows("inputs/households.csv") if r["has_battery"] == "True"}
    for r in rows("A/household_hourly.csv"):
        if r["household_id"] in owners:
            soc[r["household_id"]][int(r["hour"])] = float(r["soc"])
    grid = np.array([[soc[h][t] for t in range(24)] for h in sorted(soc)]) * 100
    ramp = LinearSegmentedColormap.from_list("battery", ["#EEF7F5", "#8FD1C7", BATTERY, "#0A4F47"])
    image = right.imshow(grid, aspect="auto", cmap=ramp, vmin=0, vmax=100, extent=(0, 24, len(grid), 0), interpolation="nearest")
    right.set_title("State of charge of each battery, scenario A")
    right.grid(False)
    right.set_ylabel("55 owners, by meter ID")
    right.set_yticks([])
    right.set_xticks(range(0, 25, 6), [f"{h:02d}:00" for h in range(0, 25, 6)])
    bar = fig.colorbar(image, ax=right, pad=0.02, format="{x:.0f}%")
    bar.outline.set_visible(False)
    fig.tight_layout(w_pad=1.5)
    save(fig, "battery_energy")


def regulator_fund():
    fig, axis = plt.subplots(figsize=(WIDTH, 2.4))
    for name, color, dy in (("B", REGULATOR, 3), ("D", "#C08A2B", 2), ("F", "#4B5A68", -4)):
        values = [0.0] + [float(r["closing_funds_eur"]) for r in rows(f"{name}/regulator_hourly.csv")]
        axis.plot(range(25), values, color=color)
        axis.text(24.25, values[-1] + dy, f"{name}  EUR {values[-1]:.2f}", va="center", fontsize=8.5)
    axis.axhline(5, color=MUTED, linewidth=1, linestyle=(0, (4, 2)))
    axis.text(12, 6.2, "EUR 5: full reward of EUR 0.02/kWh from here up", color=MUTED, fontsize=8, ha="center", va="bottom")
    axis.set_title("Money in the regulator's fund at the end of each hour (EUR)")
    axis.set_ylim(0, 98)
    hours_axis(axis)
    save(fig, "regulator_fund")


def week():
    fig, (top, low) = plt.subplots(2, 1, figsize=(WIDTH, 4.0), sharex=True, height_ratios=(1.25, 1))
    b, a = rows("week/B/community_hourly.csv"), rows("week/A/community_hourly.csv")
    x = np.arange(168) + 0.5
    pv, demand = (np.array([float(r[k]) for r in b]) for k in ("pv_kwh", "demand_kwh"))
    top.fill_between(x, pv, color=PV, alpha=0.3, linewidth=0)
    top.plot(x, pv, color=PV, linewidth=1.4, label="PV")
    top.plot(x, demand, color=INK, linewidth=1.4, label="Demand")
    top.set_title("PV and demand of the whole community (kWh per hour)")
    top.set_ylim(0, 2350)
    low.fill_between(x, [float(r["p2p_kwh"]) for r in b], color=P2P, linewidth=0, label="With regulator (B)")
    low.fill_between(x, [float(r["p2p_kwh"]) for r in a], color=LIGHT_P2P, linewidth=0, label="Without regulator (A)")
    low.set_title("P2P energy (kWh per hour)")
    low.set_ylim(0, None)
    for axis in (top, low):
        axis.yaxis.set_major_formatter("{x:,.0f}")
        axis.axvspan(120, 168, color="#F2F4F7", zorder=0, linewidth=0)
        for day in range(1, 7):
            axis.axvline(day * 24, color=RULE, linewidth=0.8, zorder=0)
        axis.legend(ncols=2, loc="lower right", bbox_to_anchor=(1, 0.98), handlelength=1.2)
    low.set_xlim(0, 168)
    low.set_xticks(np.arange(7) * 24 + 12, [f"{d} {n} May" for n, d in enumerate("Mon Tue Wed Thu Fri Sat Sun".split(), 11)])
    fig.tight_layout(h_pad=1.2)
    save(fig, "week")


def week_demand():
    kinds = {r["household_id"]: r["building_type"] for r in rows("week/inputs/households.csv")}
    totals = {t: np.zeros(7) for t in TYPES}
    for r in rows("week/inputs/hourly_inputs.csv"):
        totals[kinds[r["household_id"]]][int(r["hour"]) // 24] += float(r["demand_kwh"])
    fig, axis = plt.subplots(figsize=(WIDTH, 2.6))
    base = np.zeros(7)
    order = (("supermarket", "#3D5A80"), ("apartment_block", "#8FB3D9"), ("school", PV), ("small_house", "#C9CED6"))
    for key, color in order:
        axis.bar(range(7), totals[key], 0.62, bottom=base, color=color, label=TYPES[key], edgecolor="white", linewidth=1)
        base += totals[key]
    for i, value in enumerate(base):
        axis.text(i, value + 300, f"{value:,.0f}", ha="center", fontsize=8)
    axis.set_xticks(range(7), [f"{d} {n}" for n, d in enumerate("Mon Tue Wed Thu Fri Sat Sun".split(), 11)])
    axis.set_ylim(0, 29500)
    axis.yaxis.set_major_formatter("{x:,.0f}")
    axis.set_title("Demand of each day by building type (kWh)", pad=20)
    axis.legend(ncols=4, loc="lower left", bbox_to_anchor=(-0.01, 0.97), handlelength=1, handleheight=1)
    save(fig, "week_demand")


def reward_levels():
    data = rows("reward_levels.csv")
    offered = metrics("week")["B"]["surplus_available_after_self_balancing_kwh"]
    fig, axis = plt.subplots(figsize=(WIDTH, 2.7))
    ends = {}
    for fund in dict.fromkeys(r["fund"] for r in data):
        x = [float(r["reward_eur_kwh"]) for r in data if r["fund"] == fund]
        y = [100 * float(r["p2p_kwh"]) / offered for r in data if r["fund"] == fund]
        normal = fund == "fees_only"
        axis.plot(x, y, "-" if normal else "--", marker="o", markersize=5.5 if normal else 4,
                  color=P2P if normal else MUTED, zorder=3 if normal else 2)
        ends[normal] = (x[-1], y[-1])
        if normal:
            for a, b, dx, dy in zip(x, y, (.001, -.001, .001, .001, 0, -.001), (-.8, .6, -1.5, -1.6, -1.6, -1.6)):
                side = {.001: "left", -.001: "right"}.get(dx, "center")
                axis.text(a + dx, b + dy, f"{b:.1f}%", ha=side, fontsize=8)
    axis.text(0.0815, ends[False][1], "unlimited fund", va="center", color=MUTED)
    axis.text(0.0815, ends[True][1], "normal fund\n(filled by fees)", va="center")
    axis.axvline(0.02, color=REGULATOR, linewidth=1, linestyle=(0, (4, 2)), zorder=1)
    axis.text(0.0206, 53.3, "default reward", color=INK, fontsize=8)
    axis.set_xlim(-0.003, 0.0805)
    axis.set_ylim(52, 69)
    axis.set_yticks(range(52, 69, 4))
    axis.yaxis.set_major_formatter("{x:.0f}%")
    axis.set_xlabel("Reward for the P2P seller (EUR/kWh)")
    axis.set_title("P2P share of the week, scenario B. The axis starts at 52%.")
    save(fig, "reward_levels")


def demand_shift():
    data = rows("charts/data/demand_response_hourly.csv")
    x = np.arange(24) + 0.5
    pv, fixed, moved = (np.array([float(r[k]) for r in data]) for k in ("pv_kwh", "fixed_demand_kwh", "shifted_demand_kwh"))
    fig, axis = plt.subplots(figsize=(WIDTH, 2.7))
    axis.fill_between(x, pv, color=PV, alpha=0.22, linewidth=0)
    axis.plot(x, pv, color=PV, label="Own PV")
    axis.plot(x, fixed, color="#98A3AE", label="Fixed demand")
    axis.plot(x, moved, color=P2P, label="Shifted demand")
    axis.set_title("The 45 prosumers without a battery, together (kWh per hour)")
    axis.set_ylim(0, 1000)
    axis.yaxis.set_major_formatter("{x:,.0f}")
    axis.legend(ncols=3, loc="upper left", handlelength=1.4)
    hours_axis(axis)
    save(fig, "demand_shift")


def demand_shift_effect():
    fixed, moved = metrics(), metrics("demand_response")
    fig, axes = plt.subplots(1, 4, figsize=(WIDTH, 2.1), sharey=True)
    for axis, (key, title) in zip(axes, (("pv_direct_self_consumption_kwh", "Own PV used (kWh)"),
                                         ("p2p_energy_kwh", "P2P energy (kWh)"),
                                         ("grid_imports_kwh", "Grid imports (kWh)"),
                                         ("household_net_cost_eur", "Cost of meters (EUR)"))):
        change = [moved[s][key] - fixed[s][key] for s in fixed]
        axis.barh(range(6), change, 0.62, color=[P2P if c > 0 else "#D98A4B" for c in change])
        axis.axvline(0, color=MUTED, linewidth=0.8)
        span = max(abs(c) for c in change)
        for i, c in enumerate(change):
            axis.text(c + (0.05 if c > 0 else -0.05) * span, i, f"{c:+.0f}", va="center",
                      ha="left" if c > 0 else "right", fontsize=8)
        axis.set_xlim((0, span * 1.55) if change[0] > 0 else (-span * 1.55, 0))
        axis.set_xticks([])
        axis.spines[["bottom", "left"]].set_visible(False)
        axis.grid(False)
        axis.set_title(title, fontsize=8.5)
    axes[0].set_yticks(range(6), list(fixed), fontsize=9, color=INK)
    axes[0].invert_yaxis()
    fig.tight_layout(w_pad=1.2)
    save(fig, "demand_shift_effect")


if __name__ == "__main__":
    for draw in (day_of_community, building_profiles, p2p_result, surplus_destinations, costs, battery_energy,
                 regulator_fund, week, week_demand, reward_levels, demand_shift, demand_shift_effect):
        draw()
        print("drawn:", draw.__name__)
