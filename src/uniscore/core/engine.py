"""The game engine: clock, phases, score, penalties, time-outs, event log.

Pure Python, no UI and no real clock inside: time is fed in through
``tick(now)``, which makes every rule testable and deterministic.
"""

from __future__ import annotations

import datetime as _dt
from dataclasses import asdict, dataclass, field

from .config import MINOR_SECONDS, PENALTY_TYPES, GameConfig
from .timefmt import countdown_text, countup_text, mmss

HOME, AWAY = "home", "away"
TEAMS = (HOME, AWAY)

PREGAME, PERIOD, BREAK, OVERTIME, SHOOTOUT, FINISHED = (
    "pregame", "period", "break", "overtime", "shootout", "finished")
PLAY_PHASES = (PERIOD, OVERTIME)

_EPS = 1e-9


def other(team: str) -> str:
    return AWAY if team == HOME else HOME


@dataclass
class Team:
    name: str = ""
    short: str = ""
    color: str = "#1f4e9c"
    logo: str = ""  # path to an image file, optional


@dataclass
class Segment:
    seconds: int
    personal: bool = False


@dataclass
class Penalty:
    id: int
    team: str
    code: str
    player: str
    segments: list[Segment]
    remaining: float

    @property
    def personal(self) -> bool:
        return self.segments[0].personal

    @property
    def total_remaining(self) -> float:
        return self.remaining + sum(s.seconds for s in self.segments[1:])


@dataclass
class Event:
    id: int
    kind: str            # goal | penalty | timeout | shot | period_end
    team: str = ""
    seg: str = ""        # "1", "2", ... "OT", "SO", "PRE"
    game_seconds: float = 0.0
    player: str = ""
    assist: str = ""
    code: str = ""       # penalty code
    reason: str = ""
    wall: str = ""
    extra: dict = field(default_factory=dict)


