"""Onglet « Agenda et nouvelles » : ce que le marché attend des prochains rendez-vous, avis d'analystes récents, et nouvelles
classées (catégorie, impact habituel, sens probable). Écrit data/nouvelles.json. Lancé par update.py.

Deux niveaux :
- automatique (sans IA) : consensus de Yahoo Finance avant chaque publication, historique des surprises, changements d'avis
  des analystes, classement des titres par mots-clés. Rien d'inventé : quand on ne sait pas, c'est écrit « à lire ».
- rédigé par l'agent (compétence nouvelles-action, fichier nouvelles/<TICKER>.json) : explication de chaque nouvelle,
  ce qui est attendu, ce qui ferait monter ou baisser le cours, avec les sources. Affiché en premier quand il existe."""
import datetime as dt
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, load, num

LIVE = os.path.join(ROOT, "overrides", "live")
AI_DIR = os.path.join(ROOT, "nouvelles")

# catégorie : (mots-clés, impact habituel sur le cours à court terme)
CATS = [
    ("Prévisions annuelles", r"guidance|outlook|forecast|full[- ]year|perspectives|objectifs? (annuels?|20\d\d)|relève ses objectifs|abaisse ses objectifs|prévisions", "fort"),
    ("Avis d'analyste", r"upgrade|downgrade|price target|rating|initiat|overweight|underweight|outperform|underperform|objectif de cours|recommandation|relève (sa|son) (cible|objectif|conseil)|abaisse (sa|son)", "moyen"),
    ("Résultats", r"earnings|results|quarter|\bq[1-4]\b|revenue|sales|profit|\beps\b|résultats?|chiffre d.affaires|trimestre|semestre|bénéfice", "fort"),
    ("Rachat / cession", r"acqui|merger|takeover|buyout|to buy|to sell|divest|stake|rachat de|rachète|cession|cède|fusion|\bopa\b|offre publique", "fort"),
    ("Autorisation / justice", r"\bfda\b|\bema\b|approv|authori[sz]|lawsuit|sue[sd]?\b|court|probe|investigation|antitrust|fine[sd]?\b|settle|autorisation|feu vert|procès|tribunal|enquête|amende|plainte|litige", "moyen"),
    ("Produit / contrat / R&D", r"trial|phase (1|2|3|i|ii|iii)\b|study|launch|contract|order|wins|deal with|partnership|essai|étude|lancement|contrat|commande|partenariat|remporte", "moyen"),
    ("Incident", r"recall|strike|cyber|outage|accident|explosion|rappel|grève|cyberattaque|panne|incident", "fort"),
    ("Fiscalité / politique", r"\btax|budget|tariff|government|regulat|taxe|impôt|droits de douane|gouvernement|réglementation|surtaxe", "moyen"),
    ("Direction", r"\bceo\b|\bcfo\b|chief executive|appoint|steps down|resign|directeur général|directrice générale|nomme|nomination|démission", "moyen"),
    ("Dividende / rachat d'actions", r"dividend|buyback|share repurchase|dividende|rachat d.actions", "faible"),
    ("Marché", r"stocks?\b|shares (rise|fall)|market|index|cac ?40|stoxx|wall street|bourse", "faible"),
]
POS = r"\brises?\b|\bgains?\b|\bbeats?\b|\btops?\b|raises?|raised|upgrade|record|surges?|jumps?|soars?|rall(y|ies)|approv|\bwins?\b|strong|better than|above (estimates|expectations)|relève|bondit|s'envole|dépasse|feu vert|autorisation|hausse|meilleur que|grimpe"
NEG = r"\bmiss(es|ed)?\b|cuts?\b|lowers?|lowered|downgrade|falls?|drops?|plunges?|slumps?|tumbles?|recall|lawsuit|probe|fine[sd]?\b|warning|weak|below (estimates|expectations)|abaisse|chute|recule|baisse|plonge|rappel|amende|enquête|avertissement|décevant|déçoit|sous les attentes"


