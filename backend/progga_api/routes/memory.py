from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse

from ..schemas import MemoryIn
from ..state import AppState, get_state

router = APIRouter(prefix="/api", tags=["memory"])


@router.get("/memories")
async def list_memories(state: AppState = Depends(get_state)) -> dict[str, Any]:
    return {"memories": state.db.list_memories()}


@router.post("/memories")
async def add_memory(body: MemoryIn, state: AppState = Depends(get_state)) -> dict[str, Any]:
    mem_id = state.db.add_memory(body.category, body.content.strip(), source="user")
    return {"id": mem_id}


@router.put("/memories/{mem_id}")
async def update_memory(mem_id: int, body: MemoryIn, state: AppState = Depends(get_state)) -> dict:
    if not state.db.update_memory(mem_id, body.category, body.content.strip()):
        raise HTTPException(404, "Memory not found")
    return {"ok": True}


@router.delete("/memories/{mem_id}")
async def delete_memory(mem_id: int, state: AppState = Depends(get_state)) -> dict[str, Any]:
    if not state.db.delete_memory(mem_id):
        raise HTTPException(404, "Memory not found")
    return {"ok": True}


@router.post("/memories/delete-all")
async def delete_all(state: AppState = Depends(get_state)) -> dict[str, Any]:
    return {"deleted": state.db.delete_all_memories()}


@router.get("/data/export")
async def export_data(state: AppState = Depends(get_state)) -> JSONResponse:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return JSONResponse(
        state.db.export_all(),
        headers={"Content-Disposition": f'attachment; filename="progga-export-{stamp}.json"'},
    )


@router.post("/data/backup")
async def backup(state: AppState = Depends(get_state)) -> dict[str, Any]:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = state.db.backup_to(state.settings.backups_dir / f"progga-{stamp}.db")
    return {"path": str(dest)}
