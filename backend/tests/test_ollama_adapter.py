"""OllamaProvider against a scripted HTTP transport (no real Ollama needed)."""

import json

import httpx
import pytest

from progga_api.llm.base import ChatMessage, LLMError
from progga_api.llm.ollama import OllamaProvider


def ndjson(*objs) -> bytes:
    return b"".join((json.dumps(o) + "\n").encode() for o in objs)


def make(handler) -> OllamaProvider:
    return OllamaProvider("http://ollama.test", transport=httpx.MockTransport(handler))


async def test_health_ok_and_down() -> None:
    p = make(lambda req: httpx.Response(200, json={"version": "0.12.0"}))
    assert (await p.health()) == {"ok": True, "version": "0.12.0", "error": None}

    def boom(req):
        raise httpx.ConnectError("refused", request=req)

    h = await make(boom).health()
    assert h["ok"] is False and "not reachable" in h["error"]


async def test_chat_stream_sends_think_false_and_yields_deltas() -> None:
    seen = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen.update(json.loads(req.content))
        body = ndjson(
            {"message": {"role": "assistant", "content": "Hi"}, "done": False},
            {"message": {"role": "assistant", "content": " you"}, "done": False},
            {"message": {"role": "assistant", "content": ""}, "done": True},
        )
        return httpx.Response(200, content=body)

    out = [
        d
        async for d in make(handler).chat_stream(
            "qwen3:4b", [ChatMessage("user", "hey")], disable_thinking=True
        )
    ]
    assert out == ["Hi", " you"]
    assert seen["think"] is False
    assert seen["stream"] is True
    assert seen["keep_alive"] == "30m"


async def test_chat_stream_model_missing() -> None:
    p = make(lambda req: httpx.Response(404, json={"error": "model not found"}))
    with pytest.raises(LLMError) as e:
        [d async for d in p.chat_stream("nope", [ChatMessage("user", "x")])]
    assert e.value.code == "model_missing"


async def test_chat_stream_error_chunk() -> None:
    p = make(lambda req: httpx.Response(200, content=ndjson({"error": "out of memory"})))
    with pytest.raises(LLMError, match="out of memory"):
        [d async for d in p.chat_stream("m", [ChatMessage("user", "x")])]


async def test_pull_progress() -> None:
    body = ndjson({"status": "pulling abc", "total": 10, "completed": 5}, {"status": "success"})
    p = make(lambda req: httpx.Response(200, content=body))
    events = [e async for e in p.pull("qwen3:4b")]
    assert events[0].completed == 5 and events[-1].status == "success"


async def test_list_models() -> None:
    p = make(
        lambda req: httpx.Response(
            200,
            json={
                "models": [
                    {
                        "name": "qwen3:4b",
                        "size": 123,
                        "details": {"family": "qwen3", "parameter_size": "4.0B"},
                    }
                ]
            },
        )
    )
    models = await p.list_models()
    assert models[0].name == "qwen3:4b" and models[0].parameter_size == "4.0B"
