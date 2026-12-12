from __future__ import annotations

import shutil
from typing import Any

from fastapi import APIRouter, Depends

from .. import __version__, hardware
from ..llm import registry
from ..state import AppState, get_state

router = APIRouter(prefix="/api", tags=["system"])


def _dir_size_gb(path) -> float:
    total = 0
    if path.exists():
        for p in path.rglob("*"):
            if p.is_file():
                total += p.stat().st_size
    return round(total / 1024**3, 2)


@router.get("/health")
async def health(state: AppState = Depends(get_state)) -> dict[str, Any]:
    llm = await state.llm.health()
    return {
        "ok": True,
        "version": __version__,
        "onboarded": state.profile() is not None,
        "llm": {"provider": state.llm.name, **llm},
    }


@router.get("/system/hardware")
async def system_hardware(state: AppState = Depends(get_state)) -> dict[str, Any]:
    hw = hardware.detect(state.settings.data_dir)
    rec, reason = registry.recommend(hw)
    return {"hardware": hw.to_dict(), "recommended_model": rec.id, "reason": reason}


@router.get("/system/diagnostics")
async def diagnostics(state: AppState = Depends(get_state)) -> dict[str, Any]:
    s = state.settings
    usage = shutil.disk_usage(s.data_dir)
    return {
        "version": __version__,
        "data_dir": str(s.data_dir),
        "portable_mode": s.portable,
        "schema_version": state.db.schema_version(),
        "storage": {
            "data_gb": _dir_size_gb(s.data_dir),
            "voice_models_gb": _dir_size_gb(s.models_dir),
            "drive_free_gb": round(usage.free / 1024**3, 1),
        },
        "llm": {"provider": state.llm.name, "url": s.ollama_url, **(await state.llm.health())},
        "tts": state.tts.catalog(),
        "stt": state.stt.status(),
        "network": "Local only: API bound to 127.0.0.1. No telemetry.",
    }
