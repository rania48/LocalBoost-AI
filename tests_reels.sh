#!/usr/bin/env bash
# Tests en conditions réelles : services externes, Ollama avec les agents, analyse complète en mode réel.
cd "$(dirname "$0")"
mkdir -p logs
[ -d backend/.venv ] || ./installer.sh
[ -f .env ] || backend/.venv/bin/python scripts/generate_secrets.py
backend/.venv/bin/python scripts/test_reel_windows.py "$@"
