"""Fait rédiger la conclusion de l'onglet Récap par le modèle local (Ollama), à partir des seuls chiffres du dashboard.
Usage : python3 tools/recap_ai.py TICKER   → écrit recap_ai/<TICKER>.md (puis lancez update.py)
Pour une conclusion qui tient compte des dernières nouvelles trouvées sur internet, demandez /conclusion-action à l'agent."""
import datetime as dt, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT
import synth

SYSTEM = ("Tu es un analyste financier qui écrit pour un investisseur débutant, en français simple. Tu n'utilises QUE les faits fournis "
          "et tu n'inventes aucun chiffre. Tu ne dis jamais « achetez » ou « vendez » : tu expliques ce que disent les chiffres, "
          "à quel horizon le dossier paraît plus ou moins attrayant, et ce qui pourrait mal tourner. Les projections sont des scénarios, pas des certitudes.")
ASK = ("Écris la conclusion d'une fiche d'action en Markdown, 250 à 350 mots, avec exactement ces intertitres de niveau 3 : "
       "« ### En bref », « ### Court, moyen et long terme », « ### Ce qu'on peut espérer, et le risque », « ### Ce qu'il faut surveiller ». "
       "Sous « Court, moyen et long terme », une phrase par horizon qui reprend sa note et dit pourquoi. "
       "Sous « Ce qu'on peut espérer », reprends le scénario central à 5 ans et la fourchette pessimiste–optimiste (pour 1 000 € investis), "
       "puis le niveau de risque, la volatilité et la pire baisse passée. Termine par une phrase rappelant que ce n'est pas un conseil. Faits (JSON) :\n")


def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    T = sys.argv[1].upper()
    rec = {r["ticker"]: r for r in json.load(open(os.path.join(ROOT, "data", "recap.json"), encoding="utf-8"))}
    if T not in rec: sys.exit(f"ERREUR : {T} absent de data/recap.json (lancez update.py).")
    r = rec[T]
    co = next(c for c in json.load(open(os.path.join(ROOT, "data", "companies.json"), encoding="utf-8")) if c["ticker"] == T)
    facts = {"nom": co["name"], "secteur": co.get("sector"), "cours": r["price"], "devise": r["symbol"], "note_globale_sur_10": r["score10"],
             "horizons": [{"horizon": h["name"], "note_sur_10": h["score"], "lecture": h["label"], "critères": h["based_on"]} for h in r["horizons"]],
             "points_forts": r["strengths"], "points_faibles": r["weaknesses"],
             "chiffres": [{"donnée": i["name"], "valeur": i["value"], "verdict": i["verdict"], "pourquoi": i["why"]} for s in r["sections"] for i in s["items"] if i["verdict"] != "inconnu"],
             "projection": {"méthode": r["projection"].get("method"), "hypothèses": r["projection"].get("assumptions"), "tableau": r["projection"].get("rows"),
                            "1000_euros_dans_5_ans": r["projection"].get("per_1000")},
             "risque": r["risk"], "avis_de_la_fiche": f"{r.get('verdict')} — {r.get('verdict_line')}"}
    conf = synth.conf()
    old_sys, old_ask = synth.SYSTEM, synth.ASK
    synth.SYSTEM, synth.ASK = SYSTEM, ASK
    try:
        txt, how = synth.by_llm(facts, timeout=300)
    finally:
        synth.SYSTEM, synth.ASK = old_sys, old_ask
    if not txt:
        sys.exit(f"ERREUR : la conclusion n'a pas pu être rédigée ({how}). Vérifiez qu'Ollama tourne et que le modèle {conf.get('ollama_model')} est installé.")
    os.makedirs(os.path.join(ROOT, "recap_ai"), exist_ok=True)
    head = f"*Rédigé par le modèle local {how} le {dt.date.today().isoformat()}, à partir des seuls chiffres du dashboard (sans recherche internet).*\n\n"
    open(os.path.join(ROOT, "recap_ai", f"{T}.md"), "w", encoding="utf-8").write(head + txt.strip() + "\n")
    print(f"Conclusion rédigée pour {co['name']} ({T}) : recap_ai/{T}.md")


if __name__ == "__main__":
    main()
