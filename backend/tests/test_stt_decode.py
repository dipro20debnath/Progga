import io

import pytest

np = pytest.importorskip("numpy")
av = pytest.importorskip("av")
sf = pytest.importorskip("soundfile")

from progga_api.voice.stt import SAMPLE_RATE, STTError, decode_audio  # noqa: E402


def _tone(seconds: float = 1.0, rate: int = 24000) -> "np.ndarray":
    t = np.arange(int(seconds * rate)) / rate
    return (0.3 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)


def test_decodes_wav_to_16k_mono() -> None:
    buf = io.BytesIO()
    sf.write(buf, _tone(), 24000, format="WAV", subtype="PCM_16")
    out = decode_audio(buf.getvalue())
    assert out.dtype == np.float32
    assert abs(len(out) - SAMPLE_RATE) < 400  # ~1 s at 16 kHz
    assert 0.2 < float(np.abs(out).max()) < 0.4


def test_decodes_browser_webm_opus() -> None:
    buf = io.BytesIO()
    with av.open(buf, mode="w", format="webm") as c:
        st = c.add_stream("libopus", rate=48000)
        st.layout = "mono"
        samples = (_tone(1.0, 48000) * 32767).astype(np.int16).reshape(1, -1)
        frame = av.AudioFrame.from_ndarray(samples, format="s16", layout="mono")
        frame.sample_rate = 48000
        for p in st.encode(frame):
            c.mux(p)
        for p in st.encode(None):
            c.mux(p)
    out = decode_audio(buf.getvalue())
    assert abs(len(out) - SAMPLE_RATE) < 1600


def test_devanagari_bangla_is_converted_to_bengali_script() -> None:
    from progga_api.voice.stt import fix_bangla_script

    assert fix_bangla_script("तोमार दीन") == "তোমার দীন"
    assert fix_bangla_script("ভালো আছি। OK") == "ভালো আছি। OK"  # Bengali, danda and Latin untouched


def test_garbage_is_a_clear_error() -> None:
    with pytest.raises(STTError):
        decode_audio(b"definitely not audio")
