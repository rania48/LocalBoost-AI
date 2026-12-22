@echo off
chcp 65001 >nul
REM Validation finale sous Windows, sans intervention : tests automatisés, tests en conditions réelles, 24 captures.
cd /d "%~dp0"
if not exist logs mkdir logs
set LB_NOPAUSE=1
set PYTHONIOENCODING=utf-8
echo [1/3] Tests automatises (pytest) sous Windows...
call backend\.venv\Scripts\python -m pytest -q -p no:logging --junitxml=resultats\pytest-junit-windows.xml > resultats\pytest-windows.txt 2>&1
type resultats\pytest-windows.txt | findstr /R "passed failed error"
echo [2/3] Tests en conditions reelles (services externes, analyse des trois commerces)...
call backend\.venv\Scripts\python scripts\test_reel_windows.py --sans-ollama
echo [3/3] Parcours de bout en bout et captures...
call captures.bat
echo VALIDATION FINALE TERMINEE> logs\validation_finale_fin.txt
