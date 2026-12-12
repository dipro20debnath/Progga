# Roadmap

| Milestone | Scope | Status |
|---|---|---|
| M0 | Architecture, repo, rules, docs | ✅ done |
| M1 | Local LLM chat (Ollama), SQLite, streaming, cancellation | ✅ done (live-tested 2026-12-12 on a Ryzen 5 5500U: first token 2.2–2.7 s, see MODEL_COMPATIBILITY.md) |
| M2 | Premium UI + onboarding | ✅ done |
| M3 | Personality + memory controls | ✅ done (keyword retrieval; embeddings later) |
| M4 | Bangla/English speech recognition | 🟡 adapter + push-to-talk done, English verified live; Bangla with Whisper small is weak — needs a Bangla fine-tuned model option |
| M5 | TTS + voice conversation | 🟡 Kokoro/Edge/browser + streaming + benchmark tool done; native offline Bangla voice (Piper bn_BD) done, human listening test pending; hands-free mode (continuous VAD) next |
| M6 | VRM avatar + lip sync | 🟡 loader, blink, gaze, moods, loudness lip-sync done; viseme-level lip sync, VRMA idle animations, GPU quality setting in UI |
| M7 | Plugins + optional Internet | 🔜 permission scopes, reminders, file/PDF assistant, web search |
| M8 | Packaging | 🔜 Tauri 2 shell, Windows installer (MSI/NSIS), AppImage/deb, release workflow with prebuilt UI |
| M9 | Hardening + release | 🔜 accessibility audit, performance budget, signed releases |

## Next recommended task

A better Bangla speech-recognition model (M4): Whisper small is now the weakest part of a Bangla voice
conversation. Then a human listening test for the voices (the native Bangla voice has only been checked by
machine so far).
