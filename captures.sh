#!/usr/bin/env bash
# Captures réelles du frontend (24 images) : instance dédiée en mode démo, base temporaire dans logs/.
cd "$(dirname "$0")"; mkdir -p logs; TS=$(date +%Y%m%d_%H%M%S)
export LOCALBOOST_MODE=demo ENVIRONMENT=development DATABASE_URL="sqlite:///../logs/captures_$TS.db"
(cd backend && .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 > "../logs/captures_backend_$TS.txt" 2>&1) & B=$!
(cd frontend && npm run dev -- --host 127.0.0.1 --port 5173 > "../logs/captures_frontend_$TS.txt" 2>&1) & F=$!
for i in $(seq 60); do curl -s -o /dev/null -m 2 http://127.0.0.1:5173/api/health && break; sleep 2; done
(cd frontend && E2E_LLM_TIMEOUT_MS=1800000 E2E_TOTAL_TIMEOUT_MS=10800000 npx playwright test 2>&1 | tee "../logs/playwright_captures_$TS.txt")
kill $B $F 2>/dev/null; pkill -P $B 2>/dev/null; pkill -P $F 2>/dev/null
