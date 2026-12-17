"""Contrôle des vraies fiches du dépôt : structure valide et construction complète sans erreur."""
import os

import pytest

import build_data
import fiches
from conftest import ROOT

TICKERS = fiches.read_actions(ROOT)


def test_every_followed_stock_has_a_fiche():
    missing = [t for t in TICKERS if not os.path.exists(fiches.fiche_path(ROOT, t))]
    assert missing == []


@pytest.mark.parametrize("ticker", TICKERS)
def test_fiche_structure(ticker):
    f = fiches.load_fiche(ROOT, ticker)
    assert fiches.problems(f) == []
    if not f["company"].get("auto"):   # une fiche écrite à la main a ses cours et ses trois scénarios
        assert f["prices"], "aucun cours"
        assert {r["scenario"] for r in f["dcf"]} == {"bear", "base", "bull"}


def test_full_build_succeeds(tmp_path):
    logs = []
    tb = build_data.build(root=ROOT, out=str(tmp_path), log=lambda *a: logs.append(" ".join(map(str, a))))
    assert [c["ticker"] for c in tb.companies] == [t for t in TICKERS]
    assert not [m for m in logs if "inutilisables" in m]
