import hashlib
from pathlib import Path

import httpx
import pytest

from progga_api.hardware import GPUInfo, HardwareInfo
from progga_api.llm import registry
from progga_api.voice.download import (
    KOKORO_PINNED,
    PIPER_BN_PINNED,
    DownloadError,
    PinnedFile,
    download_kokoro,
)
from progga_api.voice.tts import KOKORO_FILES


def hw(ram: float, vram: float = 0, vendor: str = "nvidia", disk: float = 100) -> HardwareInfo:
    gpus = [GPUInfo("GPU", vram, vendor)] if vram else []
    return HardwareInfo("Windows", "11", "cpu", 6, 12, ram, ram / 2, disk, gpus)


@pytest.mark.parametrize(
    ("ram", "vram", "expected"),
    [(4, 0, "qwen3:1.7b"), (16, 0, "qwen3:4b-instruct"), (16, 8, "qwen3:8b"), (32, 12, "qwen3:14b")],
)
def test_recommend(ram, vram, expected) -> None:
    assert registry.recommend(hw(ram, vram))[0].id == expected


def test_integrated_gpu_does_not_count() -> None:
    h = hw(16, 2, vendor="amd-integrated")
    assert h.best_vram_gb == 0
    assert registry.recommend(h)[0].id == "qwen3:4b-instruct"


def test_compatibility_disk() -> None:
    assert registry.compatibility(registry.BY_ID["qwen3:14b"], hw(32, 12, disk=5)) == "no_disk"


def test_find_handles_quant_suffix() -> None:
    assert registry.find("qwen3:1.7b-q4_K_M").id == "qwen3:1.7b"
    assert registry.find("qwen3:4b-instruct-2507-q4_K_M").id == "qwen3:4b-instruct"
    # plain qwen3:4b is the thinking-only model: deliberately not in the registry
    assert registry.find("qwen3:4b") is None
    assert registry.BY_ID["qwen3:4b-instruct"].thinking is False
    assert registry.find("unknown:1b") is None


def _pinned(files: dict[str, bytes], wrong_hash: bool = False) -> list[PinnedFile]:
    return [
        PinnedFile(
            n,
            f"https://dl.test/{n}",
            "0" * 64 if wrong_hash else hashlib.sha256(b).hexdigest(),
            len(b),
            "test",
        )
        for n, b in files.items()
    ]


def _transport(files: dict[str, bytes]) -> httpx.MockTransport:
    return httpx.MockTransport(lambda req: httpx.Response(200, content=files[req.url.path.lstrip("/")]))


async def test_kokoro_download_verifies_pinned_sha256(tmp_path: Path) -> None:
    files = {n: n.encode() * 100 for n in KOKORO_FILES.values()}
    events = [e async for e in download_kokoro(tmp_path, _transport(files), _pinned(files))]
    assert events[-1]["status"] == "verified sha256"
    for n, b in files.items():
        assert (tmp_path / n).read_bytes() == b
    # second run: nothing re-downloaded
    again = [e async for e in download_kokoro(tmp_path, _transport(files), _pinned(files))]
    assert {e["status"] for e in again} == {"already verified"}


async def test_kokoro_download_rejects_bad_hash(tmp_path: Path) -> None:
    files = {n: b"data" for n in KOKORO_FILES.values()}
    with pytest.raises(DownloadError, match="Checksum mismatch"):
        [e async for e in download_kokoro(tmp_path, _transport(files), _pinned(files, wrong_hash=True))]
    assert not any(tmp_path.iterdir())


async def test_kokoro_download_rejects_oversized_file(tmp_path: Path) -> None:
    files = {"kokoro-v1.0-quantized.onnx": b"x" * 10}
    pinned = [
        PinnedFile(
            "kokoro-v1.0-quantized.onnx", "https://dl.test/kokoro-v1.0-quantized.onnx", "0" * 64, 5, "t"
        )
    ]
    with pytest.raises(DownloadError, match="larger than expected"):
        [e async for e in download_kokoro(tmp_path, _transport(files), pinned)]
    assert not any(tmp_path.iterdir())


def test_pinned_sources_are_pinned() -> None:
    for pf in [*KOKORO_PINNED, *PIPER_BN_PINNED]:
        assert len(pf.sha256) == 64
        assert "/resolve/main/" not in pf.url  # always a fixed commit
        assert pf.url.startswith("https://huggingface.co/")
