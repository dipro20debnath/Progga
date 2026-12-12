"""FastAPI application factory."""

from __future__ import annotations

import logging
import threading
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import __version__, hardware
from .config import Settings
from .db import Database
from .llm.base import LLMProvider
from .llm.ollama import OllamaProvider
from .routes import ALL as ROUTERS
from .security import make_guard
from .state import AppState
from .voice.stt import WhisperSTT
from .voice.tts import TTSRouter

log = logging.getLogger("progga")


def create_app(settings: Settings | None = None, llm: LLMProvider | None = None) -> FastAPI:
    settings = settings or Settings()
    settings.ensure_dirs()
    db = Database(settings.db_path)
    db.migrate()

    raw_profile = db.get_setting("profile") or {}
    tts = TTSRouter(settings.models_dir, online_allowed=bool(raw_profile.get("online_voice_allowed")))
    state = AppState(
        settings=settings,
        db=db,
        llm=llm or OllamaProvider(settings.ollama_url),
        tts=tts,
        stt=WhisperSTT(settings.models_dir),
    )

    app = FastAPI(
        title="PROGGA AI", version=__version__, docs_url="/api/docs", openapi_url="/api/openapi.json"
    )
    app.state.progga = state

    origins = settings.allowed_origins()
    app.middleware("http")(make_guard(origins))
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type"],
        expose_headers=["X-Progga-Voice", "X-Progga-Language"],
    )

    for r in ROUTERS:
        app.include_router(r)

    @app.exception_handler(ValueError)
    async def value_error(_, exc: ValueError) -> JSONResponse:  # pragma: no cover - safety net
        return JSONResponse({"detail": str(exc)}, status_code=400)

    # Probe CPU/GPU once in the background (result is cached) so the first onboarding screen is instant.
    threading.Thread(target=hardware.detect, args=(settings.data_dir,), daemon=True).start()

    _mount_frontend(app, settings.frontend_dist)
    return app


def _mount_frontend(app: FastAPI, dist: Path) -> None:
    """Serve the built React UI (single-page app) if it exists."""
    index = dist / "index.html"
    if not index.exists():

        @app.get("/")
        async def no_ui() -> JSONResponse:
            return JSONResponse(
                {
                    "detail": "UI not built. Run: cd frontend && npm install && npm run build",
                    "api": "/api/docs",
                }
            )

        return

    if (dist / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    async def spa(path: str) -> FileResponse:
        if path.startswith("api/"):
            return JSONResponse({"detail": "Not found"}, status_code=404)  # type: ignore[return-value]
        candidate = (dist / path).resolve()
        if path and candidate.is_file() and dist.resolve() in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(index)
