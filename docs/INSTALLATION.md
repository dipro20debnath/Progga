# Installation

## Requirements

| | Minimum | Recommended |
|---|---|---|
| OS | Windows 10 / 11, or a modern Linux (glibc, systemd optional) | |
| RAM | 8 GB (uses `qwen3:1.7b`) | 16 GB+ |
| Disk | 6 GB free | 15 GB free |
| GPU | Not required | NVIDIA 6 GB+ VRAM for `qwen3:8b` |
| Software | Installed automatically if missing: Python 3.11+, Node.js (build only), Ollama | |

## Windows

1. Download or `git clone` the repository.
2. Double-click `Install-Progga.bat` (or run `powershell -ExecutionPolicy Bypass -File scripts\install.ps1`).
3. Type your name, answer the download questions, and PROGGA opens.

Flags: `-Name`, `-Companion`, `-Model qwen3:8b`, `-Portable`, `-Yes`, `-NoVoice`, `-NoLaunch`.

## Linux

```bash
bash scripts/install.sh --name "Your Name"   # --portable --yes --no-voice --no-launch --model --companion
```

## Portable / USB mode

`-Portable` creates `progga-data/` next to the app. PROGGA then stores the database, voice models, avatars **and the
Ollama models** (`OLLAMA_MODELS`) there. On another PC, run the installer from the drive: it installs the small
runtime pieces locally and reuses the big model files already on the drive.

Notes:
- If the Ollama tray app is already running, it uses its own model folder. Quit it first.
- A slow USB 2.0 stick makes the *first* model load slow (a 2.6 GB model at 30 MB/s ≈ 90 s). After loading, the model
  runs from RAM. USB 3.x drives load in seconds.
- `backend/.venv` contains machine-specific paths; the installer recreates it on each PC.

## Manual install

```bash
uv venv backend/.venv            # or: python -m venv backend/.venv
uv pip install --python backend/.venv -e "backend[voice,stt]"
(cd frontend && npm ci && npm run build)
backend/.venv/Scripts/python -m progga_api init --name "Your Name" --model qwen3:4b-instruct
ollama pull qwen3:4b-instruct
backend/.venv/Scripts/python -m progga_api voice install   # optional, ~115 MB
backend/.venv/Scripts/python -m progga_api stt install     # optional, ~465 MB
backend/.venv/Scripts/python -m progga_api start
```

## Uninstall

Delete the repository folder, the desktop shortcut, and the data folder (`%LOCALAPPDATA%\ProggaAI` or
`~/.local/share/progga-ai`, or `progga-data/` in portable mode). Remove models with `ollama rm <model>`.
