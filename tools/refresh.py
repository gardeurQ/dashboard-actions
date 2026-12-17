"""Actualise une valeur avec les données d'internet (Yahoo Finance) puis reconstruit le dashboard.
Usage : python3 tools/refresh.py TICKER        (ex. python3 tools/refresh.py ALO)
        python3 tools/refresh.py --toutes      (toutes les valeurs, une par une)
        option --sans-build : télécharge seulement, sans relancer update.py
Ce qui est mis à jour : cours (historique mensuel + dernier cours), multiples, nouvelle publication trimestrielle
ou annuelle si Yahoo en a une plus récente que la fiche, prochaines dates (résultats, dividende) et dernières nouvelles.
Les textes d'analyse de la fiche ne sont jamais réécrits par ce script."""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, load, find_company, use_venv, save_daily
use_venv()
from live_fetch import fetch, FetchError

SYMS = os.path.join(ROOT, "symbols.json")
LIVE = os.path.join(ROOT, "overrides", "live")


def symbols():
    return json.load(open(SYMS, encoding="utf-8")) if os.path.exists(SYMS) else {}


def refresh_one(T, quiet=False):
    d = load(); co = find_company(d, T); T = co["ticker"]
    sm = symbols().get(T)
    if not sm or not sm.get("yahoo"):
        raise FetchError(f"{T} : symbole Yahoo inconnu. Ajoutez-le dans symbols.json, par ex. \"{T}\": {{\"yahoo\": \"{T}.PA\"}}.")
    live = fetch(sm["yahoo"], co.get("currency"))
    os.makedirs(LIVE, exist_ok=True)
    save_daily(T, live)
    json.dump(live, open(os.path.join(LIVE, f"{T}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if not quiet:
        q = live["quarterly"][0]["end"] if live["quarterly"] else "—"
        print(f"{co['name']} ({T}, {sm['yahoo']}) : dernier cours {live['last']['close']} {co.get('symbol', '')} le {live['last']['date']} ; "
              f"dernier trimestre chez Yahoo clos le {q} ; {len(live['news'])} nouvelles.")
    if co.get("auto") and not os.path.exists(os.path.join(ROOT, "analyses", f"{T}.json")):
        print("Note : les onglets Qualitatif et Thèse restent vides tant que l'analyse n'est pas rédigée (bouton « Faire rédiger l'analyse » ou /analyse-action).")
    return T


def build(targets=()):
    r = subprocess.run([sys.executable, os.path.join(ROOT, "update.py")], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env=dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8"))
    print(r.stdout.strip())
    if r.stderr.strip(): print(r.stderr.strip())
    bad = ("ne recoupent pas", "données d'internet inutilisables")   # seuls ces messages veulent dire que le téléchargement est inutilisable
    if any(f"ATTENTION : {t} :" in l and any(b in l for b in bad) for t in targets for l in r.stdout.splitlines()): return 2
    return r.returncode


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    if not args and "--toutes" not in flags: sys.exit(__doc__)
    targets = [c["ticker"] for c in load()["companies"]] if "--toutes" in flags else args
    errors, done = 0, []
    for t in targets:
        try:
            done.append(refresh_one(t))
        except FetchError as e:
            errors += 1; print("ERREUR :", e)
    code = 0
    if "--sans-build" not in flags and done:
        code = build(done)
    sys.exit(1 if errors or code == 2 else 0)


if __name__ == "__main__":
    main()
