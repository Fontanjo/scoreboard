"""Clock formatting helpers (pure functions, no UI)."""

from __future__ import annotations

import math

_EPS = 1e-6


def mmss(seconds: float, *, round_up: bool = False) -> str:
    """Format seconds as M:SS. Minutes are not capped at 59."""
    seconds = max(0.0, seconds)
    whole = math.ceil(seconds - _EPS) if round_up else math.floor(seconds + _EPS)
    whole = int(max(0, whole))
    return f"{whole // 60}:{whole % 60:02d}"


def countdown_text(remaining: float, *, tenths: bool) -> str:
    """Text for a clock that counts down.

    With ``tenths`` the last minute is shown as ``SS.T``; otherwise the value
    is rounded up so the clock only reads 0:00 when the time is really over.
    """
    remaining = max(0.0, remaining)
    if tenths:
        if remaining < 60.0 - _EPS:
            t = int(math.floor(remaining * 10 + _EPS))
            return f"{t // 10}.{t % 10}"
        return mmss(remaining)
    return mmss(remaining, round_up=True)


def countup_text(elapsed: float) -> str:
    return mmss(elapsed)


def parse_clock(text: str) -> float | None:
    """Parse ``M:SS``, ``MM.SS``, ``MMSS`` or plain seconds. None if invalid."""
    text = text.strip().replace(",", ":").replace(".", ":").replace(" ", "")
    if not text:
        return None
    try:
        if ":" in text:
            m, s = text.split(":", 1)
            minutes = int(m) if m else 0
            secs = int(s) if s else 0
        elif len(text) > 2:
            minutes, secs = int(text[:-2]), int(text[-2:])
        else:
            minutes, secs = 0, int(text)
    except ValueError:
        return None
    if minutes < 0 or secs < 0 or secs > 59:
        return None
    return float(minutes * 60 + secs)
