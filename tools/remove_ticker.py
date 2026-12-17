"""Retire une valeur du dashboard (sa fiche est archivée, pas effacée).
Usage : python3 tools/remove_ticker.py TICKER"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, load, find_company  # noqa: E402
import fiches  # noqa: E402


def archive(src, name):
    if os.path.exists(src):
        os.makedirs(os.path.join(ROOT, "archive"), exist_ok=True)
        shutil.move(src, os.path.join(ROOT, "archive", name))


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    c = find_company(load(), sys.argv[1])
    t = c["ticker"]
    if not fiches.unfollow(ROOT, t):
        # valeur chargée sans être dans actions.txt : on la masque
        with open(os.path.join(ROOT, "overrides", "exclus.txt"), "a", encoding="utf-8") as f:
            f.write(t + "\n")
    archive(os.path.join(ROOT, "overrides", "live", f"{t}.json"), f"live_{t}.json")
    archive(os.path.join(ROOT, "overrides", "daily", f"{t}.json"), f"daily_{t}.json")
    p = os.path.join(ROOT, "overrides", "prices.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            o = json.load(f)
        o.pop(t, None)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(o, f, ensure_ascii=False, indent=1)
    print(f"{c['name']} ({t}) retirée du dashboard ; fiche archivée dans archive/. Lancez python3 update.py.")


if __name__ == "__main__":
    main()
