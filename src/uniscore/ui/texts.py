"""Translated, human-readable descriptions shared by the UI and the report."""

from __future__ import annotations

from ..core.config import GameConfig
from ..core.engine import (AWAY, BREAK, FINISHED, HOME, OVERTIME, PERIOD, PREGAME, SHOOTOUT,
                           Engine, Event)
from ..core.timefmt import mmss
from ..i18n import tr


def team_name(engine: Engine, team: str, short: bool = False) -> str:
    t = engine.teams[team]
    if short and t.short:
        return t.short
    return t.name or tr("home" if team == HOME else "away")


def penalty_label(code: str) -> str:
    return {"2": "2'", "2+2": "2'+2'", "2+10": "2'+10'", "5": "5'",
            "tm": tr("pen_tm"), "match": tr("pen_match")}.get(code, code)


def penalty_long(code: str) -> str:
    return {"2": tr("pen_2_long"), "2+2": tr("pen_22_long"), "2+10": tr("pen_210_long"),
            "5": tr("pen_5_long"), "tm": tr("pen_tm_long"),
            "match": tr("pen_match_long")}.get(code, code)


def describe_config(cfg: GameConfig) -> str:
    parts = [f"{cfg.periods} × {mmss(cfg.period_seconds)}"]
    if cfg.periods > 1 and cfg.break_seconds:
        parts.append(tr("cfg_sum_break", t=mmss(cfg.break_seconds)))
    if cfg.overtime_seconds:
        parts.append(tr("cfg_sum_overtime", t=mmss(cfg.overtime_seconds)))
    if cfg.shootout:
        parts.append(tr("cfg_sum_shootout"))
    parts.append(tr("cfg_sum_small") if cfg.max_concurrent_penalties == 1 else tr("cfg_sum_large"))
    if cfg.timeouts_per_team == 0:
        parts.append(tr("cfg_sum_no_timeout"))
    return "  ·  ".join(parts)


def phase_text(engine: Engine) -> str:
    phase = engine.phase
    if phase == PREGAME:
        return tr("phase_pregame")
    if phase == PERIOD:
        return tr("phase_period", n=engine.period, of=engine.config.periods)
    if phase == BREAK:
        return tr("phase_break")
    if phase == OVERTIME:
        return tr("phase_overtime")
    if phase == SHOOTOUT:
        return tr("phase_shootout")
    return tr("phase_finished")


def step_text(step: tuple[str, int]) -> str:
    phase, period = step
    if phase == PERIOD:
        return tr("step_period", n=period)
    return {BREAK: tr("phase_break"), OVERTIME: tr("phase_overtime"),
            SHOOTOUT: tr("phase_shootout"), FINISHED: tr("step_end")}.get(phase, phase)


def primary_text(engine: Engine) -> str:
    action = engine.primary()
    nxt = engine.next_step()
    return {
        "start": tr("btn_start"), "stop": tr("btn_stop"),
        "start_game": tr("btn_start_game"),
        "start_period": tr("btn_start_period", n=nxt[1]),
        "start_overtime": tr("btn_start_overtime"),
        "to_break": tr("btn_to_break"), "to_period": tr("btn_to_period", n=nxt[1]),
        "to_overtime": tr("btn_to_overtime"), "to_shootout": tr("btn_to_shootout"),
        "end_game": tr("btn_end_game"), "none": tr("phase_finished"),
    }[action]


def seg_text(seg: str) -> str:
    return {"OT": tr("seg_ot"), "SO": tr("seg_so"), "PRE": "–", "END": "–"}.get(seg, seg)


def event_text(engine: Engine, ev: Event) -> str:
    """One-line description of an event, without time and team."""
    if ev.kind == "goal":
        if ev.extra.get("shootout"):
            return tr("ev_goal_shootout")
        text = tr("ev_goal")
        if ev.player:
            text += f"  #{ev.player}"
        if ev.assist:
            text += f"  ({tr('ev_assist')} #{ev.assist})"
        return text
    if ev.kind == "penalty":
        text = f"{tr('ev_penalty')} {penalty_label(ev.code)}"
        if ev.player:
            text += f"  #{ev.player}"
        if ev.reason:
            text += f"  – {ev.reason}"
        return text
    if ev.kind == "timeout":
        return tr("ev_timeout")
    if ev.kind == "shot":
        return tr("ev_shot_goal") if ev.extra.get("scored") else tr("ev_shot_miss")
    if ev.kind == "period_end":
        return tr("ev_period_end")
    return ev.kind


def running_scores(engine: Engine) -> dict[int, str]:
    """Score after each goal event, keyed by event id."""
    out, h, a = {}, 0, 0
    for ev in engine.events:
        if ev.kind == "goal":
            if ev.team == HOME:
                h += 1
            elif ev.team == AWAY:
                a += 1
            out[ev.id] = f"{h}:{a}"
    return out
