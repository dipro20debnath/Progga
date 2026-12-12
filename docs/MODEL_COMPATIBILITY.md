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
through PROGGA's `/api/chat` with the girlfriend preset (replies 137–177 characters):

| Turn | First token | Full reply |
|---|---|---|
| 1st message (model cold-loaded) | 19.2 s | 24.5 s |
| Follow-up, same chat | 9.6 s | 15.2 s |
| New chat, Bangla | 2.8 s | 29.1 s |
| Follow-up, "Are you a real human?" | 6.0 s | 12.5 s |

Replies stayed in the user's language and, asked directly, the companion said it is an AI. The time to the first
token is dominated by prompt processing on the CPU; reducing it is the top performance task (see ROADMAP).
