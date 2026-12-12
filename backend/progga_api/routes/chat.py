"""Streaming chat. Response is NDJSON: one JSON event per line.

Events: ``start`` {conversation_id} · ``delta`` {text} · ``done`` {message_id, model} ·
``error`` {code, message}. If the client disconnects (user pressed Stop), generation is cancelled and the
partial reply is saved with a "[stopped]" marker so history stays honest.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from ..llm import registry
from ..llm.base import ChatMessage, LLMError
from ..personality import build_messages, build_system_prompt, select_memories
from ..schemas import ChatRequest, RenameIn
from ..state import AppState, get_state

router = APIRouter(prefix="/api", tags=["chat"])

HISTORY_LIMIT = 20


def _line(event: dict[str, Any]) -> bytes:
    return (json.dumps(event, ensure_ascii=False) + "\n").encode("utf-8")


@router.post("/chat")
async def chat(req: ChatRequest, state: AppState = Depends(get_state)) -> StreamingResponse:
    profile = state.profile()
    if profile is None:
        raise HTTPException(409, "Finish onboarding first")
    model = req.model or profile.model
    if not model:
        raise HTTPException(409, "No AI model selected. Choose one in Model Manager.")

    conv_id = req.conversation_id
    if conv_id is None:
        title = " ".join(req.message.split())[:48] or "New chat"
        conv_id = state.db.create_conversation(title)
    elif state.db.get_conversation(conv_id) is None:
        raise HTTPException(404, "Conversation not found")

    # Whole conversation: window_history counts from the start so it can drop old messages in stable blocks.
    history = state.db.get_messages(conv_id)
    # The note is re-sent with every later turn (to keep the prompt cache valid), so keep it compact.
    memories = select_memories(state.db.list_memories(), req.message, limit=6)
    messages = [
        ChatMessage(m["role"], m["content"]) for m in build_messages(profile, history, req.message, memories)
    ]
    state.db.add_message(conv_id, "user", req.message, prompt_content=messages[-1].content)

    spec = registry.find(model)
    disable_thinking = bool(spec and spec.thinking)
    num_ctx = spec.default_ctx if spec else 4096

    async def stream() -> AsyncIterator[bytes]:
        parts: list[str] = []
        finished = False
        yield _line({"type": "start", "conversation_id": conv_id, "model": model})
        try:
            async for delta in state.llm.chat_stream(
                model, messages, num_ctx=num_ctx, disable_thinking=disable_thinking
            ):
                parts.append(delta)
                yield _line({"type": "delta", "text": delta})
            text = "".join(parts).strip()
            msg_id = state.db.add_message(conv_id, "assistant", text, model) if text else None
            finished = True
            yield _line({"type": "done", "message_id": msg_id, "model": model})
        except LLMError as e:
            finished = True
            yield _line({"type": "error", "code": e.code, "message": str(e)})
        finally:
            if not finished and parts:  # cancelled mid-stream
                state.db.add_message(conv_id, "assistant", "".join(parts).strip() + " [stopped]", model)

    return StreamingResponse(stream(), media_type="application/x-ndjson")


@router.post("/chat/warmup")
async def warmup(state: AppState = Depends(get_state)) -> dict[str, Any]:
    """Load the model and pre-process the (stable) system prompt so the first reply starts sooner.

    Called by the UI when the chat opens. Harmless if repeated: Ollama reuses its cache and returns quickly.
    """
    profile = state.profile()
    if profile is None or not profile.model:
        return {"ok": False, "reason": "no profile or model"}
    spec = registry.find(profile.model)
    try:
        await state.llm.warmup(
            profile.model,
            [ChatMessage("system", build_system_prompt(profile))],
            num_ctx=spec.default_ctx if spec else 4096,
            disable_thinking=bool(spec and spec.thinking),
        )
    except LLMError as e:
        return {"ok": False, "reason": str(e), "code": e.code}
    return {"ok": True}


@router.get("/conversations")
async def list_conversations(state: AppState = Depends(get_state)) -> dict[str, Any]:
    return {"conversations": state.db.list_conversations()}


@router.get("/conversations/{conv_id}")
async def get_conversation(conv_id: int, state: AppState = Depends(get_state)) -> dict[str, Any]:
    conv = state.db.get_conversation(conv_id)
    if conv is None:
        raise HTTPException(404, "Conversation not found")
    return {"conversation": conv, "messages": state.db.get_messages(conv_id)}


@router.patch("/conversations/{conv_id}")
async def rename_conversation(conv_id: int, body: RenameIn, state: AppState = Depends(get_state)) -> dict:
    if state.db.get_conversation(conv_id) is None:
        raise HTTPException(404, "Conversation not found")
    state.db.rename_conversation(conv_id, body.title)
    return {"ok": True}


@router.delete("/conversations/{conv_id}")
async def delete_conversation(conv_id: int, state: AppState = Depends(get_state)) -> dict[str, Any]:
    if not state.db.delete_conversation(conv_id):
        raise HTTPException(404, "Conversation not found")
    return {"ok": True}
