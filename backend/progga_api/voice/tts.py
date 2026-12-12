"""Text-to-speech adapters.

Engines
-------
* ``kokoro``  — Kokoro-82M via kokoro-onnx. Offline, Apache-2.0 weights, very fast on CPU. Excellent English
  female voices. Bangla is *experimental*: espeak-ng Bengali phonemes spoken by a Hindi Kokoro voice.
* ``edge``    — Microsoft Edge "Read aloud" neural voices via the edge-tts package. ONLINE: the text is
  sent to Microsoft. Disabled unless the user explicitly enables online voices. Best-sounding Bangla today.
* ``browser`` — handled in the frontend with the Web Speech API (no backend involvement).

Every engine returns real audio bytes; nothing here fakes or simulates output.
"""

from __future__ import annotations

import asyncio
import io
import threading
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Protocol


class TTSError(RuntimeError):
    def __init__(self, message: str, code: str = "tts_error") -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class Voice:
    id: str  # "<engine>:<voice>"
    label: str
    language: str  # "en" | "bn"
    gender: str
    engine: str
    online: bool
    experimental: bool = False
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Audio:
    data: bytes
    media_type: str  # audio/wav | audio/mpeg


class TTSEngine(Protocol):
    id: str
    online: bool

    def status(self) -> dict[str, Any]: ...

    def voices(self) -> list[Voice]: ...

    async def synthesize(self, text: str, voice: str, language: str, speed: float) -> Audio: ...


# --------------------------------------------------------------------------- Kokoro (offline)

KOKORO_FILES = {
    "model": "kokoro-v1.0-quantized.onnx",  # ~88 MB, 8-bit quantised: fastest on CPU
    "voices": "voices-v1.0.bin",  # ~27 MB, all voice style vectors
}

KOKORO_VOICES = [
    Voice("kokoro:af_heart", "Heart — warm, soft (US)", "en", "female", "kokoro", False),
    Voice("kokoro:af_bella", "Bella — bright, lively (US)", "en", "female", "kokoro", False),
    Voice("kokoro:af_nicole", "Nicole — calm, whispery (US)", "en", "female", "kokoro", False),
    Voice("kokoro:af_sarah", "Sarah — gentle (US)", "en", "female", "kokoro", False),
    Voice("kokoro:bf_emma", "Emma — elegant (UK)", "en", "female", "kokoro", False),
    Voice(
        "kokoro:hf_alpha",
        "Alpha — Bangla (experimental)",
        "bn",
        "female",
        "kokoro",
        False,
        experimental=True,
        note="Hindi-trained voice reading Bengali phonemes. Understandable but accented. Fully offline.",
    ),
    Voice(
        "kokoro:hf_beta",
        "Beta — Bangla (experimental)",
        "bn",
        "female",
        "kokoro",
        False,
        experimental=True,
        note="Hindi-trained voice reading Bengali phonemes. Fully offline.",
    ),
]


class KokoroEngine:
    id = "kokoro"
    online = False

    def __init__(self, models_dir: Path) -> None:
        self.dir = models_dir / "kokoro"
        self._model: Any = None
        self._lock = threading.Lock()
        self._synth_lock = threading.Lock()

    @property
    def model_path(self) -> Path:
        return self.dir / KOKORO_FILES["model"]

    @property
    def voices_path(self) -> Path:
        return self.dir / KOKORO_FILES["voices"]

    def _package_ok(self) -> bool:
        try:
            import kokoro_onnx  # noqa: F401

            return True
        except ImportError:
            return False

    def status(self) -> dict[str, Any]:
        files = self.model_path.exists() and self.voices_path.exists()
        pkg = self._package_ok()
        reason = None
        if not pkg:
            reason = "Python package 'kokoro-onnx' not installed (pip install 'progga-ai[voice]')."
        elif not files:
            reason = "Voice model files not downloaded yet (~115 MB)."
        return {
            "id": self.id,
            "online": False,
            "ready": pkg and files,
            "package": pkg,
            "files": files,
            "reason": reason,
        }

    def voices(self) -> list[Voice]:
        return KOKORO_VOICES

    def _load(self) -> Any:
        with self._lock:
            if self._model is None:
                if not self.status()["ready"]:
                    raise TTSError(self.status()["reason"] or "Kokoro not ready", "engine_not_ready")
                from kokoro_onnx import Kokoro

                self._model = Kokoro(str(self.model_path), str(self.voices_path))
            return self._model

    def _synth_sync(self, text: str, voice: str, language: str, speed: float) -> Audio:
        import soundfile as sf

        model = self._load()
        lang = "bn" if language == "bn" else ("en-gb" if voice.startswith("bf_") else "en-us")
        # One synthesis at a time: on a CPU, parallel runs just share cores and delay the *first* sentence,
        # which is the one the user is waiting to hear. Queued sentences finish in order instead.
        with self._synth_lock:
            samples, sample_rate = model.create(text, voice=voice, speed=speed, lang=lang)
        buf = io.BytesIO()
        sf.write(buf, samples, sample_rate, format="WAV", subtype="PCM_16")
        return Audio(buf.getvalue(), "audio/wav")

    async def synthesize(self, text: str, voice: str, language: str, speed: float) -> Audio:
        return await asyncio.to_thread(self._synth_sync, text, voice, language, speed)

    def warm_up(self) -> None:
        """Load the model so the first spoken reply is not delayed."""
        if self.status()["ready"]:
            self._synth_sync("Hi.", "af_heart", "en", 1.0)


