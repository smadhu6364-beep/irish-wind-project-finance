"""Model inputs. Every number has a source or is marked ASSUMPTION.

Illustrative project: a 40 MW Irish onshore wind farm that won a RESS 5 contract.
It is not any real project; RESS 5 wind winners ranged from 13.65 MW to 81.6 MW.
"""
from dataclasses import dataclass, replace

GBP_PER_EUR_2023 = 0.8697865  # ECB annual average 2023, series EXR.A.GBP.EUR.SP00.A

@dataclass(frozen=True)
class Inputs:
    # --- Project ---
    mw: float = 40.0                     # ASSUMPTION: illustrative size
    life_years: int = 30                 # ASSUMPTION: below Arup's 35-year medium case (conservative)
    # --- Energy ---
    # RESS 5 Final Auction Results (EirGrid, 15 Oct 2025) p.6-7: successful onshore wind
    # = 670.96 GWh deemed energy quantity over 218.84 MW -> 35.0% implied capacity factor.
    capacity_factor_p50: float = 670.96 / (218.84 * 8.76)
    # EirGrid Annual Renewable Constraint and Curtailment Report 2024, p.9:
    # wind dispatch-down in Ireland = 10.1% of available energy. Treated as lost, unpaid (conservative).
    dispatch_down: float = 0.101
    # ASSUMPTION: 1-year energy uncertainty (1 standard deviation) for P90; typical range 8-12%.
    energy_sigma_1yr: float = 0.10
    # --- Revenue ---
    # RESS 5 Final Auction Results p.6: DEQ-weighted average wind strike price.
    strike_eur_mwh: float = 96.56
    # RESS 5 Final Auction Results p.4: support "typically applies for approximately 15 years".
    ress_years: int = 15
    strike_indexation: float = 0.0       # ASSUMPTION: flat nominal (conservative; T&Cs not modelled)
    merchant_eur_mwh: float = 60.0       # ASSUMPTION: post-RESS price, flat nominal; affects equity only
    # --- Costs (Arup for DESNZ, July 2025, Table 24, medium case, 2023 real GBP) ---
    capex_gbp_kw: float = 1588.0         # pre-development + construction + infrastructure
    opex_gbp_k_mw_yr: float = 40.1       # O&M 19.5 + insurance 3.6 + connection/use-of-system 17.0
    opex_inflation: float = 0.02         # ASSUMPTION: ECB 2% target
    # --- Tax (Revenue: 12.5% trading rate; plant wear and tear 12.5% a year over 8 years) ---
    tax_rate: float = 0.125
    allowance_years: int = 8
    allowance_share: float = 1.0         # ASSUMPTION: all capex qualifies as plant (simplification)
    # --- Debt (ASSUMPTIONS: common market sizing conventions, not any agency's thresholds) ---
    tenor_years: int = 14                # one-year tail inside the ~15-year RESS term
    interest_rate: float = 0.05          # all-in fixed (swap + margin)
    dscr_p50: float = 1.30
    dscr_p90: float = 1.20
    max_gearing: float = 0.80

    @property
    def capex_eur_m(self) -> float:
        return self.capex_gbp_kw / GBP_PER_EUR_2023 * self.mw * 1000 / 1e6

    @property
    def opex_eur_m_yr1(self) -> float:
        return self.opex_gbp_k_mw_yr / GBP_PER_EUR_2023 * self.mw / 1000

    @property
    def p90_factor(self) -> float:
        return 1 - 1.2815516 * self.energy_sigma_1yr

BASE = Inputs()

def with_(**kw) -> Inputs:
    return replace(BASE, **kw)
