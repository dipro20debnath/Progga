from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from .. import hardware
from ..llm import registry
from ..llm.base import LLMError
from ..schemas import PullRequest
from ..state import AppState, get_state

router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("")
async def list_models(state: AppState = Depends(get_state)) -> dict[str, Any]:
    hw = hardware.detect(state.settings.data_dir)
    rec, reason = registry.recommend(hw)
    health = await state.llm.health()
    installed: list[dict[str, Any]] = []
    if health["ok"]:
        try:
            installed = [m.__dict__ for m in await state.llm.list_models()]
        except LLMError:
            installed = []
    installed_names = {m["name"] for m in installed}
    catalog = [
        {
            **spec.to_dict(),
            "installed": spec.id in installed_names,
            "compatibility": registry.compatibility(spec, hw),
            "recommended": spec.id == rec.id,
        }
        for spec in registry.REGISTRY
    ]
    profile = state.profile()
    return {
        "runtime": {"provider": state.llm.name, **health},
        "catalog": catalog,
        "installed": installed,
        "recommended": rec.id,
        "reason": reason,
        "selected": profile.model if profile else None,
    }


@router.post("/pull")
async def pull_model(body: PullRequest, state: AppState = Depends(get_state)) -> StreamingResponse:
    """Real download through Ollama; progress streamed as NDJSON. Only call after the user confirmed."""
    if registry.find(body.model) is None:
        raise HTTPException(400, "Only models from the reviewed registry can be downloaded from the app.")

    async def stream() -> AsyncIterator[bytes]:
        try:
            async for p in state.llm.pull(body.model):
                yield (json.dumps({"type": "progress", **p.__dict__}) + "\n").encode()
            yield (json.dumps({"type": "done"}) + "\n").encode()
        except LLMError as e:
            yield (json.dumps({"type": "error", "code": e.code, "message": str(e)}) + "\n").encode()

    return StreamingResponse(stream(), media_type="application/x-ndjson")


@router.post("/delete")
async def delete_model(body: PullRequest, state: AppState = Depends(get_state)) -> dict[str, Any]:
    try:
        await state.llm.delete(body.model)
    except LLMError as e:
        raise HTTPException(502, str(e)) from e
    return {"ok": True}
