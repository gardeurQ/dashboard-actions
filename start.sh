#!/usr/bin/env bash
# Démarre le dashboard : http://localhost:8765 (Ctrl+C pour arrêter).
cd "$(dirname "$0")" || exit 1
PY=python3; [ -x .venv/bin/python ] && PY=.venv/bin/python
exec "$PY" serve.py "$@"
