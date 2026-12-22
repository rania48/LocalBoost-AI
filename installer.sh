#!/usr/bin/env bash
# Installation sous Linux / macOS / WSL
set -e
cd "$(dirname "$0")"
mkdir -p logs
python3 -m venv backend/.venv
backend/.venv/bin/pip install -q --upgrade pip
backend/.venv/bin/pip install -q -r backend/requirements-dev.txt
backend/.venv/bin/python scripts/generate_secrets.py
(cd frontend && npm install && (npx playwright install chromium || true))
echo "Installation terminée. Lancez ./demarrer.sh"
