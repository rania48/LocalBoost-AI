@echo off
chcp 65001 >nul
REM Installation de LocalBoost AI sous Windows (Python 3.10+ et Node.js 18+ requis)
cd /d "%~dp0"
where python >nul 2>nul || (echo Python introuvable. Installez Python 3.10 ou plus recent. & pause & exit /b 1)
where npm >nul 2>nul || (echo Node.js introuvable. Installez Node.js 18 ou plus recent. & pause & exit /b 1)
if not exist logs mkdir logs
echo [1/4] Environnement Python...
if not exist backend\.venv python -m venv backend\.venv
call backend\.venv\Scripts\python -m pip install --upgrade pip >nul
call backend\.venv\Scripts\python -m pip install -r backend\requirements-dev.txt || (echo Echec de l'installation Python & pause & exit /b 1)
echo [2/4] Fichier .env et secrets locaux...
call backend\.venv\Scripts\python scripts\generate_secrets.py
echo [3/4] Dependances du frontend...
cd frontend
call npm install || (echo Echec de npm install & pause & exit /b 1)
echo [4/4] Navigateur de test Playwright (facultatif)...
call npx playwright install chromium
cd ..
echo.
echo Installation terminee. Lancez demarrer.bat
if not defined LB_NOPAUSE pause
