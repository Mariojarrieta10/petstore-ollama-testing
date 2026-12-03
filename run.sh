#!/usr/bin/env bash
# Uso: ./run.sh api | dashboard | tests | all
set -euo pipefail
cd "$(dirname "$0")"
PY=.venv/bin/python

case "${1:-all}" in
  api)       exec $PY -m uvicorn app.main:app --port 8000 ;;
  dashboard) exec $PY -m streamlit run dashboard.py --server.port 8501 ;;
  tests)     exec $PY -m pytest -v ;;
  all)
    $PY -m uvicorn app.main:app --port 8000 &
    API_PID=$!
    trap 'kill $API_PID 2>/dev/null' EXIT
    $PY -m streamlit run dashboard.py --server.port 8501
    ;;
  *) echo "Uso: ./run.sh api | dashboard | tests | all"; exit 1 ;;
esac
