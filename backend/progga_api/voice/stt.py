"""Speech-to-text via faster-whisper (MIT) with Silero VAD (MIT, built into faster-whisper's ``vad_filter``).

The model is loaded lazily on first use and cached. ``small`` is the default: multilingual (Bangla + English),
~460 MB, usable on CPU with int8. Users with a GPU can pick ``large-v3-turbo`` for better Bangla accuracy.
"""

from __future__ import annotations

import asyncio
import io
import threading
from pathlib import Path
from typing import Any


class STTError(RuntimeError):
    def __init__(self, message: str, code: str = "stt_error") -> None:
        super().__init__(message)
        self.code = code


STT_MODELS = {
    "base": {"download_mb": 145, "note": "Fastest. Weak in Bangla."},
    "small": {"download_mb": 465, "note": "Recommended for CPU. OK Bangla, good English."},
    "large-v3-turbo": {"download_mb": 1600, "note": "Best accuracy. Needs a GPU for real-time speed."},
}


SAMPLE_RATE = 16000


def decode_audio(data: bytes) -> Any:
    """Decode any container PyAV understands (WebM/Opus from the browser, WAV, OGG…) to 16 kHz mono float32.

    faster-whisper 1.2's own decoder passes ``metadata_errors=`` to ``av.open``, which PyAV 15+ removed, so it
    fails on current installs. This uses only long-stable PyAV API.
    """
    import av
    import numpy as np

    try:
        with av.open(io.BytesIO(data), mode="r") as container:
            stream = container.streams.audio[0]
            resampler = av.AudioResampler(format="s16", layout="mono", rate=SAMPLE_RATE)
            chunks: list[Any] = []
            for frame in container.decode(stream):
                for out in resampler.resample(frame):
                    chunks.append(out.to_ndarray().reshape(-1))
            for out in resampler.resample(None):  # flush
                chunks.append(out.to_ndarray().reshape(-1))
    except (av.error.FFmpegError, IndexError) as e:
        raise STTError(f"Could not decode the recording: {e}", "bad_audio") from e
    if not chunks:
        raise STTError("The recording contains no audio", "empty_audio")
    return np.concatenate(chunks).astype(np.float32) / 32768.0


def _bengali_map() -> dict[int, int]:
    import unicodedata

    table: dict[int, int] = {}
    for cp in range(0x0900, 0x0980):
        if cp in (0x0964, 0x0965):  # danda / double danda are shared by both scripts
            continue
        target = cp + 0x80
        if unicodedata.name(chr(cp), "") and unicodedata.name(chr(target), ""):
            table[cp] = target
    return table


_DEVANAGARI_TO_BENGALI = _bengali_map()


def fix_bangla_script(text: str) -> str:
    """Whisper (small) often writes Bangla speech in Devanagari script. The two Unicode blocks are laid out in
    parallel (U+0900 → U+0980), so a code-point shift gives readable Bengali script."""
    return text.translate(_DEVANAGARI_TO_BENGALI)


class WhisperSTT:
    def __init__(self, models_dir: Path, model_size: str = "small") -> None:
        self.dir = models_dir / "whisper"
        self.model_size = model_size
        self._model: Any = None
        self._lock = threading.Lock()

    def _package_ok(self) -> bool:
        try:
            import faster_whisper  # noqa: F401

            return True
        except ImportError:
            return False

    def model_downloaded(self) -> bool:
        # faster-whisper / huggingface_hub cache layout: models--Systran--faster-whisper-<size>
        return any(self.dir.glob(f"models--*faster-whisper-{self.model_size}*/snapshots/*/model.bin"))

    def status(self) -> dict[str, Any]:
        pkg = self._package_ok()
        files = self.model_downloaded()
        reason = None
        if not pkg:
            reason = "Python package 'faster-whisper' not installed (pip install 'progga-ai[stt]')."
        elif not files:
            size = STT_MODELS.get(self.model_size, {}).get("download_mb", "?")
            reason = f"Speech model '{self.model_size}' not downloaded yet (~{size} MB)."
        return {
            "ready": pkg and files,
            "package": pkg,
            "files": files,
            "model": self.model_size,
            "reason": reason,
            "models": STT_MODELS,
        }

    def _load(self, allow_download: bool) -> Any:
        with self._lock:
            if self._model is None:
                if not self._package_ok():
                    raise STTError(self.status()["reason"], "engine_not_ready")
                if not allow_download and not self.model_downloaded():
                    raise STTError(self.status()["reason"], "model_missing")
                from faster_whisper import WhisperModel

                self.dir.mkdir(parents=True, exist_ok=True)
                self._model = WhisperModel(
                    self.model_size, device="auto", compute_type="int8", download_root=str(self.dir)
                )
            return self._model

    def download(self) -> None:
        """Explicit, user-approved download of the selected model."""
        self._load(allow_download=True)

    def _transcribe_sync(self, audio: bytes, language: str | None) -> dict[str, Any]:
        model = self._load(allow_download=False)
        segments, info = model.transcribe(
            decode_audio(audio),
            language=language if language in ("bn", "en") else None,
            vad_filter=True,
            # Keep short pauses: aggressive defaults were reported to cut the first Bangla words.
            vad_parameters={"min_silence_duration_ms": 500, "speech_pad_ms": 300},
            beam_size=1,  # greedy = fastest
            condition_on_previous_text=False,
        )
        text = " ".join(s.text.strip() for s in segments).strip()
        if language == "bn" or info.language == "bn":
            text = fix_bangla_script(text)
        return {"text": text, "language": info.language, "language_probability": info.language_probability}

    async def transcribe(self, audio: bytes, language: str | None = None) -> dict[str, Any]:
        if not audio:
            raise STTError("Empty audio", "empty_audio")
        return await asyncio.to_thread(self._transcribe_sync, audio, language)
