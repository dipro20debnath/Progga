import json

from fastapi.testclient import TestClient

from progga_api.llm.base import LLMError

from .conftest import PROFILE, FakeLLM


def events(resp) -> list[dict]:
    return [json.loads(line) for line in resp.text.splitlines() if line.strip()]


def test_health_before_onboarding(client: TestClient) -> None:
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["onboarded"] is False
    assert body["llm"]["ok"] is True


def test_profile_roundtrip(client: TestClient) -> None:
    assert client.get("/api/profile").json()["profile"] is None
    r = client.put("/api/profile", json=PROFILE)
    assert r.status_code == 200
    assert client.get("/api/profile").json()["profile"]["user_name"] == "Rafi"
    assert client.get("/api/health").json()["onboarded"] is True


def test_profile_validation(client: TestClient) -> None:
    r = client.put("/api/profile", json={**PROFILE, "user_name": "   "})
    assert r.status_code == 422
    r = client.put("/api/profile", json={**PROFILE, "affection": 9})
    assert r.status_code == 422


def test_chat_requires_onboarding(client: TestClient) -> None:
    r = client.post("/api/chat", json={"message": "hi"})
    assert r.status_code == 409


def test_chat_streams_and_persists(onboarded: TestClient, llm: FakeLLM) -> None:
    r = onboarded.post("/api/chat", json={"message": "hello"})
    assert r.status_code == 200
    ev = events(r)
    assert ev[0]["type"] == "start"
    assert "".join(e["text"] for e in ev if e["type"] == "delta") == "Hello there!"
    assert ev[-1]["type"] == "done"
    conv_id = ev[0]["conversation_id"]

    msgs = onboarded.get(f"/api/conversations/{conv_id}").json()["messages"]
    assert [(m["role"], m["content"]) for m in msgs] == [("user", "hello"), ("assistant", "Hello there!")]

    call = llm.calls[-1]
    assert call["model"] == "qwen3:1.7b"
    assert call["disable_thinking"] is True  # qwen3 is a thinking model; we turn it off for speed
    assert call["messages"][0].role == "system"
    assert "Rafi" in call["messages"][0].content


def test_chat_includes_history_and_memories(onboarded: TestClient, llm: FakeLLM) -> None:
    onboarded.post("/api/memories", json={"category": "preference", "content": "loves biryani"})
    first = events(onboarded.post("/api/chat", json={"message": "hi"}))
    cid = first[0]["conversation_id"]
    onboarded.post("/api/chat", json={"message": "what food do I like?", "conversation_id": cid})
    msgs = llm.calls[-1]["messages"]
    assert [m.role for m in msgs[1:]] == ["user", "assistant", "user"]
    # memories ride in the note after the newest message, history stays exactly as typed
    assert "loves biryani" in msgs[-1].content and msgs[-1].content.startswith("what food do I like?")
    # past turns are re-sent exactly as the model first saw them (note included) -> prompt cache stays valid
    assert msgs[1].content == llm.calls[0]["messages"][-1].content
    assert msgs[1].content.startswith("hi\n\n[Note:")
    # what the user sees in the chat history is still only what they typed
    hist = onboarded.get(f"/api/conversations/{cid}").json()["messages"]
    assert hist[0]["content"] == "hi"
    # the system prompt is byte-identical between turns (so Ollama can reuse its prompt cache)
    assert llm.calls[0]["messages"][0].content == msgs[0].content
    assert "biryani" not in msgs[0].content


def test_warmup_preprocesses_system_prompt(onboarded: TestClient, llm: FakeLLM) -> None:
    assert onboarded.post("/api/chat/warmup").json() == {"ok": True}
    w = llm.warmups[-1]
    assert w["model"] == "qwen3:1.7b"
    assert [m.role for m in w["messages"]] == ["system"]
    events(onboarded.post("/api/chat", json={"message": "hi"}))
    assert llm.calls[-1]["messages"][0].content == w["messages"][0].content


def test_warmup_reports_runtime_errors(onboarded: TestClient, llm: FakeLLM) -> None:
    llm.fail = LLMError("down", "runtime_unreachable")
    assert onboarded.post("/api/chat/warmup").json()["code"] == "runtime_unreachable"


def test_chat_runtime_error_is_reported(onboarded: TestClient, llm: FakeLLM) -> None:
    llm.fail = LLMError("Ollama is not running", "runtime_unreachable")
    ev = events(onboarded.post("/api/chat", json={"message": "hi"}))
    assert ev[-1] == {"type": "error", "code": "runtime_unreachable", "message": "Ollama is not running"}


