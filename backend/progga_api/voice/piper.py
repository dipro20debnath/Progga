"""Piper (VITS) voices run directly with onnxruntime — currently the native Bangla voice.

The model is ``bn_BD-google-medium`` from rhasspy/piper-voices: trained on Bangladeshi Bengali recordings, 16
speakers. We do **not** use the ``piper-tts`` package (GPL-3.0); this module is an independent, minimal
implementation of the published voice format:

1. text → IPA phonemes with espeak-ng (voice ``bn``), stress marks and clause punctuation kept;
2. phonemes split into characters (NFD), known vowel clusters from the voice config merged into one symbol;
3. symbols → ids as ``^ _ p1 _ p2 _ … $`` using the config's ``phoneme_id_map``;
4. one onnxruntime call with ``input``, ``input_lengths``, ``scales`` (noise, length, noise_w) and ``sid``.
"""

from __future__ import annotations

import asyncio
import io
import json
import re
import threading
import unicodedata
from pathlib import Path
from typing import Any

from .tts_types import Audio, TTSError, Voice

PIPER_BN_FILES = {
    "model": "bn_BD-google-medium.onnx",  # ~77 MB
    "config": "bn_BD-google-medium.onnx.json",
}

# Speaker ids picked from the 16 in the model: the two clearly female voices. 15 (median pitch ~250 Hz) is the default:
# in a TTS -> Whisper round trip it produced far fewer garbled transcripts than 12 (~270 Hz).
PIPER_VOICES = [
    Voice(
        "piper:bn_female_a",
        "Mitali — Bangla (Bangladesh)",
        "bn",
        "female",
        "piper",
        False,
        note="Native Bangla voice trained on Bangladeshi recordings, warm and clear. Fully offline.",
    ),
    Voice(
        "piper:bn_female_b",
        "Shapla — Bangla (Bangladesh)",
        "bn",
        "female",
        "piper",
        False,
        note="Native Bangla voice, higher and brighter. Fully offline.",
    ),
]
SPEAKER_IDS = {"bn_female_a": 15, "bn_female_b": 12}

BOS, EOS, PAD = "^", "$", "_"

# Bangla sentence marks espeak-ng does not treat as punctuation.
_PUNCT_MAP = str.maketrans({"।": ".", "॥": ".", "‘": "'", "’": "'", "“": '"', "”": '"'})
_SPACES = re.compile(r"\s+")


def normalize_text(text: str) -> str:
    return _SPACES.sub(" ", text.translate(_PUNCT_MAP)).strip()


def split_phonemes(ipa: str, clusters: set[tuple[str, ...]]) -> list[str]:
    """Split espeak IPA into model symbols: NFD characters, longest known vowel cluster merged first."""
    chars = list(unicodedata.normalize("NFD", ipa))
    if not clusters:
        return chars
    longest = max(len(c) for c in clusters)
    out: list[str] = []
    i = 0
    while i < len(chars):
        for n in range(min(longest, len(chars) - i), 1, -1):
            if tuple(chars[i : i + n]) in clusters:
                out.append("".join(chars[i : i + n]))
                i += n
                break
        else:
            out.append(chars[i])
            i += 1
    return out


def phonemes_to_ids(phonemes: list[str], id_map: dict[str, list[int]]) -> list[int]:
    """``^ _ p1 _ p2 _ … $``; symbols the voice was never trained on are dropped."""
    ids = [*id_map[BOS], *id_map[PAD]]
    for p in phonemes:
        if p in id_map:
            ids += [*id_map[p], *id_map[PAD]]
    ids += id_map[EOS]
    return ids


class Phonemizer:
    """espeak-ng through the ``phonemizer`` package, using the espeak-ng library shipped by espeakng-loader."""

    def __init__(self, language: str) -> None:
        import espeakng_loader
        from phonemizer.backend import EspeakBackend
        from phonemizer.backend.espeak.wrapper import EspeakWrapper

        EspeakWrapper.set_library(espeakng_loader.get_library_path())
        EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
        self._backend = EspeakBackend(
            language,
            preserve_punctuation=True,
            with_stress=True,
            language_switch="remove-flags",
        )

    def __call__(self, text: str) -> str:
        return self._backend.phonemize([text], strip=True, njobs=1)[0]


