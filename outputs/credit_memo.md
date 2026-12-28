# Credit memo: illustrative 40 MW Irish onshore wind farm on RESS 5 terms

*Practice analysis by Madhu Sudhan Srinivas. Not a rating and not a real project. Inputs are public and sourced in the README.*

## Summary

A 40 MW onshore wind farm with a RESS 5 contract at the 2025 average wind price (EUR 96.56/MWh for about 15 years) can carry about **EUR 58.4m of 14-year debt**. That is 80% of an estimated EUR 73.0m cost. At this size the 80% gearing cap binds before either cover test does.

| Metric (base case) | Value |
|---|---|
| Debt / gearing | EUR 58.4m / 80% |
| Minimum DSCR, P50 | 1.32x (years 12-13) |
| Average DSCR, P50 | 1.42x |
| Minimum DSCR, P90 one-year | 1.22x |
| LLCR | 1.43x |
| Output fall before DSCR reaches 1.00x | 24.5% |

## What supports the debt

- **Contracted price.** Revenue during the whole debt term comes from a RESS strike price set at auction. Price risk is low while the contract runs; the debt matures one year before it ends.
- **Cushion against weak wind.** A one-year P90 output still gives 1.22x. Output would have to fall 24.5% below P50, every year, before cash flow just covers debt service.
- **Sculpted repayment.** Debt service follows cash flow, so cover stays close to flat instead of being thin in early years.

## What weakens it

- **Dispatch-down is rising.** Ireland lost 10.1% of available wind energy in 2024 and the all-island figure rose from 10.7% (2023) to 14.0% (2024). The base case already treats 10.1% as lost and unpaid; at 14.0% the minimum DSCR falls to 1.24x.
- **Output assumption is the key risk.** The 35% capacity factor comes from the energy that RESS 5 winners declared. EirGrid's 2024 fleet figure is 24%, but that includes older turbines and dispatch-down. If this project performed like the fleet, the minimum DSCR would be 1.01x: no default, but almost no headroom.
- **Tax starts in year 12.** Capital allowances and early losses shelter the project from tax for 11 years. Cash tax then begins (EUR 0.88m in year 12), and this is where the minimum P50 DSCR falls.
- **Costs are a UK proxy.** Capex and opex use the UK government's 2024 onshore wind study, converted at the 2023 ECB rate. Irish costs may differ. If capex is 20% higher, re-sized debt is EUR 59.4m (68% gearing) and equity returns fall from 18.6% to 9.3%.
- **No inflation protection assumed.** The strike price is modelled flat, while opex grows 2% a year. Opex 20% higher than assumed takes the minimum DSCR to 1.24x.

## Scenarios

| Scenario | Debt EUR m | Min DSCR | Avg DSCR | LLCR | Equity IRR |
|---|---|---|---|---|---|
| Base case | 58.4 | 1.32x | 1.42x | 1.43x | 18.6% |
| P90 one-year output (debt fixed) | 58.4 | 1.22x | 1.22x | 1.22x | 10.7% |
| Dispatch-down 14.0% (debt fixed) | 58.4 | 1.24x | 1.35x | 1.36x | 15.8% |
| Fleet capacity factor 24% (debt fixed) | 58.4 | 1.01x | 1.03x | 1.02x | 4.9% |
| Opex +20% (debt fixed) | 58.4 | 1.24x | 1.36x | 1.36x | 16.0% |
| Capex +20% (re-sized) | 59.4 | 1.30x | 1.42x | 1.42x | 9.3% |
| Interest rate +1pp (re-sized) | 55.8 | 1.30x | 1.40x | 1.41x | 15.4% |

## Questions I would ask before relying on this

1. What independent energy yield assessment backs the P50, and what P90 (1-year and 10-year) does it give?
2. How does the RESS contract treat dispatch-down: which parts are compensated, and how has the project's own node performed?
3. Is the strike price indexed in any way, and what happens to revenue if market prices go negative?
4. What do the turbine supply and O&M contracts guarantee (availability, power curve, price escalation)?
5. Is there a debt service reserve account, and how many months does it cover?
6. What is the plan after year 15, when the project becomes fully merchant?

## Limits of this model

Annual periods; no construction-period interest or delay; no reserve accounts; no grid-specific Irish charges (UK use-of-system cost used as a proxy); tax simplified to 12.5% with all capex treated as plant. The sizing DSCRs (1.30x P50, 1.20x P90) are common market conventions, not any rating agency's thresholds.
