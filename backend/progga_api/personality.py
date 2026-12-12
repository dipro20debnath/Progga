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
    "or local emergency services. What you know about the user comes only from this conversation and from the "
    "saved memories in the app's notes; if you do not know something about the user, say so instead of "
    "inventing it."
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


def build_system_prompt(profile: Profile) -> str:
    """The *stable* part of the prompt: it only changes when the user edits their profile.

    Keeping it byte-identical between turns lets Ollama reuse the already-processed prompt (KV cache). Anything
    that changes per turn (clock, relevant memories) goes into :func:`turn_note` at the end instead; putting it
    here made a CPU re-read the whole conversation on every message (5-11 s before the first word).
    """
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
        "The user's newest message may end with a [Note: …] block added by the app (not typed by the user) "
        "with the current time and, when there are any, memories the user saved. Use it silently; never quote "
        "or mention the note. Everything said earlier in this conversation is also known to you.",
        GUARDRAILS,
    ]
    return "\n\n".join(p for p in parts if p)


def turn_note(
    profile: Profile,
    memories: Sequence[dict[str, Any]] = (),
    now: datetime | None = None,
    message: str = "",
) -> str:
    """Per-turn context, appended after the newest user message (see :func:`build_system_prompt`)."""
    now = now or datetime.now()
    lines = [f"Local time: {now.strftime('%A, %d %B %Y, %H:%M')}."]
    if profile.language == "auto" and message:
        # Without this the model tends to stay in the previous message's language.
        if detect_language(message) == "bn":
            lines.append("This message is in Bengali script: reply in Bangla.")
        else:
            lines.append(
                "This message is in Latin letters: reply in English, unless it is Banglish (Bangla written in "
                "Latin letters), then reply in Bangla."
            )
    if memories:
        lines.append(f"Saved memories about {profile.user_name}:")
        lines += [f"- ({m['category']}) {m['content']}" for m in memories]
    # No "nothing saved" line: in testing it made the model deny things said earlier in the chat.
    return "[Note:\n" + "\n".join(lines) + "\n]"


def window_history(
    history: Sequence[dict[str, Any]], limit: int = 20, step: int = 10
) -> list[dict[str, Any]]:
    """Keep at most ``limit`` recent messages, but drop old ones ``step`` at a time.

    Dropping one message per turn would change the start of the prompt every turn and defeat Ollama's prompt
    cache; dropping in blocks keeps the prefix identical for ``step`` messages in a row.
    """
    n = len(history)
    if n <= limit:
        return list(history)
    start = ((n - limit - 1) // step + 1) * step
    return list(history[start:])


def build_messages(
    profile: Profile,
    history: Sequence[dict[str, Any]],
    message: str,
    memories: Sequence[dict[str, Any]] = (),
    now: datetime | None = None,
) -> list[dict[str, str]]:
    """Full prompt for one turn: stable system prompt, windowed history, newest message + note.

    Past messages are re-sent exactly as the model saw them (``prompt_content``, i.e. with their notes), so
    everything before the newest message is already in Ollama's cache.
    """
    msgs = [{"role": "system", "content": build_system_prompt(profile)}]
    msgs += [
        {"role": m["role"], "content": m.get("prompt_content") or m["content"]}
        for m in window_history(history)
        if m["role"] in ("user", "assistant")
    ]
    msgs.append({"role": "user", "content": f"{message}\n\n{turn_note(profile, memories, now, message)}"})
    return msgs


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
