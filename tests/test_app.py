import os
import re
from pathlib import Path

import pytest

from uniscore.core.config import PRESETS
from uniscore.i18n import en, it

SRC = Path(__file__).parent.parent / "src" / "uniscore"


def used_keys():
    keys = set()
    for path in SRC.rglob("*.py"):
        keys |= set(re.findall(r"""\btr\(\s*['"]([a-z0-9_]+)['"]""", path.read_text(encoding="utf-8")))
    keys = {k for k in keys if not k.endswith("_")}
    keys |= {"preset_" + p.id for p in PRESETS} | {"preset_custom"}
    return keys


def test_every_text_exists_in_both_languages():
    keys = used_keys()
    assert len(keys) > 100
    assert not keys - set(en.STRINGS), "missing in English"
    assert not keys - set(it.STRINGS), "missing in Italian"
    assert set(en.STRINGS) == set(it.STRINGS)


def test_placeholders_match():
    for key, text in en.STRINGS.items():
        assert set(re.findall(r"{(\w+)}", text)) == set(re.findall(r"{(\w+)}", it.STRINGS[key])), key


# ------------------------------------------------------- swiss unihockey data
from uniscore.net import swissunihockey as su

GAMES = {"type": "table", "data": {
    "headers": [{"text": "Datum / Zeit"}, {"text": "Ort"}, {"text": "Liga / Gruppe"},
                {"text": "Heimteam"}, {"text": "Gastteam"}, {"text": "Resultat"}],
    "slider": {"next": {"set_in_context": {"page": 12}}},
    "regions": [{"rows": [
        {"link": {"type": "web", "page": "game_detail", "ids": [1097295]},
         "cells": [{"text": ["09.01.2027", "16:30"]}, {"text": ["MUR", "Thun"]},
                   {"text": ["Herren NLB", "Gruppe 1"]}, {"text": ["UHC Thun"]},
                   {"text": ["Ticino Unihockey"], "highlight": True}, {"text": [""]}]},
        {"cells": [{"text": ["broken row"]}]},
    ]}]}}

DETAIL = {"type": "table", "data": {
    "headers": [{"key": "home_logo"}, {"key": "home_name"}, {"key": "away_logo"},
                {"key": "away_name"}, {"key": "result"}, {"key": "date"}, {"key": "time"},
                {"key": "location"}],
    "subtitle": "Herren GF NLB Gruppe 1 Runde 14 2026/27",
    "regions": [{"rows": [{"cells": [
        {"image": {"url": "https://example.org/a.png"}}, {"text": ["Bassersdorf"]},
        {"image": {"url": "http://insecure.example/b.png"}}, {"text": ["Ticino Unihockey"]},
        {"text": ["3:2"]}, {"text": ["19.12.2026"]}, {"text": ["18:00"]},
        {"text": ["Turnhalle"]}]}]}]}}


def test_parse_games():
    games, next_page = su.parse_games(GAMES)
    assert next_page == 12 and len(games) == 1
    g = games[0]
    assert (g.game_id, g.home, g.away) == (1097295, "UHC Thun", "Ticino Unihockey")
    assert (g.date, g.time, g.place, g.league) == ("09.01.2027", "16:30", "MUR, Thun",
                                                   "Herren NLB Gruppe 1")
    assert g.when.year == 2027


def test_parse_detail_only_accepts_https_logos():
    g = su.parse_game_detail(DETAIL, 5)
    assert (g.home, g.away, g.league) == ("Bassersdorf", "Ticino Unihockey",
                                          "Herren GF NLB Gruppe 1 Runde 14 2026/27")
    assert g.home_logo == "https://example.org/a.png" and g.away_logo == ""


@pytest.mark.parametrize("junk", [{}, {"data": None}, {"data": {"regions": [{"rows": [{}]}]}},
                                  {"entries": [{"text": "x"}]}])
def test_parsers_survive_junk(junk):
    assert su.parse_games(junk) == ([], None)
    assert su.parse_dropdown(junk, "club_id") == []
    assert su.parse_current_season(junk) > 2000
    with pytest.raises(su.NetError):
        su.parse_game_detail(junk, 1)


