#!/usr/bin/env python3
"""Construit les fichiers de data/ à partir des fiches (fiches/<CODE>.json) et des données locales (overrides/, analyses/, agenda/).

Chaque fichier de sortie a une colonne `ticker` et une colonne `row_id` stable.
Usage : python3 tools/build_data.py
"""
import csv
import json
import os

import fiches
import overrides

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def slug(*parts):
    return ":".join(str(x) for x in parts)


def add_row_ids(tb, events, news, warnings):
    for r in tb.prices: r["row_id"] = slug(r["ticker"], r["date"])
    for r in tb.companies: r["row_id"] = r["ticker"]
    for r in tb.fundamentals: r["row_id"] = slug(r["ticker"], r["period"])
    for r in tb.quarter: r["row_id"] = slug(r["ticker"], r["metric"])
    for r in tb.peers: r["row_id"] = slug(r["ticker"], r["basis"], r["company"])
    for r in tb.dcf: r["row_id"] = slug(r["ticker"], r["scenario"])
    for r in tb.moat: r["row_id"] = slug(r["ticker"], r["dimension"])
    for r in tb.analysis: r["row_id"] = slug(r["ticker"], r["section"], r["rank"])
    for r in events: r["row_id"] = slug(r["ticker"], r["date"], r["kind"], r["event"][:30])
    for i, r in enumerate(news): r["row_id"] = slug(r["ticker"], i)
    for i, r in enumerate(warnings): r["row_id"] = slug(r["ticker"], "w", i)


def sort_prices(tb):
    """Cours regroupés par valeur (dans l'ordre d'apparition) puis par date."""
    order = {}
    for r in tb.prices:
        order.setdefault(r["ticker"], len(order))
    tb.prices.sort(key=lambda r: (order[r["ticker"]], r["date"]))


def write_csv(out, name, rows):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def write_json(out, name, rows):
    with open(os.path.join(out, name), "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)


def build(root=ROOT, out=None, today=None, log=print):
    """Charge, applique les données locales et écrit data/. Retourne les tables pour les tests."""
    out = out or os.path.join(root, "data")
    tb = fiches.load_all(root, warn=log)
    if not tb.companies:
        raise SystemExit("Aucune fiche chargée : vérifiez actions.txt et le dossier fiches/.")
    events, news, warnings = overrides.apply(root, tb, today=today, log=log)
    sort_prices(tb)
    add_row_ids(tb, events, news, warnings)
    os.makedirs(out, exist_ok=True)
    write_csv(out, "prices.csv", tb.prices)
    write_json(out, "companies.json", tb.companies)
    write_csv(out, "fundamentals.csv", tb.fundamentals)
    write_json(out, "quarter.json", tb.quarter)
    write_csv(out, "peers.csv", tb.peers)
    write_json(out, "dcf_inputs.json", tb.dcf)
    write_json(out, "moat.json", tb.moat)
    write_json(out, "analysis.json", tb.analysis)
    write_json(out, "events.json", events)
    write_json(out, "news.json", news)
    write_json(out, "live_warnings.json", warnings)
    log(len(tb.prices), "price rows;", len(tb.analysis), "analysis rows")
    return tb


if __name__ == "__main__":
    build()
