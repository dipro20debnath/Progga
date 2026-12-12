from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from progga_api.config import Settings
from progga_api.llm.base import ChatMessage, InstalledModel, LLMError, PullProgress
from progga_api.main import create_app


class FakeLLM:
    """Test double for the provider interface. Records calls; replies with a scripted stream."""

    name = "fake"

    def __init__(self) -> None:
        self.reply = ["Hello ", "there!"]
        self.fail: LLMError | None = None
        self.calls: list[dict[str, Any]] = []
        self.warmups: list[dict[str, Any]] = []
        self.up = True

    async def health(self) -> dict[str, Any]:
        return {"ok": self.up, "version": "test", "error": None if self.up else "down"}

    async def list_models(self) -> list[InstalledModel]:
        return [InstalledModel(name="qwen3:1.7b", size_bytes=2_600_000_000)]

    async def chat_stream(
        self, model: str, messages: list[ChatMessage], *, num_ctx: int = 4096, disable_thinking: bool = False
    ) -> AsyncIterator[str]:
        self.calls.append(
            {"model": model, "messages": messages, "num_ctx": num_ctx, "disable_thinking": disable_thinking}
        )
        if self.fail:
            raise self.fail
        for part in self.reply:
            yield part

    async def warmup(
        self, model: str, messages: list[ChatMessage], *, num_ctx: int = 4096, disable_thinking: bool = False
    ) -> None:
        self.warmups.append({"model": model, "messages": messages, "num_ctx": num_ctx})
        if self.fail:
            raise self.fail

    async def pull(self, model: str) -> AsyncIterator[PullProgress]:
        yield PullProgress("pulling", 50, 100)
        yield PullProgress("success", 100, 100)

    async def delete(self, model: str) -> None:
        return None


@pytest.fixture
def tmp_settings(tmp_path: Path) -> Settings:
    return Settings(data_dir=tmp_path / "data", frontend_dist=tmp_path / "no-ui")


@pytest.fixture
def llm() -> FakeLLM:
    return FakeLLM()


@pytest.fixture
def client(tmp_settings: Settings, llm: FakeLLM) -> TestClient:
    app = create_app(tmp_settings, llm=llm)
    return TestClient(app, base_url="http://127.0.0.1:8765")


PROFILE = {
    "user_name": "Rafi",
    "companion_name": "Progga",
    "personality": "girlfriend",
    "language": "auto",
    "model": "qwen3:1.7b",
}


@pytest.fixture
def onboarded(client: TestClient) -> TestClient:
    r = client.put("/api/profile", json=PROFILE)
    assert r.status_code == 200
    return client
