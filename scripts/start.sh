#!/usr/bin/env bash
# Starts PROGGA AI (Linux): ensures Ollama is running, then opens the app window.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="$ROOT/backend/.venv/bin/python"
[[ -x "$PY" ]] || { echo "PROGGA is not installed yet. Run scripts/install.sh first."; exit 1; }
if [[ -d "$ROOT/progga-data" ]]; then
  export PROGGA_DATA_DIR="$ROOT/progga-data" OLLAMA_MODELS="$ROOT/progga-data/ollama-models"
fi
if command -v ollama >/dev/null && ! curl -fs http://127.0.0.1:11434/api/version >/dev/null; then
  (ollama serve >/dev/null 2>&1 &); sleep 2
fi
exec "$PY" -m progga_api start
