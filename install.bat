@echo off
REM Installe yfinance dans un dossier .venv (Windows).
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>nul || (echo Python est introuvable. Installez-le depuis https://www.python.org en cochant "Add python.exe to PATH", puis relancez install.bat. & pause & exit /b 1)
echo Creation de .venv...
python -m venv .venv || (echo Echec de la creation de .venv. & pause & exit /b 1)
echo Installation de yfinance (1 a 2 minutes)...
.venv\Scripts\python -m pip install --upgrade pip && .venv\Scripts\python -m pip install -r requirements.txt || (echo Echec de l installation de yfinance : verifiez la connexion internet. & pause & exit /b 1)
.venv\Scripts\python -c "import yfinance; print(\"yfinance\", yfinance.__version__, \"installe.\")"
echo.
echo Installation terminee. Lancez start.bat
pause