# --------------------------------------------------------------------------- Edge (online, opt-in)

EDGE_VOICES = [
    Voice("edge:bn-BD-NabanitaNeural", "Nabanita — Bangla (Bangladesh)", "bn", "female", "edge", True),
    Voice("edge:bn-IN-TanishaaNeural", "Tanishaa — Bangla (India)", "bn", "female", "edge", True),
    Voice("edge:en-US-AvaMultilingualNeural", "Ava — warm (US)", "en", "female", "edge", True),
    Voice("edge:en-US-EmmaMultilingualNeural", "Emma — cheerful (US)", "en", "female", "edge", True),
    Voice("edge:en-IN-NeerjaExpressiveNeural", "Neerja — expressive (India)", "en", "female", "edge", True),
]


class EdgeEngine:
    id = "edge"
    online = True

    def __init__(self, allowed: bool) -> None:
        self.allowed = allowed

    def _package_ok(self) -> bool:
        try:
            import edge_tts  # noqa: F401

            return True
        except ImportError:
            return False

    def status(self) -> dict[str, Any]:
        pkg = self._package_ok()
        reason = None
        if not self.allowed:
            reason = "Online voices are off. Enable them in Voice settings (text is sent to Microsoft)."
        elif not pkg:
            reason = "Python package 'edge-tts' not installed (pip install 'progga-ai[voice-online]')."
        return {
            "id": self.id,
            "online": True,
            "ready": pkg and self.allowed,
            "package": pkg,
            "files": True,
            "reason": reason,
        }

    def voices(self) -> list[Voice]:
        return EDGE_VOICES

    async def synthesize(self, text: str, voice: str, language: str, speed: float) -> Audio:
        if not self.status()["ready"]:
            raise TTSError(self.status()["reason"] or "Edge voices unavailable", "engine_not_ready")
        import edge_tts

        pct = round((speed - 1.0) * 100)
        rate = f"{pct:+d}%"
        comm = edge_tts.Communicate(text, voice, rate=rate)
        chunks: list[bytes] = []
        try:
            async for chunk in comm.stream():
                if chunk.get("type") == "audio":
                    chunks.append(chunk["data"])
        except Exception as e:  # network / service errors
            raise TTSError(f"Online voice failed: {e}", "network_error") from e
        if not chunks:
            raise TTSError("Online voice returned no audio.", "empty_audio")
        return Audio(b"".join(chunks), "audio/mpeg")


# --------------------------------------------------------------------------- router


class TTSRouter:
    """Routes a request to the right engine based on the voice id ("engine:voice")."""

    def __init__(self, models_dir: Path, online_allowed: bool) -> None:
        self.kokoro = KokoroEngine(models_dir)
        self.edge = EdgeEngine(online_allowed)

    def set_online_allowed(self, allowed: bool) -> None:
        self.edge.allowed = allowed

    @property
    def engines(self) -> list[TTSEngine]:
        return [self.kokoro, self.edge]

    def catalog(self) -> dict[str, Any]:
        engines = []
        for e in self.engines:
            st = e.status()
            engines.append({**st, "voices": [v.to_dict() for v in e.voices()]})
        engines.append(
            {
                "id": "browser",
                "online": None,
                "ready": True,
                "reason": None,
                "note": "Uses your operating system / browser voices via the Web Speech API. Quality varies.",
                "voices": [],
            }
        )
        return {"engines": engines}

    def best_voice(self, language: str) -> str:
        """Best *ready* voice for a language, preferring natural-sounding ones."""
        if language == "bn":
            order = ["edge:bn-BD-NabanitaNeural", "kokoro:hf_alpha"]
        else:
            order = ["kokoro:af_heart", "edge:en-US-AvaMultilingualNeural"]
        for vid in order:
            engine = self._engine_for(vid)
            if engine and engine.status()["ready"]:
                return vid
        return "browser"

    def _engine_for(self, voice_id: str) -> TTSEngine | None:
        engine_id = voice_id.split(":", 1)[0]
        return {"kokoro": self.kokoro, "edge": self.edge}.get(engine_id)

    async def synthesize(self, text: str, voice_id: str, language: str, speed: float = 1.0) -> Audio:
        engine = self._engine_for(voice_id)
        if engine is None or ":" not in voice_id:
            raise TTSError(f"Unknown voice '{voice_id}'", "unknown_voice")
        voice = voice_id.split(":", 1)[1]
        known = {v.id for v in engine.voices()}
        if voice_id not in known:
            raise TTSError(f"Unknown voice '{voice_id}'", "unknown_voice")
        return await engine.synthesize(text, voice, language, speed)
