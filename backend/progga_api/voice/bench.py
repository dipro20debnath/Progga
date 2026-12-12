"""Voice benchmark: measures real synthesis speed for every ready voice.

    progga voice bench [--out DIR] [--runs 3]

Reports synthesis time, audio duration and real-time factor (RTF = synthesis time / audio duration; < 1 means
faster than real time). Optionally saves the audio so people can listen and rate naturalness.
"""

from __future__ import annotations

import io
import statistics
import time
from dataclasses import dataclass
from pathlib import Path

from .tts import TTSError, TTSRouter

SENTENCES: list[tuple[str, str, str]] = [
    ("en-1", "en", "Hey, I'm so happy you're here. How was your day?"),
    ("en-2", "en", "Don't forget, your exam is on Monday at nine thirty."),
    ("bn-1", "bn", "হাই! তোমাকে দেখে খুব ভালো লাগছে। আজকে তোমার দিনটা কেমন গেল?"),
    ("bn-2", "bn", "মনে আছে তো, সোমবার সকাল সাড়ে নয়টায় তোমার পরীক্ষা।"),
    ("mix-1", "bn", "আজকে meeting টা কেমন হলো? Did it go well?"),
]


@dataclass
class Result:
    voice: str
    sentence: str
    synth_s: float
    audio_s: float | None
    error: str | None = None

    @property
    def rtf(self) -> float | None:
        return self.synth_s / self.audio_s if self.audio_s else None


def audio_seconds(data: bytes) -> float | None:
    try:
        import soundfile as sf

        info = sf.info(io.BytesIO(data))
        return info.frames / info.samplerate
    except Exception:
        return None


async def run(router: TTSRouter, runs: int = 3, out: Path | None = None) -> list[Result]:
    results: list[Result] = []
    voices = [v for e in router.engines if e.status()["ready"] for v in e.voices()]
    if out:
        out.mkdir(parents=True, exist_ok=True)
    for v in voices:
        for sid, lang, text in SENTENCES:
            if v.language != lang and not sid.startswith("mix"):
                continue
            if sid.startswith("mix") and v.language != "bn":
                continue
            times: list[float] = []
            data = b""
            err = None
            for _ in range(runs):
                t0 = time.perf_counter()
                try:
                    audio = await router.synthesize(text, v.id, lang)
                except TTSError as e:
                    err = str(e)
                    break
                times.append(time.perf_counter() - t0)
                data = audio.data
            if err or not times:
                results.append(Result(v.id, sid, 0.0, None, err or "no audio"))
                continue
            if out:
                ext = "wav" if data[:4] == b"RIFF" else "mp3"
                (out / f"{v.id.replace(':', '_')}_{sid}.{ext}").write_bytes(data)
            results.append(Result(v.id, sid, statistics.median(times), audio_seconds(data)))
    return results


def format_table(results: list[Result]) -> str:
    lines = ["| Voice | Sentence | Synthesis (s) | Audio (s) | RTF |", "|---|---|---|---|---|"]
    for r in results:
        if r.error:
            lines.append(f"| {r.voice} | {r.sentence} | error: {r.error} | | |")
            continue
        audio = f"{r.audio_s:.2f}" if r.audio_s else "?"
        rtf = f"{r.rtf:.2f}" if r.rtf is not None else "?"
        lines.append(f"| {r.voice} | {r.sentence} | {r.synth_s:.2f} | {audio} | {rtf} |")
    return "\n".join(lines)
