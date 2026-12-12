from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from ..personality import PRESETS
from ..schemas import Profile
from ..state import AppState, get_state

router = APIRouter(prefix="/api/profile", tags=["profile"])


@router.get("")
async def get_profile(state: AppState = Depends(get_state)) -> dict[str, Any]:
    p = state.profile()
    return {"profile": p.model_dump() if p else None}


@router.put("")
async def put_profile(profile: Profile, state: AppState = Depends(get_state)) -> dict[str, Any]:
    state.db.set_setting("profile", profile.model_dump())
    state.tts.set_online_allowed(profile.online_voice_allowed)
    return {"profile": profile.model_dump()}


@router.delete("")
async def reset_profile(state: AppState = Depends(get_state)) -> dict[str, Any]:
    if state.profile() is None:
        raise HTTPException(404, "No profile")
    state.db.set_setting("profile", None)
    return {"ok": True}


@router.get("/personalities")
async def personalities() -> dict[str, Any]:
    return {
        "personalities": [
            {"id": k, "label": v["label"], "description": v["style"]} for k, v in PRESETS.items()
        ]
    }
