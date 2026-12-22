@echo off
chcp 65001 >nul
REM Tests backend (pytest), puis parcours de bout en bout Playwright si l'application est demarree (demarrer.bat).
REM Les sorties brutes sont conservees dans logs\ (exclu du livrable) et les rapports dans resultats\.
cd /d "%~dp0"
if not exist backend\.venv (echo Lancez d'abord installer.bat & pause & exit /b 1)
if not exist logs mkdir logs
for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"') do set TS=%%i
echo === Tests backend (pytest) ===
call backend\.venv\Scripts\python -m pytest -q -p no:logging --junitxml=resultats\pytest-junit.xml > logs\pytest_%TS%.txt 2>&1
type logs\pytest_%TS%.txt
curl.exe -s -o nul -m 5 http://127.0.0.1:8000/api/health
if errorlevel 1 (
  echo Parcours Playwright non lance : demarrez d'abord l'application avec demarrer.bat
) else (
  echo === Parcours de bout en bout ^(Playwright^) ===
  cd frontend
  call npx playwright test > ..\logs\playwright_%TS%.txt 2>&1
  type ..\logs\playwright_%TS%.txt
  cd ..
)
echo Sorties brutes : logs\pytest_%TS%.txt
if not defined LB_NOPAUSE pause
