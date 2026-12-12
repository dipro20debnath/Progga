from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import StreamingResponse

from ..personality import detect_language
from ..schemas import TTSRequest
from ..state import AppState, get_state
from ..voice.download import DownloadError, download_kokoro, download_piper_bn
from ..voice.stt import STTError
from ..voice.tts import TTSError

router = APIRouter(prefix="/api/voice", tags=["voice"])

MAX_AUDIO_BYTES = 15 * 1024 * 1024  # ~ several minutes of opus


@router.get("/catalog")
async def catalog(state: AppState = Depends(get_state)) -> dict[str, Any]:
    return {
        **state.tts.catalog(),
        "best": {"en": state.tts.best_voice("en"), "bn": state.tts.best_voice("bn")},
        "stt": state.stt.status(),
    }


@router.post("/tts")
async def tts(body: TTSRequest, state: AppState = Depends(get_state)) -> Response:
    language = body.language or detect_language(body.text)
    profile = state.profile()
    voice = body.voice
    if not voice and profile:
        voice = profile.voice_bn if language == "bn" else profile.voice_en
    if not voice or voice == "auto":
        voice = state.tts.best_voice(language)
    if voice == "browser":
        raise HTTPException(
            409, {"code": "use_browser_voice", "message": "Selected voice is the browser voice"}
        )
    try:
        audio = await state.tts.synthesize(body.text, voice, language, body.speed)
    except TTSError as e:
        raise HTTPException(
            409 if e.code in ("engine_not_ready", "unknown_voice") else 502,
            {"code": e.code, "message": str(e)},
        ) from e
    return Response(
        audio.data,
        media_type=audio.media_type,
        headers={"X-Progga-Voice": voice, "X-Progga-Language": language},
    )


@router.post("/stt")
async def stt(request: Request, language: str | None = None, state: AppState = Depends(get_state)) -> dict:
    ctype = request.headers.get("content-type", "")
    if not ctype.startswith("audio/"):
        raise HTTPException(415, "Send raw audio with an audio/* content type")
    audio = await request.body()
    if len(audio) > MAX_AUDIO_BYTES:
        raise HTTPException(413, "Audio too long")
    try:
        return await state.stt.transcribe(audio, language)
    except STTError as e:
        raise HTTPException(409, {"code": e.code, "message": str(e)}) from e


@router.post("/install/stt")
async def install_stt(state: AppState = Depends(get_state)) -> dict[str, Any]:
    """Download the speech-recognition model (user-confirmed in the UI). Blocks until done."""
    st = state.stt.status()
    if not st["package"]:
        raise HTTPException(409, {"code": "engine_not_ready", "message": st["reason"]})
    try:
        await asyncio.to_thread(state.stt.download)
    except Exception as e:  # network / disk errors are reported, not hidden
        raise HTTPException(502, {"code": "download_failed", "message": str(e)}) from e
    return state.stt.status()


def _progress_stream(events: AsyncIterator[dict[str, Any]]) -> StreamingResponse:
    async def stream() -> AsyncIterator[bytes]:
        try:
            async for ev in events:
                yield (json.dumps({"type": "progress", **ev}) + "\n").encode()
            yield (json.dumps({"type": "done"}) + "\n").encode()
        except (DownloadError, Exception) as e:  # network errors surface to the UI, never silently
            yield (json.dumps({"type": "error", "message": str(e)}) + "\n").encode()

    return StreamingResponse(stream(), media_type="application/x-ndjson")


@router.post("/install/kokoro")
async def install_kokoro(state: AppState = Depends(get_state)) -> StreamingResponse:
    """Download + SHA-256-verify Kokoro voice files (~115 MB). Only call after the user confirmed."""
    return _progress_stream(download_kokoro(state.settings.models_dir / "kokoro"))


@router.post("/install/bangla")
async def install_bangla(state: AppState = Depends(get_state)) -> StreamingResponse:
    """Download + SHA-256-verify the native Bangla Piper voice (~77 MB). Only call after the user confirmed."""
    return _progress_stream(download_piper_bn(state.settings.models_dir / "piper"))
