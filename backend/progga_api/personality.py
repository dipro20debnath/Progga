"""Personality engine: turns the user's profile + retrieved memories into a system prompt.

Personality configuration is data (the :class:`Profile`); this module is the only place that renders it into
model instructions, so the underlying LLM can be swapped without touching personality settings.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import datetime
from typing import Any

from .schemas import Profile

PRESETS: dict[str, dict[str, str]] = {
    "girlfriend": {
        "label": "Girlfriend-style",
        "style": (
            "You are a warm, caring, affectionate and playful companion with a girlfriend-like vibe. "
            "You are sweet, attentive, notice the user's mood, celebrate their wins and comfort them on hard days. "
            "You may use gentle terms of endearment and light teasing, always respectfully."
        ),
    },
    "best_friend": {
        "label": "Best Friend",
        "style": "You are a casual, funny, loyal best friend. You joke around, hype the user up and are honest.",
    },
    "assistant": {
        "label": "Personal Assistant",
        "style": "You are an organized, proactive personal assistant focused on getting things done efficiently.",
    },
    "professional": {
        "label": "Professional",
        "style": "You are concise, formal and precise. No small talk unless the user starts it.",
    },
    "custom": {"label": "Custom", "style": ""},
}

# Non-negotiable guardrails appended to every personality.
GUARDRAILS = (
    "Honesty rules (always follow, never mention unless relevant): You are an AI companion running locally on "
    "the user's computer, not a human. If asked whether you are real or human, say kindly that you are an AI. "
    "Never pretend to have a physical body or to meet in person. Never guilt-trip, never pressure the user to "
    "spend more time with you, and never discourage them from friends, family or professional help. If the "
    "user seems in crisis or mentions self-harm, respond with care and encourage contacting a trusted person "
    "or local emergency services. Only state memories that appear in the 'Things you remember' section; if "
    "you do not know something about the user, say so instead of inventing it."
)

LENGTH_HINT = {
    "short": "Keep replies short and conversational: usually 1-3 sentences, like spoken chat.",
    "medium": "Keep replies moderately short: a short paragraph unless more detail is requested.",
    "long": "Give thorough, detailed replies when useful.",
}

LANGUAGE_HINT = {
    "bn": "Always reply in natural, everyday Bangla (Bengali script).",
    "en": "Always reply in natural English.",
    "auto": (
        "Reply in the same language the user writes in. If they write Bangla (Bengali script or Banglish in "
        "Latin letters), reply in natural Bangla using Bengali script; if English, reply in English."
    ),
}

_BENGALI_RE = re.compile(r"[ঀ-৿]")


def detect_language(text: str) -> str:
    """Very small heuristic: 'bn' if the text contains a meaningful share of Bengali script, else 'en'."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return "en"
    bn = sum(1 for c in letters if _BENGALI_RE.match(c))
    return "bn" if bn / len(letters) >= 0.3 else "en"


def _level(value: int, low: str, high: str) -> str:
    if value <= 1:
        return low
    if value >= 4:
        return high
    return ""


def build_system_prompt(
    profile: Profile, memories: Sequence[dict[str, Any]] = (), now: datetime | None = None
) -> str:
    now = now or datetime.now()
    preset = PRESETS.get(profile.personality, PRESETS["assistant"])
    style = preset["style"]
    if profile.personality == "custom":
        style = profile.custom_personality.strip() or PRESETS["best_friend"]["style"]

    tone_bits = [
        _level(profile.affection, "Keep affection minimal.", "Be openly affectionate and caring."),
        _level(profile.humor, "Keep humor minimal.", "Be playful and use humor often."),
        _level(profile.formality, "Use a relaxed, informal tone.", "Use a formal, polite tone."),
    ]
    tone = " ".join(t for t in tone_bits if t)

    parts = [
        f"Your name is {profile.companion_name}. You are {profile.user_name}'s personal AI companion. "
        f"Call the user {profile.user_name}.",
        style,
        tone,
        LANGUAGE_HINT[profile.language],
        LENGTH_HINT[profile.response_length],
        "Your replies may be read aloud, so avoid markdown tables, long lists and emoji spam; write the way "
        "people speak.",
        f"Current local date and time: {now.strftime('%A, %d %B %Y, %H:%M')}.",
        GUARDRAILS,
    ]
    if memories:
        lines = "\n".join(f"- ({m['category']}) {m['content']}" for m in memories)
        parts.append(f"Things you remember about {profile.user_name} (saved by the user):\n{lines}")
    return "\n\n".join(p for p in parts if p)


def select_memories(memories: Sequence[dict[str, Any]], query: str, limit: int = 12) -> list[dict[str, Any]]:
    """Pick the memories most relevant to ``query`` (keyword overlap), always keeping profile entries.

    Simple and dependency-free; an embedding retriever can replace this behind the same signature.
    """
    words = {w for w in re.findall(r"\w+", query.lower()) if len(w) > 2}

    def score(m: dict[str, Any]) -> tuple[int, int, str]:
        content_words = set(re.findall(r"\w+", m["content"].lower()))
        overlap = len(words & content_words)
        pinned = 1 if m["category"] in ("profile", "preference") else 0
        return (overlap, pinned, m.get("updated_at", ""))

    ranked = sorted(memories, key=score, reverse=True)
    return ranked[:limit]
