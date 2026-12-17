"""Fichiers propres à votre installation (liste des actions, symboles Yahoo, réglages, valeurs retirées).
Le zip du dashboard ne les contient que dans defaults/ : recopier une nouvelle version par-dessus votre dossier
ne les écrase donc jamais. Ce module crée ceux qui manquent et ajoute aux autres les nouvelles entrées des valeurs par défaut."""
import json, os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF = os.path.join(ROOT, "defaults")


def ensure():
    if not os.path.isdir(DEF): return
    for name, dest in (("actions.txt", "actions.txt"), ("exclus.txt", os.path.join("overrides", "exclus.txt"))):
        p = os.path.join(ROOT, dest)
        if not os.path.exists(p) and os.path.exists(os.path.join(DEF, name)):
            os.makedirs(os.path.dirname(p) or ROOT, exist_ok=True); shutil.copy(os.path.join(DEF, name), p)
    for name in ("symbols.json", "config.json"):   # fusion : vos valeurs gardées, nouvelles clés ajoutées
        src, p = os.path.join(DEF, name), os.path.join(ROOT, name)
        if not os.path.exists(src): continue
        d = json.load(open(src, encoding="utf-8"))
        if os.path.exists(p):
            try:
                mine = json.load(open(p, encoding="utf-8"))
            except ValueError:
                mine = None
            if isinstance(mine, dict):
                merged = dict(d); merged.update(mine)
                if merged == mine: continue
                d = merged
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    ensure()
