"""Application state container, attached to ``app.state.progga`` and injected into routes."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Request

from .config import Settings
from .db import Database
from .llm.base import LLMProvider
from .schemas import Profile
from .voice.stt import WhisperSTT
from .voice.tts import TTSRouter


@dataclass
class AppState:
    settings: Settings
    db: Database
    llm: LLMProvider
    tts: TTSRouter
    stt: WhisperSTT

    def profile(self) -> Profile | None:
        raw = self.db.get_setting("profile")
        return Profile.model_validate(raw) if raw else None


def get_state(request: Request) -> AppState:
    return request.app.state.progga
