"""Ollama runtime adapter (https://github.com/ollama/ollama, MIT).

Uses Ollama's native REST API on 127.0.0.1:11434. Model integrity is verified by Ollama itself: every layer is
content-addressed by SHA-256 and checked after download ("verifying sha256 digest" status).
"""

from __future__ import annotations

import json
import time
from collections.abc import AsyncIterator
from typing import Any

import httpx

from .base import ChatMessage, InstalledModel, LLMError, PullProgress
from .thinkfilter import ThinkFilter


class OllamaProvider:
    name = "ollama"

    def __init__(self, base_url: str, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self._transport = transport
        self._last_health: dict[str, Any] | None = None
        self._down_until = 0.0

    def _client(self, timeout: httpx.Timeout | float = 10.0) -> httpx.AsyncClient:
        return httpx.AsyncClient(base_url=self.base_url, timeout=timeout, transport=self._transport)

    async def health(self) -> dict[str, Any]:
        # A "down" result is cached briefly so several UI requests don't each wait for the connect timeout.
        now = time.monotonic()
        if self._down_until > now and self._last_health is not None:
            return self._last_health
        result = await self._probe()
        self._last_health = result
        self._down_until = now + 5 if not result["ok"] else 0
        return result

    async def _probe(self) -> dict[str, Any]:
        try:
            # Short timeout: a local runtime answers in milliseconds; don't make the UI wait when it's down.
            async with self._client(httpx.Timeout(1.5, connect=0.8)) as c:
                r = await c.get("/api/version")
                r.raise_for_status()
                return {"ok": True, "version": r.json().get("version"), "error": None}
        except (httpx.HTTPError, ValueError) as e:
            return {
                "ok": False,
                "version": None,
                "error": f"Ollama is not reachable at {self.base_url} ({str(e) or type(e).__name__})",
            }

    async def list_models(self) -> list[InstalledModel]:
        try:
            async with self._client() as c:
                r = await c.get("/api/tags")
                r.raise_for_status()
                data = r.json()
        except httpx.HTTPError as e:
            raise LLMError(f"Could not list Ollama models: {e}", "runtime_unreachable") from e
        out = []
        for m in data.get("models", []):
            details = m.get("details") or {}
            out.append(
                InstalledModel(
                    name=m.get("name") or m.get("model", "?"),
                    size_bytes=int(m.get("size") or 0),
                    family=details.get("family"),
                    parameter_size=details.get("parameter_size"),
                    quantization=details.get("quantization_level"),
                )
            )
        return out

    async def chat_stream(
        self,
        model: str,
        messages: list[ChatMessage],
        *,
        num_ctx: int = 4096,
        disable_thinking: bool = False,
    ) -> AsyncIterator[str]:
        payload: dict[str, Any] = {
            "model": model,
            "messages": [m.to_dict() for m in messages],
            "stream": True,
            "keep_alive": "30m",  # keep the model in RAM between turns -> fast replies
            "options": {"num_ctx": num_ctx},
        }
        if disable_thinking:
            payload["think"] = False
        # Generous read timeout: first token can be slow while the model loads from disk/USB.
        timeout = httpx.Timeout(connect=5.0, read=180.0, write=10.0, pool=5.0)
        think = ThinkFilter()
        try:
            async with self._client(timeout) as c, c.stream("POST", "/api/chat", json=payload) as r:
                if r.status_code == 404:
                    raise LLMError(f"Model '{model}' is not installed in Ollama.", "model_missing")
                if r.status_code >= 400:
                    body = (await r.aread()).decode(errors="replace")
                    raise LLMError(f"Ollama error {r.status_code}: {body[:300]}", "runtime_error")
                async for line in r.aiter_lines():
                    if not line.strip():
                        continue
                    try:
                        chunk = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if chunk.get("error"):
                        raise LLMError(str(chunk["error"]), "runtime_error")
                    delta = think.feed((chunk.get("message") or {}).get("content", ""))
                    if delta:
                        yield delta
                    if chunk.get("done"):
                        rest = think.flush()
                        if rest:
                            yield rest
                        break
        except httpx.ConnectError as e:
            raise LLMError(
                f"Ollama is not running at {self.base_url}. Start Ollama and try again.",
                "runtime_unreachable",
            ) from e
        except httpx.TimeoutException as e:
            raise LLMError("The model took too long to respond.", "timeout") from e

    async def warmup(
        self,
        model: str,
        messages: list[ChatMessage],
        *,
        num_ctx: int = 4096,
        disable_thinking: bool = False,
    ) -> None:
        """Load ``model`` and run ``messages`` through it, generating a single token.

        Ollama keeps the processed prompt in its cache, so a following chat request that starts with the same
        messages only has to process the new part. Options must match chat_stream's (a different num_ctx
        would reload the model).
        """
        payload: dict[str, Any] = {
            "model": model,
            "messages": [m.to_dict() for m in messages],
            "stream": False,
            "keep_alive": "30m",
            "options": {"num_ctx": num_ctx, "num_predict": 1},
        }
        if disable_thinking:
            payload["think"] = False
        timeout = httpx.Timeout(connect=5.0, read=180.0, write=10.0, pool=5.0)
        try:
            async with self._client(timeout) as c:
                r = await c.post("/api/chat", json=payload)
        except httpx.ConnectError as e:
            raise LLMError(f"Ollama is not running at {self.base_url}.", "runtime_unreachable") from e
        except httpx.TimeoutException as e:
            raise LLMError("Warm-up took too long.", "timeout") from e
        if r.status_code == 404:
            raise LLMError(f"Model '{model}' is not installed in Ollama.", "model_missing")
        if r.status_code >= 400:
            raise LLMError(f"Ollama error {r.status_code}: {r.text[:300]}", "runtime_error")

    async def pull(self, model: str) -> AsyncIterator[PullProgress]:
        timeout = httpx.Timeout(connect=5.0, read=600.0, write=10.0, pool=5.0)
        try:
            async with (
                self._client(timeout) as c,
                c.stream("POST", "/api/pull", json={"model": model, "stream": True}) as r,
            ):
                if r.status_code >= 400:
                    body = (await r.aread()).decode(errors="replace")
                    raise LLMError(f"Pull failed ({r.status_code}): {body[:300]}", "pull_failed")
                async for line in r.aiter_lines():
                    if not line.strip():
                        continue
                    chunk = json.loads(line)
                    if chunk.get("error"):
                        raise LLMError(str(chunk["error"]), "pull_failed")
                    yield PullProgress(
                        status=chunk.get("status", ""),
                        completed=chunk.get("completed"),
                        total=chunk.get("total"),
                    )
        except httpx.ConnectError as e:
            raise LLMError("Ollama is not running.", "runtime_unreachable") from e

    async def delete(self, model: str) -> None:
        async with self._client() as c:
            r = await c.request("DELETE", "/api/delete", json={"model": model})
            if r.status_code >= 400:
                raise LLMError(f"Delete failed: {r.text[:200]}", "delete_failed")
