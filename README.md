# Irish onshore wind: project finance model

A debt-sizing and credit model for an illustrative 40 MW Irish onshore wind farm that wins a RESS 5 contract. Built in Python and mirrored in live Excel formulas; a test recalculates the workbook in Excel and checks that it matches Python.

**Result (base case):** EUR 58.4m of 14-year sculpted debt (80% gearing), minimum DSCR 1.32x at P50 and 1.22x at P90. Output can fall 24.5% before cover reaches 1.00x. Full write-up: [outputs/credit_memo.md](outputs/credit_memo.md).

## What it does

- Builds CFADS year by year: energy, RESS strike price, opex, Irish corporation tax with wear-and-tear allowances and losses carried forward.
- Sizes debt by sculpting repayments to the lower of 1.30x P50 and 1.20x P90 cover, capped at 80% gearing.
- Solves the interest-tax circularity (Python iterates; Excel uses iterative calculation with a circularity switch).
- Reports DSCR (minimum and average), LLCR and equity IRR, then runs stress cases with the debt fixed and breakeven tests on output and price.

## Sources

| Input | Value | Source |
|---|---|---|
| Strike price | EUR 96.56/MWh | EirGrid, *RESS 5 Final Auction Results*, 15 Oct 2025, p.6 (wind, DEQ-weighted) |
| Support term | ~15 years | Same document, p.4 |
| Capacity factor (P50) | 35.0% | Same document, p.6-7: 670.96 GWh deemed energy / 218.84 MW of successful wind |
| Dispatch-down | 10.1% | EirGrid, *Annual Renewable Constraint and Curtailment Report 2024*, p.9 (Ireland, wind) |
| Fleet capacity factor (stress) | 24% | Same report, p.10 |
| Capex / opex | GBP 1,588/kW; GBP 40.1k/MW/yr | Arup for DESNZ, *Renewable Energy Generation Cost and Technical Assumptions 2024 - Onshore Wind and Solar PV*, July 2025, Table 24 (medium, 2023 real) |
| FX | 0.86979 GBP/EUR | ECB annual average 2023, series EXR.A.GBP.EUR.SP00.A |
| Tax | 12.5%; plant 12.5% a year over 8 years | Revenue (corporation tax; wear and tear allowances) |

Everything else (tenor, rate, sizing ratios, energy uncertainty, post-RESS price) is a labelled assumption in [pf/inputs.py](pf/inputs.py).

## Run it

```
pip install -r requirements.txt
python -m pf.scenarios        # scenario table + breakevens
python -m pf.build_excel      # writes outputs/irish_wind_pf_model.xlsx
python -m pytest -q           # 12 tests; the Excel check needs Windows + Excel
```

## Limits

Annual model, no construction delay or interest during construction, no reserve accounts, UK costs as a proxy for Irish costs, simplified tax. Not a rating and not investment advice.

Built with AI coding tools; the inputs, checks and conclusions are mine.
