#!/usr/bin/env bash
cd "$(dirname "$0")/.."
backend/.venv/bin/python -m pytest backend -q -p no:logging --junitxml=resultats/pytest-junit.xml
(cd frontend && npx playwright test)
