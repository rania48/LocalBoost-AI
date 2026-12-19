@echo off
chcp 65001 >nul
REM Execute les tests backend (pytest) puis le parcours de bout en bout (Playwright, serveurs demarres).
cd /d "%~dp0.."
call backend\.venv\Scripts\python -m pytest backend -q -p no:logging --junitxml=resultats\pytest-junit.xml
cd frontend
call npx playwright test
cd ..
pause
