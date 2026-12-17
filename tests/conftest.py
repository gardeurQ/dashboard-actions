"""Fixtures communes : un petit projet temporaire avec deux fiches, pour tester sans toucher aux vraies données."""
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)

import defaults  # noqa: E402
import fiches  # noqa: E402

defaults.ensure()   # crée actions.txt, symbols.json et config.json (fichiers locaux, ignorés par Git) s'ils manquent

TODAY = "2026-12-01"


def fundamentals_row(period, end, revenue, pe, ev_ebitda, fcf_yield=5.0, div_yield=2.0):
    row = {c: "" for c in fiches.F_COLS}
    row.update(period=period, period_end=end, revenue=revenue, gross_profit=revenue * 0.4, operating_income=revenue * 0.15,
               net_income=revenue * 0.1, fcf=revenue * 0.08, pe=pe, ps=1.5, ev_ebitda=ev_ebitda,
               fcf_yield=fcf_yield, div_yield=div_yield)
    for margin, part in fiches.MARGINS.items():
        row[margin] = fiches.pct(row[part], revenue)
    return row


def make_fiche(ticker, name, last_close=100.0, shares=10.0, net_debt=50.0):
    company = {"ticker": ticker, "name": name, "initials": ticker[:2], "listing": f"Paris : {ticker}", "currency": "EUR",
               "symbol": "€", "as_of": "Novembre 2026", "country": "France", "tag": "Éligible PEA", "sector": "Industrie",
               "price_basis": "Cours de test.", "shares_m": shares, "net_debt_m": net_debt, "verdict": "Neutre",
               "verdict_line": "Fiche de test", "fund_note": ""}
    f = fiches.new_fiche(company)
    f["prices"] = [{"date": f"2026-{m:02d}-01", "close": last_close - (11 - m)} for m in range(1, 12)]
    f["fundamentals"] = [fundamentals_row("2025", "2025-12-31", 1000, 10.0, 8.0),
                         fundamentals_row("12 mois", "2026-09-30", 1100, 12.0, 9.0)]
    f["peers"] = [dict(zip(fiches.P_COLS, [name, 1, "12 derniers mois", "2026-11-01", 12.0, 11.0, 1.5, 1.6, 9.0, 15.0, 6.0, 2.0, "test"]))]
    f["dcf"] = [dict(zip(fiches.D_COLS, [s, s, 1100, 3.0, 15.0, 25.0, 3.0, 3.0, 10.0, 0.0, 9.0, 2.0, "test"]))
                for s in ("bear", "base", "bull")]
    f["moat"] = [dict(zip(fiches.M_COLS, ["Marque", 3, "A", 3, "B", 2, "test"]))]
    f["analysis"] = [
        {"section": "thesis", "kind": "thesis", "title": "Thèse", "text": "Texte.", "status": "Opinion de l'analyse", "source": ""},
        {"section": "bull", "kind": "bull", "title": "Point fort 1", "text": "Texte.", "status": "Fait confirmé", "source": "test"},
        {"section": "bull", "kind": "bull", "title": "Point fort 2", "text": "Texte.", "status": "Fait confirmé", "source": "test"},
        {"section": "catalysts", "kind": "cat", "title": "Résultats annuels, le 12 février 2027", "text": "Texte.",
         "status": "Prochaine échéance", "source": ""},
    ]
    return f


@pytest.fixture
def project(tmp_path):
    """Projet minimal : deux valeurs suivies, aucun fichier d'internet."""
    root = tmp_path / "dash"
    for d in ("fiches", "overrides/live", "analyses", "agenda", "data"):
        (root / d).mkdir(parents=True)
    fiches.save_fiche(str(root), make_fiche("AAA", "Alpha SA"))
    fiches.save_fiche(str(root), make_fiche("BBB", "Beta SA", last_close=50.0, shares=20.0, net_debt=-30.0))
    (root / "actions.txt").write_text("# test\nAAA\nBBB\n", encoding="utf-8")
    (root / "symbols.json").write_text("{}", encoding="utf-8")
    return root


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
