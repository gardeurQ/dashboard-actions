@echo off
REM Demarre le dashboard : http://localhost:8765 (fermer la fenetre ou Ctrl+C pour arreter).
chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"
if exist .venv\Scripts\python.exe (
  .venv\Scripts\python -u serve.py
) else (
  echo .venv introuvable : lancez d abord install.bat. Tentative avec le Python du systeme...
  python -u serve.py
)
pause
