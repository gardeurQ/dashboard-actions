"""Petite synthèse d'une valeur pour le rapport : rédigée par le modèle local (Ollama) si possible,
sinon assemblée par des règles fixes. Le modèle ne reçoit que les chiffres du dashboard : il ne cherche rien sur internet."""
import json, os, urllib.request
from common import ROOT

CONF_PATH = os.path.join(ROOT, "config.json")
SYSTEM = ("Tu es un analyste financier qui écrit pour un investisseur débutant, en français simple. "
          "Tu n'utilises QUE les faits fournis ; tu n'inventes aucun chiffre ni aucune date. "
          "Tu ne donnes aucune recommandation d'achat ou de vente et tu ne présentes jamais une prévision comme un fait. "
          "Tu ne répètes pas les notes une par une.")
ASK = ("Écris une synthèse de 120 à 170 mots, en 2 ou 3 paragraphes courts, sans titre ni liste : "
       "1) ce que fait la société et la tendance de ses chiffres, 2) ce que disent la valorisation et la fenêtre d'entrée, "
       "3) la ou les prochaines dates importantes et ce qu'il faudra y regarder. Termine par une phrase sur le principal risque cité. "
       "Voici les faits (JSON) :\n")


def conf():
    try:
        return json.load(open(CONF_PATH, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def by_llm(facts, timeout=150):
    c = conf()
    if not c.get("synthese_par_ia", True): return None, "désactivée dans config.json"
    url = (c.get("ollama_url") or "http://127.0.0.1:11434").rstrip("/") + "/api/chat"
    model = c.get("ollama_model") or "gpt-oss:20b"
    body = {"model": model, "stream": False, "options": {"temperature": 0.2},
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": ASK + json.dumps(facts, ensure_ascii=False)}]}
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            txt = (json.load(r).get("message") or {}).get("content", "").strip()
    except Exception as e:
        return None, f"Ollama indisponible ({type(e).__name__})"
    if "</think>" in txt: txt = txt.split("</think>", 1)[1].strip()
    return (txt or None), model


def by_rules(f):
    """Synthèse sans IA, à partir des mêmes faits."""
    ok = lambda k: f.get(k) not in (None, "", "—")
    s = [f"{f['nom']} ({f['secteur']}) obtient une note globale de {f['note_globale']}/10 sur les critères du dashboard."]
    if ok("croissance_ca_pct_an"): s.append(f"Son chiffre d'affaires a progressé de {f['croissance_ca_pct_an']} % par an en moyenne sur les exercices suivis.")
    if ok("marge_operationnelle_pct"):
        s.append(f"Sur douze mois, la marge opérationnelle est de {f['marge_operationnelle_pct']} %" + (f" et le ROIC de {f['roic_pct']} %." if ok("roic_pct") else "."))
    if ok("per") and ok("per_moyen"): s.append(f"Le PER est de {f['per']}, contre {f['per_moyen']} en moyenne sur les exercices suivis.")
    elif not ok("per"): s.append("Le PER n'est pas calculable (bénéfice négatif ou inconnu).")
    if ok("valeur_scenario_central_vs_cours_pct"):
        v = float(str(f["valeur_scenario_central_vs_cours_pct"]).replace(",", ".").replace(" ", ""))
        s.append(f"La valeur du scénario central est {'supérieure' if v >= 0 else 'inférieure'} de {abs(round(v))} % au cours ; c'est une estimation qui dépend des hypothèses, pas un objectif.")
    fe = float(str(f["fenetre_entree_sur_100"]).replace(",", ".")) / 10 if ok("fenetre_entree_sur_100") else None
    if fe is not None:
        s.append(f"La fenêtre d'entrée est de {f['fenetre_entree_sur_100']}/100 : le cours est {'bas' if fe >= 6 else 'dans la moyenne' if fe >= 4 else 'haut'} par rapport à sa propre tendance de long terme, ce qui ne dit pas si la baisse ou la hausse va continuer.")
    ev = f.get("prochaines_dates") or []
    if ev: s.append("Prochaines dates : " + " ; ".join(f"{e['date']}, {e['evenement']}" for e in ev[:2]) + ".")
    if f.get("risque_principal"): s.append("Principal risque noté dans la fiche : " + f["risque_principal"].rstrip(".") + ".")
    return " ".join(s)


def synthesis(facts):
    txt, how = by_llm(facts)
    if txt: return txt, f"rédigée par le modèle local {how} à partir des seuls chiffres du dashboard"
    return by_rules(facts), f"assemblée par des règles fixes (synthèse par IA : {how})"
