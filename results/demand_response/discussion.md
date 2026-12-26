# Experiment discussion

These are model outputs for the recorded inputs and assumptions, not evidence of real-world performance.

| Scenario | P2P kWh | P2P share % | Imports kWh | Exports kWh | Household net cost EUR |
|---|---:|---:|---:|---:|---:|
| A | 1711.085 | 45.843 | 13898.568 | 35.680 | 4167.430 |
| B | 2539.652 | 68.042 | 13898.568 | 35.680 | 4255.979 |
| C | 2089.965 | 43.988 | 13687.292 | 255.463 | 4090.860 |
| D | 3207.708 | 67.513 | 13687.292 | 255.463 | 4166.133 |
| E | 2070.167 | 43.571 | 13795.744 | 71.114 | 4134.456 |
| F | 3187.574 | 67.090 | 13558.288 | 16.476 | 4138.494 |

## Regulation comparisons
- B versus A: regulation increased P2P energy (difference +828.567 kWh).
- D versus C: regulation increased P2P energy (difference +1117.743 kWh).
- F versus E: regulation increased P2P energy (difference +1117.407 kWh).

Price guidance and funded discounts can make more offers compatible. A reward cannot create PV surplus or demand, and does not guarantee improvement for other seeds or inputs.

## Battery interpretation

Self-consumption-first batteries remove PV surplus before trading and reduce later demand. Compare absolute P2P energy alongside its changing denominator. E/F defer charging until after P2P, so their offered-surplus denominator includes PV subsequently stored. Compare raw PV surplus as well.

Initial stored battery energy is an exogenous inventory. Final stored energy can differ between strategies. Costs exclude inventory valuation, battery investment, degradation, taxes and network charges other than the modeled regulator fee.

## Accounting and limits

Internal payments transfer money between households. Fees transfer money to the regulator, and rewards transfer it back. Household net costs include these transfers. Household-plus-regulator net costs equal net external-grid payments. Every summary reports numerical energy and financial reconciliation errors.

The model uses copper-plate energy settlement without feeder limits, voltage, power flow, battery aging or strategic learning. A single deterministic day supports a demonstration, not a statistical claim. No improvement is forced.
