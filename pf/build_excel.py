"""Write outputs/irish_wind_pf_model.xlsx: the same model in live Excel formulas.

Inputs are blue (modelling convention), formulas black. Tax needs interest and interest
needs the debt size, so the workbook turns on iterative calculation to solve the loop.
"""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as L
from openpyxl.workbook.properties import CalcProperties
from .inputs import BASE as B, GBP_PER_EUR_2023
from . import scenarios

BLUE, BOLD = Font(color="0000CC"), Font(bold=True)
HEAD = PatternFill("solid", fgColor="DDE4EE")

INPUTS = [  # key, label, value or formula, unit, source
 ("mw", "Capacity", B.mw, "MW", "Assumption: illustrative size (RESS 5 wind winners: 13.65-81.6 MW)"),
 ("life", "Operating life", B.life_years, "years", "Assumption: below Arup's 35-year medium case"),
 ("cf", "P50 net capacity factor", "=670.96/(218.84*8.76)", "", "EirGrid RESS 5 Final Auction Results p.6-7: 670.96 GWh deemed energy / 218.84 MW wind"),
 ("dd", "Dispatch-down (lost, unpaid)", B.dispatch_down, "", "EirGrid Annual Renewable Constraint and Curtailment Report 2024 p.9: Ireland wind 10.1%"),
 ("sigma", "1-year energy uncertainty", B.energy_sigma_1yr, "", "Assumption: typical 8-12%"),
 ("p90", "P90 / P50 output", "=1-1.2815516*{sigma}", "", "Normal distribution, 90% one-sided"),
 ("strike", "RESS strike price", B.strike_eur_mwh, "EUR/MWh", "EirGrid RESS 5 Final Auction Results p.6: wind DEQ-weighted average"),
 ("ress", "RESS support term", B.ress_years, "years", "EirGrid RESS 5 Final Auction Results p.4: 'approximately 15 years'"),
 ("index", "Strike indexation", B.strike_indexation, "per year", "Assumption: flat nominal (conservative)"),
 ("merchant", "Post-RESS price", B.merchant_eur_mwh, "EUR/MWh", "Assumption: flat nominal; equity only"),
 ("capex_gbp", "Capex (UK proxy)", B.capex_gbp_kw, "GBP/kW", "Arup for DESNZ (Jul 2025) Table 24, medium, 2023 real"),
 ("fx", "GBP per EUR", GBP_PER_EUR_2023, "", "ECB annual average 2023 (EXR.A.GBP.EUR.SP00.A)"),
 ("capex", "Capex", "={capex_gbp}/{fx}*{mw}*1000/1000000", "EUR m", "Converted"),
 ("opex_gbp", "Opex (UK proxy)", B.opex_gbp_k_mw_yr, "GBP k/MW/yr", "Arup Table 24 medium: O&M 19.5 + insurance 3.6 + connection/UoS 17.0"),
 ("opex", "Opex, year 1", "={opex_gbp}/{fx}*{mw}/1000", "EUR m", "Converted"),
 ("infl", "Opex inflation", B.opex_inflation, "per year", "Assumption: ECB 2% target"),
 ("tax", "Corporation tax", B.tax_rate, "", "Revenue: 12.5% trading rate"),
 ("ca_years", "Wear and tear period", B.allowance_years, "years", "Revenue: plant 12.5% a year over 8 years"),
 ("ca_share", "Share of capex as plant", B.allowance_share, "", "Assumption: simplification"),
 ("tenor", "Debt tenor", B.tenor_years, "years", "Assumption: 1-year tail inside RESS term"),
 ("rate", "All-in interest rate", B.interest_rate, "", "Assumption: fixed swap + margin"),
 ("dscr50", "Sizing DSCR at P50", B.dscr_p50, "x", "Assumption: common market convention"),
 ("dscr90", "Sizing DSCR at P90", B.dscr_p90, "x", "Assumption: common market convention"),
 ("gear", "Maximum gearing", B.max_gearing, "", "Assumption"),
 ("circ", "Circularity switch", 1, "1 = on", "Set to 0, recalculate, then back to 1 if an error ever gets stuck in the interest-tax loop"),
]

