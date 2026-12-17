"""Affiche l'état actuel d'une fiche (dernier cours, chiffres, dernier trimestre, prochaines dates).
À lire avant de mettre à jour une valeur. Usage : python3 tools/show.py TICKER"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, find_company
if len(sys.argv) < 2: sys.exit(__doc__)
d = load(); c = find_company(d, sys.argv[1]); t = c["ticker"]
px = sorted([r for r in d["prices"] if r["ticker"] == t], key=lambda r: r["date"])
print(f"# {c['name']} ({t}) — fiche : fiches/{t}.json — avis : {c['verdict']} — {c['verdict_line']}")
print(f"Cotation : {c['listing']} ({c['currency']}) ; actions : {c['shares_m']} M ; dette nette : {c['net_debt_m']} M")
print(f"Dernier cours dans la fiche : {px[-1]['close']} ({px[-1]['date'][:7]})")
print("\n## États financiers")
for f in d["fundamentals"]:
    if f["ticker"] == t:
        print(f"{f['period']:>8} fin {f['period_end']} | CA {f['revenue']} | rés. exploit. {f['operating_income']} | rés. net {f['net_income']} | BPA {f['eps']} | FCF {f['fcf']} | PER {f['pe']}")
print("\n## Dernier trimestre")
for q in d["quarter"]:
    if q["ticker"] == t:
        print(f"- {q['metric']} ({q['unit']}) {q['q_label']} : {q['q']} | {q['prev_label']} : {q['prev']} | {q['yoy_label']} : {q['yoy']}")
print("\n## Catalyseurs et prochaines dates")
for a in d["analysis"]:
    if a["ticker"] == t and a["section"] == "catalysts":
        print(f"- [{a['status']}] {a['title']} — {a['text']}")
print("\n## Sources citées")
print("; ".join(sorted({a['source'] for a in d['analysis'] if a['ticker'] == t and a['source']}))[:1500])
