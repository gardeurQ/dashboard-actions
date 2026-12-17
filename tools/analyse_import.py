"""Analyse rédigée d'une valeur (onglets Qualitatif et Thèse) : fichier analyses/<TICKER>.json.
Ce fichier remplace, pour les rubriques qu'il contient, les textes de la fiche ; les autres rubriques restent celles de la fiche.
Modèle : analyses/MODELE.json. Contrôle : python3 tools/analyse_import.py TICKER (affiche les erreurs, ne modifie rien).
Le chargement est fait par tools/overrides.py à chaque reconstruction (update.py)."""
import json, os, sys

VERDICTS = ["Positif", "Positif prudent", "Neutre", "Négatif", "Spéculatif"]
# rubrique → (type par défaut, types permis, statuts permis ou None si libre)
SECTIONS = {
    "thesis": ("thesis", {"thesis"}, None),
    "bull": ("bull", {"bull"}, {"Fait confirmé", "Annonce de la direction", "Objectif de la direction", "Hypothèse"}),
    "bear": ("bear", {"bear"}, {"Fait confirmé", "Point de vigilance", "Annonce de la direction", "Hypothèse"}),
    "risks": ("risk", {"risk"}, {"Risque modéré", "Risque significatif", "Risque majeur"}),
    "catalysts": ("cat", {"cat"}, {"Prochaine échéance", "Partiellement intégré", "Non intégré", "Invalidation"}),
    "scenarios": ("base", {"bull", "base", "bear"}, None),
    "monitor": ("m", {"m"}, None),
    "invalidation": ("down", {"up", "down"}, None),
    "call": ("emph", {"emph", "guid", "grow", "conc", "tone"}, None),
    "insiders": ("signal", {"signal", "routine", "unknown", "caveat"}, None),
    "redflags": ("flag", {"flag"}, None),
    "investigate": ("dig", {"dig"}, None),
    "valuation": ("note", {"verdict", "note"}, None),
    "moat_verdict": ("note", {"verdict", "note"}, None),
    "dcf_notes": ("note", {"note"}, None),
    "fund_obs": ("obs", {"obs"}, None),
}
MOAT_KEYS = ["dimension", "score", "peer1", "peer1_score", "peer2", "peer2_score", "comment"]


def validate(a):
    """Renvoie (erreurs bloquantes, remarques)."""
    err, warn = [], []
    if not isinstance(a, dict): return ["Le fichier doit contenir un objet JSON { ... }."], []
    if a.get("verdict") not in VERDICTS: err.append(f"« verdict » doit être l'un de : {', '.join(VERDICTS)}.")
    if not str(a.get("verdict_line") or "").strip(): err.append("« verdict_line » manquant (une phrase qui résume l'avis).")
    if not str(a.get("date") or "")[:4].isdigit(): warn.append("« date » manquante (AAAA-MM-JJ).")
    secs = a.get("sections") or {}
    if not isinstance(secs, dict): err.append("« sections » doit être un objet { rubrique: [ ... ] }."); secs = {}
    for name, items in secs.items():
        if name not in SECTIONS: err.append(f"Rubrique inconnue : « {name} »."); continue
        if not isinstance(items, list) or not items: err.append(f"« {name} » doit être une liste non vide."); continue
        dk, kinds, statuses = SECTIONS[name]
        for i, it in enumerate(items, 1):
            where = f"{name} n°{i}"
            if not isinstance(it, dict): err.append(f"{where} : doit être un objet."); continue
            if not str(it.get("title") or "").strip() or not str(it.get("text") or "").strip(): err.append(f"{where} : « title » et « text » obligatoires.")
            if it.get("kind") and it["kind"] not in kinds: err.append(f"{where} : « kind » doit être l'un de {sorted(kinds)}.")
            if statuses and it.get("status") and it["status"] not in statuses: warn.append(f"{where} : statut inhabituel « {it['status']} ».")
    # textes d'exemple du modèle laissés tels quels (une expression du modèle, ou un champ qui ne contient que « ... »)
    PLACEHOLDERS = ("Concurrent 1", "Concurrent 2", "AAAA-MM-JJ", "Pourquoi cette note", "Fait daté et chiffré", "La thèse en une phrase",
                    "Argument haussier chiffré", "Argument baissier chiffré", "Une phrase qui résume l'avis", "Ce qu'il faudra regarder.",
                    "Valeur actuelle et seuil qui changerait l'avis.", "Question à creuser")
    texts = [str(it.get(k) or "") for items in secs.values() if isinstance(items, list) for it in items if isinstance(it, dict) for k in ("title", "text", "source")] + \
            [str(m.get(k) or "") for m in (a.get("moat") or []) if isinstance(m, dict) for k in ("peer1", "peer2", "comment")] + [str(a.get("verdict_line") or "")]
    left = sorted({p for p in PLACEHOLDERS if any(p in t for t in texts)})
    empty = sum(1 for t in texts if t.strip() in ("...", "…", ".."))
    if left or empty:
        err.append("Le fichier contient encore du texte d'exemple du modèle" + (f" ({', '.join(left)})" if left else "") +
                   (f" et {empty} champ(s) qui ne contiennent que « … »" if empty else "") + " : remplacez-le par l'analyse réelle.")
    for need in ("thesis", "bull", "bear", "risks", "catalysts"):
        if need not in secs: warn.append(f"Rubrique « {need} » absente : elle restera celle de la fiche (vide pour une fiche automatique).")
    moat = a.get("moat")
    if moat is not None:
        if not isinstance(moat, list) or not moat: err.append("« moat » doit être une liste non vide.")
        else:
            for i, m in enumerate(moat, 1):
                miss = [k for k in MOAT_KEYS if k not in m]
                if miss: err.append(f"moat n°{i} : champs manquants {miss}.")
                for k in ("score", "peer1_score", "peer2_score"):
                    try:
                        if not 1 <= float(m.get(k)) <= 5: err.append(f"moat n°{i} : « {k} » doit être entre 1 et 5.")
                    except (TypeError, ValueError):
                        err.append(f"moat n°{i} : « {k} » doit être un nombre de 1 à 5.")
    else:
        warn.append("« moat » absent : le tableau d'avantage concurrentiel restera celui de la fiche.")
    return err, warn


