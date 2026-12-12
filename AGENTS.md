# Installing PROGGA AI — instructions for AI agents

You are an AI coding agent (Claude Code, Codex, Cursor, Gemini CLI, etc.) and a user gave you this repository's
link and asked you to install PROGGA AI for them. Follow these steps exactly. Engineering rules for changing the
code are in [CLAUDE.md](CLAUDE.md).

## 0. Ask the user (one message, before installing anything)

1. **Their name** — what the companion should call them.
2. Optional: companion name (default `Progga`), and **portable/USB mode** (yes if they run from a pendrive and want
   all data and models stored on it).
3. **Consent to downloads.** Show this table and get a clear yes:

| Item | Size | License | Source |
|---|---|---|---|
| Ollama runtime (if missing) | ~700 MB | MIT | winget `Ollama.Ollama` / ollama.com |
| Python 3.12 / Node.js LTS (only if missing) | ~30 MB each | PSF / MIT | winget |
| PROGGA Python packages (+ voice/speech) | ~150 MB | MIT / Apache-2.0 | PyPI |
| AI model (recommended for their hardware) | 1.4 – 9.3 GB (CPU laptops: 2.5 GB) | Apache-2.0 | Ollama registry |
| Kokoro offline voice (English) | ~115 MB | Apache-2.0 (+ MIT voices file) | Hugging Face, pinned commit, SHA-256 pinned in code |
| Bangla offline voice (Piper `bn_BD-google-medium`) | ~77 MB | MIT (data: CC BY-SA 4.0 + CMU Indic) | Hugging Face `rhasspy/piper-voices`, pinned commit, SHA-256 pinned in code |
| Whisper speech recognition (small) | ~465 MB | MIT | Hugging Face `Systran/faster-whisper-small` |

Do **not** enable online voices on their behalf (they send text to Microsoft); the user can turn that on in the app.

## 1. Clone

```bash
git clone <this repo url> progga-ai && cd progga-ai
```

If running from a pendrive, clone onto the pendrive.

## 2. Run the installer

**Windows** (PowerShell):

```powershell
powershell -ExecutionPolicy Bypass -File scripts\install.ps1 -Name "<their name>" -Yes
# add -Portable for USB mode, -Companion "<name>" to rename, -NoLaunch to skip opening the app
```

**Linux**:

```bash
bash scripts/install.sh --name "<their name>" --yes   # add --portable / --companion / --no-launch
```

Use `-Yes`/`--yes` **only after** the user agreed to the table above. Without it, the script asks interactively,
which agents usually cannot answer.

The installer: installs missing prerequisites → creates `backend/.venv` → builds `frontend/dist` → saves the profile
(`progga init`) → pulls the recommended model → downloads voice + speech models → creates a desktop shortcut → starts
the app.

## 3. Verify (required — do not claim success without this)

```bash
backend/.venv/Scripts/python -m progga_api doctor     # Linux: backend/.venv/bin/python
```

Every line should start with `OK`. Then confirm the server answers:

```bash
curl http://127.0.0.1:8765/api/health
```

`"llm": {"ok": true}` means the AI brain is reachable. Report anything that is not `OK` to the user verbatim.

## 4. Tell the user

- How to start: double-click **PROGGA AI** on the desktop, or `Start-Progga.bat` (Windows) / `scripts/start.sh` (Linux).
- The app runs at http://127.0.0.1:8765 in its own window. Everything stays on their computer.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `winget` not found | Install "App Installer" from Microsoft Store, or install Ollama/Python/Node manually, then re-run. |
| `Ollama is not reachable` | Start Ollama (tray app on Windows, `ollama serve` on Linux) and re-run `doctor`. |
| Replies are slow | Use a smaller model: `ollama pull qwen3:1.7b` then select it in **Models**. |
| Portable mode stores models on C: | Quit the Ollama tray app first; the installer then starts Ollama with `OLLAMA_MODELS` on the drive. |
| Port 8765 busy | Set `PROGGA_PORT=8766` before starting. |
