#!/usr/bin/env bash
# PROGGA AI one-command installer for Linux.
#   ./scripts/install.sh --name "Rafi" [--companion Nila] [--model qwen3:4b-instruct] [--portable] [--yes] [--no-voice] [--no-launch]
# Asks before every large download unless --yes is given (only use --yes after the user agreed to the sizes).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
VENV="$ROOT/backend/.venv"
PY="$VENV/bin/python"
NAME="" COMPANION="" MODEL="" PORTABLE=0 YES=0 NOVOICE=0 NOLAUNCH=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --name) NAME="$2"; shift 2 ;;
    --companion) COMPANION="$2"; shift 2 ;;
    --model) MODEL="$2"; shift 2 ;;
    --portable) PORTABLE=1; shift ;;
    --yes|-y) YES=1; shift ;;
    --no-voice) NOVOICE=1; shift ;;
    --no-launch) NOLAUNCH=1; shift ;;
    *) echo "Unknown option $1"; exit 2 ;;
  esac
done

say() { printf '  \033[35m%s\033[0m\n' "$*"; }
step() { printf '\n\033[36m[%s] %s\033[0m\n' "$1" "$2"; }
ask() {
  if [[ $YES == 1 ]]; then say "$1 -> yes (--yes)"; return 0; fi
  read -r -p "  $1 [Y/n] " a; [[ -z "$a" || "$a" =~ ^([yY]|yes|ha|haan)$ ]]
}
have() { command -v "$1" >/dev/null 2>&1; }

echo; say "PROGGA AI - Your Personal AI Companion (Linux installer)"
[[ -z "$NAME" ]] && read -r -p "  What should PROGGA call you? (your name) " NAME
[[ -z "${NAME// }" ]] && { echo "A name is required."; exit 1; }

if [[ $PORTABLE == 1 ]]; then
  export PROGGA_DATA_DIR="$ROOT/progga-data" OLLAMA_MODELS="$ROOT/progga-data/ollama-models"
  mkdir -p "$PROGGA_DATA_DIR"; say "Portable mode: data + models in $PROGGA_DATA_DIR"
fi

step 1 "Checking Python and Node.js"
have python3 && python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' \
  || { echo "Python 3.11+ is required (e.g. sudo apt install python3 python3-venv)."; exit 1; }
if [[ ! -f frontend/dist/index.html ]] && ! have npm; then
  echo "Node.js 18+ is required once to build the UI (e.g. sudo apt install nodejs npm)."; exit 1
fi

step 2 "Checking the local AI runtime (Ollama)"
if ! have ollama; then
  if ask "Ollama (MIT) runs the AI brain locally. Install it with the official script from ollama.com?"; then
    curl -fsSL https://ollama.com/install.sh | sh
  else say "Skipped. PROGGA will show setup instructions until Ollama is installed."; fi
fi
if have ollama && ! curl -fs http://127.0.0.1:11434/api/version >/dev/null; then
  (ollama serve >/dev/null 2>&1 &) ; sleep 3
fi

step 3 "Installing PROGGA backend"
[[ -x "$PY" ]] || { if have uv; then uv venv "$VENV"; else python3 -m venv "$VENV"; fi; }
SPEC="backend[voice,stt]"
if [[ $NOVOICE == 1 ]] || ! ask "Install offline voice + speech-recognition packages (~150 MB)?"; then SPEC="backend"; NOVOICE=1; fi
if have uv; then uv pip install --python "$PY" -e "$SPEC"; else "$PY" -m pip install -e "$SPEC"; fi

step 4 "Building the interface"
if [[ ! -f frontend/dist/index.html ]]; then (cd frontend && npm ci --no-audit --no-fund && npm run build); fi

step 5 "Personalising PROGGA for $NAME"
[[ -z "$MODEL" ]] && MODEL="$("$PY" -m progga_api recommend)"
INIT=(init --name "$NAME"); [[ -n "$COMPANION" ]] && INIT+=(--companion "$COMPANION")
if have ollama; then
  if ollama list | grep -q "^${MODEL}"; then INIT+=(--model "$MODEL")
  elif ask "Download the AI brain '$MODEL' recommended for this PC (1.4-9.3 GB depending on model, Apache-2.0)?"; then
    ollama pull "$MODEL" && INIT+=(--model "$MODEL")
  fi
fi
"$PY" -m progga_api "${INIT[@]}"
if [[ $NOVOICE == 0 ]]; then
  ask "Download the natural offline voices (Kokoro English ~115 MB, Apache-2.0 + Bangla Piper ~77 MB, MIT; SHA-256 verified)?" && "$PY" -m progga_api voice install
  ask "Download the speech-recognition model (Whisper small, ~465 MB, MIT)?" && "$PY" -m progga_api stt install
fi

step 6 "Finishing"
chmod +x "$ROOT/scripts/start.sh"
if [[ -d "$HOME/.local/share/applications" ]] || mkdir -p "$HOME/.local/share/applications"; then
  cat > "$HOME/.local/share/applications/progga-ai.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=PROGGA AI
Comment=Your personal AI companion
Exec=$ROOT/scripts/start.sh
Icon=$ROOT/frontend/public/favicon.svg
Terminal=false
Categories=Utility;
EOF
  say "App menu entry created"
fi
"$PY" -m progga_api doctor
say "All set, $NAME! Start PROGGA with scripts/start.sh or from your app menu."
[[ $NOLAUNCH == 1 ]] || exec "$ROOT/scripts/start.sh"
