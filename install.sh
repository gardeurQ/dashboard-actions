#!/usr/bin/env bash
# Installe la bibliothèque qui télécharge les données (yfinance) dans un dossier .venv, sans toucher au reste de l'ordinateur.
cd "$(dirname "$0")" || exit 1
if ! python3 -m venv .venv; then
  echo "Impossible de créer .venv. Sous Ubuntu/Debian : sudo apt install python3-venv, puis relancez ./install.sh"; exit 1
fi
.venv/bin/python -m pip install --upgrade pip >/dev/null
.venv/bin/python -m pip install -r requirements.txt || { echo "Échec de l'installation de yfinance (connexion internet ?)."; exit 1; }
echo "Installation terminée. Lancez ./start.sh"
