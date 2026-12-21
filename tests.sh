#!/usr/bin/env bash
# Tests backend (pytest), puis parcours Playwright si l'application est démarrée. Sorties brutes dans logs/.
cd "$(dirname "$0")"
mkdir -p logs
TS=$(date +%Y%m%d_%H%M%S)
backend/.venv/bin/python -m pytest -q -p no:logging --junitxml=resultats/pytest-junit.xml 2>&1 | tee "logs/pytest_$TS.txt"
if curl -s -o /dev/null -m 5 http://127.0.0.1:8000/api/health; then
  (cd frontend && npx playwright test 2>&1 | tee "../logs/playwright_$TS.txt")
else
  echo "Parcours Playwright non lancé : démarrez d'abord l'application (./demarrer.sh)"
fi