def build(path="outputs/irish_wind_pf_model.xlsx"):
    wb = Workbook()
    ws = wb.active; ws.title = "Inputs"
    ws.append(["Irish onshore wind project finance model (illustrative 40 MW, RESS 5 terms)"]); ws["A1"].font = Font(bold=True, size=13)
    ws.append(["Blue = input, black = formula. EUR m unless stated."])
    ws.append(["Input", "Value", "Unit", "Source"])
    for c in ws[3]: c.font = BOLD; c.fill = HEAD
    ref = {}
    for i, (k, *_ ) in enumerate(INPUTS):
        ref[k] = f"Inputs!$B${4 + i}"
    for i, (k, label, val, unit, src) in enumerate(INPUTS):
        r = 4 + i
        if isinstance(val, str):
            val = val.format(**{kk: v.replace("Inputs!", "") for kk, v in ref.items()})
        ws.cell(r, 1, label); c = ws.cell(r, 2, val); ws.cell(r, 3, unit); ws.cell(r, 4, src)
        if not isinstance(val, str): c.font = BLUE
        c.number_format = "0.0000" if isinstance(val, float) and abs(val) < 1 else "#,##0.00"
    for col, w in zip("ABCD", (30, 12, 13, 95)): ws.column_dimensions[col].width = w

    cf = wb.create_sheet("CashFlow")
    n = B.life_years
    cols = [L(2 + t) for t in range(n + 1)]      # B = year 0 ... AF = year 30
    R = {}
    rows = ["Year", "Operating flag", "RESS flag", "Debt flag", "Energy P50 (GWh)", "Energy P90 (GWh)",
            "Price (EUR/MWh)", "Revenue P50", "Revenue P90", "Opex", "EBITDA P50", "EBITDA P90",
            "Capital allowance", "Interest", "Taxable P50", "Loss pool P50", "Tax P50",
            "Taxable P90", "Loss pool P90", "Tax P90", "CFADS P50", "CFADS P90",
            "Sculpted debt service", "Debt service", "Opening balance", "Principal", "Closing balance",
            "DSCR P50", "DSCR P90", "Equity cash flow"]
    for i, name in enumerate(rows):
        R[name] = i + 3
        cf.cell(i + 3, 1, name)
    cf.cell(1, 1, "Cash flow (EUR m)").font = Font(bold=True, size=13)
    g = lambda k: ref[k]
    first, last = cols[1], cols[-1]
    m = {}  # metric cells
    mrow = R["Equity cash flow"] + 3
    labels = ["PV of sculpted debt service", "Gearing cap", "Debt", "Scale", "Min DSCR P50",
              "Avg DSCR P50", "Min DSCR P90", "LLCR", "Equity IRR", "Gearing"]
    for j, lab in enumerate(labels):
        cf.cell(mrow + j, 1, lab).font = BOLD; m[lab] = f"$B${mrow + j}"
    for t, c in enumerate(cols):
        p = cols[t - 1] if t else None
        y = f"{c}${R['Year']}"
        f = {
         "Year": t,
         "Operating flag": f"=IF(AND({y}>=1,{y}<={g('life')}),1,0)",
         "RESS flag": f"=IF(AND({y}>=1,{y}<={g('ress')}),1,0)",
         "Debt flag": f"=IF(AND({y}>=1,{y}<={g('tenor')}),1,0)",
         "Energy P50 (GWh)": f"={g('mw')}*8.76*{g('cf')}*(1-{g('dd')})*{c}{R['Operating flag']}",
         "Energy P90 (GWh)": f"={c}{R['Energy P50 (GWh)']}*{g('p90')}",
         "Price (EUR/MWh)": f"={c}{R['RESS flag']}*{g('strike')}*(1+{g('index')})^MAX({y}-1,0)+(1-{c}{R['RESS flag']})*{c}{R['Operating flag']}*{g('merchant')}",
         "Revenue P50": f"={c}{R['Energy P50 (GWh)']}*{c}{R['Price (EUR/MWh)']}/1000",
         "Revenue P90": f"={c}{R['Energy P90 (GWh)']}*{c}{R['Price (EUR/MWh)']}/1000",
         "Opex": f"={g('opex')}*(1+{g('infl')})^MAX({y}-1,0)*{c}{R['Operating flag']}",
         "EBITDA P50": f"={c}{R['Revenue P50']}-{c}{R['Opex']}",
         "EBITDA P90": f"={c}{R['Revenue P90']}-{c}{R['Opex']}",
         "Capital allowance": f"=IF(AND({y}>=1,{y}<={g('ca_years')}),{g('capex')}*{g('ca_share')}/{g('ca_years')},0)",
         "Interest": 0 if t == 0 else f"=IF({g('circ')}=1,{c}{R['Debt flag']}*{p}{R['Closing balance']}*{g('rate')},0)",
         "Taxable P50": f"={c}{R['EBITDA P50']}-{c}{R['Capital allowance']}-{c}{R['Interest']}",
         "Loss pool P50": f"=MIN(0,{(p + str(R['Loss pool P50']) + '+') if p else ''}{c}{R['Taxable P50']})",
         "Tax P50": f"={g('tax')}*MAX(0,{(p + str(R['Loss pool P50']) + '+') if p else ''}{c}{R['Taxable P50']})",
         "Taxable P90": f"={c}{R['EBITDA P90']}-{c}{R['Capital allowance']}-{c}{R['Interest']}",
         "Loss pool P90": f"=MIN(0,{(p + str(R['Loss pool P90']) + '+') if p else ''}{c}{R['Taxable P90']})",
         "Tax P90": f"={g('tax')}*MAX(0,{(p + str(R['Loss pool P90']) + '+') if p else ''}{c}{R['Taxable P90']})",
         "CFADS P50": f"={c}{R['EBITDA P50']}-{c}{R['Tax P50']}",
         "CFADS P90": f"={c}{R['EBITDA P90']}-{c}{R['Tax P90']}",
         "Sculpted debt service": f"=MIN({c}{R['CFADS P50']}/{g('dscr50')},{c}{R['CFADS P90']}/{g('dscr90')})*{c}{R['Debt flag']}",
         "Debt service": f"={c}{R['Sculpted debt service']}*{m['Scale']}",
         "Opening balance": "" if t == 0 else f"={p}{R['Closing balance']}",
         "Principal": f"={c}{R['Debt service']}-{c}{R['Interest']}",
         "Closing balance": f"={m['Debt']}" if t == 0 else f"={c}{R['Opening balance']}-{c}{R['Principal']}",
         "DSCR P50": f'=IF({c}{R["Debt flag"]}=1,{c}{R["CFADS P50"]}/{c}{R["Debt service"]},"")',
         "DSCR P90": f'=IF({c}{R["Debt flag"]}=1,{c}{R["CFADS P90"]}/{c}{R["Debt service"]},"")',
         "Equity cash flow": f"=-({g('capex')}-{m['Debt']})" if t == 0 else f"={c}{R['CFADS P50']}-{c}{R['Debt service']}",
        }
        for name, v in f.items():
            cell = cf[f"{c}{R[name]}"]; cell.value = v
            cell.number_format = "0" if name in ("Year",) or "flag" in name else ("0.00x" if "DSCR" in name else "#,##0.00")
    yr, rate = f"$B${R['Year']}:${last}${R['Year']}", g("rate")
    rng = lambda name: f"${first}${R[name]}:${last}${R[name]}"
    metrics = {
      "PV of sculpted debt service": f"=NPV({rate},{rng('Sculpted debt service')})",
      "Gearing cap": f"={g('gear')}*{g('capex')}",
      "Debt": f"=MIN({m['PV of sculpted debt service']},{m['Gearing cap']})",
      "Scale": f"=IF({m['PV of sculpted debt service']}>0,{m['Debt']}/{m['PV of sculpted debt service']},0)",
      "Min DSCR P50": f"=MIN({rng('DSCR P50')})",
      "Avg DSCR P50": f"=AVERAGE({rng('DSCR P50')})",
      "Min DSCR P90": f"=MIN({rng('DSCR P90')})",
      "LLCR": f"=SUMPRODUCT({rng('CFADS P50')}*{rng('Debt flag')}/(1+{rate})^{first}${R['Year']}:{last}${R['Year']})/{m['Debt']}",
      "Equity IRR": f"=IRR($B${R['Equity cash flow']}:${last}${R['Equity cash flow']})",
      "Gearing": f"={m['Debt']}/{g('capex')}",
    }
    for lab, v in metrics.items():
        c = cf[m[lab].replace("$", "")]; c.value = v
        c.number_format = "0.00%" if lab in ("Equity IRR", "Gearing") else ("0.000x" if "DSCR" in lab or lab == "LLCR" else "#,##0.00")
    for r in (R["Year"],):
        for c in cf[r]: c.font = BOLD; c.fill = HEAD
    cf.column_dimensions["A"].width = 28
    cf.freeze_panes = "B4"

    sc = wb.create_sheet("Scenarios")
    _, out = scenarios.rows()
    sc.append(list(out[0].keys()))
    for c in sc[1]: c.font = BOLD; c.fill = HEAD
    for r in out: sc.append(list(r.values()))
    sc.column_dimensions["A"].width = 40; sc.column_dimensions["B"].width = 20; sc.column_dimensions["I"].width = 60
    sc.append([]); sc.append(["Values from the Python model (pf/scenarios.py); stress cases keep the base-case debt fixed."])

    wb.calculation = CalcProperties(iterate=True, iterateCount=1000, iterateDelta=1e-9, fullCalcOnLoad=True)
    wb.save(path)
    return path, m

if __name__ == "__main__":
    print(build())