class PiperEngine:
    id = "piper"
    online = False

    def __init__(self, models_dir: Path) -> None:
        self.dir = models_dir / "piper"
        self._session: Any = None
        self._config: dict[str, Any] = {}
        self._phonemizer: Phonemizer | None = None
        self._lock = threading.Lock()

    @property
    def model_path(self) -> Path:
        return self.dir / PIPER_BN_FILES["model"]

    @property
    def config_path(self) -> Path:
        return self.dir / PIPER_BN_FILES["config"]

    def _packages_ok(self) -> bool:
        try:
            import espeakng_loader  # noqa: F401
            import onnxruntime  # noqa: F401
            import phonemizer  # noqa: F401

            return True
        except ImportError:
            return False

    def status(self) -> dict[str, Any]:
        files = self.model_path.exists() and self.config_path.exists()
        pkg = self._packages_ok()
        reason = None
        if not pkg:
            reason = "Voice packages not installed (pip install 'progga-ai[voice]')."
        elif not files:
            reason = "Bangla voice model not downloaded yet (~77 MB)."
        return {
            "id": self.id,
            "online": False,
            "ready": pkg and files,
            "package": pkg,
            "files": files,
            "reason": reason,
        }

    def voices(self) -> list[Voice]:
        return PIPER_VOICES

    def _load(self) -> tuple[Any, dict[str, Any], Phonemizer]:
        with self._lock:
            if self._session is None:
                st = self.status()
                if not st["ready"]:
                    raise TTSError(st["reason"] or "Bangla voice not ready", "engine_not_ready")
                import onnxruntime as ort

                config = json.loads(self.config_path.read_text(encoding="utf-8"))
                opts = ort.SessionOptions()
                opts.log_severity_level = 3
                session = ort.InferenceSession(
                    str(self.model_path), sess_options=opts, providers=["CPUExecutionProvider"]
                )
                self._phonemizer = Phonemizer(config.get("espeak", {}).get("voice", "bn"))
                self._config = config
                self._session = session
            assert self._phonemizer is not None
            return self._session, self._config, self._phonemizer

    def synth_sync(self, text: str, voice: str, speed: float) -> Audio:
        import numpy as np
        import soundfile as sf

        session, config, phonemize = self._load()
        clean = normalize_text(text)
        if not any(ch.isalnum() for ch in clean):  # only punctuation: the model would just make noise
            raise TTSError("Nothing to say.", "empty_text")
        clusters = {tuple(c) for c in config.get("vowel_clusters", [])}
        id_map: dict[str, list[int]] = config["phoneme_id_map"]
        inf = config.get("inference", {})
        speed = min(max(speed, 0.5), 2.0)
        with self._lock:  # espeak-ng is process-global; also keeps one synthesis at a time on the CPU
            ipa = phonemize(clean)
            ids = phonemes_to_ids(split_phonemes(ipa, clusters), id_map)
            feeds = {
                "input": np.array([ids], dtype=np.int64),
                "input_lengths": np.array([len(ids)], dtype=np.int64),
                "scales": np.array(
                    [
                        inf.get("noise_scale", 0.667),
                        inf.get("length_scale", 1.0) / speed,
                        inf.get("noise_w", 0.8),
                    ],
                    dtype=np.float32,
                ),
            }
            if config.get("num_speakers", 1) > 1:
                feeds["sid"] = np.array(
                    [SPEAKER_IDS.get(voice, config.get("default_speaker_id", 0))], dtype=np.int64
                )
            audio = session.run(None, feeds)[0].squeeze()
        audio = np.clip(audio, -1.0, 1.0).astype(np.float32)
        buf = io.BytesIO()
        sf.write(buf, audio, config["audio"]["sample_rate"], format="WAV", subtype="PCM_16")
        return Audio(buf.getvalue(), "audio/wav")

    async def synthesize(self, text: str, voice: str, language: str, speed: float) -> Audio:
        return await asyncio.to_thread(self.synth_sync, text, voice, speed)

    def warm_up(self) -> None:
        """Load the model and espeak-ng so the first Bangla sentence is not delayed."""
        if self.status()["ready"]:
            self.synth_sync("হ্যালো।", "bn_female_a", 1.0)
