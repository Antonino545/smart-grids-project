# Experiment discussion

These are model outputs for the recorded inputs and assumptions, not evidence of real-world performance.

| Scenario | P2P kWh | P2P share % | Imports kWh | Exports kWh | Household net cost EUR |
|---|---:|---:|---:|---:|---:|
| A | 681.362 | 18.306 | 15001.607 | 66.689 | 4496.481 |
| B | 1969.772 | 52.922 | 15001.607 | 66.689 | 4607.768 |
| C | 910.217 | 19.165 | 14927.726 | 247.443 | 4463.471 |
| D | 2608.465 | 54.921 | 14927.726 | 247.443 | 4563.054 |
| E | 891.311 | 18.767 | 14902.754 | 46.303 | 4468.048 |
| F | 2589.059 | 54.513 | 14771.518 | 0.000 | 4527.389 |
| G | 1777.199 | 47.748 | 15001.607 | 66.689 | 4512.525 |
| H | 1953.238 | 52.478 | 15001.607 | 66.689 | 4557.271 |
| I | 1391.190 | 37.377 | 15001.607 | 66.689 | 4496.481 |
| J | 1969.772 | 52.922 | 15001.607 | 66.689 | 4496.481 |
| K | 1917.878 | 51.528 | 15001.607 | 66.689 | 4556.217 |
| L | 2404.491 | 50.627 | 14789.640 | 0.000 | 4497.914 |

## Regulation comparisons
- B versus A: regulation increased P2P energy (difference +1288.410 kWh).
- D versus C: regulation increased P2P energy (difference +1698.248 kWh).
- F versus E: regulation increased P2P energy (difference +1697.748 kWh).

## Regulator policy variants (each compared with B)

| Scenario | Change | P2P kWh vs B | Fees EUR | Rewards EUR | Refunds EUR | Fund left EUR | Household cost vs B EUR |
|---|---|---:|---:|---:|---:|---:|---:|
| B | reference | +0.000 | 150.68 | 39.40 | 0.00 | 111.29 | +0.00 |
| G | B with a lower grid fee (EUR 0.0025/kWh) | -192.573 | 37.67 | 21.63 | 0.00 | 16.04 | -95.24 |
| H | B with a bigger reward (EUR 0.075/kWh upper tier, 0.0375 lower) | -16.534 | 150.68 | 89.89 | 0.00 | 60.79 | -50.50 |
| I | B, fee only on grid energy a neighbour could have traded | -578.582 | 0.00 | 0.00 | 0.00 | 0.00 | -111.29 |
| J | B, leftover fund refunded to P2P traders at day end | +0.000 | 150.68 | 39.40 | 111.29 | 0.00 | -111.29 |
| K | B, reward rate sized each hour to spend the fund | -51.894 | 150.68 | 90.95 | 0.00 | 59.74 | -51.55 |

## Combined scenario L (F battery order + K fund-sized reward)

| Compared with | P2P kWh change | Meter cost change EUR | Meters + regulator change EUR | Final storage change kWh |
|---|---:|---:|---:|---:|
| F | -184.567 | -29.48 | +5.44 | +15.148 |
| K | +486.613 | -58.30 | -59.59 | -117.138 |

Price guidance and funded discounts can make more offers compatible. A reward cannot create PV surplus or demand, and does not guarantee improvement for other seeds or inputs.

## Battery interpretation

Self-consumption-first batteries remove PV surplus before trading and reduce later demand. Compare absolute P2P energy alongside its changing denominator. E/F defer charging until after P2P, so their offered-surplus denominator includes PV subsequently stored. Compare raw PV surplus as well.

Initial stored battery energy is an exogenous inventory. Final stored energy can differ between strategies. Costs exclude inventory valuation, battery investment, degradation, taxes and network charges other than the modeled regulator fee.

## Accounting and limits

Internal payments transfer money between households. Fees transfer money to the regulator, and rewards transfer it back. Household net costs include these transfers. Household-plus-regulator net costs equal net external-grid payments. Every summary reports numerical energy and financial reconciliation errors.

The model uses copper-plate energy settlement without feeder limits, voltage, power flow, battery aging or strategic learning. A single deterministic day supports a demonstration, not a statistical claim. No improvement is forced.
