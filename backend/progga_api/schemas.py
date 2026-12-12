"""Pydantic request/response models shared by the API routes."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

PersonalityId = Literal["girlfriend", "best_friend", "assistant", "professional", "custom"]
LanguageMode = Literal["bn", "en", "auto"]
ResponseLength = Literal["short", "medium", "long"]


class Profile(BaseModel):
    """Everything the user configured in onboarding. Stored as JSON under settings key ``profile``."""

    user_name: str = Field(min_length=1, max_length=60)
    companion_name: str = Field(default="Progga", min_length=1, max_length=40)
    personality: PersonalityId = "girlfriend"
    custom_personality: str = Field(default="", max_length=2000)
    language: LanguageMode = "auto"
    response_length: ResponseLength = "short"
    affection: int = Field(default=3, ge=0, le=5)
    humor: int = Field(default=3, ge=0, le=5)
    formality: int = Field(default=1, ge=0, le=5)
    model: str | None = Field(default=None, max_length=120)
    voice_enabled: bool = True
    # "auto" = best ready voice for the language; "browser" = Web Speech API; else "<engine>:<voice>"
    voice_en: str = Field(default="auto", max_length=80)
    voice_bn: str = Field(default="auto", max_length=80)
    online_voice_allowed: bool = False
    avatar: str | None = Field(default=None, max_length=200)

    @field_validator("user_name", "companion_name")
    @classmethod
    def strip_names(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("must not be blank")
        return v


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    conversation_id: int | None = None
    model: str | None = Field(default=None, max_length=120)


class MemoryIn(BaseModel):
    category: Literal["profile", "preference", "fact", "project", "routine", "other"] = "fact"
    content: str = Field(min_length=1, max_length=1000)


class RenameIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)


class PullRequest(BaseModel):
    model: str = Field(min_length=1, max_length=120)


class TTSRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1200)
    voice: str | None = Field(default=None, max_length=80)
    language: Literal["bn", "en"] | None = None
    speed: float = Field(default=1.0, ge=0.5, le=2.0)