def test_dead_connection_fails_fast(monkeypatch):
    """A server that accepts the connection but never answers must not hang."""
    import socket, threading, time
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    held = []
    threading.Thread(target=lambda: held.append(srv.accept()), daemon=True).start()
    monkeypatch.setattr(su, "SOCKET_TIMEOUT", 0.5)
    start = time.monotonic()
    with pytest.raises(su.NetError):
        su.fetch(f"http://127.0.0.1:{srv.getsockname()[1]}/clubs", deadline=1.0)
    assert time.monotonic() - start < 3
    srv.close()


def test_trickling_connection_hits_the_deadline(monkeypatch):
    """Data arriving byte by byte forever is cut off by the overall deadline."""
    import socket, threading, time
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)

    def serve():
        conn, _ = srv.accept()
        conn.recv(4096)
        conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n\r\n")
        try:
            for _ in range(200):
                conn.sendall(b" " * 20000)
                time.sleep(0.2)
        except OSError:
            pass

    threading.Thread(target=serve, daemon=True).start()
    start = time.monotonic()
    with pytest.raises(su.NetError):
        su.fetch(f"http://127.0.0.1:{srv.getsockname()[1]}/x", deadline=1.0)
    assert time.monotonic() - start < 4
    srv.close()


# -------------------------------------------------------------------- report
def test_report(tmp_path, monkeypatch):
    monkeypatch.setenv("UNISCORE_DATA", str(tmp_path))
    from uniscore import report
    from uniscore.core.engine import AWAY, HOME, Engine
    monkeypatch.setattr(report, "reports_dir", lambda: tmp_path)
    eng = Engine()
    eng.teams[HOME].name = "A <b>"
    eng.teams[AWAY].name = "B"
    eng.do_primary()
    eng.goal(HOME, "7", "9")
    eng.add_penalty(AWAY, "2", "4", "hooking")
    path = report.save_report(eng)
    text = path.read_text(encoding="utf-8")
    assert "A &lt;b&gt;" in text and "#7" in text and "1 : 0" in text
    assert path.with_suffix(".csv").exists()
    assert report.period_scores(eng) == [("1", 1, 0)]


# ------------------------------------------------------------ export / horn
def test_export_formats(tmp_path):
    import json
    from uniscore import report
    from uniscore.core.engine import AWAY, HOME, Engine
    eng = Engine()
    eng.teams[HOME].name, eng.teams[AWAY].name = "Lugano", "Chur"
    eng.do_primary()
    eng.goal(HOME, "7", "9")
    eng.add_penalty(AWAY, "2", "4")
    for ext in report.EXPORT_FORMATS:
        assert report.export(eng, tmp_path / f"game{ext}")
    csv_text = (tmp_path / "game.csv").read_text(encoding="utf-8-sig")
    assert "Lugano" in csv_text and "#7" in csv_text and csv_text.count("\n") == 3
    assert "1 : 0" in (tmp_path / "game.html").read_text(encoding="utf-8")
    data = json.loads((tmp_path / "game.json").read_text(encoding="utf-8"))
    assert data["score"] == [1, 0] and len(data["events"]) == 2
    assert Engine.from_dict(data["game"]).score(HOME) == 1      # can be loaded back
    assert not report.export(eng, tmp_path / "missing_folder" / "x.csv")


def test_horn_selection(tmp_path, monkeypatch):
    monkeypatch.setenv("UNISCORE_DATA", str(tmp_path))
    from uniscore import sound
    assert sound.is_playable_wav(str(sound.BUNDLED_HORN))
    sound.configure("classic")
    assert sound.horn_path() == sound.BUNDLED_HORN
    sound.configure("synth")
    assert sound.horn_path().parent == tmp_path and sound.is_playable_wav(str(sound.horn_path()))
    junk = tmp_path / "not_audio.wav"
    junk.write_text("hello")
    assert not sound.is_playable_wav(str(junk))
    sound.configure("custom", str(tmp_path / "gone.wav"))       # file vanished: fall back
    assert sound.horn_path() == sound.BUNDLED_HORN
    sound.configure("custom", str(sound.horn_path()))
    assert sound.horn_path() == sound.BUNDLED_HORN
    sound.configure("classic")
