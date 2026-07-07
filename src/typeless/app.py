"""Wires hotkey -> recorder -> transcriber -> formatter -> injector."""

from __future__ import annotations

import threading

from . import sounds
from .audio import Recorder, duration_seconds, encode_wav, peak
from .cleanup import cleanup_text
from .config import Config, config_path
from .formatting import build_prompt, format_text
from .hotkey import HotkeyListener
from .inject import Injector
from .providers import create_transcriber

IDLE, RECORDING, TRANSCRIBING = "idle", "recording", "transcribing"


class TypelessApp:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.state = IDLE
        self.recorder = Recorder(
            samplerate=cfg.sample_rate, device=cfg.audio_device, max_seconds=cfg.max_seconds
        )
        self.injector = Injector(cfg.injection, cfg.restore_clipboard)
        self._transcriber = None
        self._transcriber_lock = threading.Lock()
        self._state_lock = threading.Lock()
        self._icon = None
        self._listener = None
        self._timer: threading.Timer | None = None
        self._stop_event = threading.Event()

    def log(self, msg: str) -> None:
        print(f"[typeless] {msg}", flush=True)

    def _play(self, kind: str) -> None:
        if self.cfg.sounds:
            sounds.play(kind)

    def _set_state(self, state: str) -> None:
        self.state = state
        if self._icon is not None:
            try:
                from .tray import STATE_COLORS, make_image

                self._icon.icon = make_image(STATE_COLORS[state])
                self._icon.title = f"Typeless - {state}"
                self._icon.update_menu()
            except Exception:
                pass

    def get_transcriber(self):
        with self._transcriber_lock:
            if self._transcriber is None:
                self._transcriber = create_transcriber(self.cfg)
            return self._transcriber

    # hotkey / menu entry points

    def on_activate(self) -> None:
        if self.cfg.hotkey_mode == "hold":
            self.start_recording()
        else:
            self.toggle()

    def on_deactivate(self) -> None:
        self.stop_recording()

    def toggle(self, *_args) -> None:
        if self.state == RECORDING:
            self.stop_recording()
        else:
            self.start_recording()

    # recording lifecycle

    def start_recording(self, *_args) -> None:
        with self._state_lock:
            if self.state != IDLE:
                return
            try:
                self.recorder.start()
            except Exception as exc:
                self.log(f"could not open microphone: {exc}")
                self._play("error")
                return
            self._set_state(RECORDING)
        self._play("start")
        self._timer = threading.Timer(self.cfg.max_seconds, self.stop_recording)
        self._timer.daemon = True
        self._timer.start()

    def stop_recording(self, *_args) -> None:
        with self._state_lock:
            if self.state != RECORDING:
                return
            self._set_state(TRANSCRIBING)
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None
        pcm = self.recorder.stop()
        self._play("stop")
        threading.Thread(target=self._process, args=(pcm,), daemon=True).start()

    def _process(self, pcm: bytes) -> None:
        try:
            secs = duration_seconds(pcm, self.cfg.sample_rate)
            if secs < self.cfg.min_seconds or peak(pcm) < self.cfg.silence_peak:
                self.log(f"skipped {secs:.1f}s of near-silence")
                return
            wav = encode_wav(pcm, self.cfg.sample_rate)
            prompt = build_prompt(self.cfg.prompt, self.cfg.vocabulary)
            text = self.get_transcriber().transcribe(
                wav, language=self.cfg.language, prompt=prompt
            )
            if self.cfg.cleanup:
                text = cleanup_text(text, self.cfg)
            text = format_text(text, self.cfg.replacements, self.cfg.append_space)
            if text:
                self.injector.inject(text)
                self.log(f"typed {len(text)} chars from {secs:.1f}s of audio")
            else:
                self.log("empty transcript")
        except Exception as exc:
            self._play("error")
            self.log(f"error: {exc}")
        finally:
            self._set_state(IDLE)

    # main loop

    def warm(self) -> None:
        try:
            self.get_transcriber()
        except Exception as exc:
            self.log(f"provider check failed: {exc}")

    def quit(self, *_args) -> None:
        if self._listener is not None:
            self._listener.stop()
        self._stop_event.set()
        if self._icon is not None:
            self._icon.stop()

    def run(self, tray: bool = True) -> None:
        mode_hint = "hold to talk" if self.cfg.hotkey_mode == "hold" else "tap to start/stop"
        self.log(f"provider={self.cfg.provider} model={self.cfg.model or '(default)'}")
        self.log(f"hotkey: {self.cfg.hotkey} ({mode_hint})")
        self.log(f"config: {config_path()}")
        self._listener = HotkeyListener(
            self.cfg.hotkey, self.cfg.hotkey_mode, self.on_activate, self.on_deactivate
        )
        self._listener.start()
        threading.Thread(target=self.warm, daemon=True).start()
        if tray:
            try:
                from .tray import build_icon

                self._icon = build_icon(self)
            except Exception as exc:
                self.log(f"tray unavailable ({exc}); running in console mode (Ctrl+C to quit)")
        if self._icon is not None:
            self._icon.run()
        else:
            try:
                self._stop_event.wait()
            except KeyboardInterrupt:
                pass
        self.quit()
