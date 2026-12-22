@echo off
chcp 65001 >nul
REM Telecharge le modele Ollama leger qwen2.5:3b (environ 1,9 Go). llama3 est conserve.
cd /d "%~dp0"
if not exist logs mkdir logs
echo Telechargement de qwen2.5:3b...
ollama pull qwen2.5:3b > logs\ollama_pull.txt 2>&1
echo code retour %ERRORLEVEL% >> logs\ollama_pull.txt
ollama list >> logs\ollama_pull.txt 2>&1
echo FIN >> logs\ollama_pull.txt
