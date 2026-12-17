"""Ajoute une valeur au dashboard en récupérant ses données sur internet (Yahoo Finance).
Usage : python3 tools/add_live.py SYMBOLE_YAHOO [CODE]
Exemples : python3 tools/add_live.py HO.PA          (Thales, Euronext Paris → code HO)
           python3 tools/add_live.py OR.PA OR       (L'Oréal)
           python3 tools/add_live.py AAPL           (Apple, Nasdaq)
Le symbole Yahoo se trouve sur fr.finance.yahoo.com (suffixe .PA Paris, .AS Amsterdam, .BR Bruxelles, .DE Francfort,
.MI Milan, .MC Madrid, .L Londres, .SW Zurich, .WA Varsovie ; rien pour les États-Unis).
La fiche créée contient les chiffres et les cours ; les textes d'analyse restent à rédiger (avec l'agent : /maj-action)."""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, load, use_venv, save_daily
import fiches
use_venv()
from live_fetch import fetch, FetchError

EU = {"France", "Germany", "Netherlands", "Belgium", "Italy", "Spain", "Portugal", "Ireland", "Austria", "Finland", "Luxembourg", "Greece",
      "Denmark", "Sweden", "Poland", "Czech Republic", "Hungary", "Romania", "Bulgaria", "Croatia", "Slovenia", "Slovakia", "Estonia",
      "Latvia", "Lithuania", "Cyprus", "Malta", "Norway", "Iceland", "Liechtenstein"}
PAYS = {"France": "France", "Germany": "Allemagne", "Netherlands": "Pays-Bas", "Belgium": "Belgique", "Italy": "Italie", "Spain": "Espagne",
        "Switzerland": "Suisse", "United Kingdom": "Royaume-Uni", "United States": "États-Unis", "Poland": "Pologne", "Sweden": "Suède",
        "Denmark": "Danemark", "Norway": "Norvège", "Finland": "Finlande", "Ireland": "Irlande", "Portugal": "Portugal", "Japan": "Japon",
        "Canada": "Canada", "Luxembourg": "Luxembourg", "Austria": "Autriche"}
SYM = {"EUR": "€", "USD": "$", "PLN": "zł", "GBP": "£", "CHF": "CHF", "JPY": "¥", "SEK": "kr", "DKK": "kr", "NOK": "kr", "CAD": "C$"}


def add(symbol, code=None, quiet=False):
    symbol = symbol.strip().upper()
    T = (code or re.split(r"[.\-=^]", symbol)[0]).upper()
    T = re.sub(r"[^A-Z0-9]", "", T)[:8] or "X"
    d = load()
    if any(c["ticker"] == T for c in d["companies"]):
        raise FetchError(f"Le code {T} est déjà utilisé dans le dashboard. Choisissez un autre code.")
    path = fiches.fiche_path(ROOT, T)
    if os.path.exists(path):
        raise FetchError(f"fiches/{T}.json existe déjà : supprimez-le ou choisissez un autre code.")
    live = fetch(symbol, None)   # devise de la cotation
    I = live["info"]; cur = live["currency"]; name = I["name"]
    words = [w for w in re.split(r"[\s'\-]+", name) if w and w[0].isalpha() and w.upper() not in ("SA", "S.A.", "SE", "NV", "N.V.", "AG", "PLC", "INC.", "INC", "CORP", "CORPORATION")]
    ini = ("".join(w[0] for w in words[:2]) if len(words) >= 2 else (words[0][:2] if words else T[:2])).upper()
    pays = PAYS.get(I.get("country"), I.get("country") or "")
    tag = "Éligible PEA (à vérifier)" if I.get("country") in EU else "Hors PEA"
    co = {"ticker": T, "name": name, "initials": ini[:2], "listing": f"{I.get('exchange') or 'Bourse'} : {symbol}", "currency": cur,
          "symbol": SYM.get(cur, cur), "as_of": "", "country": pays, "tag": tag, "sector": " · ".join(x for x in (I.get("sector"), I.get("industry")) if x),
          "price_basis": f"Cours mensuels de Yahoo Finance ({symbol}), en {cur}.", "shares_m": None, "net_debt_m": None,
          "verdict": "Non évalué", "verdict_line": "fiche automatique : l'analyse reste à rédiger", "fund_note": "", "auto": True}
    # Les chiffres viennent de overrides/live/<T>.json (bouton « Actualiser ») ; les textes restent à rédiger (/maj-action).
    fiches.save_fiche(ROOT, fiches.new_fiche(co))
    os.makedirs(os.path.join(ROOT, "overrides", "live"), exist_ok=True)
    save_daily(T, live)
    json.dump(live, open(os.path.join(ROOT, "overrides", "live", f"{T}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sp = os.path.join(ROOT, "symbols.json")
    sm = json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else {}
    sm[T] = {"yahoo": symbol, "auto": True}
    json.dump(sm, open(sp, "w", encoding="utf-8"), indent=1)
    fiches.follow(ROOT, T)
    if not quiet: print(f"{name} ajoutée sous le code {T} ({symbol}, {cur}).")
    return T


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    try:
        add(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    except FetchError as e:
        sys.exit("ERREUR : " + str(e))
    subprocess.run([sys.executable, os.path.join(ROOT, "update.py")], cwd=ROOT)
