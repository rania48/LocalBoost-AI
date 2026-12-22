@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
call backend\.venv\Scripts\python scripts\sonde_overpass.py
