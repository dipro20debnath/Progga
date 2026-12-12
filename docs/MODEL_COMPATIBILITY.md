# Model compatibility

Models are run by Ollama with its default 4-bit (Q4_K_M) quantisation. Sizes are download sizes.

| Model | Size | Runs smoothly on | Bangla | Notes |
|---|---|---|---|---|
| qwen3:1.7b | 1.4 GB | Any PC with 4 GB+ RAM | Basic | Fastest; simple chat |
| qwen3:4b-instruct | 2.5 GB | 8 GB+ RAM, CPU only | Fair | **Default for laptops without a big GPU** (Qwen3-4B-Instruct-2507) |
| qwen3:8b | 5.3 GB | GPU 6 GB+ VRAM (or 16 GB RAM, slower) | Good | Best balance with a GPU |
| qwen3:14b | 9.3 GB | GPU 10 GB+ VRAM | Better | Highest quality offered |
| qwen2.5-coder:7b | 4.7 GB | GPU 6 GB+ / 16 GB RAM | Weak | Coding helper profile |

Capabilities declared in `backend/progga_api/llm/registry.py` follow the upstream model cards. PROGGA disables
Qwen3's thinking mode for chat to keep replies fast.

Do **not** use the plain `qwen3:4b` tag: in Ollama it is now Qwen3-4B-Thinking-2507, which always writes long hidden reasoning before answering and ignores `think: false` (measured 2026-12-12: 4,000-6,000 characters of reasoning per reply on CPU). The UI only offers the Instruct variant.

Integrated GPUs (e.g. AMD Radeon Vega in Ryzen 5000U, Intel Iris Xe) are treated as CPU-only for recommendations.

## Measured (real runs only)

**2026-12-12 · Ryzen 5 5500U, 17.8 GB RAM, integrated Radeon (CPU inference), Ollama 0.40.21, `qwen3:4b-instruct`**,
through PROGGA's `/api/chat`, girlfriend preset, model unloaded before each run. Generation speed: ~10 tokens/s.

| Turn | First token, v0.1.0 | First token, now | What changed |
|---|---|---|---|
| Chat opens | — | warm-up 11–12 s in the background | model load + system prompt processed before the user types |
| 1 | 19.2 s (11.1 s direct) | 2.2 s | |
| 2 | 9.6 s (5.3 s) | 2.2 s | prompt cache reused |
| 3 (Bangla) | 2.8 s (6.9 s) | 2.7 s | |
| 4 | 6.0 s (9.9 s) | 2.4 s | |
| 5–8 | — | 2.5–2.7 s | stays flat as the chat grows |

Why it was slow: the system prompt contained the clock (to the minute) and the per-message memories, so it changed
on every message and Ollama had to re-read the whole conversation at ~50–90 tokens/s on this CPU. Now the system
prompt never changes between messages, the clock/memories/reply language ride in a note after the newest message,
past messages are re-sent exactly as the model first saw them, and old history is dropped 10 messages at a time.
Details: `backend/progga_api/personality.py`.

Quality checks in the same run: it recalled what was said earlier in the chat, used a saved memory, said "I don't
know" when asked something it was never told, and switched back to English after a Bangla message. Bangla replies
from the 4B model are understandable but sometimes awkward; `qwen3:8b` is better if the PC can run it.
