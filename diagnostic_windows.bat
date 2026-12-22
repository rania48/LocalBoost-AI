@echo off
chcp 65001 >nul
cd /d "%~dp0"
set LOG=logs\diagnostic_windows.txt
echo === Diagnostic Windows LocalBoost AI === > %LOG%
echo Date : %DATE% %TIME% >> %LOG%
echo. >> %LOG%
echo --- Python --- >> %LOG%
where python >> %LOG% 2>&1
python --version >> %LOG% 2>&1
py -0p >> %LOG% 2>&1
echo --- Node --- >> %LOG%
node --version >> %LOG% 2>&1
npm --version >> %LOG% 2>&1
echo --- Ollama (CLI) --- >> %LOG%
where ollama >> %LOG% 2>&1
ollama --version >> %LOG% 2>&1
ollama list >> %LOG% 2>&1
echo --- Ollama (API) --- >> %LOG%
curl.exe -s -m 10 http://127.0.0.1:11434/api/tags >> %LOG% 2>&1
echo. >> %LOG%
echo --- Materiel --- >> %LOG%
powershell -NoProfile -Command "Get-CimInstance Win32_ComputerSystem | Select-Object -ExpandProperty TotalPhysicalMemory" >> %LOG% 2>&1
powershell -NoProfile -Command "Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name" >> %LOG% 2>&1
powershell -NoProfile -Command "(Get-CimInstance Win32_Processor).Name" >> %LOG% 2>&1
echo --- Acces reseau (code HTTP) --- >> %LOG%
for %%U in (https://nominatim.openstreetmap.org/status https://overpass-api.de/api/status https://api.tavily.com https://api.aladhan.com/v1/status https://generativelanguage.googleapis.com https://api.groq.com https://graph.instagram.com https://api.instagram.com https://pypi.org/simple/ https://registry.npmjs.org/) do (
  echo %%U >> %LOG%
  curl.exe -s -o nul -m 15 -A "LocalBoostAI-PFA/1.0 diagnostic" -w "  HTTP %%{http_code} en %%{time_total}s\n" %%U >> %LOG% 2>&1
)
echo --- .env present ? --- >> %LOG%
if exist .env (echo OUI >> %LOG%) else (echo NON >> %LOG%)
echo === FIN === >> %LOG%
