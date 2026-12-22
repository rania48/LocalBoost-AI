@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist logs mkdir logs
set PYTHONIOENCODING=utf-8
backend\.venv\Scripts\python scripts\verifier_parcours_email.py %* > logs\parcours_email.txt 2>&1
type logs\parcours_email.txt
if not defined LB_NOPAUSE pause
