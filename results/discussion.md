# Experiment discussion

These are model outputs for the recorded inputs and assumptions, not evidence of real-world performance.

| Scenario | P2P kWh | P2P share % | Imports kWh | Exports kWh | Household net cost EUR |
|---|---:|---:|---:|---:|---:|
| A | 698.534 | 17.497 | 15120.908 | 185.990 | 4525.113 |
| B | 2058.761 | 51.569 | 15120.908 | 185.990 | 4637.007 |
| C | 929.440 | 18.516 | 15074.908 | 394.625 | 4498.795 |
| D | 2700.887 | 53.806 | 15074.908 | 394.625 | 4599.473 |
| E | 908.288 | 18.095 | 15023.454 | 157.842 | 4497.566 |
| F | 2681.961 | 53.429 | 14846.627 | 68.852 | 4545.373 |
| G | 1856.274 | 46.497 | 15120.908 | 185.990 | 4541.459 |
| H | 2051.763 | 51.394 | 15120.908 | 185.990 | 4587.194 |
| I | 1463.983 | 36.671 | 15120.908 | 185.990 | 4525.113 |
| J | 2058.761 | 51.569 | 15120.908 | 185.990 | 4525.113 |
| K | 2011.576 | 50.387 | 15120.908 | 185.990 | 4586.502 |
| L | 2458.528 | 48.978 | 14847.511 | 46.198 | 4514.042 |

## Regulation comparisons
- B versus A: regulation increased P2P energy (difference +1360.228 kWh).
- D versus C: regulation increased P2P energy (difference +1771.447 kWh).
- F versus E: regulation increased P2P energy (difference +1773.673 kWh).

## Regulator policy variants (each compared with B)

| Scenario | Change | P2P kWh vs B | Fees EUR | Rewards EUR | Refunds EUR | Fund left EUR | Household cost vs B EUR |
|---|---|---:|---:|---:|---:|---:|---:|
| B | reference | +0.000 | 153.07 | 41.18 | 0.00 | 111.89 | +0.00 |
| G | B with a lower grid fee (EUR 0.0025/kWh) | -202.488 | 38.27 | 21.92 | 0.00 | 16.35 | -95.55 |
| H | B with a bigger reward (EUR 0.075/kWh upper tier, 0.0375 lower) | -6.998 | 153.07 | 90.99 | 0.00 | 62.08 | -49.81 |
| I | B, fee only on grid energy a neighbour could have traded | -594.779 | 0.00 | 0.00 | 0.00 | 0.00 | -111.89 |
| J | B, leftover fund refunded to P2P traders at day end | +0.000 | 153.07 | 41.18 | 111.89 | 0.00 | -111.89 |
| K | B, reward rate sized each hour to spend the fund | -47.186 | 153.07 | 91.68 | 0.00 | 61.39 | -50.51 |

## Combined scenario L (F battery order + K fund-sized reward)

| Compared with | P2P kWh change | Meter cost change EUR | Meters + regulator change EUR | Final storage change kWh |
|---|---:|---:|---:|---:|
| F | -223.433 | -31.33 | +1.62 | +20.026 |
| K | +446.953 | -72.46 | -73.63 | -106.905 |

Price guidance and funded discounts can make more offers compatible. A reward cannot create PV surplus or demand, and does not guarantee improvement for other seeds or inputs.

## Battery interpretation

Self-consumption-first batteries remove PV surplus before trading and reduce later demand. Compare absolute P2P energy alongside its changing denominator. E/F defer charging until after P2P, so their offered-surplus denominator includes PV subsequently stored. Compare raw PV surplus as well.

Initial stored battery energy is an exogenous inventory. Final stored energy can differ between strategies. Costs exclude inventory valuation, battery investment, degradation, taxes and network charges other than the modeled regulator fee.

## Accounting and limits

Internal payments transfer money between households. Fees transfer money to the regulator, and rewards transfer it back. Household net costs include these transfers. Household-plus-regulator net costs equal net external-grid payments. Every summary reports numerical energy and financial reconciliation errors.

The model uses copper-plate energy settlement without feeder limits, voltage, power flow, battery aging or strategic learning. A single deterministic day supports a demonstration, not a statistical claim. No improvement is forced.
