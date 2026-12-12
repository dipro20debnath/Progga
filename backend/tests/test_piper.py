"""Native Bangla voice (Piper/VITS run with onnxruntime): text prep, symbol ids, model inputs, routing."""

import io
import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest
import soundfile as sf

from progga_api.voice import piper
from progga_api.voice.piper import PiperEngine, normalize_text, phonemes_to_ids, split_phonemes
from progga_api.voice.tts import TTSError, TTSRouter

ID_MAP = {"_": [0], "^": [1], "$": [2], " ": [3], ".": [10], "a": [14], "k": [23], "ɪ": [74], "aɪ": [200]}


def test_normalize_text_maps_danda_and_spaces() -> None:
    assert normalize_text("  আমি   ভালো আছি।  তুমি?\n") == "আমি ভালো আছি. তুমি?"


def test_split_phonemes_merges_known_vowel_clusters() -> None:
    assert split_phonemes("kaɪ ka", {("a", "ɪ")}) == ["k", "aɪ", " ", "k", "a"]
    assert split_phonemes("kaɪ", set()) == ["k", "a", "ɪ"]


def test_split_phonemes_uses_nfd() -> None:
    # "ã" precomposed becomes "a" + combining tilde, as the voice was trained
    assert split_phonemes("ã", set()) == ["a", "̃"]


def test_phonemes_to_ids_interleaves_pad_and_drops_unknown() -> None:
    assert phonemes_to_ids(["k", "aɪ", "?", "."], ID_MAP) == [1, 0, 23, 0, 200, 0, 10, 0, 2]


class FakeSession:
    def __init__(self) -> None:
        self.feeds: dict[str, Any] = {}

    def run(self, _outputs: Any, feeds: dict[str, Any]) -> list[np.ndarray]:
        self.feeds = feeds
        return [np.full((1, 1, 2205), 2.0, dtype=np.float32)]  # out-of-range values must be clipped


def _engine_with_fake_model(tmp_path: Path) -> tuple[PiperEngine, FakeSession]:
    eng = PiperEngine(tmp_path)
    session = FakeSession()
    config = {
        "audio": {"sample_rate": 22050},
        "num_speakers": 16,
        "inference": {"noise_scale": 0.5, "length_scale": 1.0, "noise_w": 0.333},
        "vowel_clusters": [["a", "ɪ"]],
        "phoneme_id_map": ID_MAP,
    }
    eng._load = lambda: (session, config, lambda text: "kaɪ.")  # type: ignore[method-assign]
    return eng, session


def test_synthesis_feeds_model_and_returns_wav(tmp_path: Path) -> None:
    eng, session = _engine_with_fake_model(tmp_path)
    audio = eng.synth_sync("কাই।", "bn_female_b", speed=1.25)
    assert audio.media_type == "audio/wav"
    data, sr = sf.read(io.BytesIO(audio.data))
    assert sr == 22050 and len(data) == 2205
    assert np.max(np.abs(data)) <= 1.0
    assert session.feeds["input"].tolist() == [[1, 0, 23, 0, 200, 0, 10, 0, 2]]
    assert session.feeds["input_lengths"].tolist() == [9]
    assert session.feeds["sid"].tolist() == [piper.SPEAKER_IDS["bn_female_b"]]
    noise, length, noise_w = session.feeds["scales"].tolist()
    assert noise == pytest.approx(0.5) and noise_w == pytest.approx(0.333)
    assert length == pytest.approx(1.0 / 1.25)  # faster speech = shorter phonemes


def test_empty_text_is_rejected(tmp_path: Path) -> None:
    eng, _ = _engine_with_fake_model(tmp_path)
    with pytest.raises(TTSError) as e:
        eng.synth_sync(" । ", "bn_female_a", 1.0)
    assert e.value.code == "empty_text"


def test_not_ready_without_model_files(tmp_path: Path) -> None:
    eng = PiperEngine(tmp_path)
    st = eng.status()
    assert st["ready"] is False and "77 MB" in (st["reason"] or "")
    with pytest.raises(TTSError) as e:
        eng.synth_sync("হাই", "bn_female_a", 1.0)
    assert e.value.code == "engine_not_ready"


def test_router_prefers_native_bangla_voice_when_installed(tmp_path: Path) -> None:
    router = TTSRouter(tmp_path, online_allowed=False)
    assert router.best_voice("bn") != "piper:bn_female_a"  # not downloaded
    d = tmp_path / "piper"
    d.mkdir()
    (d / piper.PIPER_BN_FILES["model"]).write_bytes(b"x")
    (d / piper.PIPER_BN_FILES["config"]).write_text(json.dumps({}))
    assert router.best_voice("bn") == "piper:bn_female_a"
    assert router.best_voice("en") != "piper:bn_female_a"
    assert {v["id"] for e in router.catalog()["engines"] if e["id"] == "piper" for v in e["voices"]} == {
        "piper:bn_female_a",
        "piper:bn_female_b",
    }
