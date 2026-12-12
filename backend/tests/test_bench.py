from pathlib import Path

from progga_api.voice import bench
from progga_api.voice.tts import TTSRouter


async def test_bench_skips_engines_that_are_not_ready(tmp_path: Path) -> None:
    router = TTSRouter(tmp_path, online_allowed=False)
    assert await bench.run(router, runs=1) == []


def test_format_table_and_rtf() -> None:
    rows = [bench.Result("kokoro:af_heart", "en-1", 0.5, 2.0), bench.Result("x:y", "bn-1", 0, None, "boom")]
    assert rows[0].rtf == 0.25
    table = bench.format_table(rows)
    assert "| kokoro:af_heart | en-1 | 0.50 | 2.00 | 0.25 |" in table
    assert "error: boom" in table
