"""Reconstruit les données à partir des fiches (fiches/<CODE>.json), régénère data.js et dashboard.html, puis contrôle le tout.
Usage : python3 update.py"""
import os
import subprocess
import sys

os.environ.setdefault("PYTHONUTF8", "1")
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
ROOT = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(ROOT, "tools")
sys.path.insert(0, TOOLS)
import defaults  # noqa: E402

# Étapes après la construction des données : chacune lit data/ et y écrit son propre fichier.
STEPS = ["overview.py", "nouvelles.py", "shortterm.py", "recap.py", "controle.py"]


def run(script, capture=True):
    cmd = [sys.executable, os.path.join(TOOLS, script)]
    if not capture:
        return subprocess.run(cmd, cwd=ROOT)
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")


def main():
    defaults.ensure()
    b = run("build_data.py")
    for line in b.stdout.splitlines():
        if line.startswith("ATTENTION"):
            print(line)
    if b.returncode:
        print(b.stderr.strip()[-3000:])
        print("\nLa reconstruction a échoué (erreur ci-dessus) : la page n'a pas été modifiée.")
        return 1
    for step in STEPS:
        r = run(step)
        out = (r.stdout + r.stderr).strip()
        if out:
            print(out)
    if run("build_page.py", capture=False).returncode:
        print("\nLa génération de la page a échoué.")
        return 1
    if run("check.py", capture=False).returncode:
        print("\nLe dashboard est généré, mais des fiches sont incomplètes (liste ci-dessus) : à corriger.")
        return 1
    print("Tout est en ordre : rechargez dashboard.html dans le navigateur.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
