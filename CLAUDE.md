# PROGGA AI — Engineering rules for AI agents and contributors

PROGGA AI is an open-source, offline-first, local AI companion (Bangla + English) for Windows 10/11 and Linux.
These rules are permanent. Read them before changing anything.

## Ground rules

1. Build working software. No fake AI replies, fake progress bars, simulated audio, or buttons that do nothing.
   A control that is not implemented yet must be visibly marked "Coming soon" and disabled.
2. Never claim a feature works, or a test passed, unless it was actually run. Report failures with their output.
3. Small, verifiable milestones. After each: run tests, type-check, build, update docs and `CHANGELOG.md`.
4. Never commit model weights, user data, conversations, voice recordings, memory databases, or secrets.
   `.gitignore` already excludes `progga-data/`, `*.db`, `*.onnx`, `*.gguf`, `*.vrm`, `*.wav`, `.env`.
5. Never hardcode a specific user's name, identity or preferences. Everything personal lives in the user's data directory.
6. Ask the user before installing large dependencies or downloading models. Always show size and license first.
7. Check licenses of code, model weights, voices and 3D assets. Record every third-party item in `THIRD_PARTY_NOTICES.md`.
   Never bundle proprietary weights (ElevenLabs, Claude, etc.), celebrity voices, or copyrighted characters.
8. Security defaults: backend binds `127.0.0.1` only; Host/Origin checks on every request; no telemetry; no network
   calls in offline mode; no arbitrary command execution from model output; destructive actions need confirmation.
9. The companion must always be honest that it is an AI. Warm/affectionate personalities are allowed; manipulation,
   guilt-tripping, or encouraging isolation/dependency is not. See `backend/progga_api/personality.py`.
10. Keep code modular and typed. No god files. Python: type hints + pydantic. Frontend: strict TypeScript.

## Layout

```
backend/          Python 3.11+ FastAPI service (progga_api) + pytest suite
  progga_api/
    llm/          provider abstraction (Ollama today; llama.cpp later) + model registry
    voice/        TTS / STT adapters (Kokoro, Edge online opt-in, faster-whisper)
    routes/       HTTP API, one module per area
frontend/         React + TypeScript + Vite + Tailwind UI (served by the backend in production)
scripts/          install.ps1 / install.sh / start scripts (one-command install, portable USB mode)
docs/             architecture, installation, security, model + voice notes
AGENTS.md         step-by-step install procedure for any AI coding agent
```

## Commands

```powershell
# backend (from repo root)
uv venv backend/.venv ; uv pip install --python backend/.venv -e "backend[dev]"
backend/.venv/Scripts/python -m pytest backend/tests -q
backend/.venv/Scripts/python -m progga_api.cli start      # serves API + built UI on http://127.0.0.1:8765

# frontend
cd frontend ; npm install ; npm run typecheck ; npm run test ; npm run build
npm run dev        # Vite dev server on :5173, proxies /api to :8765
```

## Data locations

- Default: `%LOCALAPPDATA%\ProggaAI` (Windows) or `$XDG_DATA_HOME/progga-ai` (Linux).
- Portable/USB mode: a folder named `progga-data/` next to the repo, or `PROGGA_DATA_DIR` env var.
- Never write private data inside the application source folder except the explicit `progga-data/` portable folder.

## Milestones

M0 architecture · M1 local LLM chat + SQLite · M2 UI + onboarding · M3 personality + memory · M4 STT · M5 TTS + voice
conversation · M6 VRM avatar + lip sync · M7 plugins · M8 packaging (Tauri) · M9 hardening + release.
Current status is tracked in `CHANGELOG.md` and `docs/ROADMAP.md`. Do not mark a milestone done without tests.