def classify(title):
    t = (title or "").lower()
    cat, imp = "Autre", "faible"
    for name, rx, i in CATS:
        if re.search(rx, t): cat, imp = name, i; break
    p, n = bool(re.search(POS, t)), bool(re.search(NEG, t))
    sens = "positif" if p and not n else "négatif" if n and not p else "à lire"
    return cat, imp, sens


def fr(v, d=1):
    return "—" if v is None else f"{v:,.{d}f}".replace(",", " ").replace(".", ",")


def frd(s):
    return f"{s[8:10]}/{s[5:7]}/{s[:4]}" if s and len(s) >= 10 else (s or "")


def kind_of(ev):
    e = (ev or "").lower()
    if any(w in e for w in ("résultat", "chiffre d'affaires", "earnings", "trimestre", "semestr", "publication")): return "resultats"
    if "dividende" in e: return "dividende"
    if "assemblée" in e: return "ag"
    if any(w in e for w in ("journée investisseurs", "capital markets", "investor day", "plan stratégique")): return "investisseurs"
    return "autre"


def expectations(T, L, sym, kind):
    """Ce que les analystes attendent (consensus de Yahoo Finance) et ce que la société a fait les fois précédentes."""
    lines = []
    est = (L or {}).get("estimates") or {}
    eps, rev = est.get("eps") or {}, est.get("revenue") or {}
    lab = {"0q": "le trimestre en cours", "0y": "l'exercice en cours"}
    for per in ("0q", "0y"):
        e, r = eps.get(per) or {}, rev.get(per) or {}
        parts = []
        if num(r.get("avg")) is not None:
            g = f" ({'+' if (r.get('growth') or 0) > 0 else ''}{fr(r.get('growth'), 1)} % sur un an)" if r.get("growth") is not None else ""
            parts.append(f"chiffre d'affaires {fr(r['avg'], 0)} M{sym}{g}")
        if num(e.get("avg")) is not None:
            g = f" ({'+' if (e.get('growth') or 0) > 0 else ''}{fr(e.get('growth'), 1)} % sur un an)" if e.get("growth") is not None else ""
            rng = f", fourchette {fr(e.get('low'), 2)} à {fr(e.get('high'), 2)}" if e.get("low") is not None and e.get("high") is not None else ""
            parts.append(f"bénéfice par action {fr(e['avg'], 2)} {sym}{g}{rng}")
        if parts:
            n = e.get("n") or r.get("n")
            lines.append(f"Consensus pour {lab[per]} : " + " ; ".join(parts) + (f" (moyenne de {int(n)} analystes, Yahoo Finance)." if n else " (Yahoo Finance)."))
    h = (L or {}).get("earnings_hist") or []
    if h:
        beat = sum(1 for x in h if x["rep"] > x["est"])
        last = h[0]
        lines.append(f"Historique : bénéfice par action au-dessus du consensus {beat} fois sur les {len(h)} dernières publications. "
                     f"La dernière fois ({frd(last['date'])}) : {fr(last['rep'], 2)} {sym} publié pour {fr(last['est'], 2)} attendu"
                     + (f" ({'+' if (last.get('surprise') or 0) > 0 else ''}{fr(last.get('surprise'), 1)} %)." if last.get("surprise") is not None else "."))
    return lines


RULES = {
    "resultats": ("forte",
                  "Chiffres au-dessus du consensus ET objectifs annuels confirmés ou relevés. Ce sont surtout les objectifs pour la suite qui comptent.",
                  "Chiffres sous le consensus, ou objectifs annuels abaissés (même avec un bon trimestre, c'est souvent ce qui fait baisser le cours).",
                  "Le cours réagit à l'écart avec ce qui était attendu, pas au chiffre lui-même : un bon résultat déjà attendu peut faire baisser le titre."),
    "investisseurs": ("forte", "Nouveaux objectifs à moyen terme supérieurs à ce qu'attend le marché, retour d'argent aux actionnaires (dividende, rachats).",
                      "Objectifs jugés prudents, investissements plus lourds que prévu.", "Journée où la direction fixe ses objectifs pour plusieurs années."),
    "dividende": ("faible", "Rien de particulier : c'est une formalité.",
                  "Ce n'est pas une mauvaise nouvelle : ce jour-là, le cours baisse mécaniquement du montant du dividende détaché.",
                  "Date de détachement : il faut détenir l'action la veille pour toucher le dividende."),
    "ag": ("faible", "Vote du dividende et des résolutions : rarement un effet sur le cours.", "Résolution rejetée, contestation d'actionnaires (rare).", ""),
    "autre": ("moyenne", "", "", ""),
}


