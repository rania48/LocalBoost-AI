@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist logs mkdir logs
set PYTHONIOENCODING=utf-8
call backend\.venv\Scripts\python scripts\diagnostic_ollama.py %*
