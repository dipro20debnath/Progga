# Architecture

## Process model

```
┌──────────────────────── user's computer ────────────────────────┐
│  App window (Edge/Chrome --app, later Tauri)                    │
│   React UI ── fetch / NDJSON streams ──┐                        │
│                                        ▼                        │
│  progga_api (FastAPI, 127.0.0.1:8765) ─────────────┐            │
│   ├─ security guard (Host, Origin, content type)   │            │
│   ├─ routes/  chat · profile · memory · models · voice · avatar │
│   ├─ personality.py  profile + memories → system prompt         │
│   ├─ db.py           SQLite (WAL) + migrations                  │
│   ├─ llm/            LLMProvider protocol ── OllamaProvider ──► Ollama :11434 (Qwen3)
│   ├─ voice/tts.py    TTSRouter ── Kokoro (onnxruntime, offline) │
│   │                             └ Edge (online, opt-in)         │
│   └─ voice/stt.py    faster-whisper + Silero VAD                │
│  Data dir: profile/chats/memories DB, voice models, avatars     │
└─────────────────────────────────────────────────────────────────┘
```

## Latency design (why it feels fast)

1. **Right-sized model.** `registry.recommend()` picks the largest model that runs smoothly on the detected hardware.
2. **No hidden thinking.** Qwen3's reasoning mode is disabled (`think: false`) for chat.
3. **Warm model.** `keep_alive: 30m` keeps the model in RAM between messages.
4. **Short context.** 4k context, last 20 messages, top-12 relevant memories.
5. **Streaming everywhere.** Tokens stream as NDJSON; the UI splits them into sentences (`SentenceSplitter`) and
   synthesises sentence *n+1* while sentence *n* plays (`SpeechQueue`). First audio ≈ first sentence time + TTS time.
6. **Fast TTS.** Kokoro int8 ONNX (82M params) runs faster than real time on modern laptop CPUs.
7. **Barge-in.** Pressing the mic or Stop cancels generation (client abort → server task cancelled) and audio.

## Chat stream protocol

`POST /api/chat` → `application/x-ndjson`:

```
{"type":"start","conversation_id":7,"model":"qwen3:4b-instruct"}
{"type":"delta","text":"Hi "}
{"type":"done","message_id":42,"model":"qwen3:4b-instruct"}
{"type":"error","code":"runtime_unreachable","message":"..."}
```

A cancelled reply is saved with a `[stopped]` suffix so history is never silently altered.

## Data

| Table | Purpose |
|---|---|
| `settings` | JSON values; `profile` holds onboarding/personality/voice settings |
| `conversations`, `messages` | Chat history (cascade delete) |
| `memories` | User-saved memories (category, content, source, timestamps) |
| `schema_version` | Applied migration number |

Migrations are append-only (`db.MIGRATIONS`).

## Extending

- **New LLM runtime**: implement `llm.base.LLMProvider` (health, list_models, chat_stream, pull, delete) and pass it
  to `create_app(llm=...)`.
- **New TTS engine**: implement the `TTSEngine` protocol in `voice/tts.py` and register it in `TTSRouter`.
- **Embeddings memory**: replace `personality.select_memories()` (same signature).
