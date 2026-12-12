"""Verified downloads of the offline voice model files (Kokoro, Piper Bangla).

Files come from Hugging Face at **pinned commits**, and each file's SHA-256 is **pinned in this module** (values
taken from Hugging Face's published Git-LFS metadata). Bytes are hashed while streaming into a ``.part`` file and
only moved into place when the hash matches; any mismatch deletes the file and aborts.

(The kokoro-onnx GitHub release does not publish asset digests, so it is not used as a source.)
"""

from __future__ import annotations

import hashlib
from collections.abc import AsyncIterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from .piper import PIPER_BN_FILES
from .tts import KOKORO_FILES


class DownloadError(RuntimeError):
    pass


@dataclass(frozen=True)
class PinnedFile:
    filename: str  # local name
    url: str
    sha256: str
    size: int
    license: str


_ONNX_COMMUNITY = "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/1939ad2a8e416c0acfeecc08a694d14ef25f2231"
_FASTRTC = "https://huggingface.co/fastrtc/kokoro-onnx/resolve/8d07950c9b6c87ce6809e9bba7bd494336217c2a"

KOKORO_PINNED: list[PinnedFile] = [
    PinnedFile(
        KOKORO_FILES["model"],
        f"{_ONNX_COMMUNITY}/onnx/model_quantized.onnx",
        "fbae9257e1e05ffc727e951ef9b9c98418e6d79f1c9b6b13bd59f5c9028a1478",
        92361116,
        "Apache-2.0",
    ),
    PinnedFile(
        KOKORO_FILES["voices"],
        f"{_FASTRTC}/voices-v1.0.bin",
        "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
        28214398,
        "MIT (voice data from hexgrad/Kokoro-82M, Apache-2.0)",
    ),
]


# rhasspy/piper-voices (MIT). Voice trained on OpenSLR 37 (CC BY-SA 4.0) + CMU Indic (CMU licence).
_PIPER_VOICES = "https://huggingface.co/rhasspy/piper-voices/resolve/5e5cbfd83ff2692b1220d72e3effc4a4a62c6dd7"

PIPER_BN_PINNED: list[PinnedFile] = [
    PinnedFile(
        PIPER_BN_FILES["model"],
        f"{_PIPER_VOICES}/bn/bn_BD/google/medium/bn_BD-google-medium.onnx",
        "825dd8c2315957e0287a14b9744eca1852a688bc369ae33cf8d005b28d9e4ab1",
        76782515,
        "MIT (rhasspy/piper-voices); data OpenSLR 37 CC BY-SA 4.0 + CMU Indic",
    ),
    PinnedFile(
        PIPER_BN_FILES["config"],
        f"{_PIPER_VOICES}/bn/bn_BD/google/medium/bn_BD-google-medium.onnx.json",
        "d33f871f293f8351498884ee61b23eba39daf92e760e997d7532d819258788fb",
        6556,
        "MIT (rhasspy/piper-voices)",
    ),
]


def download_kokoro(
    dest_dir: Path,
    transport: httpx.AsyncBaseTransport | None = None,
    files: list[PinnedFile] | None = None,
) -> AsyncIterator[dict[str, Any]]:
    return download_pinned(dest_dir, files or KOKORO_PINNED, transport)


def download_piper_bn(
    dest_dir: Path, transport: httpx.AsyncBaseTransport | None = None
) -> AsyncIterator[dict[str, Any]]:
    return download_pinned(dest_dir, PIPER_BN_PINNED, transport)


async def download_pinned(
    dest_dir: Path,
    files: list[PinnedFile],
    transport: httpx.AsyncBaseTransport | None = None,
) -> AsyncIterator[dict[str, Any]]:
    """Yield progress events {file, completed, total, status}. Raises DownloadError on failure."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    timeout = httpx.Timeout(connect=10.0, read=120.0, write=10.0, pool=10.0)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, transport=transport) as client:
        for pf in files:
            target = dest_dir / pf.filename
            if target.exists() and _sha256(target) == pf.sha256:
                yield {
                    "file": pf.filename,
                    "completed": pf.size,
                    "total": pf.size,
                    "status": "already verified",
                }
                continue

            part = target.with_suffix(target.suffix + ".part")
            h = hashlib.sha256()
            done = 0
            try:
                async with client.stream("GET", pf.url) as r:
                    r.raise_for_status()
                    with part.open("wb") as f:
                        async for chunk in r.aiter_bytes(1 << 16):
                            f.write(chunk)
                            h.update(chunk)
                            done += len(chunk)
                            if done > pf.size:
                                raise DownloadError(f"{pf.filename} is larger than expected; aborted")
                            yield {
                                "file": pf.filename,
                                "completed": done,
                                "total": pf.size,
                                "status": "downloading",
                            }
            except httpx.HTTPError as e:
                part.unlink(missing_ok=True)
                raise DownloadError(f"Download of {pf.filename} failed: {e}") from e
            except DownloadError:
                part.unlink(missing_ok=True)
                raise
            if h.hexdigest() != pf.sha256:
                part.unlink(missing_ok=True)
                raise DownloadError(f"Checksum mismatch for {pf.filename}; file deleted")
            part.replace(target)
            yield {"file": pf.filename, "completed": done, "total": pf.size, "status": "verified sha256"}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()
