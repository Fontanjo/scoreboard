import json

import pytest

from uniscore.core import engine as E
from uniscore.core.config import GameConfig, PRESETS, preset_config
from uniscore.core.engine import AWAY, HOME, Engine
from uniscore.core.timefmt import countdown_text, mmss, parse_clock


class Clock:
    """Drives an engine with a fake monotonic clock."""

    def __init__(self, eng):
        self.eng, self.now, self.signals = eng, 100.0, []
        eng.tick(self.now)

    def run(self, seconds, step=0.05):
        end = self.now + seconds
        while self.now < end - 1e-9:
            self.now = min(end, self.now + step)
            self.signals += self.eng.tick(self.now)


def make(**kw):
    cfg = GameConfig(**kw)
    eng = Engine(cfg)
    return eng, Clock(eng)


def started(**kw):
    eng, clk = make(**kw)
    assert eng.do_primary() == "start_game"
    return eng, clk


# ---------------------------------------------------------------- formatting
def test_formatting():
    assert mmss(125) == "2:05"
    assert mmss(59.2, round_up=True) == "1:00"
    assert countdown_text(1200, tenths=True) == "20:00"
    assert countdown_text(60, tenths=True) == "1:00"
    assert countdown_text(59.94, tenths=True) == "59.9"
    assert countdown_text(0.04, tenths=True) == "0.0"
    assert countdown_text(0.04, tenths=False) == "0:01"
    assert countdown_text(0, tenths=False) == "0:00"


@pytest.mark.parametrize("text,expected", [
    ("12:34", 754), ("5.07", 307), ("1234", 754), ("45", 45), ("0:00", 0),
    ("abc", None), ("1:75", None), ("", None)])
def test_parse_clock(text, expected):
    assert parse_clock(text) == expected


# --------------------------------------------------------------------- clock
def test_one_press_starts_the_game():
    eng, clk = started()
    assert (eng.phase, eng.period, eng.running) == (E.PERIOD, 1, True)
    clk.run(65)
    assert eng.clock_text() == "18:55"
    assert eng.do_primary() == "stop"
    clk.run(30)
    assert eng.clock_text() == "18:55"


def test_clock_is_exact_regardless_of_tick_rate():
    a, ca = started()
    b, cb = started()
    ca.run(300, step=0.05)
    cb.run(300, step=7.3)
    assert a.elapsed == pytest.approx(b.elapsed) == pytest.approx(300)


def test_count_up():
    eng, clk = started(count_down=False)
    clk.run(75)
    assert eng.clock_text() == "1:15"


def test_period_end_horn_and_automatic_break():
    eng, clk = started(period_seconds=60, break_seconds=30)
    clk.run(61)
    assert clk.signals == ["horn"]
    assert (eng.phase, eng.period, eng.running) == (E.BREAK, 1, True)
    assert eng.primary() == "start_period"
    clk.run(31)  # break runs out by itself -> next period, waiting
    assert (eng.phase, eng.period, eng.running) == (E.PERIOD, 2, False)
    assert clk.signals == ["horn", "beep"]
    assert eng.primary() == "start"


def test_starting_next_period_cuts_the_break_short():
    eng, clk = started(period_seconds=60, break_seconds=600)
    clk.run(61)
    assert eng.do_primary() == "start_period"
    assert (eng.phase, eng.period, eng.running) == (E.PERIOD, 2, True)


def test_no_auto_break():
    eng, clk = started(period_seconds=60, auto_break=False)
    clk.run(61)
    assert (eng.phase, eng.running) == (E.PERIOD, False)
    assert eng.do_primary() == "to_break"
    assert (eng.phase, eng.running) == (E.BREAK, True)


def test_game_ends_after_last_period():
    eng, clk = started(periods=2, period_seconds=60, break_seconds=0)
    clk.run(61)
    assert eng.do_primary() == "to_period"
    eng.do_primary()
    eng.goal(HOME)
    clk.run(61)
    assert eng.primary() == "end_game"
    eng.do_primary()
    assert eng.phase == E.FINISHED and eng.primary() == "none"


