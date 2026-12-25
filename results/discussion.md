# Experiment discussion

These are model outputs for the recorded inputs and assumptions, not evidence of real-world performance.

| Scenario | P2P kWh | P2P share % | Imports kWh | Exports kWh | Household net cost EUR |
|---|---:|---:|---:|---:|---:|
| A | 675.749 | 19.667 | 15023.510 | 78.052 | 4502.370 |
| B | 2469.765 | 71.879 | 15023.510 | 78.052 | 4603.990 |
| C | 857.042 | 19.335 | 14765.098 | 236.038 | 4415.367 |
| D | 3082.638 | 69.545 | 14765.098 | 236.038 | 4503.726 |
| E | 850.918 | 19.197 | 14923.306 | 68.243 | 4472.897 |
| F | 3073.183 | 69.331 | 14667.786 | 31.443 | 4483.978 |

## Regulation comparisons
- B versus A: regulation increased P2P energy (difference +1794.017 kWh).
- D versus C: regulation increased P2P energy (difference +2225.596 kWh).
- F versus E: regulation increased P2P energy (difference +2222.265 kWh).

Price guidance and funded discounts can make more offers compatible. A reward cannot create PV surplus or demand, and does not guarantee improvement for other seeds or inputs.

## Battery interpretation

Self-consumption-first batteries remove PV surplus before trading and reduce later demand. Compare absolute P2P energy alongside its changing denominator. E/F defer charging until after P2P, so their offered-surplus denominator includes PV subsequently stored. Compare raw PV surplus as well.

Initial stored battery energy is an exogenous inventory. Final stored energy can differ between strategies. Costs exclude inventory valuation, battery investment, degradation, taxes and network charges other than the modeled regulator fee.

## Accounting and limits

Internal payments transfer money between households. Fees transfer money to the regulator, and rewards transfer it back. Household net costs include these transfers. Household-plus-regulator net costs equal net external-grid payments. Every summary reports numerical energy and financial reconciliation errors.

The model uses copper-plate energy settlement without feeder limits, voltage, power flow, battery aging or strategic learning. A single deterministic day supports a demonstration, not a statistical claim. No improvement is forced.
