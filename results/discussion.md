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

## Regulation comparisons
- B versus A: regulation increased P2P energy (difference +1360.228 kWh).
- D versus C: regulation increased P2P energy (difference +1771.447 kWh).
- F versus E: regulation increased P2P energy (difference +1773.673 kWh).

Price guidance and funded discounts can make more offers compatible. A reward cannot create PV surplus or demand, and does not guarantee improvement for other seeds or inputs.

## Battery interpretation

Self-consumption-first batteries remove PV surplus before trading and reduce later demand. Compare absolute P2P energy alongside its changing denominator. E/F defer charging until after P2P, so their offered-surplus denominator includes PV subsequently stored. Compare raw PV surplus as well.

Initial stored battery energy is an exogenous inventory. Final stored energy can differ between strategies. Costs exclude inventory valuation, battery investment, degradation, taxes and network charges other than the modeled regulator fee.

## Accounting and limits

Internal payments transfer money between households. Fees transfer money to the regulator, and rewards transfer it back. Household net costs include these transfers. Household-plus-regulator net costs equal net external-grid payments. Every summary reports numerical energy and financial reconciliation errors.

The model uses copper-plate energy settlement without feeder limits, voltage, power flow, battery aging or strategic learning. A single deterministic day supports a demonstration, not a statistical claim. No improvement is forced.