def ai_file(T):
    p = os.path.join(AI_DIR, f"{T}.json")
    if not os.path.exists(p): return None
    try:
        A = json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return None
    try:
        from nouvelles_import import validate
        errs, _ = validate(A, T)
        if errs: return {"invalid": errs[:5]}
    except ImportError:
        pass
    try:
        A["age_days"] = (dt.date.today() - dt.date.fromisoformat(str(A.get("date"))[:10])).days
    except ValueError:
        A["age_days"] = None
    return A


def one(d, co, today):
    T, sym = co["ticker"], co.get("symbol") or "€"
    L = None
    p = os.path.join(LIVE, f"{T}.json")
    if os.path.exists(p):
        try: L = json.load(open(p, encoding="utf-8"))
        except (OSError, ValueError): L = None

    att = []
    evs = sorted((e for e in d.get("events") or [] if e.get("ticker") == T and str(e.get("date") or "") >= today), key=lambda e: e["date"])
    shown = False
    for e in evs[:6]:
        k = kind_of(e.get("event"))
        imp, pos, neg, note = RULES[k]
        try: days = (dt.date.fromisoformat(e["date"]) - dt.date.fromisoformat(today)).days
        except ValueError: days = None
        att.append({"date": e["date"], "days": days, "event": str(e.get("event") or "").split(",")[0], "estimated": bool(num(e.get("estimated"))),
                    "kind": k, "importance": imp, "attendu": expectations(T, L, sym, k) if k == "resultats" and not shown else [],
                    "positif_si": pos, "negatif_si": neg, "note": note, "source": e.get("source") or ""})
        shown = shown or k == "resultats"

    an = []
    for c in ((L or {}).get("estimates") or {}).get("changes") or []:
        if not c.get("date") or c["date"] < (dt.date.fromisoformat(today) - dt.timedelta(days=120)).isoformat(): continue
        act, ta = (c.get("action") or "").lower(), (c.get("target_action") or "").lower()
        sens = "positif" if act == "up" or ta.startswith("rais") else "négatif" if act == "down" or ta.startswith("lower") else "neutre"
        txt = {"up": "relève son avis", "down": "abaisse son avis", "init": "commence à suivre la valeur", "main": "confirme son avis", "reit": "confirme son avis"}.get(act, "avis")
        grade = f" : {c.get('from')} → {c.get('to')}" if c.get("from") and c.get("from") != c.get("to") else (f" : {c.get('to')}" if c.get("to") else "")
        tgt = ""
        if c.get("target"):
            tgt = f" ; objectif {fr(c.get('prior_target'), 0)} → {fr(c['target'], 0)} {sym}" if c.get("prior_target") and abs(c["prior_target"] - c["target"]) > 0.01 else f" ; objectif {fr(c['target'], 0)} {sym}"
        an.append({"date": c["date"], "firm": c.get("firm") or "", "sens": sens, "text": f"{c.get('firm')} {txt}{grade}{tgt}"})

    news = []
    for n in (L or {}).get("news") or []:
        cat, imp, sens = classify(n.get("title"))
        news.append({**n, "cat": cat, "impact": imp, "sens": sens})

    watch = [a.get("title") or a.get("text") for a in d.get("analysis") or [] if a.get("ticker") == T and a.get("section") == "monitor"][:5]
    return {"ticker": T, "has_live": L is not None, "fetched_at": (L or {}).get("fetched_at"), "attendus": att, "analystes": an, "news": news,
            "surveiller": [w for w in watch if w], "ia": ai_file(T)}


def main():
    d = load()
    today = dt.date.today().isoformat()
    out = [one(d, co, today) for co in d["companies"]]
    json.dump(out, open(os.path.join(ROOT, "data", "nouvelles.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
