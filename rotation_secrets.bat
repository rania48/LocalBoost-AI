@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist logs mkdir logs
set PYTHONIOENCODING=utf-8
echo Renouvellement des secrets internes (fermez d'abord la fenetre du backend)...
backend\.venv\Scripts\python scripts\rotation_secrets.py --oui > logs\rotation_secrets.txt 2>&1
type logs\rotation_secrets.txt
if not defined LB_NOPAUSE pause
