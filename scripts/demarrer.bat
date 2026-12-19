@echo off
chcp 65001 >nul
REM Demarre le backend (port 8000) et le frontend (port 5173), puis ouvre le navigateur.
cd /d "%~dp0.."
if not exist backend\.venv (echo Lancez d'abord scripts\installer.bat & pause & exit /b 1)
start "LocalBoost - backend" cmd /k "cd /d %cd%\backend && .venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
start "LocalBoost - frontend" cmd /k "cd /d %cd%\frontend && npm run dev"
timeout /t 8 /nobreak >nul
start "" http://localhost:5173
echo Application : http://localhost:5173   ^|   API et Swagger : http://localhost:8000/docs
