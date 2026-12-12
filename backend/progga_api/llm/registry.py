"""Curated model registry + hardware-based recommendation.

Sizes are the Ollama default (Q4_K_M) download sizes, rounded up. Capabilities are only declared when the
upstream model card documents them; the router never assumes vision/tools/structured output otherwise.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass

from ..hardware import HardwareInfo


@dataclass(frozen=True)
class ModelSpec:
    id: str  # Ollama tag
    label: str
    profile: str  # ultralight | low | balanced | quality | coding
    download_gb: float
    min_ram_gb: float  # system RAM needed to run on CPU comfortably
    license: str
    license_url: str
    languages_note: str
    thinking: bool = False  # supports hybrid thinking; we disable it for fast chat
    tools: bool = False
    vision: bool = False
    default_ctx: int = 4096
    description: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


QWEN_LICENSE = "Apache-2.0"
QWEN3_NOTE = "Qwen3 is trained on 119 languages incl. Bengali; small sizes are weaker in Bangla."

REGISTRY: list[ModelSpec] = [
    ModelSpec(
        id="qwen3:1.7b",
        label="Qwen3 1.7B — Ultra light",
        profile="ultralight",
        download_gb=1.4,
        min_ram_gb=4,
        license=QWEN_LICENSE,
        license_url="https://huggingface.co/Qwen/Qwen3-1.7B/blob/main/LICENSE",
        languages_note=QWEN3_NOTE,
        thinking=True,
        tools=True,
        description="Fastest replies on old laptops. Simple chat only.",
    ),
    # NOTE: Ollama's plain "qwen3:4b" tag now points to Qwen3-4B-*Thinking*-2507, which always reasons first and
    # ignores think=false (tested 2026-12-12: 4-6k characters of reasoning per reply). The Instruct-2507
    # variant answers directly, which is what a fast voice companion needs.
    ModelSpec(
        id="qwen3:4b-instruct",
        label="Qwen3 4B Instruct — Fast",
        profile="low",
        download_gb=2.5,
        min_ram_gb=8,
        license=QWEN_LICENSE,
        license_url="https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507/blob/main/LICENSE",
        languages_note=QWEN3_NOTE,
        thinking=False,
        tools=True,
        description="Best speed/quality balance for CPU-only laptops. Answers directly (no hidden thinking).",
    ),
    ModelSpec(
        id="qwen3:8b",
        label="Qwen3 8B — Balanced",
        profile="balanced",
        download_gb=5.3,
        min_ram_gb=16,
        license=QWEN_LICENSE,
        license_url="https://huggingface.co/Qwen/Qwen3-8B/blob/main/LICENSE",
        languages_note=QWEN3_NOTE,
        thinking=True,
        tools=True,
        description="Noticeably smarter, better Bangla. Wants a GPU with 6+ GB VRAM for smooth speed.",
    ),
    ModelSpec(
        id="qwen3:14b",
        label="Qwen3 14B — Quality",
        profile="quality",
        download_gb=9.3,
        min_ram_gb=24,
        license=QWEN_LICENSE,
        license_url="https://huggingface.co/Qwen/Qwen3-14B/blob/main/LICENSE",
        languages_note=QWEN3_NOTE,
        thinking=True,
        tools=True,
        description="High quality. Needs a GPU with 10+ GB VRAM.",
    ),
    ModelSpec(
        id="qwen2.5-coder:7b",
        label="Qwen2.5 Coder 7B — Coding",
        profile="coding",
        download_gb=4.7,
        min_ram_gb=16,
        license=QWEN_LICENSE,
        license_url="https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct/blob/main/LICENSE",
        languages_note="Optimised for code; weaker as a chat companion.",
        tools=True,
        description="Optional coding helper profile.",
    ),
]

BY_ID = {m.id: m for m in REGISTRY}


def find(model_id: str) -> ModelSpec | None:
    if model_id in BY_ID:
        return BY_ID[model_id]
    # Strip an explicit quantisation suffix: "qwen3:1.7b-q4_K_M" -> "qwen3:1.7b",
    # "qwen3:4b-instruct-2507-q4_K_M" -> "qwen3:4b-instruct".
    base = re.sub(r"(-2507)?(-(q\d\w*|fp16|bf16))?$", "", model_id, flags=re.IGNORECASE)
    return BY_ID.get(base)


def recommend(hw: HardwareInfo) -> tuple[ModelSpec, str]:
    """Pick the chat model that will feel fast on this machine. Returns (spec, human reason)."""
    vram = hw.best_vram_gb
    ram = hw.ram_gb
    if vram >= 10 and ram >= 16:
        return BY_ID["qwen3:14b"], f"Dedicated GPU with {vram} GB VRAM can run the 14B model smoothly."
    if vram >= 6:
        return BY_ID["qwen3:8b"], f"Dedicated GPU with {vram} GB VRAM can run the 8B model smoothly."
    if ram >= 8:
        return (
            BY_ID["qwen3:4b-instruct"],
            f"No large dedicated GPU detected; with {ram} GB RAM the 4B model gives the smoothest CPU speed.",
        )
    return BY_ID["qwen3:1.7b"], f"Only {ram} GB RAM detected; the 1.7B model keeps replies fast."


def compatibility(spec: ModelSpec, hw: HardwareInfo) -> str:
    """'ok' | 'slow' | 'too_big' for display next to each model."""
    if spec.download_gb + 1 > hw.disk_free_gb:
        return "no_disk"
    if hw.ram_gb < spec.min_ram_gb * 0.75 and hw.best_vram_gb < spec.download_gb:
        return "too_big"
    if hw.best_vram_gb >= spec.download_gb + 1:
        return "ok"
    if hw.ram_gb >= spec.min_ram_gb and spec.download_gb <= 3:
        return "ok"
    return "slow"
