#!/usr/bin/env bash
# One command to run Nadir: builds the static rule table, then serves the app.
set -euo pipefail
cd "$(dirname "$0")"

PY=${PYTHON:-python3}

if ! "$PY" -c "import fastapi" >/dev/null 2>&1; then
  echo "Installing dependencies..."
  "$PY" -m pip install -q -r requirements.txt
fi

if ! command -v tesseract >/dev/null 2>&1; then
  echo "Note: tesseract is not on PATH, so reading report photos is off. The symptom check works without it."
fi

echo "Compiling the rule table for offline use..."
"$PY" -m engine.build_static

PORT=${PORT:-8000}
echo "Nadir is running at http://127.0.0.1:${PORT}"
exec "$PY" -m uvicorn app.main:app --host 0.0.0.0 --port "$PORT"
