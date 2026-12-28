import sys, numpy as np, pytest
from dataclasses import replace
from pf.inputs import BASE
from pf.model import run, stress, breakeven_energy, breakeven_price, _tax

def test_inputs_trace_to_sources():
    assert BASE.capacity_factor_p50 == pytest.approx(0.3500, abs=1e-4)   # 670.96 / (218.84 * 8.76)
    assert BASE.capex_eur_m == pytest.approx(1588 / 0.8697865 * 40 / 1000)
    assert BASE.p90_factor == pytest.approx(0.8718, abs=1e-4)

def test_debt_fully_repaid_at_tenor():
    r = run()
    assert abs(r.balance[BASE.tenor_years]) < 1e-8
    assert np.all(np.abs(r.balance[BASE.tenor_years + 1:]) < 1e-8)

def test_debt_service_is_interest_plus_principal():
    r = run()
    assert np.allclose(r.debt_service, r.interest + r.principal)

def test_sizing_respects_both_dscr_floors_and_gearing():
    r = run()
    assert r.dscr("p50").min() >= BASE.dscr_p50 - 1e-9
    assert r.dscr("p90").min() >= BASE.dscr_p90 - 1e-9
    assert r.gearing <= BASE.max_gearing + 1e-12

def test_without_gearing_cap_a_dscr_floor_binds_exactly():
    r = run(replace(BASE, max_gearing=1.0))
    assert min(r.dscr("p50").min() / BASE.dscr_p50, r.dscr("p90").min() / BASE.dscr_p90) == pytest.approx(1.0)

def test_interest_tax_loop_converged():
    r = run()
    bal_prev = np.r_[0.0, r.balance[:-1]]
    expected = np.where((r.years >= 1) & (r.years <= BASE.tenor_years), bal_prev * BASE.interest_rate, 0)
    assert np.allclose(r.interest, expected)

def test_tax_carries_losses_forward():
    tax = _tax(np.array([0, 10, 10]), np.array([0, 15, 0]), np.zeros(3), 0.125)
    assert tax.tolist() == pytest.approx([0, 0, 0.625])     # 5 loss used in year 2

def test_llcr_matches_definition():
    r = run()
    disc = (1 + BASE.interest_rate) ** -np.arange(1, BASE.tenor_years + 1)
    assert r.llcr == pytest.approx((r.cfads[1:BASE.tenor_years + 1] * disc).sum() / r.debt)

def test_stress_keeps_financing_fixed_and_lowers_cover():
    b = run(); s = stress(b, 0.9)
    assert s.debt == b.debt and np.array_equal(s.debt_service, b.debt_service)
    assert s.dscr().min() < b.dscr().min()

def test_breakevens_land_on_one_times_cover():
    b = run()
    assert stress(b, 1 - breakeven_energy(b)).dscr().min() == pytest.approx(1.0, abs=1e-6)
    p = breakeven_price(b)
    s = stress(b, inp=replace(BASE, strike_eur_mwh=BASE.strike_eur_mwh * (1 - p)))
    assert s.dscr().min() == pytest.approx(1.0, abs=1e-6)

def test_higher_rate_means_less_debt():
    assert run(replace(BASE, interest_rate=0.06)).debt < run().debt

@pytest.mark.skipif(sys.platform != "win32", reason="needs Excel")
def test_excel_formulas_match_python():
    pytest.importorskip("win32com")
    from pf.build_excel import build
    from pf.excel_check import excel_metrics
    build()
    x, r = excel_metrics(), run()
    assert x["debt"] == pytest.approx(r.debt, abs=1e-4)
    assert x["min_dscr_p50"] == pytest.approx(r.dscr("p50").min(), abs=1e-6)
    assert x["min_dscr_p90"] == pytest.approx(r.dscr("p90").min(), abs=1e-6)
    assert x["llcr"] == pytest.approx(r.llcr, abs=1e-6)
    assert x["equity_irr"] == pytest.approx(r.equity_irr, abs=1e-6)
    assert abs(x["closing_balance_end_tenor"]) < 1e-6
