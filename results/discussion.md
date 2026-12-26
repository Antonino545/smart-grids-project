# Experiment discussion

These are model outputs for the recorded inputs and assumptions, not evidence of real-world performance.

| Scenario | P2P kWh | P2P share % | Imports kWh | Exports kWh | Household net cost EUR |
|---|---:|---:|---:|---:|---:|
| A | 1749.638 | 44.689 | 14001.300 | 138.413 | 4192.085 |
| B | 2590.225 | 66.159 | 14001.300 | 138.413 | 4281.678 |
| C | 2124.003 | 43.049 | 13816.431 | 384.602 | 4121.853 |
| D | 3258.015 | 66.033 | 13816.431 | 384.602 | 4198.703 |
| E | 2104.432 | 42.653 | 13925.184 | 200.196 | 4165.543 |
| F | 3238.465 | 65.637 | 13626.679 | 84.695 | 4155.266 |

## Regulation comparisons
- B versus A: regulation increased P2P energy (difference +840.587 kWh).
- D versus C: regulation increased P2P energy (difference +1134.012 kWh).
- F versus E: regulation increased P2P energy (difference +1134.033 kWh).

Price guidance and funded discounts can make more offers compatible. A reward cannot create PV surplus or demand, and does not guarantee improvement for other seeds or inputs.

## Battery interpretation

Self-consumption-first batteries remove PV surplus before trading and reduce later demand. Compare absolute P2P energy alongside its changing denominator. E/F defer charging until after P2P, so their offered-surplus denominator includes PV subsequently stored. Compare raw PV surplus as well.

Initial stored battery energy is an exogenous inventory. Final stored energy can differ between strategies. Costs exclude inventory valuation, battery investment, degradation, taxes and network charges other than the modeled regulator fee.

## Accounting and limits

Internal payments transfer money between households. Fees transfer money to the regulator, and rewards transfer it back. Household net costs include these transfers. Household-plus-regulator net costs equal net external-grid payments. Every summary reports numerical energy and financial reconciliation errors.

The model uses copper-plate energy settlement without feeder limits, voltage, power flow, battery aging or strategic learning. A single deterministic day supports a demonstration, not a statistical claim. No improvement is forced.
