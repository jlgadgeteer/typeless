"""Command-line interface: `typeless` with no arguments starts dictation."""

from __future__ import annotations

import argparse
import sys
import time


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="typeless",
        description="Push-to-talk voice dictation: press a hotkey, speak, and the "
        "transcript is typed wherever your cursor is.",
    )
    sub = parser.add_subparsers(dest="command")

    p_run = sub.add_parser("run", help="start Typeless (this is the default command)")
    p_run.add_argument("--no-tray", action="store_true", help="run without a system-tray icon")

    p_setup = sub.add_parser("setup", help="interactive first-run configuration")
    p_setup.add_argument("--provider", choices=["groq", "openai", "local", "custom"])
    p_setup.add_argument("--api-key")
    p_setup.add_argument("--hotkey")
    p_setup.add_argument("--mode", choices=["toggle", "hold"])
    p_setup.add_argument("--language")

    p_cfg = sub.add_parser("config", help="show the config, or: config set KEY VALUE")
    p_cfg.add_argument("args", nargs="*")

    sub.add_parser("devices", help="list audio input devices")

    p_tr = sub.add_parser("transcribe", help="transcribe an audio file (for debugging)")
    p_tr.add_argument("file")

    p_test = sub.add_parser("test", help="record a few seconds and print the transcript")
    p_test.add_argument("seconds", nargs="?", type=float, default=4.0)

    p_auto = sub.add_parser("autostart", help="start Typeless automatically at login")
    p_auto.add_argument("action", choices=["enable", "disable", "status"])

    args = parser.parse_args(argv)
    command = args.command or "run"

    if command == "run":
        cmd_run(no_tray=getattr(args, "no_tray", False))
    elif command == "setup":
        cmd_setup(args)
    elif command == "config":
        cmd_config(args.args)
    elif command == "devices":
        cmd_devices()
    elif command == "transcribe":
        cmd_transcribe(args.file)
    elif command == "test":
        cmd_test(args.seconds)
    elif command == "autostart":
        cmd_autostart(args.action)


def cmd_run(no_tray: bool) -> None:
    from .app import TypelessApp
    from .config import load_config

    app = TypelessApp(load_config())
    app.run(tray=not no_tray)


def _ask(prompt: str, default: str) -> str:
    shown = default if default else "none"
    try:
        answer = input(f"{prompt} [{shown}]: ").strip()
    except EOFError:
        answer = ""
    return answer or default


def cmd_setup(args) -> None:
    from .config import load_config, resolve_api_key, save_config

    cfg = load_config()
    print("Typeless setup - press Enter to keep the value shown in brackets.\n")

    cfg.provider = args.provider or _ask(
        "Provider (groq = free tier & fast / openai / local = offline / custom)", cfg.provider
    )
    if cfg.provider in ("groq", "openai", "custom"):
        has_key = bool(resolve_api_key(cfg.provider, cfg.api_key))
        state = "already set" if has_key else "not set"
        entered = args.api_key or _ask(
            f"API key ({state}; blank keeps current or uses the environment variable)", ""
        )
        if entered:
            cfg.api_key = entered
    if cfg.provider == "custom":
        cfg.base_url = _ask(
            "Base URL of your OpenAI-compatible server",
            cfg.base_url or "http://localhost:8000/v1",
        )
    cfg.hotkey = args.hotkey or _ask("Hotkey", cfg.hotkey)
    cfg.hotkey_mode = args.mode or _ask(
        "Mode (toggle = tap to start/stop, hold = push-to-talk)", cfg.hotkey_mode
    )
    if args.language is not None:
        cfg.language = args.language
    else:
        cfg.language = _ask("Language code, e.g. en (blank = auto-detect)", cfg.language)

    path = save_config(cfg)
    print(f"\nSaved {path}")
    if cfg.provider in ("groq", "openai") and not resolve_api_key(cfg.provider, cfg.api_key):
        from .providers import KEY_URLS

        print(f"Reminder: you still need an API key -> {KEY_URLS[cfg.provider]}")
    if sys.platform == "darwin":
        print(
            "macOS: grant your terminal Microphone, Accessibility, and Input Monitoring\n"
            "permissions in System Settings > Privacy & Security, then restart the terminal."
        )
    print("Next: run `typeless test` to check your mic and provider, then `typeless` to start.")


def cmd_config(items: list[str]) -> None:
    import dataclasses
    import json

    from .config import config_path, load_config, save_config, set_value

    cfg = load_config()
    if not items:
        print(f"# {config_path()}")
        print(json.dumps(dataclasses.asdict(cfg), indent=2))
        return
    if items[0] == "set" and len(items) == 3:
        try:
            set_value(cfg, items[1], items[2])
        except KeyError as exc:
            raise SystemExit(str(exc.args[0])) from exc
        save_config(cfg)
        print(f"{items[1]} = {getattr(cfg, items[1])!r}")
        return
    raise SystemExit("usage: typeless config [set KEY VALUE]")


def cmd_devices() -> None:
    from .audio import list_devices

    print(list_devices())


def cmd_transcribe(file: str) -> None:
    from pathlib import Path

    from .config import load_config
    from .formatting import build_prompt
    from .providers import create_transcriber

    cfg = load_config()
    path = Path(file)
    transcriber = create_transcriber(cfg)
    started = time.monotonic()
    text = transcriber.transcribe(
        path.read_bytes(),
        filename=path.name,
        language=cfg.language,
        prompt=build_prompt(cfg.prompt, cfg.vocabulary),
    )
    elapsed = time.monotonic() - started
    print(text)
    print(f"({elapsed:.1f}s via {cfg.provider})", file=sys.stderr)


def cmd_test(seconds: float) -> None:
    from .audio import Recorder, duration_seconds, encode_wav, peak
    from .config import load_config
    from .formatting import build_prompt
    from .providers import create_transcriber

    cfg = load_config()
    recorder = Recorder(cfg.sample_rate, cfg.audio_device, max_seconds=int(seconds) + 5)
    print(f"Recording {seconds:g}s - speak now...")
    recorder.start()
    time.sleep(seconds)
    pcm = recorder.stop()
    level = peak(pcm)
    print(f"Captured {duration_seconds(pcm, cfg.sample_rate):.1f}s (peak level {level})")
    if level < cfg.silence_peak:
        print("Warning: audio is near-silent - check your microphone (`typeless devices`).")
    transcriber = create_transcriber(cfg)
    started = time.monotonic()
    text = transcriber.transcribe(
        encode_wav(pcm, cfg.sample_rate),
        language=cfg.language,
        prompt=build_prompt(cfg.prompt, cfg.vocabulary),
    )
    print(f"\nTranscript ({time.monotonic() - started:.1f}s via {cfg.provider}):\n{text}")


def cmd_autostart(action: str) -> None:
    from . import autostart

    if action == "enable":
        print(f"Autostart enabled: {autostart.enable()}")
    elif action == "disable":
        print(f"Autostart disabled: {autostart.disable()}")
    else:
        enabled, path = autostart.status()
        print(f"Autostart {'enabled' if enabled else 'disabled'} ({path})")