def test_any_structure():
    eng, clk = started(periods=4, period_seconds=30, break_seconds=5)
    for expected in (2, 3, 4):
        clk.run(36)
        assert eng.period == expected
        eng.do_primary()
    clk.run(31)
    assert eng.primary() == "end_game"


# ------------------------------------------------------- overtime / shootout
def tied_regulation(**kw):
    eng, clk = started(periods=1, period_seconds=60, **kw)
    clk.run(61)
    return eng, clk


def test_overtime_sudden_death():
    eng, clk = tied_regulation(overtime_seconds=120, overtime_break_seconds=10, shootout=True)
    assert (eng.phase, eng.running) == (E.BREAK, True)   # break before overtime
    assert eng.do_primary() == "start_overtime"
    assert (eng.phase, eng.running) == (E.OVERTIME, True)
    clk.run(40)
    eng.goal(AWAY)
    assert not eng.running and eng.decided
    assert eng.primary() == "end_game"
    assert eng.events[-1].seg == "OT"
    assert eng.events[-1].game_seconds == pytest.approx(100)


def test_shootout_winner_gets_a_goal():
    eng, clk = tied_regulation(overtime_seconds=60, overtime_break_seconds=0, shootout=True)
    assert eng.do_primary() == "to_overtime"
    eng.do_primary()
    clk.run(61)
    assert eng.do_primary() == "to_shootout"
    for team, scored in ((HOME, True), (AWAY, False), (HOME, False), (AWAY, False)):
        eng.shot(team, scored)
    eng.do_primary()
    assert eng.phase == E.FINISHED
    assert (eng.score(HOME), eng.score(AWAY)) == (1, 0)


def test_no_overtime_when_not_tied():
    eng, clk = started(periods=1, period_seconds=60, overtime_seconds=60, shootout=True)
    eng.goal(HOME)
    clk.run(61)
    assert eng.primary() == "end_game"


# ----------------------------------------------------------------- penalties
def test_penalty_runs_only_with_the_clock():
    eng, clk = started()
    eng.add_penalty(HOME, "2", "7")
    clk.run(30)
    eng.stop()
    clk.run(100)
    assert eng.penalty_rows(HOME)[0]["time"] == "1:30"
    eng.start()
    clk.run(91)
    assert eng.penalties == []


def test_goal_ends_minor_only_when_short_handed():
    eng, clk = started()
    eng.add_penalty(HOME, "2", "7")
    clk.run(10)
    eng.goal(HOME)                       # penalised team scores: nothing happens
    assert len(eng.penalties) == 1
    eng.goal(AWAY)
    assert eng.penalties == []


def test_equal_strength_goal_does_not_end_penalties():
    eng, clk = started()
    eng.add_penalty(HOME, "2")
    eng.add_penalty(AWAY, "2")
    eng.goal(AWAY)
    assert len(eng.penalties) == 2


def test_five_minutes_survive_goals():
    eng, clk = started()
    eng.add_penalty(HOME, "5")  # legacy type
    eng.goal(AWAY)
    assert len(eng.penalties) == 1


def test_double_minor():
    eng, clk = started()
    eng.add_penalty(HOME, "2+2", "9")
    clk.run(30)
    eng.goal(AWAY)                       # first 2' ends, second starts in full
    assert eng.penalty_rows(HOME)[0]["time"] == "2:00"
    eng.goal(AWAY)
    assert eng.penalties == []


def test_small_field_runs_one_penalty_at_a_time():
    eng, clk = started(max_concurrent_penalties=1)
    eng.add_penalty(HOME, "2", "1")
    eng.add_penalty(HOME, "2", "2")
    assert [r["waiting"] for r in eng.penalty_rows(HOME)] == [False, True]
    eng.goal(AWAY)
    assert [r["player"] for r in eng.penalty_rows(HOME)] == ["2"]


def test_third_penalty_waits_for_a_free_slot():
    eng, clk = started()
    eng.add_penalty(HOME, "2", "1")
    clk.run(20)
    eng.add_penalty(HOME, "2", "2")
    eng.add_penalty(HOME, "2", "3")
    rows = eng.penalty_rows(HOME)
    assert [r["waiting"] for r in rows] == [False, False, True]
    clk.run(101, step=3.7)               # first one expires at 120 s
    rows = eng.penalty_rows(HOME)
    assert [r["player"] for r in rows] == ["2", "3"]
    assert rows[1]["waiting"] is False
    assert rows[1]["time"] == "1:59"      # started exactly when the slot freed


