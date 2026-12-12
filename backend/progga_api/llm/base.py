"""Provider-independent LLM interface.

Any runtime (Ollama, llama.cpp server, OpenAI-compatible local endpoint) implements :class:`LLMProvider`.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol


class LLMError(RuntimeError):
    """Raised for runtime failures; ``code`` is a stable machine-readable reason shown to the UI."""

    def __init__(self, message: str, code: str = "llm_error") -> None:
        super().__init__(message)
        self.code = code


@dataclass
class ChatMessage:
    role: Literal["system", "user", "assistant"]
    content: str

    def to_dict(self) -> dict[str, str]:
        return {"role": self.role, "content": self.content}


@dataclass
class InstalledModel:
    name: str
    size_bytes: int
    family: str | None = None
    parameter_size: str | None = None
    quantization: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class PullProgress:
    status: str
    completed: int | None = None
    total: int | None = None


class LLMProvider(Protocol):
    name: str

    async def health(self) -> dict[str, Any]:
        """Return ``{"ok": bool, "version": str | None, "error": str | None}``. Never raises."""
        ...

    async def list_models(self) -> list[InstalledModel]: ...

    def chat_stream(
        self,
        model: str,
        messages: list[ChatMessage],
        *,
        num_ctx: int = 4096,
        disable_thinking: bool = False,
    ) -> AsyncIterator[str]:
        """Yield text deltas. Cancellation = stop iterating / cancel the task."""
        ...

    async def warmup(
        self,
        model: str,
        messages: list[ChatMessage],
        *,
        num_ctx: int = 4096,
        disable_thinking: bool = False,
    ) -> None:
        """Load the model and pre-process ``messages`` so the next chat that starts with them is fast."""
        ...

    def pull(self, model: str) -> AsyncIterator[PullProgress]: ...

    async def delete(self, model: str) -> None: ...
