"""Contrôle de cohérence des données : chaque valeur doit avoir sa fiche complète.
Affiche les problèmes et sort en erreur s'il y en a. Usage : python3 tools/check.py"""
import csv, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
def j(n): return json.load(open(os.path.join(D, n), encoding="utf-8"))
def c(n): return list(csv.DictReader(open(os.path.join(D, n), encoding="utf-8", newline="")))
co = j("companies.json"); tick = [x["ticker"] for x in co]
auto = {x["ticker"] for x in co if x.get("auto")}   # fiches créées depuis la page : textes à rédiger, pas une erreur
need = {"prix": {r["ticker"] for r in c("prices.csv")},
        "fondamentaux": {r["ticker"] for r in c("fundamentals.csv")},
        "trimestre": {r["ticker"] for r in j("quarter.json")},
        "pairs": {r["ticker"] for r in c("peers.csv")},
        "scénarios": {r["ticker"] for r in j("dcf_inputs.json")},
        "avantage concurrentiel": {r["ticker"] for r in j("moat.json")},
        "analyse": {r["ticker"] for r in j("analysis.json")}}
pb = []
for t in tick:
    for k, s in need.items():
        if t not in s: pb.append(f"{t} : aucune donnée « {k} »")
    sc = {r["scenario"] for r in j("dcf_inputs.json") if r["ticker"] == t}
    if sc != {"bear", "base", "bull"}: pb.append(f"{t} : scénarios incomplets {sorted(sc)}")
    if not any(r["ticker"] == t and not r["period"].isdigit() for r in c("fundamentals.csv")): pb.append(f"{t} : pas de ligne « 12 mois »")
    secs = {r["section"] for r in j("analysis.json") if r["ticker"] == t}
    for s in ("thesis", "bull", "bear", "risks", "valuation", "catalysts", "dcf_notes"):
        if s not in secs: pb.append(f"{t} : section d'analyse « {s} » absente")
# Fiches pas encore remplies (modèle de tools/new_ticker.py)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fiches
for t in fiches.read_actions(ROOT):
    try:
        n = fiches.incomplete_fields(fiches.load_fiche(ROOT, t))
    except FileNotFoundError:
        continue
    if n: pb.append(f"fiches/{t}.json : {n} champ(s) « À COMPLÉTER » à remplir")
for t in tick:
    for r in j("dcf_inputs.json"):
        if r["ticker"] == t and any(r.get(k) in (None, "") for k in ("revenue0_m", "rev_growth", "op_margin")): pb.append(f"{t} : scénario {r['scenario']} sans chiffre d'affaires, croissance ou marge"); break
    co = next(x for x in j("companies.json") if x["ticker"] == t)
    if co.get("shares_m") in (None, "") or co.get("net_debt_m") in (None, ""): pb.append(f"{t} : nombre d'actions ou dette nette manquant")
notes = [p for p in pb if p.split(" :")[0] in auto]
pb = [p for p in pb if p not in notes]
print(f"{len(tick)} valeurs contrôlées.")
for p in pb: print(" -", p)
if notes:
    print("Fiches automatiques (à compléter avec l'agent, ce n'est pas bloquant) :")
    for p in notes: print("   ·", p)
sys.exit(1 if pb else 0)
