"""Run Typeless at login: Startup script on Windows, LaunchAgent on macOS,
XDG autostart on Linux."""

from __future__ import annotations

import os
import plistlib
import subprocess
import sys
from pathlib import Path

APP_ID = "com.typeless.dictation"


def _command() -> list[str]:
    exe = Path(sys.executable)
    if sys.platform == "win32":
        pythonw = exe.with_name("pythonw.exe")
        if pythonw.exists():  # avoids a console window at login
            exe = pythonw
    return [str(exe), "-m", "typeless", "run"]


def entry_path() -> Path:
    if sys.platform == "win32":
        return (
            Path(os.environ["APPDATA"])
            / "Microsoft/Windows/Start Menu/Programs/Startup/typeless.vbs"
        )
    if sys.platform == "darwin":
        return Path.home() / f"Library/LaunchAgents/{APP_ID}.plist"
    return Path.home() / ".config/autostart/typeless.desktop"


def enable() -> Path:
    path = entry_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    cmd = _command()
    if sys.platform == "win32":
        # VBS string literals escape quotes by doubling them
        line = " ".join(f'""{part}""' if " " in part else part for part in cmd)
        path.write_text(
            f'CreateObject("WScript.Shell").Run "{line}", 0, False\n', encoding="utf-8"
        )
    elif sys.platform == "darwin":
        payload = {"Label": APP_ID, "ProgramArguments": cmd, "RunAtLoad": True}
        path.write_bytes(plistlib.dumps(payload))
        subprocess.run(["launchctl", "load", "-w", str(path)], check=False, capture_output=True)
    else:
        path.write_text(
            "[Desktop Entry]\nType=Application\nName=Typeless\n"
            f"Exec={' '.join(cmd)}\nX-GNOME-Autostart-enabled=true\n",
            encoding="utf-8",
        )
    return path


def disable() -> Path:
    path = entry_path()
    if sys.platform == "darwin" and path.exists():
        subprocess.run(["launchctl", "unload", str(path)], check=False, capture_output=True)
    path.unlink(missing_ok=True)
    return path


def status() -> tuple[bool, Path]:
    path = entry_path()
    return path.exists(), path
