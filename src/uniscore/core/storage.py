"""Local files: settings, the auto-saved game and finished-game archive.

All writes are atomic (write to a temp file, then replace) so a power cut in
the middle of a save can never corrupt the saved game.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

from .. import APP_NAME


def data_dir() -> Path:
    override = os.environ.get("UNISCORE_DATA")
    if override:
        base = Path(override)
    elif sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / APP_NAME
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / APP_NAME
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / APP_NAME
    base.mkdir(parents=True, exist_ok=True)
    return base


def read_json(path: Path, default=None):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def write_json(path: Path, data) -> bool:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=1)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
        return True
    except OSError:
        return False


SETTINGS_DEFAULTS = {
    "language": "",          # "" = follow the system on first start
    "theme": "classic",
    "sound": True,
    "horn_mode": "classic",  # classic | synth | custom
    "horn_file": "",
    "ask_save": True,        # ask to save the events when closing
    "display_screen": -1,    # -1 = automatic (second screen if there is one)
    "club_id": 0,            # last club used for the swiss unihockey import
    "club_name": "",
    "last_home": {},
    "last_away": {},
    "last_preset": "",
}


class Settings:
    def __init__(self):
        self.path = data_dir() / "settings.json"
        self.values = dict(SETTINGS_DEFAULTS)
        stored = read_json(self.path, {})
        if isinstance(stored, dict):
            self.values.update({k: v for k, v in stored.items() if k in SETTINGS_DEFAULTS})

    def __getitem__(self, key):
        return self.values[key]

    def __setitem__(self, key, value):
        if self.values.get(key) != value:
            self.values[key] = value
            write_json(self.path, self.values)


def game_path() -> Path:
    return data_dir() / "current_game.json"


def save_game(state: dict) -> bool:
    return write_json(game_path(), state)


def load_game() -> dict | None:
    data = read_json(game_path())
    return data if isinstance(data, dict) and "phase" in data else None


def clear_game() -> None:
    try:
        game_path().unlink()
    except OSError:
        pass


def reports_dir() -> Path:
    docs = Path.home() / "Documents"
    base = (docs if docs.is_dir() else Path.home()) / APP_NAME
    base.mkdir(parents=True, exist_ok=True)
    return base


def themes_dir() -> Path:
    d = data_dir() / "themes"
    d.mkdir(parents=True, exist_ok=True)
    return d
