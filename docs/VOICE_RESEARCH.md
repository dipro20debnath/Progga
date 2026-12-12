# Voice research (Dec 2026)

Goal: a voice that sounds genuinely warm and natural, in Bangla and English, fast on an ordinary CPU laptop, with an
open license. Findings, and what PROGGA does with them:

## Text-to-speech

| Candidate | Bangla | English quality | CPU speed | License | Decision |
|---|---|---|---|---|---|
| **Piper `bn_BD-google-medium`** (rhasspy/piper-voices) | **Yes — native, trained on Bangladeshi recordings**, 16 speakers (2 clearly female) | n/a | ~20× faster than real time | MIT (data CC BY-SA 4.0 + CMU Indic) | **Default offline Bangla voice** (since Dec 2026). Run with our own onnxruntime code; the `piper-tts` package is GPL-3.0 and not used |
| **Kokoro-82M** (kokoro-onnx) | No official voice; espeak-ng Bengali phonemes + Hindi voice = experimental | Excellent (af_heart) | Faster than real-time | Apache-2.0 | **Default English voice** |
| **Indic Parler-TTS** (AI4Bharat) | Yes, incl. female speakers | n/a | Slow on CPU (~0.9B params) | Apache-2.0 (verify on HF; model is gated) | Planned optional "HQ Bangla offline" engine for GPU users |
| **AI4Bharat Indic-TTS** (FastPitch/VITS) | Yes | n/a | Fast | MIT (repo) — verify per-checkpoint | Planned candidate for offline Bangla; benchmark first |
| **DhVaani** (IISc Vaani) | 27 Indian languages | — | ~0.1B, likely fast | Not confirmed | Watch; check license |
| Qwen3-TTS | **Not supported** (10 languages: zh, en, ja, ko, de, fr, ru, pt, es, it) | Very good | Needs GPU | Apache-2.0 | Possible future English engine on GPUs |
| Chatterbox (Resemble) | Not in documented list | Very expressive | GPU preferred | MIT | Future English "expressive" option |
| XTTS-v2, F5-TTS, Fish/OpenAudio | — | Good | GPU | **Non-commercial** | Rejected |
| Meta MMS-TTS ben | Yes | — | Fast | **CC-BY-NC** | Rejected |
| Edge neural (edge-tts) | Yes — Nabanita (BD), Tanishaa (IN) | Excellent | Cloud | Microsoft service terms, online | **Opt-in online option** for best Bangla today |

## Speech-to-text

- **faster-whisper** (MIT, CTranslate2): `small` default for CPU, `large-v3-turbo` for GPUs.
- Bengali fine-tunes exist (e.g. `bengali-whisper-medium` CT2 int8 builds derived from tugstugi's Apache-2.0 model);
  planned as a selectable Bangla STT model after license verification.
- **Silero VAD** (MIT) via `vad_filter=True`. Research reports that default VAD settings can clip the first Bangla
  words, so PROGGA uses `speech_pad_ms=300`, `min_silence_duration_ms=500`.

## Avatar

- **@pixiv/three-vrm** (MIT) renders VRM 0.x/1.0 avatars; PROGGA bundles none.
- CC0 sources to suggest to users: VRoid Studio sample models, 100Avatars, and the open-source-avatars registry
  (check each file's embedded license). See `AVATARS.md`.

## Inspiration (similar open-source projects)

- **AIRI** (moeru-ai) — web-first VRM/Live2D companion with local Kokoro TTS.
- **Open-LLM-VTuber** — offline Live2D companion with swappable ASR/LLM/TTS (MIT).
- **Amica** — VRM-focused companion.

PROGGA's niche: **Bangla-first**, one-name installer, agent-installable, USB-portable, CPU-friendly defaults.

## Next: Voice Benchmark tool (M5)

Measure per engine: time-to-first-audio, real-time factor, and a 1–5 user rating for Bangla, English and mixed
sentences. Results go to `VOICE_BENCHMARK.md`. No quality claim is made until this runs on real hardware.
