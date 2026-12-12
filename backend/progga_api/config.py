"""Runtime configuration and data-directory resolution.

Data directory precedence:
1. ``PROGGA_DATA_DIR`` environment variable.
2. Portable/USB mode: a ``progga-data`` folder next to the repository root (created by ``install --portable``).
3. OS default: ``%LOCALAPPDATA%/ProggaAI`` on Windows, ``$XDG_DATA_HOME/progga-ai`` elsewhere.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PORTABLE_DIR_NAME = "progga-data"
DEFAULT_PORT = 8765
DEFAULT_OLLAMA_URL = "http://127.0.0.1:11434"


def default_data_dir() -> Path:
    env = os.environ.get("PROGGA_DATA_DIR")
    if env:
        return Path(env).expanduser().resolve()
    portable = REPO_ROOT / PORTABLE_DIR_NAME
    if portable.is_dir():
        return portable
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        return base / "ProggaAI"
    base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "progga-ai"


@dataclass(frozen=True)
class Settings:
    data_dir: Path = field(default_factory=default_data_dir)
    host: str = "127.0.0.1"
    port: int = int(os.environ.get("PROGGA_PORT", DEFAULT_PORT))
    ollama_url: str = os.environ.get("PROGGA_OLLAMA_URL", DEFAULT_OLLAMA_URL)
    # Extra allowed browser origins (comma separated), e.g. the Vite dev server.
    extra_origins: tuple[str, ...] = tuple(
        o.strip() for o in os.environ.get("PROGGA_DEV_ORIGINS", "").split(",") if o.strip()
    )
    frontend_dist: Path = REPO_ROOT / "frontend" / "dist"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "progga.db"

    @property
    def models_dir(self) -> Path:
        return self.data_dir / "models"

    @property
    def avatars_dir(self) -> Path:
        return self.data_dir / "avatars"

    @property
    def backups_dir(self) -> Path:
        return self.data_dir / "backups"

    @property
    def portable(self) -> bool:
        return self.data_dir == (REPO_ROOT / PORTABLE_DIR_NAME)

    def allowed_origins(self) -> list[str]:
        own = [f"http://127.0.0.1:{self.port}", f"http://localhost:{self.port}"]
        return own + list(self.extra_origins)

    def ensure_dirs(self) -> None:
        for d in (self.data_dir, self.models_dir, self.avatars_dir, self.backups_dir):
            d.mkdir(parents=True, exist_ok=True)
