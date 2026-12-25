# Experiment discussion

These are model outputs for the recorded inputs and assumptions, not evidence of real-world performance.

| Scenario | P2P kWh | P2P share % | Imports kWh | Exports kWh | Household net cost EUR |
|---|---:|---:|---:|---:|---:|
| A | 650.766 | 20.057 | 14950.559 | 5.101 | 4484.862 |
| B | 2399.705 | 73.959 | 14950.559 | 5.101 | 4586.424 |
| C | 832.359 | 19.625 | 14655.462 | 126.403 | 4389.055 |
| D | 3010.319 | 70.978 | 14655.462 | 126.403 | 4476.667 |
| E | 825.795 | 19.471 | 14843.687 | 0.000 | 4453.106 |
| F | 3000.864 | 70.755 | 14629.349 | 0.000 | 4475.081 |

## Regulation comparisons
- B versus A: regulation increased P2P energy (difference +1748.939 kWh).
- D versus C: regulation increased P2P energy (difference +2177.961 kWh).
- F versus E: regulation increased P2P energy (difference +2175.069 kWh).

Price guidance and funded discounts can make more offers compatible. A reward cannot create PV surplus or demand, and does not guarantee improvement for other seeds or inputs.

## Battery interpretation

Self-consumption-first batteries remove PV surplus before trading and reduce later demand. Compare absolute P2P energy alongside its changing denominator. E/F defer charging until after P2P, so their offered-surplus denominator includes PV subsequently stored. Compare raw PV surplus as well.

Initial stored battery energy is an exogenous inventory. Final stored energy can differ between strategies. Costs exclude inventory valuation, battery investment, degradation, taxes and network charges other than the modeled regulator fee.

## Accounting and limits

Internal payments transfer money between households. Fees transfer money to the regulator, and rewards transfer it back. Household net costs include these transfers. Household-plus-regulator net costs equal net external-grid payments. Every summary reports numerical energy and financial reconciliation errors.

The model uses copper-plate energy settlement without feeder limits, voltage, power flow, battery aging or strategic learning. A single deterministic day supports a demonstration, not a statistical claim. No improvement is forced.
