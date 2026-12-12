# Changelog

All notable changes. Format: [Keep a Changelog](https://keepachangelog.com/), versioning: SemVer.

## [Unreleased]

### Added
- **Native offline Bangla voice.** Piper `bn_BD-google-medium` (trained on Bangladeshi recordings, MIT; data
  CC BY-SA 4.0), two female speakers as "Mitali" and "Shapla". It is now the automatic Bangla voice when installed.
  About 20x faster than real time on a Ryzen 5 5500U (RTF 0.05), about 10x faster than the old Hindi-accented
  Kokoro Bangla voice in the same benchmark run (RTF 0.5); that voice stays available as an option. Download: ~77 MB from Hugging Face at a
  pinned commit, SHA-256 pinned in code; installed from Voice settings, `progga voice install` or the installers.
  PROGGA runs the model with its own onnxruntime code; the GPL `piper-tts` package is not used.
- `progga voice install --only kokoro|bangla`; `progga doctor` reports the Bangla voice.

### Changed
- **Replies start ~4x sooner.** First token on a CPU laptop: 2.2–2.7 s on every turn (was 5–19 s and growing).
  The system prompt is now identical between messages so Ollama reuses its prompt cache; clock, saved memories and
  the reply language go in a note after the newest message; past messages are re-sent exactly as first sent
  (new `prompt_content` column, schema v2); history is trimmed in blocks of 10; the chat page preloads the model
  and system prompt (`POST /api/chat/warmup`) while the user is still typing.
- Default CPU model is now `qwen3:4b-instruct` (Qwen3-4B-Instruct-2507). Ollama's plain `qwen3:4b` tag is the
  Thinking-2507 model, which wrote 4,000-6,000 characters of reasoning per reply in a live test and ignored
  `think: false`. Any `<think>` block that still reaches the stream is now filtered out and never shown or spoken.
- Kokoro voice download moved from GitHub release assets (no published digests) to Hugging Face files at pinned
  commits, each checked against a SHA-256 hash pinned in code.
- Speech: TTS requests run one sentence at a time (fastest first audio on a CPU) and the first long clause may be
  cut at a comma so the voice starts sooner.

### Fixed
- Punctuation-only text (for example a lone "।") is no longer sent to the Bangla voice, which would only make noise.
- Speech recognition failed with current PyAV (faster-whisper 1.2 passes a removed `metadata_errors` argument).
  PROGGA now decodes recordings itself (WebM/Opus, WAV, …) to 16 kHz mono.
- Bangla transcripts that Whisper writes in Devanagari script are converted to Bengali script.

### Added
- `progga voice bench` and the first measured results in `docs/VOICE_BENCHMARK.md` (Kokoro on a Ryzen 5 5500U:
  about real time, RTF 0.90-1.13).

## [0.1.0] — 2026-12-12 — first alpha

### Added
- **M0** Monorepo layout, engineering rules (`CLAUDE.md`), agent install guide (`AGENTS.md`), docs, MIT license,
  third-party notices.
- **M1** FastAPI backend bound to 127.0.0.1; SQLite with versioned migrations; provider-independent LLM interface with
  an Ollama adapter (streaming, cancellation, timeouts, Qwen3 thinking disabled for speed, `keep_alive` for fast
  follow-up replies); curated model registry with licenses and hardware-based recommendation; hardware detection.
- **M2** React + TypeScript + Tailwind UI: 5-step onboarding, companion chat with streaming replies, conversation
  list, model manager with confirmed downloads and real progress, diagnostics.
- **M3** Personality engine (5 presets + custom, affection/humor/formality, reply length, language) with honesty
  guardrails; user-controlled memory with relevance selection, edit/delete, JSON export, database backup.
- **M4/M5 (partial)** TTS router: Kokoro offline adapter, Edge online adapter (opt-in), browser fallback;
  SHA-256-verified Kokoro downloader; sentence-level streaming speech with barge-in; faster-whisper STT adapter with
  Silero VAD; push-to-talk recording.
- **M6 (partial)** Built-in animated 2D companion; VRM avatar import with blink, gaze, mood expressions, idle motion
  and loudness-driven lip sync.
- Windows (`install.ps1`, `Install-Progga.bat`) and Linux (`install.sh`) one-command installers with portable/USB
  mode; `progga` CLI (`start`, `doctor`, `init`, `recommend`, `voice install`, `stt install`).
- Local API protection: Host check (DNS rebinding), Origin allow-list, JSON-only mutations, security headers.

### Known limitations
- Voice quality/latency has not been benchmarked on real hardware yet; Bangla offline voice is experimental.
- Desktop packaging uses a browser app-window; a Tauri build is planned (M8).
- No plugins yet (UI shows them as "coming soon").
