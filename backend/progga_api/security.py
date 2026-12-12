"""Local-API protection.

The backend listens on 127.0.0.1 only, but any website open in the user's browser can still try to send
requests to localhost. Defences:

* **Host check** — rejects DNS-rebinding attacks (Host must be 127.0.0.1/localhost).
* **Origin check** — any request carrying an ``Origin`` header must come from an allowed origin
  (the app itself, or an explicitly configured dev server). Browsers always send Origin on cross-site
  fetch/XHR and on POST form submissions.
* **JSON-only mutations** — state-changing requests must be JSON (or raw audio for STT), which forces a CORS
  preflight that foreign origins fail.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse

ALLOWED_HOSTS = {"127.0.0.1", "localhost", "testserver"}
MUTATING = {"POST", "PUT", "PATCH", "DELETE"}
# None of these are CORS "simple" content types, so a foreign page cannot send them without a preflight.
ALLOWED_BODY_TYPES = ("application/json", "audio/", "application/octet-stream")


def make_guard(
    allowed_origins: list[str],
) -> Callable[[Request, Callable[[Request], Awaitable[Response]]], Awaitable[Response]]:
    origins = set(allowed_origins)

    async def guard(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        host = (request.headers.get("host") or "").rsplit(":", 1)[0].strip("[]")
        if host not in ALLOWED_HOSTS:
            return JSONResponse({"detail": "Host not allowed"}, status_code=403)

        origin = request.headers.get("origin")
        if origin and origin not in origins:
            return JSONResponse({"detail": "Origin not allowed"}, status_code=403)

        if request.method in MUTATING and request.url.path.startswith("/api/"):
            ctype = request.headers.get("content-type", "")
            has_body = request.headers.get("content-length", "0") not in ("", "0")
            if has_body and not ctype.startswith(ALLOWED_BODY_TYPES):
                return JSONResponse({"detail": "Unsupported content type"}, status_code=415)

        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("X-Frame-Options", "DENY")
        return response

    return guard
