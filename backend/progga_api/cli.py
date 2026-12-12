"""``progga`` command-line entry point.

progga start [--no-browser]   start the local server and open the app window
progga doctor                 check runtime, models, voice and data folder
progga voice install          download + verify the offline voices: Kokoro (~115 MB) and Bangla (~77 MB)
progga voice install --only kokoro|bangla
progga stt install            download the speech-recognition model
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import webbrowser

import httpx

from . import __version__, hardware
from .config import Settings
from .llm import registry
from .llm.ollama import OllamaProvider


def _open_app_window(url: str) -> None:
    """Open the UI as a chromeless app window (Edge/Chrome --app) so it feels like a desktop app."""
    candidates = []
    if sys.platform == "win32":
        candidates = [
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        ]
    else:
        candidates = [
            shutil.which(b) or "" for b in ("chromium", "chromium-browser", "google-chrome", "msedge")
        ]
    for exe in candidates:
        if exe and os.path.exists(exe):
            try:
                subprocess.Popen([exe, f"--app={url}", "--window-size=1280,820"])  # noqa: S603
                return
            except OSError:
                continue
    webbrowser.open(url)


def cmd_start(args: argparse.Namespace) -> int:
    import uvicorn

    from .main import create_app

    settings = Settings()
    url = f"http://127.0.0.1:{settings.port}"
    print(f"PROGGA AI {__version__}")
    print(f"  data folder : {settings.data_dir}{'  (portable)' if settings.portable else ''}")
    print(f"  app         : {url}")

    if not args.no_browser:

        def opener() -> None:
            for _ in range(50):
                try:
                    httpx.get(f"{url}/api/health", timeout=1)
                    break
                except httpx.HTTPError:
                    time.sleep(0.2)
            _open_app_window(url)

        threading.Thread(target=opener, daemon=True).start()

    # Bind to loopback only. Never 0.0.0.0 by default.
    uvicorn.run(create_app(settings), host="127.0.0.1", port=settings.port, log_level="warning")
    return 0


async def _doctor() -> dict:
    settings = Settings()
    hw = hardware.detect(settings.data_dir if settings.data_dir.exists() else None)
    rec, reason = registry.recommend(hw)
    llm = OllamaProvider(settings.ollama_url)
    health = await llm.health()
    installed = [m.name for m in await llm.list_models()] if health["ok"] else []
    from .voice.stt import WhisperSTT
    from .voice.tts import TTSRouter

    tts = TTSRouter(settings.models_dir, online_allowed=False)
    return {
        "version": __version__,
        "python": sys.version.split()[0],
        "data_dir": str(settings.data_dir),
        "portable": settings.portable,
        "hardware": hw.to_dict(),
        "recommended_model": rec.id,
        "recommendation_reason": reason,
        "ollama": {**health, "installed_models": installed},
        "kokoro_voice": tts.kokoro.status(),
        "bangla_voice": tts.piper.status(),
        "speech_recognition": WhisperSTT(settings.models_dir).status(),
        "ui_built": (settings.frontend_dist / "index.html").exists(),
    }


def cmd_doctor(args: argparse.Namespace) -> int:
    report = asyncio.run(_doctor())
    if args.json:
        print(json.dumps(report, indent=2))
        return 0
    ok = lambda b: "OK " if b else "-- "  # noqa: E731
    hw = report["hardware"]
    print(f"PROGGA AI {report['version']} doctor")
    print(
        f"  CPU   : {hw['cpu']} ({hw['cpu_cores']} cores)  RAM {hw['ram_gb']} GB  free disk {hw['disk_free_gb']} GB"
    )
    print(f"  GPU   : {', '.join(g['name'] for g in hw['gpus']) or 'none detected'}")
    print(f"  Data  : {report['data_dir']}{' (portable)' if report['portable'] else ''}")
    o = report["ollama"]
    print(f"  {ok(o['ok'])}Ollama {o.get('version') or ''} {o.get('error') or ''}")
    print(f"     installed models: {', '.join(o['installed_models']) or 'none'}")
    print(f"     recommended: {report['recommended_model']} — {report['recommendation_reason']}")
    k = report["kokoro_voice"]
    print(f"  {ok(k['ready'])}Kokoro offline voice {k['reason'] or ''}")
    b = report["bangla_voice"]
    print(f"  {ok(b['ready'])}Bangla offline voice (Piper) {b['reason'] or ''}")
    s = report["speech_recognition"]
    print(f"  {ok(s['ready'])}Speech recognition ({s['model']}) {s['reason'] or ''}")
    print(f"  {ok(report['ui_built'])}UI built")
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    """Create (or update) the user profile without the UI — used by installers and AI agents."""
    from .db import Database
    from .schemas import Profile

    settings = Settings()
    settings.ensure_dirs()
    db = Database(settings.db_path)
    db.migrate()
    current = db.get_setting("profile") or {}
    data = {**current, "user_name": args.name}
    if args.companion:
        data["companion_name"] = args.companion
    if args.personality:
        data["personality"] = args.personality
    if args.language:
        data["language"] = args.language
    if args.model:
        data["model"] = args.model
    profile = Profile.model_validate(data)
    db.set_setting("profile", profile.model_dump())
    print(
        f"Profile saved for {profile.user_name} (companion: {profile.companion_name}) in {settings.data_dir}"
    )
    return 0


def cmd_recommend(_: argparse.Namespace) -> int:
    """Print only the recommended Ollama model tag (for scripts)."""
    rec, _reason = registry.recommend(hardware.detect())
    print(rec.id)
    return 0


def cmd_voice_install(args: argparse.Namespace) -> int:
    from .voice.download import download_kokoro, download_piper_bn

    settings = Settings()
    settings.ensure_dirs()
    only = getattr(args, "only", None)
    packs = [
        ("kokoro", "Kokoro voice (English + experimental Bangla)", download_kokoro),
        ("bangla", "Bangla voice (Piper bn_BD)", download_piper_bn),
    ]

    async def run() -> None:
        for key, label, fn in packs:
            if only and only != key:
                continue
            print(f"{label}:")
            last = ""
            folder = "kokoro" if key == "kokoro" else "piper"
            async for ev in fn(settings.models_dir / folder):
                pct = f"{100 * ev['completed'] / ev['total']:.0f}%" if ev.get("total") else ""
                line = f"  {ev['file']}: {ev['status']} {pct}"
                if line != last:
                    print(line, end="\r" if ev["status"] == "downloading" else "\n", flush=True)
                    last = line
            print(f"{label} installed and verified.")

    asyncio.run(run())
    return 0


def cmd_voice(args: argparse.Namespace) -> int:
    if args.action == "install":
        return cmd_voice_install(args)
    from pathlib import Path

    from .voice import bench
    from .voice.tts import TTSRouter

    settings = Settings()
    router = TTSRouter(settings.models_dir, online_allowed=args.online)
    if args.online:
        print("Including ONLINE voices: benchmark sentences are sent to Microsoft's Edge read-aloud service.")
    results = asyncio.run(bench.run(router, runs=args.runs, out=Path(args.out) if args.out else None))
    if not results:
        print("No voice engine is ready. Run `progga voice install` first.")
        return 1
    print(bench.format_table(results))
    return 0


def cmd_stt_install(args: argparse.Namespace) -> int:
    from .voice.stt import WhisperSTT

    settings = Settings()
    settings.ensure_dirs()
    stt = WhisperSTT(settings.models_dir, model_size=args.size)
    print(f"Downloading faster-whisper '{args.size}' ...")
    stt.download()
    print("Speech recognition model ready.")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="progga", description="PROGGA AI — your personal AI companion")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start", help="start PROGGA")
    s.add_argument("--no-browser", action="store_true")
    s.set_defaults(fn=cmd_start)
    d = sub.add_parser("doctor", help="check installation")
    d.add_argument("--json", action="store_true")
    d.set_defaults(fn=cmd_doctor)
    i = sub.add_parser("init", help="create the user profile (non-interactive setup)")
    i.add_argument("--name", required=True, help="what the companion should call you")
    i.add_argument("--companion", help="companion name (default Progga)")
    i.add_argument(
        "--personality", choices=["girlfriend", "best_friend", "assistant", "professional", "custom"]
    )
    i.add_argument("--language", choices=["bn", "en", "auto"])
    i.add_argument("--model", help="Ollama model tag, e.g. qwen3:4b-instruct")
    i.set_defaults(fn=cmd_init)
    r = sub.add_parser("recommend", help="print the recommended model tag for this PC")
    r.set_defaults(fn=cmd_recommend)
    v = sub.add_parser("voice", help="voice models: install | bench")
    v.add_argument("action", choices=["install", "bench"])
    v.add_argument("--runs", type=int, default=3, help="bench: runs per sentence (median reported)")
    v.add_argument("--out", help="bench: folder to save the audio for listening")
    v.add_argument("--online", action="store_true", help="bench: include online Edge voices")
    v.add_argument("--only", choices=["kokoro", "bangla"], help="install: just one voice pack")
    v.set_defaults(fn=cmd_voice)
    t = sub.add_parser("stt", help="speech recognition models")
    t.add_argument("action", choices=["install"])
    t.add_argument("--size", default="small", choices=["base", "small", "large-v3-turbo"])
    t.set_defaults(fn=cmd_stt_install)
    args = p.parse_args(argv)
    return int(args.fn(args) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
