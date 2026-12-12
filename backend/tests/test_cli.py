from pathlib import Path

import pytest

from progga_api import cli
from progga_api.db import Database


def test_init_creates_profile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROGGA_DATA_DIR", str(tmp_path))
    assert cli.main(["init", "--name", "Mitu", "--companion", "Nila", "--model", "qwen3:4b"]) == 0
    profile = Database(tmp_path / "progga.db").get_setting("profile")
    assert profile["user_name"] == "Mitu"
    assert profile["companion_name"] == "Nila"
    assert profile["model"] == "qwen3:4b"

    # re-running updates only what is passed
    assert cli.main(["init", "--name", "Mitu Rahman"]) == 0
    profile = Database(tmp_path / "progga.db").get_setting("profile")
    assert profile["user_name"] == "Mitu Rahman" and profile["companion_name"] == "Nila"


def test_init_rejects_blank_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROGGA_DATA_DIR", str(tmp_path))
    with pytest.raises(Exception):  # noqa: B017 - pydantic ValidationError
        cli.main(["init", "--name", "   "])
