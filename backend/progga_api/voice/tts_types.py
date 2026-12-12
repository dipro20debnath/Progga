"""Shared TTS types (kept apart from the engines to avoid import cycles)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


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
