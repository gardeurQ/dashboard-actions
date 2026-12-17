"""Fonctions partagées par les outils en ligne de commande."""
import csv, json, os, sys
os.environ.setdefault("PYTHONUTF8", "1"); os.environ.setdefault("PYTHONIOENCODING", "utf-8")   # accents corrects sous Windows
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import defaults as _defaults; _defaults.ensure()
except Exception:
    pass

def load():
    d = {}
    for f in os.listdir(DATA):
        p = os.path.join(DATA, f); k = f.rsplit(".", 1)[0]
        if f.endswith(".csv"):
            d[k] = list(csv.DictReader(open(p, encoding="utf-8", newline="")))
        elif f.endswith(".json"):
            d[k] = json.load(open(p, encoding="utf-8"))
    return d

def num(v):
    try:
        return None if v in (None, "") else float(v)
    except ValueError:
        return None

def find_company(d, query):
    q = query.strip().upper()
    for c in d["companies"]:
        if c["ticker"].upper() == q: return c
    for c in d["companies"]:
        if q in c["name"].upper(): return c
    sys.exit(f"Valeur introuvable : {query}. Valeurs suivies : " + ", ".join(c["ticker"] for c in d["companies"]))

def use_venv():
    """Si yfinance manque mais que install.sh / install.bat a créé .venv, relance le script avec le Python de .venv."""
    import importlib.util
    if importlib.util.find_spec("yfinance") is not None: return
    for cand in (os.path.join(ROOT, ".venv", "bin", "python"), os.path.join(ROOT, ".venv", "Scripts", "python.exe")):
        if os.path.exists(cand) and os.path.realpath(cand) != os.path.realpath(sys.executable):
            if os.name == "nt":   # Windows : os.execv ne remplace pas le processus, on attend la fin du script relancé
                import subprocess
                sys.exit(subprocess.call([cand] + sys.argv))
            os.execv(cand, [cand] + sys.argv)


def save_daily(T, live):
    """Range les cours quotidiens à part (overrides/daily/<T>.json, format compact) : ils servent à l'onglet « Court terme »."""
    rows = live.pop("daily", None)
    if not rows: return
    p = os.path.join(ROOT, "overrides", "daily"); os.makedirs(p, exist_ok=True)
    json.dump({"fetched_at": live.get("fetched_at"), "symbol": live.get("symbol"), "rows": rows}, open(os.path.join(p, f"{T}.json"), "w", encoding="utf-8"), separators=(",", ":"))