class Engine:
    def __init__(self, config: GameConfig | None = None,
                 home: Team | None = None, away: Team | None = None):
        self.config = config or GameConfig()
        self.teams: dict[str, Team] = {
            HOME: home or Team(color="#1f4e9c"),
            AWAY: away or Team(color="#b3261e"),
        }
        self.phase = PREGAME
        self.period = 0
        self.elapsed = 0.0
        self.length = float(self.config.warmup_seconds)
        self.running = False
        self.decided = False            # sudden-death goal scored
        self.penalties: list[Penalty] = []
        self.timeouts_used = {HOME: 0, AWAY: 0}
        self.timeout_team = ""
        self.timeout_remaining = 0.0
        self.events: list[Event] = []
        self.shots: dict[str, list[bool]] = {HOME: [], AWAY: []}
        self.shootout_awarded = False
        self.revision = 0               # bumped on every structural change
        self._next_id = 1
        self._base = 0.0                # game seconds before the current segment
        self._last_game_seconds = 0.0
        self._last_now: float | None = None

    # ------------------------------------------------------------------ time
    def tick(self, now: float) -> list[str]:
        """Advance to monotonic time ``now``. Returns signals: 'horn', 'beep'."""
        if self._last_now is None:
            self._last_now = now
            return []
        dt = now - self._last_now
        self._last_now = now
        if dt <= 0:
            return []
        signals: list[str] = []
        if self.timeout_team:
            self.timeout_remaining -= dt
            if self.timeout_remaining <= _EPS:
                self.timeout_team = ""
                self.timeout_remaining = 0.0
                signals.append("beep")
                self._changed()
        if self.running:
            step = min(dt, self.length - self.elapsed) if self.length > 0 else dt
            step = max(0.0, step)
            self.elapsed += step
            if self.phase in PLAY_PHASES:
                self._run_penalties(step)
            if self.length > 0 and self.elapsed >= self.length - _EPS:
                self.elapsed = self.length
                self.running = False
                signals += self._segment_finished()
                self._changed()
        return signals

    def _segment_finished(self) -> list[str]:
        cfg = self.config
        if self.phase == PREGAME:
            self._enter(PERIOD, 1)
            return ["beep"]
        if self.phase == BREAK:
            if self.period < cfg.periods:
                self._enter(PERIOD, self.period + 1)
            else:
                self._enter(OVERTIME, 1)
            return ["beep"]
        signals = ["horn"] if cfg.horn else []
        self._log("period_end")
        if cfg.auto_break and self.phase == PERIOD:
            nxt = self.next_step()
            if nxt[0] == BREAK:
                self._enter(*nxt)
                self.running = True
        return signals

    # ---------------------------------------------------------------- phases
    @property
    def tied(self) -> bool:
        return self.score(HOME) == self.score(AWAY)

    @property
    def segment_over(self) -> bool:
        return self.length > 0 and self.elapsed >= self.length - _EPS

    def _break_length(self, after_period: int) -> int:
        cfg = self.config
        return cfg.break_seconds if after_period < cfg.periods else cfg.overtime_break_seconds

    def next_step(self) -> tuple[str, int]:
        """The phase that naturally follows the current one."""
        cfg = self.config
        if self.phase == PREGAME:
            return (PERIOD, 1)
        if self.phase == PERIOD:
            if self.period < cfg.periods:
                if cfg.break_seconds > 0:
                    return (BREAK, self.period)
                return (PERIOD, self.period + 1)
            if self.tied and cfg.overtime_seconds > 0:
                if cfg.overtime_break_seconds > 0:
                    return (BREAK, self.period)
                return (OVERTIME, 1)
            if self.tied and cfg.shootout:
                return (SHOOTOUT, 0)
            return (FINISHED, 0)
        if self.phase == BREAK:
            if self.period < cfg.periods:
                return (PERIOD, self.period + 1)
            return (OVERTIME, 1)
        if self.phase == OVERTIME:
            if self.tied and cfg.shootout:
                return (SHOOTOUT, 0)
            return (FINISHED, 0)
        return (FINISHED, 0)

    def _enter(self, phase: str, period: int = 0) -> None:
        cfg = self.config
        if self.phase in PLAY_PHASES:
            self._last_game_seconds = self._base + self.elapsed
        self.running = False
        self.elapsed = 0.0
        self.timeout_team = ""
        self.timeout_remaining = 0.0
        self.phase = phase
        if phase == PREGAME:
            self.period, self.length = 0, float(cfg.warmup_seconds)
        elif phase == PERIOD:
            self.period, self.length = period, float(cfg.period_seconds)
            self._base = (period - 1) * cfg.period_seconds
            self.decided = False
        elif phase == BREAK:
            self.period, self.length = period, float(self._break_length(period))
        elif phase == OVERTIME:
            self.period, self.length = cfg.periods + 1, float(cfg.overtime_seconds)
            self._base = cfg.periods * cfg.period_seconds
            self.decided = False
        else:  # SHOOTOUT, FINISHED
            self.length = 0.0
        self._changed()

    def goto(self, phase: str, period: int = 0) -> None:
        """Manual jump (corrections)."""
        if phase == FINISHED:
            self.finish()
        else:
            self._enter(phase, period)

    def advance(self) -> None:
        """Move to the next natural phase. Breaks start counting immediately."""
        nxt = self.next_step()
        if nxt[0] == FINISHED:
            self.finish()
            return
        self._enter(*nxt)
        if nxt[0] == BREAK:
            self.running = True

    def finish(self) -> None:
        if self.phase == SHOOTOUT and not self.shootout_awarded:
            h, a = sum(self.shots[HOME]), sum(self.shots[AWAY])
            if h != a:
                self.shootout_awarded = True
                self._log("goal", HOME if h > a else AWAY, extra={"shootout": True})
        self._enter(FINISHED)

    # ------------------------------------------------- the one big button
    def primary(self) -> str:
        """What the main button does right now (the UI maps it to a label)."""
        if self.phase == FINISHED:
            return "none"
        if self.phase == SHOOTOUT:
            return "end_game"
        if self.phase == PREGAME:
            return "start_game"
        if self.phase == BREAK:
            return "start_period" if self.period < self.config.periods else "start_overtime"
        if self.running:
            return "stop"
        if self.segment_over or self.decided:
            return {BREAK: "to_break", PERIOD: "to_period", OVERTIME: "to_overtime",
                    SHOOTOUT: "to_shootout", FINISHED: "end_game"}[self.next_step()[0]]
        return "start"

    def do_primary(self) -> str:
        action = self.primary()
        if action == "start":
            self.start()
        elif action == "stop":
            self.stop()
        elif action in ("start_game", "start_period", "start_overtime"):
            self._enter(*self.next_step())
            self.start()
        elif action in ("to_break", "to_period", "to_overtime", "to_shootout"):
            self.advance()
        elif action == "end_game":
            self.finish()
        return action

    # ----------------------------------------------------------------- clock
    def start(self) -> None:
        if self.phase in (SHOOTOUT, FINISHED) or self.running:
            return
        if self.length > 0 and self.segment_over:
            return
        if self.phase == PREGAME and self.length <= 0:
            return
        self.running = True
        self.timeout_team = ""
        self.timeout_remaining = 0.0
        self._changed()

    def stop(self) -> None:
        if self.running:
            self.running = False
            self._changed()

    def set_elapsed(self, elapsed: float) -> None:
        hi = self.length if self.length > 0 else elapsed
        self.elapsed = min(max(0.0, elapsed), hi)
        self._changed()

    def set_remaining(self, remaining: float) -> None:
        self.set_elapsed(self.length - remaining)

    def adjust_clock(self, delta_elapsed: float) -> None:
        self.set_elapsed(self.elapsed + delta_elapsed)

    @property
    def remaining(self) -> float:
        return max(0.0, self.length - self.elapsed)

    @property
    def game_seconds(self) -> float:
        if self.phase in PLAY_PHASES:
            return self._base + self.elapsed
        return self._last_game_seconds

    def seg_label(self) -> str:
        if self.phase == PREGAME:
            return "PRE"
        if self.phase == SHOOTOUT:
            return "SO"
        if self.phase == OVERTIME or self.period > self.config.periods:
            return "OT"
        if self.phase == FINISHED:
            return self.events[-1].seg if self.events else "END"
        return str(self.period)

    def clock_text(self) -> str:
        cfg = self.config
        if self.phase in PLAY_PHASES:
            if cfg.count_down:
                return countdown_text(self.remaining, tenths=cfg.show_tenths)
            return countup_text(self.elapsed)
        if self.phase == BREAK or (self.phase == PREGAME and self.length > 0):
            return countdown_text(self.remaining, tenths=False)
        return ""

    # ----------------------------------------------------------------- score
    def score(self, team: str) -> int:
        return sum(1 for e in self.events if e.kind == "goal" and e.team == team)

    def goal(self, team: str, player: str = "", assist: str = "") -> Event:
        ev = self._log("goal", team, player=player, assist=assist)
        if self.phase in PLAY_PHASES:
            if self.config.goal_ends_minor:
                self._end_minor_on_goal(team, ev)
            if self.phase == OVERTIME and self.config.sudden_death:
                self.running = False
                self.decided = True
        return ev

    def remove_last_goal(self, team: str) -> bool:
        for ev in reversed(self.events):
            if ev.kind == "goal" and ev.team == team:
                self.delete_event(ev.id)
                return True
        return False

    # ------------------------------------------------------------- penalties
    def active_penalties(self, team: str) -> list[Penalty]:
        """Penalties whose time is currently being served."""
        out, slots = [], self.config.max_concurrent_penalties
        for p in self.penalties:
            if p.team != team:
                continue
            if p.personal:
                out.append(p)
            elif slots > 0:
                out.append(p)
                slots -= 1
        return out

    def _bench_running(self, team: str) -> list[Penalty]:
        return [p for p in self.active_penalties(team) if not p.personal]

    def add_penalty(self, team: str, code: str, player: str = "", reason: str = "") -> Penalty:
        segs = [Segment(s, personal) for s, personal in PENALTY_TYPES[code]]
        pen = Penalty(self._take_id(), team, code, player, segs, float(segs[0].seconds))
        self.penalties.append(pen)
        self._log("penalty", team, player=player, code=code, reason=reason,
                  extra={"penalty_id": pen.id})
        return pen

    def remove_penalty(self, penalty_id: int) -> None:
        self.penalties = [p for p in self.penalties if p.id != penalty_id]
        self._changed()

    def adjust_penalty(self, penalty_id: int, delta: float) -> None:
        for p in self.penalties:
            if p.id == penalty_id:
                p.remaining = max(1.0, p.remaining + delta)
        self._changed()

    def _run_penalties(self, step: float) -> None:
        left = step
        while left > _EPS:
            active = self.active_penalties(HOME) + self.active_penalties(AWAY)
            if not active:
                return
            chunk = min(left, min(p.remaining for p in active))
            for p in active:
                p.remaining -= chunk
            left -= chunk
            expired = [p for p in active if p.remaining <= _EPS]
            for p in expired:
                self._end_segment(p)
            if expired:
                self._changed()

    def _end_segment(self, pen: Penalty) -> None:
        pen.segments.pop(0)
        if pen.segments:
            pen.remaining = float(pen.segments[0].seconds)
        else:
            self.penalties = [p for p in self.penalties if p.id != pen.id]

    def _end_minor_on_goal(self, scoring_team: str, ev: Event) -> None:
        conceding = other(scoring_team)
        theirs = self._bench_running(conceding)
        if len(theirs) <= len(self._bench_running(scoring_team)):
            return  # not short-handed
        minors = [p for p in theirs if p.segments[0].seconds <= MINOR_SECONDS]
        if not minors:
            return
        pen = min(minors, key=lambda p: p.remaining)
        ev.extra["ended_penalty"] = _penalty_to_dict(pen)
        ev.extra["ended_index"] = self.penalties.index(pen)
        self._end_segment(pen)

    # -------------------------------------------------------------- time-out
    def timeouts_left(self, team: str) -> int:
        return max(0, self.config.timeouts_per_team - self.timeouts_used[team])

    def start_timeout(self, team: str) -> bool:
        if self.phase not in PLAY_PHASES or self.timeouts_left(team) <= 0:
            return False
        self.running = False
        self.timeouts_used[team] += 1
        self.timeout_team = team
        self.timeout_remaining = float(self.config.timeout_seconds)
        self._log("timeout", team)
        return True

    def cancel_timeout(self) -> None:
        if self.timeout_team:
            self.timeout_team = ""
            self.timeout_remaining = 0.0
            self._changed()

    # -------------------------------------------------------------- shootout
    def shot(self, team: str, scored: bool) -> None:
        self.shots[team].append(bool(scored))
        self._log("shot", team, extra={"scored": bool(scored)})

    # ------------------------------------------------------------ event log
    def _take_id(self) -> int:
        self._next_id += 1
        return self._next_id - 1

    def _log(self, kind: str, team: str = "", **kw) -> Event:
        ev = Event(self._take_id(), kind, team, seg=self.seg_label(),
                   game_seconds=self.game_seconds,
                   wall=_dt.datetime.now().isoformat(timespec="seconds"), **kw)
        self.events.append(ev)
        self._changed()
        return ev

    def event(self, event_id: int) -> Event | None:
        return next((e for e in self.events if e.id == event_id), None)

    def edit_event(self, event_id: int, **changes) -> None:
        ev = self.event(event_id)
        if not ev:
            return
        for key in ("player", "assist", "reason"):
            if key in changes:
                setattr(ev, key, str(changes[key]))
        if ev.kind == "penalty" and "player" in changes:
            for p in self.penalties:
                if p.id == ev.extra.get("penalty_id"):
                    p.player = ev.player
        self._changed()

    def delete_event(self, event_id: int) -> Event | None:
        ev = self.event(event_id)
        if not ev:
            return None
        self.events.remove(ev)
        if ev.kind == "goal":
            ended = ev.extra.get("ended_penalty")
            if ended and not any(p.id == ended["id"] and len(p.segments) == len(ended["segments"])
                                 for p in self.penalties):
                self.penalties = [p for p in self.penalties if p.id != ended["id"]]
                idx = min(ev.extra.get("ended_index", 0), len(self.penalties))
                self.penalties.insert(idx, _penalty_from_dict(ended))
            if ev.extra.get("shootout"):
                self.shootout_awarded = False
            if self.phase == OVERTIME:
                self.decided = False
        elif ev.kind == "penalty":
            self.penalties = [p for p in self.penalties if p.id != ev.extra.get("penalty_id")]
        elif ev.kind == "timeout":
            self.timeouts_used[ev.team] = max(0, self.timeouts_used[ev.team] - 1)
            if self.timeout_team == ev.team:
                self.timeout_team, self.timeout_remaining = "", 0.0
        elif ev.kind == "shot":
            if self.shots[ev.team]:
                self.shots[ev.team].pop()
        self._changed()
        return ev

    def last_undoable(self) -> Event | None:
        for ev in reversed(self.events):
            if ev.kind in ("goal", "penalty", "timeout", "shot"):
                return ev
        return None

    def undo_last(self) -> Event | None:
        ev = self.last_undoable()
        return self.delete_event(ev.id) if ev else None

    def _changed(self) -> None:
        self.revision += 1

    # ------------------------------------------------------------- snapshot
    def penalty_rows(self, team: str) -> list[dict]:
        active = {p.id for p in self.active_penalties(team)}
        rows = []
        for p in self.penalties:
            if p.team == team:
                rows.append({
                    "id": p.id, "player": p.player, "code": p.code,
                    "time": mmss(p.remaining, round_up=True),
                    "waiting": p.id not in active, "personal": p.personal,
                })
        return rows

    def snapshot(self) -> dict:
        """Everything the public display needs, as plain values."""
        snap = {
            "phase": self.phase, "period": self.period,
            "periods": self.config.periods, "competition": self.config.competition,
            "clock": self.clock_text(), "running": self.running,
            "segment_over": self.segment_over, "decided": self.decided,
            "timeout_team": self.timeout_team,
            "timeout": mmss(self.timeout_remaining, round_up=True) if self.timeout_team else "",
        }
        for t in TEAMS:
            team = self.teams[t]
            snap[t] = {
                "name": team.name, "short": team.short, "color": team.color,
                "logo": team.logo, "score": self.score(t),
                "penalties": self.penalty_rows(t),
                "timeouts_left": self.timeouts_left(t),
                "shots": list(self.shots[t]),
            }
        return snap

    # -------------------------------------------------------- serialization
    def to_dict(self) -> dict:
        return {
            "version": 1,
            "config": self.config.to_dict(),
            "teams": {t: asdict(self.teams[t]) for t in TEAMS},
            "phase": self.phase, "period": self.period,
            "elapsed": self.elapsed, "length": self.length,
            "decided": self.decided,
            "penalties": [_penalty_to_dict(p) for p in self.penalties],
            "timeouts_used": dict(self.timeouts_used),
            "events": [asdict(e) for e in self.events],
            "shots": {t: list(self.shots[t]) for t in TEAMS},
            "shootout_awarded": self.shootout_awarded,
            "next_id": self._next_id, "base": self._base,
            "last_game_seconds": self._last_game_seconds,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Engine":
        """Restore a saved game. The clock always comes back *stopped*."""
        eng = cls(GameConfig.from_dict(data.get("config", {})))
        for t in TEAMS:
            eng.teams[t] = Team(**{k: v for k, v in data.get("teams", {}).get(t, {}).items()
                                   if k in Team.__dataclass_fields__})
        eng.phase = data.get("phase", PREGAME)
        eng.period = int(data.get("period", 0))
        eng.elapsed = float(data.get("elapsed", 0.0))
        eng.length = float(data.get("length", 0.0))
        eng.decided = bool(data.get("decided", False))
        eng.penalties = [_penalty_from_dict(p) for p in data.get("penalties", [])]
        eng.timeouts_used = {t: int(data.get("timeouts_used", {}).get(t, 0)) for t in TEAMS}
        eng.events = [Event(**e) for e in data.get("events", [])]
        eng.shots = {t: [bool(x) for x in data.get("shots", {}).get(t, [])] for t in TEAMS}
        eng.shootout_awarded = bool(data.get("shootout_awarded", False))
        eng._next_id = int(data.get("next_id", 1))
        eng._base = float(data.get("base", 0.0))
        eng._last_game_seconds = float(data.get("last_game_seconds", 0.0))
        return eng


def _penalty_to_dict(p: Penalty) -> dict:
    return {"id": p.id, "team": p.team, "code": p.code, "player": p.player,
            "segments": [[s.seconds, s.personal] for s in p.segments],
            "remaining": p.remaining}


def _penalty_from_dict(d: dict) -> Penalty:
    return Penalty(d["id"], d["team"], d["code"], d.get("player", ""),
                   [Segment(int(s), bool(personal)) for s, personal in d["segments"]],
                   float(d["remaining"]))
