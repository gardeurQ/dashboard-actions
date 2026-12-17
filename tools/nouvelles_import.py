"""Contrôle du fichier nouvelles/<TICKER>.json écrit par l'agent (compétence nouvelles-action).
Usage : python3 tools/nouvelles_import.py TICKER   (affiche les erreurs, ne modifie rien)."""
import json, os, re, sys

SENS = {"positif", "négatif", "neutre", "incertain"}
IMPACT = {"fort", "moyen", "faible"}
IMPORTANCE = {"forte", "moyenne", "faible"}
HORIZON = {"court terme", "moyen terme", "les deux"}
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PLACEHOLDER = ("AAAA-MM-JJ", "https://...", "Titre de la nouvelle, en français", "Nom du média ou document, date", "Ce qui s'est passé, en mots simples")


def validate(a, T=None):
    err, warn = [], []
    if not isinstance(a, dict): return ["Le fichier doit contenir un objet JSON { ... }."], []
    if T and str(a.get("ticker") or "").upper() != T.upper(): err.append(f"« ticker » doit valoir {T}.")
    if not DATE.match(str(a.get("date") or "")): err.append("« date » : date de rédaction au format AAAA-MM-JJ.")
    if len(str(a.get("resume") or "")) < 30: err.append("« resume » manquant ou trop court (2 ou 3 phrases).")
    txt = json.dumps(a, ensure_ascii=False)
    for p in PLACEHOLDER:
        if p in txt and not (p == "AAAA-MM-JJ" and False): err.append(f"Texte du modèle encore présent : « {p} ». Remplace-le."); break
    news = a.get("nouvelles") or []
    if not isinstance(news, list) or not news: err.append("« nouvelles » : au moins une nouvelle.")
    for i, n in enumerate(news if isinstance(news, list) else [], 1):
        w = f"nouvelles n°{i}"
        if not isinstance(n, dict): err.append(f"{w} : doit être un objet."); continue
        for k in ("titre", "source", "explication", "pourquoi"):
            if not str(n.get(k) or "").strip(): err.append(f"{w} : « {k} » manquant.")
        if not DATE.match(str(n.get("date") or "")): err.append(f"{w} : « date » au format AAAA-MM-JJ.")
        if n.get("sens") not in SENS: err.append(f"{w} : « sens » doit être l'un de : {', '.join(sorted(SENS))}.")
        if n.get("impact") not in IMPACT: err.append(f"{w} : « impact » doit être fort, moyen ou faible.")
        if n.get("horizon") not in HORIZON: err.append(f"{w} : « horizon » doit être court terme, moyen terme ou les deux.")
        if n.get("url") and not str(n["url"]).startswith("http"): err.append(f"{w} : « url » doit commencer par http.")
    for i, e in enumerate(a.get("attendus") or [], 1):
        w = f"attendus n°{i}"
        if not isinstance(e, dict): err.append(f"{w} : doit être un objet."); continue
        for k in ("evenement", "attendu", "positif_si", "negatif_si"):
            if not str(e.get(k) or "").strip(): err.append(f"{w} : « {k} » manquant.")
        if e.get("date") and not DATE.match(str(e["date"])): err.append(f"{w} : « date » au format AAAA-MM-JJ (ou vide si inconnue).")
        if e.get("importance") not in IMPORTANCE: err.append(f"{w} : « importance » doit être forte, moyenne ou faible.")
    for k in ("moteurs_hausse", "risques_baisse"):
        v = a.get(k)
        if v is not None and not (isinstance(v, list) and all(isinstance(x, str) for x in v)): err.append(f"« {k} » : liste de phrases.")
    if not a.get("attendus"): warn.append("« attendus » vide : aucun rendez-vous à venir décrit.")
    return err, warn


def main():
    if len(sys.argv) < 2: print(__doc__); sys.exit(2)
    T = sys.argv[1].upper()
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "nouvelles", f"{T}.json")
    if not os.path.exists(p): print(f"ERREUR : fichier introuvable : nouvelles/{T}.json"); sys.exit(1)
    try:
        a = json.load(open(p, encoding="utf-8"))
    except ValueError as e:
        print(f"ERREUR : JSON invalide ({e}). Vérifie les virgules et les guillemets."); sys.exit(1)
    err, warn = validate(a, T)
    for e in err: print("ERREUR :", e)
    for w in warn: print("Remarque :", w)
    if err: sys.exit(1)
    print(f"nouvelles/{T}.json est valide : {len(a.get('nouvelles') or [])} nouvelle(s), {len(a.get('attendus') or [])} rendez-vous.")


if __name__ == "__main__":
    main()