def test_chat_unknown_conversation(onboarded: TestClient) -> None:
    r = onboarded.post("/api/chat", json={"message": "hi", "conversation_id": 999})
    assert r.status_code == 404


def test_conversation_rename_delete(onboarded: TestClient) -> None:
    cid = events(onboarded.post("/api/chat", json={"message": "hi"}))[0]["conversation_id"]
    assert onboarded.patch(f"/api/conversations/{cid}", json={"title": "New"}).status_code == 200
    assert onboarded.get("/api/conversations").json()["conversations"][0]["title"] == "New"
    assert onboarded.delete(f"/api/conversations/{cid}").status_code == 200
    assert onboarded.get(f"/api/conversations/{cid}").status_code == 404


def test_memory_crud_and_export(onboarded: TestClient) -> None:
    mid = onboarded.post("/api/memories", json={"category": "fact", "content": "exam Monday"}).json()["id"]
    assert (
        onboarded.put(
            f"/api/memories/{mid}", json={"category": "fact", "content": "exam Tuesday"}
        ).status_code
        == 200
    )
    assert onboarded.get("/api/memories").json()["memories"][0]["content"] == "exam Tuesday"
    export = onboarded.get("/api/data/export").json()
    assert export["memories"][0]["content"] == "exam Tuesday"
    assert export["profile"]["user_name"] == "Rafi"
    assert onboarded.delete(f"/api/memories/{mid}").status_code == 200
    assert onboarded.delete(f"/api/memories/{mid}").status_code == 404


def test_backup(onboarded: TestClient, tmp_settings) -> None:
    path = onboarded.post("/api/data/backup").json()["path"]
    assert path.startswith(str(tmp_settings.backups_dir))


def test_models_catalog(onboarded: TestClient) -> None:
    body = onboarded.get("/api/models").json()
    ids = [m["id"] for m in body["catalog"]]
    assert "qwen3:1.7b" in ids
    assert body["selected"] == "qwen3:1.7b"
    assert next(m for m in body["catalog"] if m["id"] == "qwen3:1.7b")["installed"] is True
    assert all(m["license"] for m in body["catalog"])


def test_pull_rejects_unreviewed_models(onboarded: TestClient) -> None:
    assert onboarded.post("/api/models/pull", json={"model": "random/evil"}).status_code == 400
    ev = events(onboarded.post("/api/models/pull", json={"model": "qwen3:1.7b"}))
    assert ev[-1]["type"] == "done"


def test_voice_catalog_and_tts_not_ready(onboarded: TestClient) -> None:
    cat = onboarded.get("/api/voice/catalog").json()
    engines = {e["id"]: e for e in cat["engines"]}
    assert {"piper", "kokoro", "edge", "browser"} <= set(engines)
    assert engines["piper"]["ready"] is False  # model not downloaded in tests
    assert engines["edge"]["ready"] is False  # online voices are off by default
    r = onboarded.post("/api/voice/tts", json={"text": "hi", "voice": "edge:bn-BD-NabanitaNeural"})
    assert r.status_code == 409
    r = onboarded.post("/api/voice/tts", json={"text": "hi", "voice": "kokoro:nope"})
    assert r.status_code == 409
    r = onboarded.post("/api/voice/tts", json={"text": "হাই", "voice": "piper:bn_female_a"})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "engine_not_ready"


def test_stt_requires_audio_content_type(onboarded: TestClient) -> None:
    r = onboarded.post("/api/voice/stt", content=b"abc", headers={"Content-Type": "text/plain"})
    assert r.status_code == 415


def test_avatar_upload_validation(onboarded: TestClient) -> None:
    r = onboarded.post(
        "/api/avatars/upload?filename=x.vrm",
        content=b"nope",
        headers={"Content-Type": "application/octet-stream"},
    )
    assert r.status_code == 400
    r = onboarded.post(
        "/api/avatars/upload?filename=../../evil.vrm",
        content=b"glTF" + b"\0" * 16,
        headers={"Content-Type": "application/octet-stream"},
    )
    assert r.status_code == 200
    name = r.json()["name"]
    assert "/" not in name and ".." not in name
    assert onboarded.get(f"/api/avatars/file/{name}").status_code == 200
    assert [a["name"] for a in onboarded.get("/api/avatars").json()["avatars"]] == [name]
