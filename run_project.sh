#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Prepare the local environment and stop early so the user can configure MySQL credentials.
if [ ! -d ".venv" ]; then python3 -m venv .venv; fi
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "Created .env. Edit DATABASE_URL, then run this script again."
  exit 0
fi
API_HOST="$(python -c 'from dotenv import dotenv_values; print(dotenv_values(".env").get("API_HOST") or "127.0.0.1")')"
API_PORT="$(python -c 'from dotenv import dotenv_values; print(dotenv_values(".env").get("API_PORT") or "8000")')"
# Keep the API and static frontend together, and stop both child processes on exit.
uvicorn backend.main:app --host "$API_HOST" --port "$API_PORT" --reload &
API_PID=$!
python -m http.server 5500 --directory frontend &
WEB_PID=$!
cleanup(){ kill "$API_PID" "$WEB_PID" 2>/dev/null || true; }
trap cleanup EXIT INT TERM
echo "API: http://${API_HOST}:${API_PORT}/docs"
echo "Dashboard: http://127.0.0.1:5500"
wait