def test_personal_penalty_follows_the_minor_and_ignores_goals():
    eng, clk = started()
    eng.add_penalty(HOME, "2+10", "4")
    clk.run(121)
    row = eng.penalty_rows(HOME)[0]
    assert row["personal"] and row["time"] == "9:59"
    eng.goal(AWAY)
    assert len(eng.penalties) == 1


def test_penalties_carry_over_periods_but_not_through_breaks():
    eng, clk = started(period_seconds=60, break_seconds=30)
    clk.run(30)
    eng.add_penalty(AWAY, "2")
    clk.run(31)                          # 30 s served, then break
    clk.run(20)
    assert eng.penalty_rows(AWAY)[0]["time"] == "1:30"


# ------------------------------------------------------------------ timeouts
def test_timeout():
    eng, clk = started()
    clk.run(5)
    assert eng.start_timeout(HOME)
    assert not eng.running and eng.timeout_team == HOME
    assert not eng.start_timeout(HOME)   # only one per team
    clk.run(31)
    assert eng.timeout_team == "" and "beep" in clk.signals


def test_starting_the_clock_ends_the_timeout():
    eng, clk = started()
    eng.start_timeout(AWAY)
    eng.start()
    assert eng.timeout_team == ""


# ---------------------------------------------------------------------- undo
def test_undo_goal_restores_ended_penalty():
    eng, clk = started()
    eng.add_penalty(HOME, "2", "7")
    clk.run(45)
    eng.goal(AWAY)
    assert eng.penalties == []
    assert eng.undo_last().kind == "goal"
    assert eng.score(AWAY) == 0
    assert eng.penalty_rows(HOME)[0]["time"] == "1:15"


def test_undo_penalty_and_timeout():
    eng, clk = started()
    eng.add_penalty(HOME, "5")
    eng.undo_last()
    assert eng.penalties == []
    eng.start_timeout(HOME)
    eng.undo_last()
    assert eng.timeouts_left(HOME) == 1 and eng.timeout_team == ""


def test_score_correction():
    eng, clk = started()
    eng.goal(HOME)
    eng.goal(AWAY)
    eng.goal(HOME)
    assert eng.remove_last_goal(HOME)
    assert (eng.score(HOME), eng.score(AWAY)) == (1, 1)
    assert not eng.remove_last_goal(HOME) or eng.score(HOME) == 0


def test_event_details_can_be_filled_in_later():
    eng, clk = started()
    ev = eng.goal(HOME)
    eng.edit_event(ev.id, player="12", assist="8")
    assert (eng.events[-1].player, eng.events[-1].assist) == ("12", "8")
    pen = eng.add_penalty(AWAY, "2")
    eng.edit_event(eng.events[-1].id, player="33", reason="hooking")
    assert pen.player == "33"


# --------------------------------------------------------------- persistence
def test_save_and_restore_roundtrip():
    eng, clk = started(period_seconds=600)
    eng.teams[HOME].name = "Lugano"
    eng.goal(HOME, "10")
    eng.add_penalty(AWAY, "2+10", "5")
    eng.start_timeout(AWAY)
    eng.start()
    clk.run(42)
    data = json.loads(json.dumps(eng.to_dict()))
    back = Engine.from_dict(data)
    assert back.running is False          # never resumes a running clock
    assert back.snapshot()["home"] == eng.snapshot()["home"]
    assert back.snapshot()["away"] == eng.snapshot()["away"]
    assert back.clock_text() == eng.clock_text()
    assert back.game_seconds == pytest.approx(eng.game_seconds)
    c2 = Clock(back)
    back.start()
    c2.run(80)
    assert back.penalty_rows(AWAY)[0]["personal"]


def test_presets_are_valid():
    assert len({p.id for p in PRESETS}) == len(PRESETS)
    for p in PRESETS:
        cfg = preset_config(p.id)
        assert cfg.preset_id == p.id and cfg.periods >= 1
        Engine(cfg).do_primary()
