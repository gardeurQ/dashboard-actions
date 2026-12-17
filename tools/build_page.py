"""Exporte data/*.csv|json vers data.js et génère dashboard.html (ouvrable par double-clic, sans serveur)."""
import csv, json, os, re, io
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA, PAGE = os.path.join(ROOT, "data"), os.path.join(ROOT, "page")

def load():
    out = {}
    for f in sorted(os.listdir(DATA)):
        p, ident = os.path.join(DATA, f), re.sub(r"\.(csv|json)$", "", f)
        if f.endswith(".csv"):
            with open(p, encoding="utf-8", newline="") as h:
                out[ident] = [{k: (None if v == "" else v) for k, v in r.items()} for r in csv.DictReader(h)]
        elif f.endswith(".json"):
            with open(p, encoding="utf-8") as h:
                out[ident] = json.load(h)
    return out

def main():
    data = load()
    with open(os.path.join(ROOT, "data.js"), "w", encoding="utf-8") as h:
        h.write("window.__DATA__=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
    frag = open(os.path.join(PAGE, "index.html"), encoding="utf-8").read()
    frag = re.sub(r'<script src="([^"]+)"></script>', r'<script src="page/\1"></script>', frag)
    html = f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dashboard d'actions</title>
<style>html,body{{margin:0;background:#12100c}}.dash-select{{font:inherit;padding:4px 28px 4px 8px;border:1px solid #444;border-radius:8px}}</style>
<script src="page/d3.min.js"></script>
<script src="data.js"></script>
<script src="page/runtime.js"></script>
</head><body><div id="dash-root">
{frag}
</div></body></html>
"""
    with open(os.path.join(ROOT, "dashboard.html"), "w", encoding="utf-8") as h:
        h.write(html)
    n = len(data.get("companies", []))
    print(f"dashboard.html et data.js générés : {n} valeurs.")

if __name__ == "__main__":
    main()
