"""Stress and sizing scenarios. Writes outputs/scenarios.csv and prints a markdown table."""
from dataclasses import replace
from pathlib import Path
import csv
from .inputs import BASE
from .model import run, stress, breakeven_energy, breakeven_price

def rows():
    b = run()
    out = []
    def add(name, kind, r, note):
        out.append({"scenario": name, "type": kind, "debt_eur_m": round(r.debt, 2),
                    "gearing": round(r.gearing, 3),
                    "min_dscr": round(float(r.dscr().min()), 3),
                    "avg_dscr": round(float(r.dscr().mean()), 3),
                    "llcr": round(float(r.llcr), 3),
                    "equity_irr": round(float(r.equity_irr), 4), "note": note})
    add("Base case (P50, 10.1% dispatch-down)", "sized", b, "RESS 5 price and implied capacity factor")
    add("P90 one-year output", "stress, debt fixed", stress(b, BASE.p90_factor), "P50 x (1 - 1.2816 x 10%)")
    add("Dispatch-down 14.0%", "stress, debt fixed", stress(b, (1 - 0.140) / (1 - BASE.dispatch_down)),
        "All-island 2024 level (EirGrid)")
    add("Fleet capacity factor 24%", "stress, debt fixed",
        stress(b, 0.24 / (BASE.capacity_factor_p50 * (1 - BASE.dispatch_down))),
        "EirGrid 2024 fleet figure, older turbines, after dispatch-down")
    add("Opex +20%", "stress, debt fixed",
        stress(b, inp=replace(BASE, opex_gbp_k_mw_yr=BASE.opex_gbp_k_mw_yr * 1.2)), "")
    add("Capex +20%", "re-sized", run(replace(BASE, capex_gbp_kw=BASE.capex_gbp_kw * 1.2)),
        "UK cost proxy may understate Irish costs")
    add("Interest rate +1pp", "re-sized", run(replace(BASE, interest_rate=BASE.interest_rate + 0.01)), "")
    add("No gearing cap", "re-sized", run(replace(BASE, max_gearing=1.0)), "Debt capacity from DSCR alone")
    return b, out

def main():
    b, out = rows()
    Path("outputs").mkdir(exist_ok=True)
    with open("outputs/scenarios.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=out[0].keys()); w.writeheader(); w.writerows(out)
    print("| Scenario | Type | Debt EUR m | Gearing | Min DSCR | Avg DSCR | LLCR | Equity IRR |")
    print("|---|---|---|---|---|---|---|---|")
    for r in out:
        print(f"| {r['scenario']} | {r['type']} | {r['debt_eur_m']:.1f} | {r['gearing']:.0%} | "
              f"{r['min_dscr']:.2f}x | {r['avg_dscr']:.2f}x | {r['llcr']:.2f}x | {r['equity_irr']:.1%} |")
    print(f"\nBreakeven: output can fall {breakeven_energy(b):.1%} below P50, or the strike price "
          f"{breakeven_price(b):.1%}, before the minimum DSCR reaches 1.00x (debt fixed).")

if __name__ == "__main__":
    main()
