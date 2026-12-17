"""Valorisation par les flux de trésorerie actualisés (même modèle que la page, page/calc.js : SA.dcf).

Cinq années de flux à partir du chiffre d'affaires des 12 derniers mois, puis une valeur terminale (Gordon).
Les paramètres sont ceux d'une ligne de data/dcf_inputs.json (pourcentages en points : 8.0 = 8 %).

Usage : python3 tools/dcf.py TICKER     valeur par action des trois scénarios de la fiche
"""
import os
import sys

YEARS = 5


def free_cash_flows(p):
    """Flux de trésorerie disponibles des années 1 à 5."""
    rev = p["revenue0_m"]
    flows = []
    for _ in range(YEARS):
        prev, rev = rev, rev * (1 + p["rev_growth"] / 100)
        nopat = rev * p["op_margin"] / 100 * (1 - p["tax_rate"] / 100)
        flows.append(nopat + rev * p["da_pct"] / 100 - rev * p["capex_pct"] / 100 + rev * p["other_pct"] / 100
                     - (rev - prev) * p["nwc_pct"] / 100)
    return flows


def dcf(p, shares, net_debt):
    """Valeur par action : (valeur actuelle des flux + valeur terminale − dette nette) / nombre d'actions."""
    if p["wacc"] <= p["terminal_g"]:
        raise ValueError("Le taux d'actualisation doit être supérieur à la croissance terminale.")
    if not shares:
        raise ValueError("Nombre d'actions manquant.")
    w = p["wacc"] / 100
    flows = free_cash_flows(p)
    pv = sum(f / (1 + w) ** t for t, f in enumerate(flows, 1))
    terminal = flows[-1] * (1 + p["terminal_g"] / 100) / (w - p["terminal_g"] / 100)
    return (pv + terminal / (1 + w) ** YEARS - net_debt) / shares


PARAMS = ("revenue0_m", "rev_growth", "op_margin", "tax_rate", "da_pct", "capex_pct", "nwc_pct", "other_pct", "wacc", "terminal_g")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from common import load, find_company, num
    d = load()
    c = find_company(d, sys.argv[1])
    shares, nd = num(c.get("shares_m")), num(c.get("net_debt_m")) or 0.0
    for row in (r for r in d["dcf_inputs"] if r["ticker"] == c["ticker"]):
        p = {k: num(row[k]) for k in PARAMS}
        if None in p.values():
            print(f"{row['label']} : paramètres incomplets")
            continue
        try:
            print(f"{row['label']} : {dcf(p, shares, nd):.2f} {c.get('symbol', '')} par action")
        except ValueError as e:
            print(f"{row['label']} : {e}")


if __name__ == "__main__":
    main()
