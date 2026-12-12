# Voice benchmark

Run it yourself: `progga voice bench --runs 3 --out voice-bench/` (add `--online` to include Edge voices — this
sends the test sentences to Microsoft). Only measured numbers are recorded here, with the hardware.

## Protocol

Test sentences (each engine, 3 runs, median):

| ID | Language | Text |
|---|---|---|
| en-1 | English | Hey, I'm so happy you're here. How was your day? |
| en-2 | English | Don't forget, your exam is on Monday at nine thirty. |
| bn-1 | Bangla | হাই! তোমাকে দেখে খুব ভালো লাগছে। আজকে তোমার দিনটা কেমন গেল? |
| bn-2 | Bangla | মনে আছে তো, সোমবার সকাল সাড়ে নয়টায় তোমার পরীক্ষা। |
| mix-1 | Mixed | আজকে meeting টা কেমন হলো? Did it go well? |

Metrics: time to first audio byte, total synthesis time, real-time factor (synthesis time / audio duration),
pronunciation errors (manual), naturalness rating 1–5 (listener).

## Results

### 2026-12-12 · AMD Ryzen 5 5500U (6C/12T), 17.8 GB RAM, integrated Radeon, Windows 11 · Kokoro v1.0 8-bit ONNX

Median of 3 runs, model already loaded, nothing else running. RTF < 1 = faster than real time.

| Voice | en-1 | en-2 | bn-1 | bn-2 | mix-1 |
|---|---|---|---|---|---|
| kokoro:af_heart | 2.53 s / 2.47 s audio (RTF 1.02) | 2.84 / 2.90 (0.98) | | | |
| kokoro:af_bella | 2.48 / 2.39 (1.04) | 2.98 / 3.11 (0.96) | | | |
| kokoro:af_nicole | 3.52 / 3.80 (0.93) | 4.33 / 4.80 (0.90) | | | |
| kokoro:af_sarah | 2.61 / 2.35 (1.11) | 3.03 / 2.88 (1.05) | | | |
| kokoro:bf_emma | 2.66 / 2.35 (1.13) | 3.12 / 2.97 (1.05) | | | |
| kokoro:hf_alpha (Bangla, experimental) | | | 4.97 / 5.03 (0.99) | 4.20 / 4.39 (0.96) | 4.14 / 4.14 (1.00) |
| kokoro:hf_beta (Bangla, experimental) | | | 4.05 / 4.18 (0.97) | 3.75 / 3.93 (0.96) | 3.49 / 3.56 (0.98) |

onnxruntime thread tuning did not help on this CPU (6 threads: RTF 1.00; 12 threads: 1.22). Naturalness ratings:
pending a human listening test.

### 2026-12-12 (later) · same machine · Piper bn_BD-google-medium added

Median of 3 runs (`progga voice bench --runs 3`), model loaded. Audio length differs per voice, so compare RTF.

| Voice | bn-1 | bn-2 | mix-1 |
|---|---|---|---|
| piper:bn_female_a (Mitali, default Bangla) | 0.30 s / 6.39 s audio (RTF 0.05) | 0.27 / 5.65 (0.05) | 0.22 / 4.47 (0.05) |
| piper:bn_female_b (Shapla) | 0.26 / 5.47 (0.05) | 0.23 / 5.21 (0.05) | 0.18 / 3.85 (0.05) |
| kokoro:hf_alpha (experimental) | 2.59 / 5.03 (0.51) | 2.17 / 4.39 (0.49) | 2.07 / 4.14 (0.50) |
| kokoro:hf_beta (experimental) | 2.12 / 4.18 (0.51) | 1.99 / 3.93 (0.51) | 1.87 / 3.56 (0.53) |

In this run Kokoro's English voices also measured RTF 0.48–0.61 (the earlier run above measured about 1.0 on the
same laptop; the difference is unexplained, possibly background load or power state). Model load: Piper 0.8 s.

Whisper small as a judge of Bangla voices: **not usable**. On 10 sentences it hallucinated (Japanese, Georgian,
Telugu or English text, 40–50 s per clip) for 6 of 10 Mitali clips and 3 of 10 Shapla clips; where it did answer
in Bengali script the character error rate was about 50% for both. Speaker 15 was made the default because of the
fewer garbled transcripts. A human listening test is still needed.

### Round trip: TTS → Whisper small (same machine)

| Voice | Spoken text | Whisper heard | STT time (warm) |
|---|---|---|---|
| kokoro:af_heart | "Hey, I'm so happy you're here. How was your day?" | identical (punctuation aside) | 2.8 s |
| kokoro:hf_alpha | "আজকে তোমার দিনটা কেমন গেল?" | "আজো কে তো মর দীনোট্টা কে মোংগেল" (after Devanagari→Bengali fix) | 3.2 s |
| piper:bn_female_a (speaker 15) | "আজকে তোমার দিনটা কেমন গেল?" | "আজ কে তো মাড দীংটা কে আমূন গেল" | 3.0 s |

The English voice is clear enough to be transcribed word-for-word. The experimental Bangla voice (a Hindi voice
reading Bangla phonemes) is only approximately intelligible. The native Piper voice was added for that reason;
Whisper small is too unreliable on Bangla to rank them (see above).
