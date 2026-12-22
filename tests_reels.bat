@echo off
chcp 65001 >nul
REM Tests en conditions reelles sur ce PC : services externes, Ollama avec les agents, analyse complete en mode reel.
REM Options : tests_reels.bat --ollama-seulement   ou   tests_reels.bat --sans-ollama
cd /d "%~dp0"
where python >nul 2>nul || (echo Python introuvable. Installez Python 3.10 ou plus recent. & pause & exit /b 1)
if not exist logs mkdir logs
if not exist backend\.venv (
  echo Premiere execution : creation de l'environnement Python, patientez quelques minutes...
  python -m venv backend\.venv
  call backend\.venv\Scripts\python -m pip install -q --upgrade pip
  call backend\.venv\Scripts\python -m pip install -q -r backend\requirements-dev.txt || (echo Echec de l'installation Python & pause & exit /b 1)
)
if not exist .env call backend\.venv\Scripts\python scripts\generate_secrets.py
set PYTHONIOENCODING=utf-8
call backend\.venv\Scripts\python scripts\test_reel_windows.py %*
echo.
echo Synthese : resultats\tests_reels.md   -   Journal brut : logs\
if not defined LB_NOPAUSE pause
