"""Calculs financiers : actualisation des flux (tools/dcf.py), lignes de chiffres (tools/livecalc.py), scores comptables."""
import pytest

import dcf
import livecalc
import scores_calc

BASE = {"revenue0_m": 100.0, "rev_growth": 0.0, "op_margin": 10.0, "tax_rate": 0.0, "da_pct": 0.0, "capex_pct": 0.0,
        "nwc_pct": 0.0, "other_pct": 0.0, "wacc": 10.0, "terminal_g": 0.0}


def test_constant_flow_without_growth_is_a_perpetuity():
    # 10 par an, actualisé à 10 %, sans croissance : valeur = 10 / 0,10 = 100
    assert dcf.dcf(BASE, shares=1, net_debt=0) == pytest.approx(100.0)


def test_net_debt_and_shares():
    assert dcf.dcf(BASE, shares=4, net_debt=20) == pytest.approx(20.0)   # (100 − 20) / 4
    assert dcf.dcf(BASE, shares=1, net_debt=-50) == pytest.approx(150.0)  # trésorerie nette : s'ajoute


def test_growth_raises_the_value():
    assert dcf.dcf(dict(BASE, rev_growth=5.0, terminal_g=2.0), 1, 0) > dcf.dcf(BASE, 1, 0)


def test_working_capital_is_consumed_by_growth():
    flows = dcf.free_cash_flows(dict(BASE, rev_growth=10.0, nwc_pct=10.0))
    # année 1 : CA 110, résultat 11, besoin en fonds de roulement 10 % de la hausse (10) = 1
    assert flows[0] == pytest.approx(10.0)
    assert len(flows) == 5


def test_discount_rate_must_exceed_terminal_growth():
    with pytest.raises(ValueError):
        dcf.dcf(dict(BASE, terminal_g=10.0), 1, 0)


def test_shares_are_required():
    with pytest.raises(ValueError):
        dcf.dcf(BASE, 0, 0)


def test_fund_row_computes_ratios_from_raw_items():
    items = {"revenue": 1000, "gross_profit": 400, "operating_income": 150, "net_income": 100, "eps": 5.0, "fcf": 80,
             "ocf": 120, "dividends": 40, "equity": 500, "total_debt": 300, "cash": 100, "ebitda": 200,
             "cur_assets": 600, "cur_liab": 400, "inventory": 100}
    row = livecalc.fund_row("2025", "2025-12-31", items, price=50.0, shares_m=20.0)
    assert row["gross_margin"] == 40.0
    assert row["pe"] == 10.0                    # 50 / 5
    assert row["ps"] == 1.0                     # capitalisation 1 000 / CA 1 000
    assert row["ev_ebitda"] == 6.0              # (1 000 + 300 − 100) / 200
    assert row["roe"] == 20.0
    assert row["payout"] == 40.0
    assert row["quick_ratio"] == 1.25           # (600 − 100) / 400


def test_fund_row_leaves_meaningless_ratios_empty():
    row = livecalc.fund_row("2025", "2025-12-31", {"revenue": 1000, "net_income": -50, "eps": -1.0}, price=10.0, shares_m=5.0)
    assert row["pe"] == ""          # pas de PER sur une perte
    assert row["payout"] == ""


def test_french_date():
    assert livecalc.fr_date("2027-02-12") == "12 févr. 2027"


def year(**items):
    return {"items": items}


def test_piotroski_counts_only_computable_criteria():
    cur = year(total_assets=1000, net_income=80, ocf=120, lt_debt=200, cur_assets=500, cur_liab=250, shares_out=100,
               gross_profit=400, revenue=900)
    prev = year(total_assets=1000, net_income=50, ocf=90, lt_debt=250, cur_assets=450, cur_liab=250, shares_out=100,
                gross_profit=350, revenue=850)
    score, detail, known = scores_calc.piotroski(cur, prev)
    assert known == 9 and score == 9 and len(detail) == 9


def test_piotroski_with_missing_data():
    score, _, known = scores_calc.piotroski(year(net_income=10), year())
    assert known < 9 and 0 <= score <= known
