"""Game structure: configuration, penalty types and ready-made presets.

Everything about *how a game is played* lives here, so any structure
(2 periods, 3 periods, overtime of X minutes, running clock, ...) is just a
different ``GameConfig``.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields

# --- penalty types ---------------------------------------------------------
# code -> list of (seconds, personal). A *personal* segment does not reduce
# the number of players on the field, is never ended by a goal and does not
# occupy one of the team's penalty "slots".
PENALTY_TYPES: dict[str, list[tuple[int, bool]]] = {
    "2": [(120, False)],                    # minor bench penalty
    "2+2": [(120, False), (120, False)],    # major bench penalty (two units)
    "2+10": [(120, False), (600, True)],    # minor + 10' personal penalty
    "tm": [(120, False), (120, False)],     # technical match penalty (with a major)
    "match": [(120, False), (120, False)],  # match penalty (with a major)
    "5": [(300, False)],                    # legacy 5' (rules before 2026), off by default
}
PENALTY_ORDER = ["2", "2+2", "2+10", "tm", "match", "5"]
MINOR_SECONDS = 120  # segments up to this length end when the opponent scores


@dataclass
class GameConfig:
    preset_id: str = "custom"
    competition: str = ""            # free text shown on the display (league, round...)
    periods: int = 3
    period_seconds: int = 20 * 60
    break_seconds: int = 10 * 60
    overtime_seconds: int = 0        # 0 = no overtime
    overtime_break_seconds: int = 2 * 60
    sudden_death: bool = True        # overtime ends with the first goal
    shootout: bool = False           # penalty shots if still tied
    warmup_seconds: int = 0          # optional countdown before the game
    count_down: bool = True          # clock direction on the display
    show_tenths: bool = True         # tenths of a second in the last minute
    timeouts_per_team: int = 1
    timeout_seconds: int = 30
    penalty_codes: list[str] = field(
        default_factory=lambda: ["2", "2+2", "2+10", "tm", "match"])
    max_concurrent_penalties: int = 2
    goal_ends_minor: bool = True     # a goal against ends a running 2' penalty
    auto_break: bool = True          # start the break countdown automatically
    horn: bool = True                # horn at the end of each period

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "GameConfig":
        known = {f.name for f in fields(cls)}
        cfg = cls(**{k: v for k, v in data.items() if k in known})
        cfg.sanitize()
        return cfg

    def sanitize(self) -> None:
        self.periods = max(1, min(9, int(self.periods)))
        self.period_seconds = max(10, int(self.period_seconds))
        self.break_seconds = max(0, int(self.break_seconds))
        self.overtime_seconds = max(0, int(self.overtime_seconds))
        self.overtime_break_seconds = max(0, int(self.overtime_break_seconds))
        self.warmup_seconds = max(0, int(self.warmup_seconds))
        self.timeouts_per_team = max(0, int(self.timeouts_per_team))
        self.timeout_seconds = max(5, int(self.timeout_seconds))
        self.max_concurrent_penalties = max(1, int(self.max_concurrent_penalties))
        self.penalty_codes = [c for c in PENALTY_ORDER if c in self.penalty_codes] or ["2"]


@dataclass(frozen=True)
class Preset:
    id: str
    config: GameConfig

    def make(self) -> GameConfig:
        return GameConfig.from_dict(self.config.to_dict())


def _p(pid: str, **kw) -> Preset:
    return Preset(pid, GameConfig(preset_id=pid, **kw))


# Presets follow the swiss unihockey game forms (Weisung "Spielzeit", rules
# edition 2026). They are starting points: every value can be changed in the
# "Customize" dialog, because leagues, cups and tournaments use variations.
#   ES   = single game, effective time      ESTF / TF = tournament forms
#   Small field (Kleinfeld): only one bench penalty per team runs at a time.
_M = 60
PRESETS: list[Preset] = [
    _p("es_3x20", periods=3, period_seconds=20 * _M, break_seconds=10 * _M,
       overtime_seconds=10 * _M, shootout=True),
    _p("es_3x20_15", periods=3, period_seconds=20 * _M, break_seconds=15 * _M,
       overtime_seconds=10 * _M, shootout=True),
    _p("es_3x20_no_ot", periods=3, period_seconds=20 * _M, break_seconds=10 * _M),
    _p("tf_2x20", periods=2, period_seconds=20 * _M, break_seconds=5 * _M,
       max_concurrent_penalties=1),
    _p("sen_3x15", periods=3, period_seconds=15 * _M, break_seconds=5 * _M,
       max_concurrent_penalties=1),
    _p("jr_d_2x20", periods=2, period_seconds=20 * _M, break_seconds=5 * _M,
       max_concurrent_penalties=1, show_tenths=False),
    _p("jr_e_1x24", periods=1, period_seconds=24 * _M, break_seconds=0,
       max_concurrent_penalties=1, show_tenths=False, timeouts_per_team=0),
    _p("friendly", periods=2, period_seconds=15 * _M, break_seconds=3 * _M,
       show_tenths=False),
]

PRESETS_BY_ID = {p.id: p for p in PRESETS}
DEFAULT_PRESET = "es_3x20"


def preset_config(preset_id: str) -> GameConfig:
    return PRESETS_BY_ID.get(preset_id, PRESETS_BY_ID[DEFAULT_PRESET]).make()
