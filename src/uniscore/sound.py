"""Horn and beep, played asynchronously so the UI never waits for audio.

The horn can be the bundled recording (``assets/horn.wav``, see
THIRD_PARTY_NOTICES.md), a synthesised one, or any WAV file the user chooses.
The beep and the synthesised horn are generated on first use."""

from __future__ import annotations

import math
import struct
import sys
import wave
from pathlib import Path

from .core.storage import data_dir

RATE = 22050
BUNDLED_HORN = Path(__file__).parent / "assets" / "horn.wav"
HORN_MODES = ("classic", "synth", "custom")
_horn_mode = "classic"
_horn_file = ""


def configure(mode: str, custom_file: str = "") -> None:
    """Choose which horn ``play('horn')`` uses."""
    global _horn_mode, _horn_file
    _horn_mode = mode if mode in HORN_MODES else "classic"
    _horn_file = custom_file or ""


def is_playable_wav(path: str) -> bool:
    """True for an uncompressed (PCM) WAV file - what every PC can play."""
    try:
        with wave.open(path, "rb") as w:
            return w.getnframes() > 0 and w.getcomptype() == "NONE"
    except (wave.Error, OSError, EOFError):
        return False


def horn_path() -> Path | None:
    if _horn_mode == "custom" and _horn_file and Path(_horn_file).is_file():
        return Path(_horn_file)
    if _horn_mode != "synth" and BUNDLED_HORN.is_file():
        return BUNDLED_HORN
    return _file("horn")


def _synth(path: Path, freqs: list[float], seconds: float, harmonics: int) -> None:
    n = int(RATE * seconds)
    frames = bytearray()
    for i in range(n):
        t = i / RATE
        v = 0.0
        for f in freqs:
            for h in range(1, harmonics + 1):
                v += math.sin(2 * math.pi * f * h * t) / h
        v /= len(freqs) * 1.6
        attack = min(1.0, t / 0.02)
        release = min(1.0, (seconds - t) / 0.08)
        v = max(-1.0, min(1.0, v * attack * release))
        frames += struct.pack("<h", int(v * 30000))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(bytes(frames))


def _file(name: str) -> Path | None:
    path = data_dir() / f"{name}_v1.wav"
    if not path.exists():
        try:
            if name == "horn":
                _synth(path, [233.0, 311.0, 349.0], 1.6, 7)
            else:
                _synth(path, [880.0], 0.35, 2)
        except OSError:
            return None
    return path


def prepare() -> None:
    _file("horn")
    _file("beep")


def play(name: str) -> None:
    """Play 'horn' or 'beep' without blocking. Never raises."""
    try:
        path = horn_path() if name == "horn" else _file(name)
        if path and sys.platform == "win32":
            import winsound
            winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC
                               | winsound.SND_NODEFAULT)
            return
        from PySide6.QtWidgets import QApplication
        QApplication.beep()
    except Exception:
        pass
