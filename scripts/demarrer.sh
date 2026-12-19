#!/usr/bin/env bash
cd "$(dirname "$0")/.."
(cd backend && .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000) &
(cd frontend && npm run dev) &
sleep 6; echo "Application : http://localhost:5173 — Swagger : http://localhost:8000/docs"; wait
