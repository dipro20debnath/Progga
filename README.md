<div align="center">

<img src="frontend/public/favicon.svg" width="96" alt="PROGGA logo" />

# PROGGA AI · প্রজ্ঞা

### Your Personal AI Companion — runs 100% on your own computer.

**Bangla + English · Natural female voice · Animated companion · Private memory · No cloud, no subscription**

[Quick start](#-quick-start) · [Let an AI agent install it](#-install-with-any-ai-agent) · [Features](#-features) · [Roadmap](docs/ROADMAP.md) · [বাংলা](#-বাংলায়)

</div>

> **Status: early alpha (v0.1).** Chat, onboarding, personality, memory, model manager, offline voice pipeline and VRM
> avatar support are implemented and tested. See [what works today](#-what-works-today) — we never claim features
> that aren't real.

---

## ✨ Why PROGGA

- **Truly yours.** The AI model, your chats and your memories live on *your* PC. Nothing is sent anywhere.
- **Talks like a person.** Replies stream sentence-by-sentence into speech, so she starts talking while still thinking.
- **Bangla first.** Understands and replies in বাংলা, English or a mix — automatically.
- **Picks the right brain for your PC.** Detects your CPU / RAM / GPU and recommends a model that feels fast.
- **One name, one command.** Enter your name; the installer does the rest — or give the repo link to any AI agent.
- **Honest by design.** Warm, caring and playful if you want — but always transparent that she's an AI, never manipulative.

## 🚀 Quick start

**Windows 10/11** — download/clone this repo, then double-click **`Install-Progga.bat`**, type your name, and say
yes to the downloads it lists. Or from PowerShell:

```powershell
git clone https://github.com/<you>/progga-ai.git ; cd progga-ai
powershell -ExecutionPolicy Bypass -File scripts\install.ps1 -Name "Your Name"
```

**Linux**

```bash
git clone https://github.com/<you>/progga-ai.git && cd progga-ai
bash scripts/install.sh --name "Your Name"
```

Then start any time with the **PROGGA AI** desktop shortcut, `Start-Progga.bat`, or `scripts/start.sh`.

### 🔌 Pendrive / USB mode

Put the repo on a USB drive and add `-Portable` (`--portable` on Linux). Your profile, chats, memories, voice and AI
models are stored in `progga-data/` on the drive. On a new computer, run the installer from the drive again — it
reuses the models already on the USB instead of downloading them. *USB read speed affects how fast the model loads
the first time; after that it runs from RAM.*

## 🤖 Install with any AI agent

Paste this into Claude Code, Codex, Cursor, Gemini CLI or any coding agent:

> Install PROGGA AI for me from `https://github.com/<you>/progga-ai`. Follow AGENTS.md.

The agent follows [AGENTS.md](AGENTS.md): it asks your name, shows every download with size and license, installs,
and verifies with `progga doctor` before reporting success.

## 🎯 Features

| Area | What you get | Status |
|---|---|---|
| Onboarding | Name, companion name, personality, language, hardware-aware model choice, voice | ✅ |
| Local brain | Ollama runtime, curated Qwen3 models (1.7B–14B), streaming, stop, history | ✅ |
| Personality | Girlfriend-style, Best Friend, Assistant, Professional, Custom · affection / humor / formality | ✅ |
| Memory | User-controlled memories, relevant ones recalled per message, edit / delete / export / backup | ✅ |
| Voice out | Kokoro-82M offline (natural English female voices), sentence-streaming, lip-sync level | ✅ code + tests · ⏳ listening benchmark |
| Bangla voice | **Native offline Bangla female voices** (Piper bn_BD, ~20× faster than real time on a laptop CPU, ~10× faster than Kokoro) · online Nabanita/Tanishaa (opt-in) · system voice fallback | ✅ code + tests · ⏳ listening test |
| Voice in | Push-to-talk, faster-whisper + Silero VAD, barge-in (talking interrupts her) | ✅ code · ⏳ hardware test |
| Avatar | Animated 2D companion built in · import any **VRM** 3D avatar: blink, gaze, moods, lip sync | ✅ |
| Privacy | 127.0.0.1 only, Host/Origin checks, no telemetry, export & delete | ✅ |
| Plugins, desktop app (Tauri), hands-free mode | See [roadmap](docs/ROADMAP.md) | 🔜 |

## 🧠 Models (picked automatically)

| Your PC | Model | Download |
|---|---|---|
| ≤ 8 GB RAM | `qwen3:1.7b` | 1.4 GB |
| 8 GB+ RAM, no big GPU (most laptops) | `qwen3:4b-instruct` | 2.5 GB |
| GPU with 6 GB+ VRAM | `qwen3:8b` | 5.3 GB |
| GPU with 10 GB+ VRAM | `qwen3:14b` | 9.3 GB |

All Apache-2.0. Details: [docs/MODEL_COMPATIBILITY.md](docs/MODEL_COMPATIBILITY.md).

## 🗣️ Voices

| Voice | Language | Runs | License |
|---|---|---|---|
| Kokoro · Heart, Bella, Nicole, Sarah, Emma | English | Offline, CPU real-time | Apache-2.0 |
| Piper bn_BD · Mitali, Shapla | Bangla (trained on Bangladeshi recordings) | Offline, CPU ~20× real time | MIT (data CC BY-SA 4.0) |
| Kokoro · Alpha/Beta (experimental) | Bangla (Hindi-trained voice + Bengali phonemes) | Offline | Apache-2.0 |
| Edge Neural · Nabanita, Tanishaa, Ava, Emma | Bangla / English | **Online, opt-in** | Microsoft service terms |
| System voice | Any installed | Offline | OS |

Why not Qwen3-TTS / XTTS / F5? See [docs/VOICE_RESEARCH.md](docs/VOICE_RESEARCH.md) — licenses and Bangla support were
checked for each.

## ✅ What works today

Tested by the automated suites (`pytest`: backend API, database, security, Ollama adapter, downloads; `vitest`:
speech streaming, onboarding UI): onboarding, profile, streaming chat with history + memory, conversation management,
memory CRUD / export / backup, model catalog + download through Ollama, voice catalog, verified Kokoro and Bangla voice downloads,
VRM upload validation, local-API protections.

Not yet verified on real hardware: voice quality and latency numbers (benchmark tool is next), speech recognition
accuracy for Bangla, VRM rendering performance on integrated GPUs.

## 🏗️ Architecture

```
 Browser-style app window (React + Vite + Tailwind + three-vrm)
        │  HTTP / NDJSON streams on 127.0.0.1:8765
 FastAPI backend ── personality engine ── SQLite (profile, chats, memories)
        ├── LLM provider ── Ollama (Qwen3)        [llama.cpp provider planned]
        ├── TTS router ── Piper Bangla + Kokoro (offline) · Edge (online, opt-in) · browser
        └── STT ── faster-whisper + Silero VAD
```

More: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## 👩‍💻 Development

```powershell
uv venv backend/.venv ; uv pip install --python backend/.venv -e "backend[dev,voice,stt]"
backend/.venv/Scripts/python -m pytest backend/tests -q
cd frontend ; npm install ; npm run typecheck ; npm test ; npm run build
backend/.venv/Scripts/python -m progga_api start
```

Contributions welcome — read [CLAUDE.md](CLAUDE.md) (engineering rules) and [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md).

## 🇧🇩 বাংলায়

**প্রজ্ঞা** তোমার নিজের কম্পিউটারে চলা একটা AI সঙ্গী। ইনস্টলারে শুধু তোমার নাম দাও — বাকিটা সে নিজেই করে নেবে।
তোমার কথা, স্মৃতি আর ভয়েস তোমার কাছেই থাকে, কোথাও পাঠানো হয় না। পেনড্রাইভে রেখেও চালাতে পারবে (`-Portable`)।
যেকোনো AI এজেন্টকে এই রিপোর লিংক দিয়ে বললেই সে [AGENTS.md](AGENTS.md) অনুযায়ী সব ইনস্টল করে দেবে।

## ⚖️ License & responsibility

Code: [MIT](LICENSE). Third-party models, voices and libraries keep their own licenses — see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). PROGGA bundles no model weights, voices or 3D characters.
PROGGA is an AI companion, not a human, therapist or doctor. If you are struggling, please reach out to people you
trust or local emergency services.
