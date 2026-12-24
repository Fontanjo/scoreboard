"""Themes of the public display.

A theme is a small set of colours and style switches. Built-in themes live
here; users can add their own by dropping a ``*.json`` file with the same keys
into the ``themes`` folder of the data directory (see README).
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields

from ..core.storage import read_json, themes_dir

TEXT_FONTS = ["Bahnschrift", "DIN Alternate", "Segoe UI", "Helvetica Neue", "DejaVu Sans", "Arial"]
SERIF_FONTS = ["Georgia", "Palatino Linotype", "Times New Roman", "DejaVu Serif"]


@dataclass
class Theme:
    id: str = "custom"
    name: str = "Custom"
    bg_top: str = "#0b1424"
    bg_bottom: str = "#111d35"
    panel: str = "#16243f"          # cards behind scores / penalties ("" = none)
    line: str = "#2a3b5e"           # thin separators
    text: str = "#f4efe4"
    muted: str = "#8fa0bd"
    accent: str = "#c9a45c"
    clock: str = "#f4efe4"
    score: str = "#f4efe4"
    penalty: str = "#ff6b5e"
    digits: str = "font"            # "font" or "segment"
    segment_off: str = ""           # colour of unlit segments ("" = hidden)
    name_fonts: list[str] = field(default_factory=lambda: list(TEXT_FONTS))
    digit_fonts: list[str] = field(default_factory=lambda: list(TEXT_FONTS))
    uppercase: bool = True
    team_panels: bool = False       # fill the score cards with the team colours
    team_bars: bool = True          # thin bar in the team colour under the name
    bold_digits: bool = True


THEMES: dict[str, Theme] = {t.id: t for t in [
    Theme(id="classic", name="Classic",
          name_fonts=list(SERIF_FONTS)),
    Theme(id="arena", name="Arena LED",
          bg_top="#050505", bg_bottom="#0a0a0a", panel="#0f0f0f", line="#262626",
          text="#f2f2f2", muted="#8a8a8a", accent="#ffb000",
          clock="#ffb000", score="#ff3b30", penalty="#ffb000",
          digits="segment", segment_off="#1c1c1c"),
    Theme(id="light", name="Daylight",
          bg_top="#f7f5f0", bg_bottom="#ece8df", panel="#ffffff", line="#d5cfc2",
          text="#1c1c1c", muted="#6d6a63", accent="#9b1c1c",
          clock="#1c1c1c", score="#1c1c1c", penalty="#b3261e",
          name_fonts=list(SERIF_FONTS)),
    Theme(id="team", name="Team colours",
          bg_top="#15171c", bg_bottom="#1c1f26", panel="#262a33", line="#3a3f4b",
          text="#ffffff", muted="#a6adbb", accent="#ffffff",
          clock="#ffffff", score="#ffffff", penalty="#ffd166",
          team_panels=True, team_bars=False),
    Theme(id="contrast", name="High contrast",
          bg_top="#000000", bg_bottom="#000000", panel="", line="#ffffff",
          text="#ffffff", muted="#ffffff", accent="#ffe600",
          clock="#ffe600", score="#ffffff", penalty="#ffe600",
          team_bars=False),
]}
DEFAULT_THEME = "classic"


def load_user_themes() -> None:
    """Add/replace themes from JSON files in the user's themes folder."""
    known = {f.name for f in fields(Theme)}
    try:
        files = sorted(themes_dir().glob("*.json"))
    except OSError:
        return
    for path in files:
        data = read_json(path)
        if not isinstance(data, dict):
            continue
        base = THEMES.get(str(data.get("base", "")), Theme())
        values = {**base.__dict__, **{k: v for k, v in data.items() if k in known}}
        values["id"] = "user_" + path.stem
        values.setdefault("name", path.stem)
        if "name" not in data:
            values["name"] = path.stem
        try:
            THEMES[values["id"]] = Theme(**values)
        except TypeError:
            continue


def get_theme(theme_id: str) -> Theme:
    return THEMES.get(theme_id) or THEMES[DEFAULT_THEME]
