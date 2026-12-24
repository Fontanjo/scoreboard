"""Read-only import of game data from swiss unihockey's public web data.

Design rules (the scoreboard must never depend on the network):

* nothing here is ever called from the UI thread - see ``run_async``;
* every request has a socket timeout *and* a hard overall deadline, so a
  connection that is open but delivers no (or very slow) data is abandoned;
* the club list is cached on disk, so the import dialog opens offline too;
* any failure is reported as ``NetError`` - the caller just shows a message.

The endpoint is the one used by the federation's own web widgets. It is not
an officially documented API and may change; the base URL can be overridden
with the ``UNISCORE_SU_API`` environment variable.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .. import APP_NAME, __version__
from ..core.storage import data_dir, read_json, write_json

BASE_URL = os.environ.get("UNISCORE_SU_API", "https://wc.swissunihockey.ch").rstrip("/")
SOCKET_TIMEOUT = 5.0     # seconds without any data
DEADLINE = 10.0          # seconds for a whole request, whatever happens
MAX_BYTES = 4 * 1024 * 1024
CLUB_CACHE_DAYS = 30


class NetError(Exception):
    pass


@dataclass
class GameInfo:
    game_id: int
    date: str = ""        # DD.MM.YYYY
    time: str = ""        # HH:MM
    place: str = ""
    league: str = ""
    home: str = ""
    away: str = ""
    result: str = ""
    home_logo: str = ""   # URL
    away_logo: str = ""

    @property
    def when(self) -> _dt.datetime | None:
        try:
            return _dt.datetime.strptime(f"{self.date} {self.time or '00:00'}", "%d.%m.%Y %H:%M")
        except ValueError:
            return None


# ------------------------------------------------------------------- HTTP
def fetch(url: str, deadline: float = DEADLINE) -> bytes:
    start = time.monotonic()
    req = urllib.request.Request(url, headers={
        "User-Agent": f"{APP_NAME}/{__version__}", "Accept": "application/json, image/*"})
    try:
        with urllib.request.urlopen(req, timeout=SOCKET_TIMEOUT) as resp:
            chunks, size = [], 0
            while True:
                if time.monotonic() - start > deadline:
                    raise NetError("timeout")
                chunk = resp.read(16384)
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_BYTES:
                    raise NetError("too large")
                chunks.append(chunk)
            return b"".join(chunks)
    except NetError:
        raise
    except Exception as exc:  # URLError, timeout, ssl, connection reset, ...
        raise NetError(str(exc)) from exc


def fetch_json(resource: str, **params) -> dict:
    query = urllib.parse.urlencode({k: v for k, v in params.items() if v not in (None, "")})
    raw = fetch(f"{BASE_URL}/{resource.lstrip('/')}" + (f"?{query}" if query else ""))
    try:
        data = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise NetError("bad answer") from exc
    if not isinstance(data, dict):
        raise NetError("bad answer")
    return data


# ---------------------------------------------------------------- parsing
def _text(cell: dict, index: int = 0) -> str:
    try:
        value = cell["text"][index]
    except (KeyError, IndexError, TypeError):
        return ""
    return str(value).strip() if value is not None else ""


def parse_dropdown(data: dict, key: str) -> list[tuple[int, str]]:
    out = []
    for entry in data.get("entries") or []:
        try:
            out.append((int(entry["set_in_context"][key]), str(entry["text"]).strip()))
        except (KeyError, TypeError, ValueError):
            continue
    return out


def parse_current_season(data: dict) -> int:
    seasons = []
    for entry in data.get("entries") or []:
        try:
            season = int(entry["set_in_context"]["season"])
        except (KeyError, TypeError, ValueError):
            continue
        if entry.get("highlight"):
            return season
        seasons.append(season)
    if seasons:
        return max(seasons)
    today = _dt.date.today()
    return today.year if today.month >= 6 else today.year - 1


_HEADER_KEYS = {"datum / zeit": "date", "ort": "place", "liga / gruppe": "league",
                "heimteam": "home", "gastteam": "away", "resultat": "result"}
_DEFAULT_ORDER = ["date", "place", "league", "home", "away", "result"]


def parse_games(data: dict) -> tuple[list[GameInfo], int | None]:
    """Rows of a ``/games?mode=club|team`` answer and the next page (if any)."""
    body = data.get("data") or {}
    order = [_HEADER_KEYS.get(str(h.get("text", "")).strip().lower(), "")
             for h in body.get("headers") or []]
    if "home" not in order:
        order = _DEFAULT_ORDER
    games = []
    for region in body.get("regions") or []:
        for row in region.get("rows") or []:
            try:
                game_id = int(row["link"]["ids"][0])
            except (KeyError, IndexError, TypeError, ValueError):
                continue
            g = GameInfo(game_id)
            for key, cell in zip(order, row.get("cells") or []):
                if key == "date":
                    g.date, g.time = _text(cell, 0), _text(cell, 1)
                elif key == "place":
                    g.place = ", ".join(x for x in (_text(cell, 0), _text(cell, 1)) if x)
                elif key == "league":
                    g.league = " ".join(x for x in (_text(cell, 0), _text(cell, 1)) if x)
                elif key:
                    setattr(g, key, _text(cell))
            if g.home and g.away:
                games.append(g)
    try:
        next_page = int(body["slider"]["next"]["set_in_context"]["page"])
    except (KeyError, TypeError, ValueError):
        next_page = None
    return games, next_page


def parse_game_detail(data: dict, game_id: int) -> GameInfo:
    body = data.get("data") or {}
    keys = [str(h.get("key", "")) for h in body.get("headers") or []]
    try:
        cells = body["regions"][0]["rows"][0]["cells"]
    except (KeyError, IndexError, TypeError) as exc:
        raise NetError("bad answer") from exc
    by_key = dict(zip(keys, cells))

    def image(key: str) -> str:
        url = ((by_key.get(key) or {}).get("image") or {}).get("url") or ""
        return url if str(url).startswith("https://") else ""

    return GameInfo(
        game_id, date=_text(by_key.get("date", {})), time=_text(by_key.get("time", {})),
        place=_text(by_key.get("location", {})), league=str(body.get("subtitle") or "").strip(),
        home=_text(by_key.get("home_name", {})), away=_text(by_key.get("away_name", {})),
        result=_text(by_key.get("result", {})),
        home_logo=image("home_logo"), away_logo=image("away_logo"))


# ------------------------------------------------------------- operations
def _club_cache() -> Path:
    return data_dir() / "su_clubs.json"


def cached_clubs() -> list[tuple[int, str]]:
    data = read_json(_club_cache(), {})
    try:
        return [(int(i), str(n)) for i, n in data.get("clubs", [])]
    except (TypeError, ValueError, AttributeError):
        return []


def clubs(force: bool = False) -> list[tuple[int, str]]:
    """Club list; served from the disk cache when it is fresh enough."""
    data = read_json(_club_cache(), {}) or {}
    cached = cached_clubs()
    fresh = time.time() - float(data.get("saved", 0) or 0) < CLUB_CACHE_DAYS * 86400
    if cached and fresh and not force:
        return cached
    try:
        found = parse_dropdown(fetch_json("clubs"), "club_id")
    except NetError:
        if cached:
            return cached
        raise
    if not found:
        if cached:
            return cached
        raise NetError("empty")
    found.sort(key=lambda c: c[1].lower())
    write_json(_club_cache(), {"saved": time.time(), "clubs": found})
    return found


def upcoming_games(club_id: int) -> list[GameInfo]:
    """Games of a club from yesterday on (the server opens on today's page)."""
    season = parse_current_season(fetch_json("seasons"))
    games, next_page = parse_games(fetch_json("games", mode="club", club_id=club_id,
                                              season=season, games_per_page=20))
    if next_page:
        try:
            more, _ = parse_games(fetch_json("games", mode="club", club_id=club_id,
                                             season=season, games_per_page=20, page=next_page))
            games += more
        except NetError:
            pass
    limit = _dt.datetime.now() - _dt.timedelta(days=1)
    recent = [g for g in games if g.when is None or g.when >= limit]
    recent.sort(key=lambda g: g.when or _dt.datetime.max)
    return recent or games


def game_detail(game_id: int) -> GameInfo:
    return parse_game_detail(fetch_json(f"games/{int(game_id)}"), int(game_id))


def download_logo(url: str) -> str:
    """Download a team logo into the local cache. Returns '' on any problem."""
    if not url.startswith("https://"):
        return ""
    ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower()
    if ext not in (".png", ".jpg", ".jpeg", ".gif", ".webp"):
        ext = ".png"
    folder = data_dir() / "logos"
    path = folder / (hashlib.sha1(url.encode("utf-8")).hexdigest()[:16] + ext)
    if path.exists() and path.stat().st_size > 0:
        return str(path)
    try:
        raw = fetch(url, deadline=6.0)
        folder.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return str(path)
    except (NetError, OSError):
        return ""


def game_with_logos(game: GameInfo) -> GameInfo:
    """Complete a list row with the detail page (logos, full competition name)."""
    try:
        detail = game_detail(game.game_id)
    except NetError:
        return game
    detail.home = detail.home or game.home
    detail.away = detail.away or game.away
    detail.league = detail.league or game.league
    detail.home_logo = download_logo(detail.home_logo)
    detail.away_logo = download_logo(detail.away_logo)
    return detail


# -------------------------------------------------------------- threading
def run_async(func: Callable, on_done: Callable[[object, Exception | None], None], *args) -> None:
    """Run ``func(*args)`` in a daemon thread; ``on_done(result, error)`` is
    called from that thread (the UI wraps it in a queued Qt signal)."""

    def work():
        try:
            result, error = func(*args), None
        except Exception as exc:
            result, error = None, exc
        try:
            on_done(result, error)
        except Exception:
            pass

    threading.Thread(target=work, daemon=True, name="uniscore-net").start()
