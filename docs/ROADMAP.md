# Roadmap

| Milestone | Scope | Status |
|---|---|---|
| M0 | Architecture, repo, rules, docs | ✅ done |
| M1 | Local LLM chat (Ollama), SQLite, streaming, cancellation | ✅ done (tested with a scripted runtime; live Ollama test pending on target PC) |
| M2 | Premium UI + onboarding | ✅ done |
| M3 | Personality + memory controls | ✅ done (keyword retrieval; embeddings later) |
| M4 | Bangla/English speech recognition | 🟡 adapter + push-to-talk done; needs real-hardware accuracy test, Bangla fine-tuned model option |
| M5 | TTS + voice conversation | 🟡 Kokoro/Edge/browser + streaming done; **Voice Benchmark tool** and offline HQ Bangla engine next; hands-free mode (continuous VAD) |
| M6 | VRM avatar + lip sync | 🟡 loader, blink, gaze, moods, loudness lip-sync done; viseme-level lip sync, VRMA idle animations, GPU quality setting in UI |
| M7 | Plugins + optional Internet | 🔜 permission scopes, reminders, file/PDF assistant, web search |
| M8 | Packaging | 🔜 Tauri 2 shell, Windows installer (MSI/NSIS), AppImage/deb, release workflow with prebuilt UI |
| M9 | Hardening + release | 🔜 accessibility audit, performance budget, signed releases |

## Next recommended task

Voice Benchmark tool (M5) + live end-to-end test on a real machine with Ollama + Kokoro installed.
