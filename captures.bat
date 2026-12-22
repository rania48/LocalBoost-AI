@echo off
chcp 65001 >nul
REM Captures d'ecran reelles du frontend (24 images dans captures\) par le parcours Playwright de bout en bout.
REM Une instance dediee est lancee en mode demonstration avec une base temporaire (logs\) : vos donnees ne sont pas touchees.
REM Si un LLM est configure dans .env (ex. Ollama), il est reellement utilise : comptez plusieurs minutes par analyse.
cd /d "%~dp0"
if not exist backend\.venv (echo Lancez d'abord installer.bat & pause & exit /b 1)
if not exist frontend\node_modules (echo Lancez d'abord installer.bat & pause & exit /b 1)
curl.exe -s -o nul -m 3 http://127.0.0.1:8000/api/health && (echo Fermez d'abord les fenetres de demarrer.bat ^(ports 8000/5173 occupes^). & pause & exit /b 1)
if not exist logs mkdir logs
for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"') do set TS=%%i
set LOCALBOOST_MODE=demo
set ENVIRONMENT=development
set DATABASE_URL=sqlite:///../logs/captures_%TS%.db
echo [1/4] Navigateur de test Playwright...
cd frontend
call npx playwright install chromium >nul 2>&1
cd ..
echo [2/4] Demarrage de l'instance de captures...
start "LB-captures-backend" /min cmd /c "cd /d "%~dp0backend" && .venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 > "%~dp0logs\captures_backend_%TS%.txt" 2>&1"
start "LB-captures-frontend" /min cmd /c "cd /d "%~dp0frontend" && npm run dev -- --host 127.0.0.1 --port 5173 > "%~dp0logs\captures_frontend_%TS%.txt" 2>&1"
set /a N=0
:attente
timeout /t 2 /nobreak >nul
set /a N+=1
curl.exe -s -o nul -m 2 http://127.0.0.1:5173/api/health && goto pret
if %N% LSS 60 goto attente
echo L'application n'a pas demarre : voir logs\captures_backend_%TS%.txt & goto fin
:pret
echo [3/4] Parcours Playwright et captures (ne fermez pas cette fenetre)...
cd frontend
set E2E_LLM_TIMEOUT_MS=1800000
set E2E_TOTAL_TIMEOUT_MS=10800000
call npx playwright test > "..\logs\playwright_captures_%TS%.txt" 2>&1
type "..\logs\playwright_captures_%TS%.txt"
cd ..
:fin
echo [4/4] Arret de l'instance de captures...
taskkill /FI "WINDOWTITLE eq LB-captures-backend*" /T /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq LB-captures-frontend*" /T /F >nul 2>&1
echo Captures : dossier captures\   -   Journal : logs\playwright_captures_%TS%.txt
if not defined LB_NOPAUSE pause
