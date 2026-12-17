"""Enregistre le dernier cours d'une valeur et recalcule les multiples qui en dépendent.
Usage : python3 tools/set_price.py TICKER COURS AAAA-MM-JJ "source"
Exemple : python3 tools/set_price.py ALO 9.11 2026-11-18 "Boursorama, clôture"
Le cours est dans la devise de cotation de la fiche (€, $, zł). Lancer ensuite python3 update.py."""
import json, os, sys, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, load, find_company
if len(sys.argv) < 4: sys.exit(__doc__)
t, px, date = sys.argv[1], float(sys.argv[2].replace(",", ".")), sys.argv[3]
src = sys.argv[4] if len(sys.argv) > 4 else "source non précisée"
if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date): sys.exit("Date attendue au format AAAA-MM-JJ.")
c = find_company(load(), t)
p = os.path.join(ROOT, "overrides", "prices.json")
o = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
o[c["ticker"]] = {"close": px, "date": date, "source": src}
json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{c['name']} ({c['ticker']}) : cours {px} {c.get('symbol','')} au {date} enregistré. Lancez python3 update.py.")