def rows_for(T, a):
    """Lignes prêtes à insérer : (rubriques remplacées, lignes d'analyse, lignes d'avantage concurrentiel)."""
    stamp = f"rédigé par l'agent le {a.get('date', '?')}"
    secs, out = a.get("sections") or {}, []
    for name, items in secs.items():
        dk = SECTIONS[name][0]
        for i, it in enumerate(items, 1):
            kind = it.get("kind") or ("verdict" if name in ("valuation", "moat_verdict") and i == 1 else dk)
            status = it.get("status") or ("Opinion de l'analyse" if name in ("thesis",) or kind == "verdict" else
                                          "Hypothèse" if name == "scenarios" else "À creuser" if name == "investigate" else "")
            src = (it.get("source") or "").strip()
            out.append({"ticker": T, "section": name, "rank": i, "kind": kind, "title": it["title"].strip(), "text": it["text"].strip(),
                        "status": status, "source": (src + " ; " if src else "") + stamp})
    moat = [dict({"ticker": T}, **{k: m[k] for k in MOAT_KEYS}) for m in a.get("moat") or []]
    for m in moat:
        for k in ("score", "peer1_score", "peer2_score"): m[k] = float(m[k]) if float(m[k]) % 1 else int(float(m[k]))
    return set(secs), out, moat


def load(root, T):
    p = os.path.join(root, "analyses", f"{T}.json")
    if not os.path.exists(p): return None, None
    try:
        a = json.load(open(p, encoding="utf-8"))
    except ValueError as e:
        return None, f"analyses/{T}.json illisible (JSON invalide : {e})."
    err, _ = validate(a)
    if err: return None, f"analyses/{T}.json ignoré : " + " ".join(err[:3])
    return a, None


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from common import ROOT
    T = sys.argv[1].upper()
    p = os.path.join(ROOT, "analyses", f"{T}.json")
    if not os.path.exists(p): sys.exit(f"ERREUR : {p} n'existe pas (partez de analyses/MODELE.json).")
    try:
        a = json.load(open(p, encoding="utf-8"))
    except ValueError as e:
        sys.exit(f"ERREUR : JSON invalide dans {p} : {e}")
    err, warn = validate(a)
    for w in warn: print("Remarque :", w)
    for e in err: print("ERREUR :", e)
    if err: sys.exit(1)
    s, rows, moat = rows_for(T, a)
    print(f"analyses/{T}.json est valide : {len(rows)} textes dans {len(s)} rubriques, {len(moat)} lignes d'avantage concurrentiel. Lancez update.py.")
