"""User-supplied VRM avatars. PROGGA bundles no 3D character; users import a VRM they have rights to use."""

from __future__ import annotations

import re
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse

from ..state import AppState, get_state

router = APIRouter(prefix="/api/avatars", tags=["avatar"])

MAX_VRM_BYTES = 80 * 1024 * 1024
_SAFE = re.compile(r"[^A-Za-z0-9_.-]+")


def _safe_name(name: str) -> str:
    name = _SAFE.sub("_", name).strip("._") or "avatar"
    if not name.lower().endswith(".vrm"):
        name += ".vrm"
    return name[:80]


@router.get("")
async def list_avatars(state: AppState = Depends(get_state)) -> dict[str, Any]:
    d = state.settings.avatars_dir
    items = [
        {"name": p.name, "size_mb": round(p.stat().st_size / 1024**2, 1)} for p in sorted(d.glob("*.vrm"))
    ]
    return {"avatars": items}


@router.post("/upload")
async def upload_avatar(request: Request, filename: str, state: AppState = Depends(get_state)) -> dict:
    if request.headers.get("content-type", "") != "application/octet-stream":
        raise HTTPException(415, "Send the .vrm file as application/octet-stream")
    data = await request.body()
    if len(data) > MAX_VRM_BYTES:
        raise HTTPException(413, "VRM file too large (max 80 MB)")
    if data[:4] != b"glTF":
        raise HTTPException(400, "Not a VRM/GLB file")
    name = _safe_name(filename)
    (state.settings.avatars_dir / name).write_bytes(data)
    return {"name": name}


@router.get("/file/{name}")
async def avatar_file(name: str, state: AppState = Depends(get_state)) -> FileResponse:
    safe = _safe_name(name)
    path = state.settings.avatars_dir / safe
    if safe != name or not path.is_file():
        raise HTTPException(404, "Avatar not found")
    return FileResponse(path, media_type="model/gltf-binary")


@router.delete("/file/{name}")
async def delete_avatar(name: str, state: AppState = Depends(get_state)) -> dict[str, Any]:
    safe = _safe_name(name)
    path = state.settings.avatars_dir / safe
    if safe != name or not path.is_file():
        raise HTTPException(404, "Avatar not found")
    path.unlink()
    return {"ok": True}
