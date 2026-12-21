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

## Regulation comparisons
- B versus A: regulation increased P2P energy (difference +1288.410 kWh).
- D versus C: regulation increased P2P energy (difference +1698.248 kWh).
- F versus E: regulation increased P2P energy (difference +1697.748 kWh).

Price guidance and funded discounts can make more offers compatible. A reward cannot create PV surplus or demand, and does not guarantee improvement for other seeds or inputs.

## Battery interpretation

Self-consumption-first batteries remove PV surplus before trading and reduce later demand. Compare absolute P2P energy alongside its changing denominator. E/F defer charging until after P2P, so their offered-surplus denominator includes PV subsequently stored. Compare raw PV surplus as well.

Initial stored battery energy is an exogenous inventory. Final stored energy can differ between strategies. Costs exclude inventory valuation, battery investment, degradation, taxes and network charges other than the modeled regulator fee.

## Accounting and limits

Internal payments transfer money between households. Fees transfer money to the regulator, and rewards transfer it back. Household net costs include these transfers. Household-plus-regulator net costs equal net external-grid payments. Every summary reports numerical energy and financial reconciliation errors.

The model uses copper-plate energy settlement without feeder limits, voltage, power flow, battery aging or strategic learning. A single deterministic day supports a demonstration, not a statistical claim. No improvement is forced.
