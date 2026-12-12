# Third-party notices

PROGGA AI's own source code is MIT licensed. PROGGA **does not redistribute** any model weights, voices or 3D
avatars: they are downloaded on the user's machine, after confirmation, from their original publishers.
Licenses below were checked on 2026-12-12; always re-check upstream before a release.

## Models and voices (downloaded at install time)

| Component | License | Source | Notes |
|---|---|---|---|
| Qwen3 1.7B / 4B-Instruct-2507 / 8B / 14B | Apache-2.0 | Qwen (Alibaba) via Ollama registry | Chat models |
| Qwen2.5-Coder 7B | Apache-2.0 | Qwen via Ollama registry | Optional coding profile |
| Kokoro-82M v1.0 (ONNX, 8-bit) | Apache-2.0 | hexgrad/Kokoro-82M; model from `onnx-community/Kokoro-82M-v1.0-ONNX` (Apache-2.0), voices file from `fastrtc/kokoro-onnx` (MIT), both Hugging Face at pinned commits | Offline TTS |
| Piper voice `bn_BD-google-medium` (Bangla, 16 speakers; PROGGA uses speakers 15 and 12) | MIT (model) · training data CC BY-SA 4.0 (OpenSLR 37, Google) + CMU Indic license | `rhasspy/piper-voices` on Hugging Face at a pinned commit; SHA-256 pinned in code | Offline Bangla TTS. Run by PROGGA's own onnxruntime code — the GPL `piper-tts` package is **not** used |
| faster-whisper models (Whisper small, etc.) | MIT | Systran/faster-whisper-* (OpenAI Whisper weights) | Speech recognition |
| Silero VAD | MIT | snakers4/silero-vad (bundled inside faster-whisper) | Voice activity detection |
| Microsoft Edge neural voices | Microsoft service terms | Online service used by the `edge-tts` package | **Opt-in only**; not open source. Text is sent to Microsoft. |

## Runtime software

| Component | License |
|---|---|
| Ollama | MIT |
| FastAPI, Starlette, Pydantic, Uvicorn, HTTPX | MIT / BSD-3-Clause |
| psutil | BSD-3-Clause |
| kokoro-onnx | MIT |
| onnxruntime | MIT |
| espeak-ng (phonemes for Kokoro and the Piper Bangla voice, via phonemizer + espeakng-loader) | GPL-3.0 — loaded as a separate shared library at runtime |
| phonemizer | GPL-3.0 (installed as a dependency of kokoro-onnx; not redistributed by PROGGA) |
| faster-whisper, CTranslate2 | MIT |
| edge-tts | LGPL-3.0 (optional extra) |
| soundfile / libsndfile | BSD-3-Clause / LGPL-2.1 |
| React, React DOM | MIT |
| three.js | MIT |
| @pixiv/three-vrm | MIT |
| lucide-react | ISC |
| Tailwind CSS, Vite | MIT |

## 3D avatars

None bundled. Users import VRM files they have the right to use. VRM files carry their own license metadata;
respect it. See [docs/AVATARS.md](docs/AVATARS.md).

## Rejected for now (license or language reasons)

| Candidate | Reason |
|---|---|
| Coqui XTTS-v2 | Coqui Public Model License — non-commercial |
| F5-TTS weights, Fish Speech / OpenAudio | Non-commercial (CC-BY-NC variants) |
| Meta MMS-TTS Bengali | CC-BY-NC-4.0 |
| Qwen3-TTS | Apache-2.0, but Bengali is not among its 10 documented languages |
| ElevenLabs | Proprietary service |
