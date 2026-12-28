"""Annual project-finance model: CFADS, sculpted debt, DSCR, LLCR, equity IRR.

Year 0 = construction (capex paid, debt drawn at its end). Years 1..life = operations.
Tax depends on interest and interest depends on debt size, so the model iterates
until debt size stops moving (the same circularity the Excel version solves by iteration).
"""
from dataclasses import dataclass
import numpy as np
import numpy_financial as npf
from .inputs import Inputs, BASE


def _tax(ebitda, allowance, interest, rate):
    """Tax with losses carried forward. Returns array of tax paid."""
    pool, out = 0.0, np.zeros(len(ebitda))
    for t in range(len(ebitda)):
        base = pool + ebitda[t] - allowance[t] - interest[t]
        out[t] = rate * max(0.0, base)
        pool = min(0.0, base)
    return out


@dataclass
class Result:
    inp: Inputs
    years: np.ndarray
    energy_gwh: np.ndarray
    revenue: np.ndarray
    opex: np.ndarray
    ebitda: np.ndarray
    tax: np.ndarray
    cfads: np.ndarray
    cfads_p90: np.ndarray
    debt: float
    debt_service: np.ndarray
    interest: np.ndarray
    principal: np.ndarray
    balance: np.ndarray
    binding: str

    @property
    def tenor(self):
        return slice(1, self.inp.tenor_years + 1)

    def dscr(self, case="p50"):
        cf = self.cfads if case == "p50" else self.cfads_p90
        return cf[self.tenor] / self.debt_service[self.tenor]

    @property
    def llcr(self):
        cf = self.cfads[self.tenor]
        return npf.npv(self.inp.interest_rate, np.r_[0, cf]) / self.debt

    @property
    def gearing(self):
        return self.debt / self.inp.capex_eur_m

    @property
    def equity_irr(self):
        cf = self.cfads - self.debt_service
        cf[0] = -(self.inp.capex_eur_m - self.debt)
        return npf.irr(cf)

    def summary(self):
        return {
            "capex_eur_m": round(self.inp.capex_eur_m, 2),
            "debt_eur_m": round(self.debt, 2),
            "gearing": round(self.gearing, 4),
            "binding_constraint": self.binding,
            "min_dscr_p50": round(float(self.dscr("p50").min()), 3),
            "avg_dscr_p50": round(float(self.dscr("p50").mean()), 3),
            "min_dscr_p90": round(float(self.dscr("p90").min()), 3),
            "llcr": round(float(self.llcr), 3),
            "equity_irr": round(float(self.equity_irr), 4),
            "yr1_revenue_eur_m": round(float(self.revenue[1]), 3),
            "yr1_cfads_eur_m": round(float(self.cfads[1]), 3),
        }


def operating(inp: Inputs, energy_factor: float = 1.0):
    n = inp.life_years
    t = np.arange(n + 1)
    op = (t >= 1).astype(float)
    ress = ((t >= 1) & (t <= inp.ress_years)).astype(float)
    energy = inp.mw * 8.76 * inp.capacity_factor_p50 * (1 - inp.dispatch_down) * energy_factor * op
    strike = inp.strike_eur_mwh * (1 + inp.strike_indexation) ** np.maximum(t - 1, 0)
    price = ress * strike + (1 - ress) * op * inp.merchant_eur_mwh
    revenue = energy * price / 1000                      # GWh x EUR/MWh / 1000 = EUR m
    opex = inp.opex_eur_m_yr1 * (1 + inp.opex_inflation) ** np.maximum(t - 1, 0) * op
    allowance = np.where((t >= 1) & (t <= inp.allowance_years),
                         inp.capex_eur_m * inp.allowance_share / inp.allowance_years, 0.0)
    return t, energy, revenue, opex, revenue - opex, allowance


def run(inp: Inputs = BASE, energy_factor: float = 1.0) -> Result:
    """Size debt (or use fixed_debt for stress tests) and build the cash-flow waterfall.

    energy_factor scales output for a stress case; sizing always uses the unstressed P50/P90.
    """
    t, e50, rev50, opex, ebitda50, allow = operating(inp)
    _, e90, rev90, _, ebitda90, _ = operating(inp, inp.p90_factor)
    tn = np.zeros(len(t)); tn[1:inp.tenor_years + 1] = 1
    r = inp.interest_rate

    interest = np.zeros(len(t))
    for _ in range(200):
        cf50 = ebitda50 - _tax(ebitda50, allow, interest, inp.tax_rate)
        cf90 = ebitda90 - _tax(ebitda90, allow, interest, inp.tax_rate)
        ds_sculpt = np.minimum(cf50 / inp.dscr_p50, cf90 / inp.dscr_p90) * tn
        pv = npf.npv(r, ds_sculpt)  # npv() discounts index 0 at t=0; ds_sculpt[0] = 0
        cap = inp.max_gearing * inp.capex_eur_m
        if True:
            debt = min(pv, cap)
            binding = "gearing" if cap < pv else (
                "P50 DSCR" if np.all((cf50 / inp.dscr_p50)[1:inp.tenor_years + 1] <= (cf90 / inp.dscr_p90)[1:inp.tenor_years + 1]) else "P90 DSCR")
            ds = ds_sculpt * (debt / pv)
        bal = np.zeros(len(t)); bal[0] = debt
        new_int = np.zeros(len(t)); prin = np.zeros(len(t))
        for k in range(1, len(t)):
            new_int[k] = bal[k - 1] * r if k <= inp.tenor_years else 0.0
            prin[k] = ds[k] - new_int[k]
            bal[k] = bal[k - 1] - prin[k]
        if np.max(np.abs(new_int - interest)) < 1e-10:
            break
        interest = new_int
    res = Result(inp, t, e50, rev50, opex, ebitda50, ebitda50 - cf50, cf50, cf90,
                 debt, ds, new_int, prin, bal, binding)
    if energy_factor != 1.0:
        return stress(res, energy_factor)
    return res


def stress(base: Result, energy_factor: float = 1.0, inp: Inputs | None = None) -> Result:
    """Same debt and debt service as the base case; output scaled by energy_factor.
    inp lets a stress change prices or costs while the financing stays fixed."""
    inp = inp or base.inp
    t, e, rev, opex, ebitda, allow = operating(inp, energy_factor)
    tax = _tax(ebitda, allow, base.interest, inp.tax_rate)
    cf = ebitda - tax
    return Result(inp, t, e, rev, opex, ebitda, tax, cf, base.cfads_p90, base.debt,
                  base.debt_service, base.interest, base.principal, base.balance, "fixed")


def breakeven_energy(base: Result) -> float:
    """Largest fall in output (vs P50) before the minimum DSCR hits 1.00x, debt fixed."""
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if stress(base, mid).dscr().min() >= 1.0:
            hi = mid
        else:
            lo = mid
    return 1 - hi


def breakeven_price(base: Result) -> float:
    """Largest fall in the RESS strike price before the minimum DSCR hits 1.00x, debt fixed."""
    from dataclasses import replace
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        inp = replace(base.inp, strike_eur_mwh=base.inp.strike_eur_mwh * (1 - mid))
        if stress(base, inp=inp).dscr().min() >= 1.0:
            lo = mid
        else:
            hi = mid
    return lo
