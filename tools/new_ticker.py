"""Crée la fiche vide d'une nouvelle valeur (fiches/<CODE>.json), à remplir ensuite avec des données sourcées.
Usage : python3 tools/new_ticker.py TICKER "Nom de la société" DEVISE
DEVISE : EUR, USD, PLN, GBP, CHF… Exemple : python3 tools/new_ticker.py OR "L'Oréal" EUR"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, load  # noqa: E402
import fiches  # noqa: E402

TODO = "À COMPLÉTER"
SYMBOLS = {"EUR": "€", "USD": "$", "PLN": "zł", "GBP": "£", "CHF": "CHF", "JPY": "¥"}
MOAT_DIMENSIONS = ("Marque", "Coûts de changement", "Effets de réseau", "Pouvoir de fixation des prix", "Distribution",
                   "Propriété intellectuelle", "Avantage de coûts")
# Une ligne par rubrique de texte : (section, type, titre, texte, statut, source)
TEXTS = [
    ("thesis", "thesis", TODO, f"{TODO} : la thèse en 3 ou 4 phrases.", "Opinion de l'analyse", ""),
    ("bull", "bull", TODO, f"{TODO} : point fort chiffré.", "Fait confirmé", TODO),
    ("bear", "bear", TODO, f"{TODO} : point faible chiffré.", "Fait confirmé", TODO),
    ("risks", "risk", TODO, f"{TODO} : risque.", "Risque significatif", ""),
    ("fund_obs", "obs", TODO, f"{TODO} : ce que disent les 5 ans de chiffres.", "Fait confirmé", TODO),
    ("investigate", "dig", TODO, f"{TODO} : question ouverte.", "À creuser", ""),
    ("redflags", "flag", TODO, f"{TODO} : signal d'alerte, ou « Aucun signal comptable majeur relevé ».", "Point de vigilance", ""),
    ("valuation", "verdict", TODO, f"{TODO} : prix, multiples, résultat des 3 scénarios.", "Opinion de l'analyse", TODO),
    ("catalysts", "cat", f"{TODO} : prochaine publication, date", TODO, "Prochaine échéance", ""),
    ("call", "emph", "Ce que la direction a mis en avant", TODO, "", TODO),
    ("insiders", "unknown", "Transactions d'initiés", "Non vérifiées pour cette fiche.", "Non vérifié", ""),
    ("scenarios", "base", "Scénario central", TODO, "Hypothèse", ""),
    ("monitor", "m", TODO, f"{TODO} : indicateur à suivre et sa dernière valeur.", "", ""),
    ("invalidation", "down", "La thèse serait trop optimiste si…", TODO, "", ""),
    ("moat_verdict", "verdict", TODO, f"{TODO} : l'avantage concurrentiel en 2 phrases.", "Opinion de l'analyse", ""),
    ("dcf_notes", "note", "Point de départ", f"{TODO} : CA de départ et dette nette retenus, avec leur source.", "Hypothèse", ""),
]


def template(t, name, cur):
    sym = SYMBOLS.get(cur, cur)
    ini = "".join(w[0] for w in name.replace("'", " ").split()[:2]).upper() or t[:2]
    company = {
        "ticker": t, "name": name, "initials": ini[:2],
        "listing": f"{TODO} : place de cotation : {t}", "currency": cur, "symbol": sym,
        "as_of": f"{TODO} : mois et année", "country": TODO, "tag": f"{TODO} : Éligible PEA / Hors PEA",
        "sector": f"{TODO} : activité en quelques mots",
        "price_basis": f"{TODO} : d'où viennent les cours mensuels et le dernier cours (source, date).",
        "shares_m": None, "net_debt_m": None,
        "verdict": "Neutre", "verdict_line": f"{TODO} : l'avis en une phrase",
        "fund_note": f"{TODO} : exercices (calendaires ou décalés), unité (millions de la devise), définition de la ligne « 12 mois ».",
    }
    f = fiches.new_fiche(company)
    f["quarter"] = [dict(zip(fiches.Q_COLS, [f"{TODO} : chiffre d'affaires du dernier trimestre", f"M{sym}", TODO, None, "", "", "", "", "up"]))]
    f["peers"] = [dict(zip(fiches.P_COLS, [name, 1, "12 derniers mois", f"{TODO} : AAAA-MM-JJ", "", "", "", "", "", "", "", "", f"{TODO} : source"]))]
    f["dcf"] = [dict(zip(fiches.D_COLS, row)) for row in (
        ["bear", "Pessimiste", None, None, None, 25.0, 3.0, 3.0, 10.0, 0.0, 10.0, 2.0, f"{TODO} : hypothèse pessimiste"],
        ["base", "Central", None, None, None, 25.0, 3.0, 3.0, 10.0, 0.0, 9.0, 2.5, f"{TODO} : hypothèse centrale"],
        ["bull", "Optimiste", None, None, None, 25.0, 3.0, 3.0, 10.0, 0.0, 8.5, 3.0, f"{TODO} : hypothèse optimiste"])]
    f["moat"] = [dict(zip(fiches.M_COLS, [d, None, TODO, None, TODO, None, TODO])) for d in MOAT_DIMENSIONS]
    f["analysis"] = [dict(zip(("section", "kind", "title", "text", "status", "source"), row)) for row in TEXTS]
    return f


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    t, name, cur = sys.argv[1].upper(), sys.argv[2], sys.argv[3].upper()
    if any(c["ticker"] == t for c in load()["companies"]):
        sys.exit(f"{t} est déjà suivie.")
    if os.path.exists(fiches.fiche_path(ROOT, t)):
        sys.exit(f"fiches/{t}.json existe déjà : supprimez-le ou choisissez un autre code.")
    fiches.save_fiche(ROOT, template(t, name, cur))
    fiches.follow(ROOT, t)
    print(f"Fiche créée : fiches/{t}.json. Remplissez chaque « À COMPLÉTER » et chaque null, ajoutez les cours mensuels "
          "dans « prices » et les exercices dans « fundamentals », puis lancez python3 update.py.")


if __name__ == "__main__":
    main()
