@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist logs mkdir logs
set PYTHONIOENCODING=utf-8
echo Envoi d'un e-mail de test avec la configuration SMTP du .env...
backend\.venv\Scripts\python scripts\test_smtp.py %* > logs\test_smtp.txt 2>&1
type logs\test_smtp.txt
if not defined LB_NOPAUSE pause
