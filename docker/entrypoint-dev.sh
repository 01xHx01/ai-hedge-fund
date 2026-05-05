#!/bin/sh
# Development container entrypoint
# Starts both Vite dev server (frontend hot-reload) and Uvicorn (backend hot-reload)
# Uses setsid to detach Vite from the process group, preventing uvicorn reload
# signals from killing the Vite process.

set -e

echo "[dev] Installing frontend dependencies..."
cd /app/app/frontend && npm install

echo "[dev] Starting Vite dev server on port 5173 (detached)..."
cd /app/app/frontend && setsid npx vite --host 0.0.0.0 --port 5173 >/tmp/vite.log 2>&1 &
echo "[dev] Vite PID: $!"

echo "[dev] Running Alembic migrations..."
cd /app && python -m alembic -c app/backend/alembic.ini upgrade head || echo "[dev] WARNING: Alembic migration failed (continuing with create_all fallback)"

echo "[dev] Starting Uvicorn on port 8000 with hot-reload..."
cd /app && exec uvicorn app.backend.main:app --host 0.0.0.0 --port 8000 --reload --reload-exclude 'app/frontend/node_modules/*'
