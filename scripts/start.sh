#!/usr/bin/env bash
# Start the whole MBA360 stack: PostgreSQL -> migrations -> (seed if empty) -> FastAPI + React.
#   scripts/start.sh          dev mode:  React http://127.0.0.1:5173 , API http://127.0.0.1:8000/docs
#   scripts/start.sh --demo   one port:  builds React, serves everything at http://127.0.0.1:8000
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="$HOME/.local/node/bin:$PATH"
PY="$ROOT/.venv/bin/python"

"$ROOT/scripts/db.sh" init
cd "$ROOT/backend"
"$ROOT/.venv/bin/alembic" upgrade head
if [ "$("$PY" -c 'from app.db import SessionLocal; from app.models import User; print(SessionLocal().query(User).count())')" = "0" ]; then
  "$PY" seed.py
fi

pids=()
cleanup() { for p in "${pids[@]}"; do kill "$p" 2>/dev/null || true; done; }
trap cleanup EXIT INT TERM

if [ "${1:-}" = "--demo" ]; then
  (cd "$ROOT/frontend" && npm run build --silent)
  echo "MBA360 running at http://127.0.0.1:8000  (API docs: /docs)"
  "$PY" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
else
  rm -rf "$ROOT/frontend/dist"   # dev mode: React is served by Vite, not FastAPI
  "$PY" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload &
  pids+=($!)
  echo "API:      http://127.0.0.1:8000/docs"
  echo "Frontend: http://127.0.0.1:5173"
  cd "$ROOT/frontend" && npm run dev
fi
