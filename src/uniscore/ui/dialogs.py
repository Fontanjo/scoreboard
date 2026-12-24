"""Small dialogs of the operator window."""

from __future__ import annotations

from PySide6.QtCore import QObject, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDialog, QFileDialog, QFormLayout,
                               QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
                               QListWidget, QListWidgetItem, QPushButton, QScrollArea,
                               QRadioButton, QSpinBox, QVBoxLayout, QWidget)

from ..core.config import PENALTY_ORDER, GameConfig
from ..core.engine import AWAY, HOME, Engine, Event
from ..core.timefmt import mmss, parse_clock
from .. import sound
from ..i18n import tr
from ..net import swissunihockey as su
from . import style
from .display import paint_scoreboard
from .texts import penalty_long, team_name
from .themes import THEMES, Theme


def _btn(text: str, name: str = "", slot=None) -> QPushButton:
    b = QPushButton(text)
    if name:
        b.setObjectName(name)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    if slot:
        b.clicked.connect(slot)
    return b


def _buttons(dialog: QDialog, ok_text: str, extra: list[QPushButton] | None = None) -> QHBoxLayout:
    row = QHBoxLayout()
    for b in extra or []:
        row.addWidget(b)
    row.addStretch(1)
    row.addWidget(_btn(tr("cancel"), slot=dialog.reject))
    ok = _btn(ok_text, "primary", dialog.accept)
    ok.setDefault(True)
    row.addWidget(ok)
    return row


# ----------------------------------------------------------------- number pad
class NumberPad(QDialog):
    """Touch-friendly entry of a player number (optional by design)."""

    def __init__(self, parent, title: str, hint: str = "", skip_text: str = ""):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.value = ""
        lay = QVBoxLayout(self)
        lay.setSpacing(12)
        head = QLabel(title)
        head.setObjectName("h2")
        lay.addWidget(head)
        if hint:
            h = QLabel(hint)
            h.setObjectName("muted")
            h.setWordWrap(True)
            lay.addWidget(h)
        self.edit = QLineEdit()
        self.edit.setObjectName("bigedit")
        self.edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.edit.setMaxLength(3)
        self.edit.setPlaceholderText("#")
        lay.addWidget(self.edit)
        grid = QGridLayout()
        grid.setSpacing(8)
        for i, key in enumerate("123456789"):
            grid.addWidget(self._key(key), i // 3, i % 3)
        grid.addWidget(self._key("⌫", self._back), 3, 0)
        grid.addWidget(self._key("0"), 3, 1)
        ok = _btn("OK", "primary", self.accept)
        ok.setMinimumHeight(58)
        ok.setDefault(True)
        grid.addWidget(ok, 3, 2)
        lay.addLayout(grid)
        skip = _btn(skip_text or tr("pad_skip"), slot=self._skip)
        skip.setMinimumHeight(46)
        lay.addWidget(skip)
        lay.addWidget(_btn(tr("cancel"), slot=self.reject))

    def _key(self, text: str, slot=None) -> QPushButton:
        b = _btn(text, "pad", slot or (lambda: self.edit.insert(text)))
        b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        return b

    def _back(self) -> None:
        self.edit.backspace()

    def _skip(self) -> None:
        self.edit.clear()
        self.accept()

    def accept(self) -> None:
        self.value = "".join(ch for ch in self.edit.text() if ch.isdigit())
        super().accept()

    @staticmethod
    def ask(parent, title: str, hint: str = "") -> str | None:
        dlg = NumberPad(parent, title, hint)
        return dlg.value if dlg.exec() else None


# ---------------------------------------------------------------- clock edit
class ClockDialog(QDialog):
    def __init__(self, parent, title: str, hint: str, current: float):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.seconds: float | None = None
        lay = QVBoxLayout(self)
        lay.setSpacing(12)
        head = QLabel(title)
        head.setObjectName("h2")
        lay.addWidget(head)
        sub = QLabel(hint)
        sub.setObjectName("muted")
        sub.setWordWrap(True)
        lay.addWidget(sub)
        self.edit = QLineEdit(mmss(current))
        self.edit.setObjectName("bigedit")
        self.edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.edit.selectAll()
        lay.addWidget(self.edit)
        self.error = QLabel("")
        self.error.setStyleSheet(f"color: {style.RED};")
        lay.addWidget(self.error)
        lay.addLayout(_buttons(self, tr("ok")))
        self.setMinimumWidth(340)

    def accept(self) -> None:
        value = parse_clock(self.edit.text())
        if value is None:
            self.error.setText(tr("clock_invalid"))
            return
        self.seconds = value
        super().accept()


# ---------------------------------------------------------------- event edit
class EventDialog(QDialog):
    """Fill in the details of a goal/penalty after the fact, or delete it."""

    def __init__(self, parent, engine: Engine, ev: Event):
        super().__init__(parent)
        self.setWindowTitle(tr("event_edit"))
        self.delete = False
        lay = QVBoxLayout(self)
        lay.setSpacing(12)
        kind = {"goal": tr("ev_goal"), "penalty": penalty_long(ev.code),
                "timeout": tr("ev_timeout")}.get(ev.kind, ev.kind)
        head = QLabel(f"{mmss(ev.game_seconds)}  ·  {team_name(engine, ev.team)}  ·  {kind}")
        head.setObjectName("h2")
        lay.addWidget(head)
        form = QFormLayout()
        form.setSpacing(10)
        self.player = self.assist = self.reason = None
        if ev.kind in ("goal", "penalty"):
            self.player = QLineEdit(ev.player)
            self.player.setMaxLength(3)
            form.addRow(tr("event_scorer") if ev.kind == "goal" else tr("event_player"), self.player)
        if ev.kind == "goal":
            self.assist = QLineEdit(ev.assist)
            self.assist.setMaxLength(3)
            form.addRow(tr("event_assist"), self.assist)
        if ev.kind == "penalty":
            self.reason = QLineEdit(ev.reason)
            self.reason.setPlaceholderText(tr("event_reason_hint"))
            form.addRow(tr("event_reason"), self.reason)
        lay.addLayout(form)
        delete = _btn(tr("event_delete"), "danger", self._delete)
        lay.addLayout(_buttons(self, tr("save"), [delete]))
        self.setMinimumWidth(420)
        if self.player:
            self.player.setFocus()

    def _delete(self) -> None:
        self.delete = True
        self.accept()

    def changes(self) -> dict:
        out = {}
        for key, w in (("player", self.player), ("assist", self.assist), ("reason", self.reason)):
            if w is not None:
                out[key] = w.text().strip()
        return out


# -------------------------------------------------------------- game format
class ConfigDialog(QDialog):
    def __init__(self, parent, cfg: GameConfig):
        super().__init__(parent)
        self.setWindowTitle(tr("cfg_title"))
        self.cfg = GameConfig.from_dict(cfg.to_dict())
        outer = QVBoxLayout(self)
        head = QLabel(tr("cfg_title"))
        head.setObjectName("h1")
        outer.addWidget(head)

        body = QWidget()
        grid = QHBoxLayout(body)
        grid.setSpacing(28)
        left, right = QFormLayout(), QFormLayout()
        for f in (left, right):
            f.setSpacing(9)
            f.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        grid.addLayout(left)
        grid.addLayout(right)

        def spin(lo, hi, value, suffix="") -> QSpinBox:
            s = QSpinBox()
            s.setRange(lo, hi)
            s.setValue(value)
            if suffix:
                s.setSuffix(" " + suffix)
            s.setFixedWidth(120)
            return s

        def check(text, value) -> QCheckBox:
            c = QCheckBox(text)
            c.setChecked(value)
            return c

        c, mn = self.cfg, tr("unit_min")
        self.periods = spin(1, 9, c.periods)
        self.period_min = spin(1, 99, max(1, c.period_seconds // 60), mn)
        self.break_min = spin(0, 60, c.break_seconds // 60, mn)
        self.ot_min = spin(0, 60, c.overtime_seconds // 60, mn)
        self.ot_break = spin(0, 30, c.overtime_break_seconds // 60, mn)
        self.sudden = check(tr("cfg_sudden_death"), c.sudden_death)
        self.shootout = check(tr("cfg_shootout"), c.shootout)
        self.warmup = spin(0, 180, c.warmup_seconds // 60, mn)
        left.addRow(self._h(tr("cfg_sec_time")))
        left.addRow(tr("cfg_periods"), self.periods)
        left.addRow(tr("cfg_period_len"), self.period_min)
        left.addRow(tr("cfg_break_len"), self.break_min)
        left.addRow(tr("cfg_warmup"), self.warmup)
        left.addRow(self._h(tr("cfg_sec_tie")))
        left.addRow(tr("cfg_overtime_len"), self.ot_min)
        left.addRow(tr("cfg_ot_break"), self.ot_break)
        left.addRow(self.sudden)
        left.addRow(self.shootout)

        self.count_down = QComboBox()
        self.count_down.addItems([tr("cfg_count_down"), tr("cfg_count_up")])
        self.count_down.setCurrentIndex(0 if c.count_down else 1)
        self.tenths = check(tr("cfg_tenths"), c.show_tenths)
        self.auto_break = check(tr("cfg_auto_break"), c.auto_break)
        self.horn = check(tr("cfg_horn"), c.horn)
        self.timeouts = spin(0, 5, c.timeouts_per_team)
        self.timeout_sec = spin(5, 300, c.timeout_seconds, tr("unit_sec"))
        self.field = QComboBox()
        self.field.addItems([tr("cfg_field_large"), tr("cfg_field_small")])
        self.field.setCurrentIndex(0 if c.max_concurrent_penalties >= 2 else 1)
        self.goal_ends = check(tr("cfg_goal_ends"), c.goal_ends_minor)
        right.addRow(self._h(tr("cfg_sec_clock")))
        right.addRow(tr("cfg_direction"), self.count_down)
        right.addRow(self.tenths)
        right.addRow(self.auto_break)
        right.addRow(self.horn)
        right.addRow(self._h(tr("cfg_sec_rules")))
        right.addRow(tr("cfg_timeouts"), self.timeouts)
        right.addRow(tr("cfg_timeout_len"), self.timeout_sec)
        right.addRow(tr("cfg_field"), self.field)
        right.addRow(self.goal_ends)
        self.pen_checks: dict[str, QCheckBox] = {}
        right.addRow(self._h(tr("cfg_sec_penalties")))
        for code in PENALTY_ORDER:
            self.pen_checks[code] = check(penalty_long(code), code in c.penalty_codes)
            right.addRow(self.pen_checks[code])

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)
        outer.addLayout(_buttons(self, tr("ok")))
        self.resize(1060, 720)

    @staticmethod
    def _h(text: str) -> QLabel:
        lab = QLabel(text)
        lab.setObjectName("h2")
        lab.setContentsMargins(0, 10, 0, 2)
        return lab

    def accept(self) -> None:
        c = self.cfg
        c.preset_id = "custom"
        c.periods = self.periods.value()
        c.period_seconds = self.period_min.value() * 60
        c.break_seconds = self.break_min.value() * 60
        c.overtime_seconds = self.ot_min.value() * 60
        c.overtime_break_seconds = self.ot_break.value() * 60
        c.sudden_death = self.sudden.isChecked()
        c.shootout = self.shootout.isChecked()
        c.warmup_seconds = self.warmup.value() * 60
        c.count_down = self.count_down.currentIndex() == 0
        c.show_tenths = self.tenths.isChecked()
        c.auto_break = self.auto_break.isChecked()
        c.horn = self.horn.isChecked()
        c.timeouts_per_team = self.timeouts.value()
        c.timeout_seconds = self.timeout_sec.value()
        c.max_concurrent_penalties = 2 if self.field.currentIndex() == 0 else 1
        c.goal_ends_minor = self.goal_ends.isChecked()
        c.penalty_codes = [k for k, w in self.pen_checks.items() if w.isChecked()]
        c.sanitize()
        super().accept()


# ------------------------------------------------------------------ settings
class SettingsDialog(QDialog):
    """Sound on/off, which horn to use, and the save question on closing."""

    def __init__(self, parent, settings):
        super().__init__(parent)
        self.setWindowTitle(tr("set_title"))
        self.settings = settings
        self.horn_file = settings["horn_file"]
        lay = QVBoxLayout(self)
        lay.setSpacing(10)
        head = QLabel(tr("set_title"))
        head.setObjectName("h1")
        lay.addWidget(head)

        lay.addWidget(self._h(tr("set_sound")))
        self.sound_on = QCheckBox(tr("set_sound_on"))
        self.sound_on.setChecked(bool(settings["sound"]))
        lay.addWidget(self.sound_on)

        lay.addWidget(self._h(tr("set_horn")))
        self.radios = {}
        for mode, text in (("classic", tr("set_horn_classic")), ("synth", tr("set_horn_synth")),
                           ("custom", tr("set_horn_custom"))):
            r = QRadioButton(text)
            r.setChecked(settings["horn_mode"] == mode)
            r.setMinimumHeight(30)
            self.radios[mode] = r
            lay.addWidget(r)
        row = QHBoxLayout()
        row.setContentsMargins(28, 0, 0, 0)
        self.file_label = QLabel("")
        self.file_label.setObjectName("muted")
        self.file_label.setWordWrap(True)
        row.addWidget(self.file_label, 1)
        row.addWidget(_btn(tr("set_horn_choose"), slot=self._choose))
        lay.addLayout(row)
        self.error = QLabel("")
        self.error.setStyleSheet(f"color: {style.RED};")
        self.error.setWordWrap(True)
        lay.addWidget(self.error)
        test_row = QHBoxLayout()
        test_row.addWidget(_btn("🔊  " + tr("set_horn_test"), slot=self._test))
        test_row.addStretch(1)
        lay.addLayout(test_row)

        lay.addWidget(self._h(tr("set_events")))
        self.ask_save = QCheckBox(tr("set_ask_save"))
        self.ask_save.setChecked(bool(settings["ask_save"]))
        lay.addWidget(self.ask_save)
        lay.addStretch(1)
        lay.addLayout(_buttons(self, tr("ok")))
        self.setMinimumWidth(560)
        self._show_file()

    @staticmethod
    def _h(text: str) -> QLabel:
        lab = QLabel(text)
        lab.setObjectName("h2")
        lab.setContentsMargins(0, 8, 0, 0)
        return lab

    def mode(self) -> str:
        return next((m for m, r in self.radios.items() if r.isChecked()), "classic")

    def _show_file(self) -> None:
        self.file_label.setText(self.horn_file or tr("set_horn_none"))

    def _choose(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, tr("set_horn_choose"), "", "WAV (*.wav)")
        if not path:
            return
        if not sound.is_playable_wav(path):
            self.error.setText(tr("set_horn_bad"))
            return
        self.error.setText("")
        self.horn_file = path
        self.radios["custom"].setChecked(True)
        self._show_file()

    def _valid(self) -> bool:
        if self.mode() == "custom" and not sound.is_playable_wav(self.horn_file):
            self.error.setText(tr("set_horn_missing"))
            return False
        self.error.setText("")
        return True

    def _test(self) -> None:
        if self._valid():
            sound.configure(self.mode(), self.horn_file)
            sound.play("horn")

    def reject(self) -> None:
        sound.configure(self.settings["horn_mode"], self.settings["horn_file"])
        super().reject()

    def accept(self) -> None:
        if not self._valid():
            return
        self.settings["sound"] = self.sound_on.isChecked()
        self.settings["horn_mode"] = self.mode()
        self.settings["horn_file"] = self.horn_file
        self.settings["ask_save"] = self.ask_save.isChecked()
        sound.configure(self.mode(), self.horn_file)
        super().accept()


# -------------------------------------------------------------------- colour
class ColorDialog(QDialog):
    def __init__(self, parent, current: str):
        super().__init__(parent)
        self.setWindowTitle(tr("color_title"))
        self.color = current
        lay = QVBoxLayout(self)
        head = QLabel(tr("color_title"))
        head.setObjectName("h2")
        lay.addWidget(head)
        grid = QGridLayout()
        grid.setSpacing(10)
        for i, col in enumerate(style.TEAM_COLORS):
            b = QPushButton()
            b.setFixedSize(64, 54)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(f"background: {col}; border: 2px solid #8a8478; border-radius: 10px;")
            b.clicked.connect(lambda _=False, c=col: self._pick(c))
            grid.addWidget(b, i // 6, i % 6)
        lay.addLayout(grid)
        row = QHBoxLayout()
        row.addWidget(_btn(tr("color_other"), slot=self._other))
        row.addStretch(1)
        row.addWidget(_btn(tr("cancel"), slot=self.reject))
        lay.addLayout(row)

    def _pick(self, col: str) -> None:
        self.color = col
        self.accept()

    def _other(self) -> None:
        col = QColorDialog.getColor(QColor(self.color), self)
        if col.isValid():
            self._pick(col.name())


# -------------------------------------------------------------------- themes
def demo_snapshot() -> dict:
    def team(name, short, color, score, pens):
        return {"name": name, "short": short, "color": color, "logo": "", "score": score,
                "penalties": pens, "timeouts_left": 1, "shots": []}
    pen = {"id": 1, "player": "7", "code": "2", "time": "1:24", "waiting": False, "personal": False}
    return {"phase": "period", "period": 2, "periods": 3, "competition": "", "clock": "12:47",
            "running": True, "segment_over": False, "decided": False,
            "timeout_team": "", "timeout": "",
            "home": team(tr("home"), "", "#1f4e9c", 3, [pen]),
            "away": team(tr("away"), "", "#b3261e", 2, [])}


def theme_pixmap(theme: Theme, size: QSize, snap: dict | None = None) -> QPixmap:
    pm = QPixmap(size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    paint_scoreboard(p, QRectF(0, 0, size.width(), size.height()), snap or demo_snapshot(), theme)
    p.end()
    return pm


class ThemeDialog(QDialog):
    chosen = Signal(str)

    def __init__(self, parent, current: str, snap: dict | None = None):
        super().__init__(parent)
        self.setWindowTitle(tr("theme_title"))
        lay = QVBoxLayout(self)
        head = QLabel(tr("theme_title"))
        head.setObjectName("h1")
        lay.addWidget(head)
        sub = QLabel(tr("theme_hint"))
        sub.setObjectName("muted")
        lay.addWidget(sub)
        self.list = QListWidget()
        self.list.setViewMode(QListWidget.ViewMode.IconMode)
        self.list.setIconSize(QSize(272, 153))
        self.list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.list.setMovement(QListWidget.Movement.Static)
        self.list.setSpacing(10)
        self.list.setWordWrap(True)
        for theme in THEMES.values():
            pm = theme_pixmap(theme, QSize(576, 324), snap)
            icon = QIcon()
            for mode in (QIcon.Mode.Normal, QIcon.Mode.Selected, QIcon.Mode.Active):
                icon.addPixmap(pm, mode)
            item = QListWidgetItem(icon, theme.name)
            item.setData(Qt.ItemDataRole.UserRole, theme.id)
            item.setTextAlignment(Qt.AlignmentFlag.AlignHCenter)
            self.list.addItem(item)
            if theme.id == current:
                self.list.setCurrentItem(item)
        self.list.itemClicked.connect(
            lambda it: self.chosen.emit(it.data(Qt.ItemDataRole.UserRole)))
        lay.addWidget(self.list, 1)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(_btn(tr("close"), "primary", self.accept))
        lay.addLayout(row)
        self.resize(980, 640)


# ------------------------------------------------- swiss unihockey import
class _Bridge(QObject):
    """Carries results from the network thread to the UI thread."""
    done = Signal(int, str, object, object)   # token, what, result, error


class ImportDialog(QDialog):
    """Pick a club, then one of its next games. Never blocks: every request
    runs in the background and is given up after a few seconds."""

    WATCHDOG_MS = 14000

    def __init__(self, parent, club_id: int = 0):
        super().__init__(parent)
        self.setWindowTitle(tr("imp_title"))
        self.game: su.GameInfo | None = None
        self.club: tuple[int, str] | None = None
        self._token = 0
        self._wanted_club = club_id
        self._clubs: list[tuple[int, str]] = []
        self._games: list[su.GameInfo] = []
        self._bridge = _Bridge()
        self._bridge.done.connect(self._on_done)
        self._watchdog = QTimer(self)
        self._watchdog.setSingleShot(True)
        self._watchdog.timeout.connect(self._on_timeout)
        self._pending = ""

        lay = QVBoxLayout(self)
        lay.setSpacing(10)
        head = QLabel(tr("imp_title"))
        head.setObjectName("h1")
        lay.addWidget(head)
        sub = QLabel(tr("imp_hint"))
        sub.setObjectName("muted")
        sub.setWordWrap(True)
        lay.addWidget(sub)

        cols = QHBoxLayout()
        cols.setSpacing(14)
        left = QVBoxLayout()
        left.addWidget(self._h(tr("imp_club")))
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("imp_search"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._filter)
        left.addWidget(self.search)
        self.club_list = QListWidget()
        self.club_list.currentItemChanged.connect(self._club_selected)
        left.addWidget(self.club_list, 1)
        right = QVBoxLayout()
        right.addWidget(self._h(tr("imp_games")))
        self.game_list = QListWidget()
        self.game_list.itemDoubleClicked.connect(lambda _: self._use())
        self.game_list.currentItemChanged.connect(
            lambda cur, _: self.use_btn.setEnabled(cur is not None and not self._pending))
        right.addWidget(self.game_list, 1)
        cols.addLayout(left, 2)
        cols.addLayout(right, 3)
        lay.addLayout(cols, 1)

        self.status = QLabel("")
        self.status.setObjectName("banner")
        self.status.setWordWrap(True)
        self.status.hide()
        lay.addWidget(self.status)
        row = QHBoxLayout()
        self.retry_btn = _btn(tr("imp_retry"), slot=self._retry)
        self.retry_btn.hide()
        row.addWidget(self.retry_btn)
        row.addStretch(1)
        row.addWidget(_btn(tr("cancel"), slot=self.reject))
        self.use_btn = _btn(tr("imp_use"), "primary", self._use)
        self.use_btn.setEnabled(False)
        row.addWidget(self.use_btn)
        lay.addLayout(row)
        self.resize(980, 640)

        self._clubs = su.cached_clubs()
        self._fill_clubs()
        self._request("clubs", su.clubs)

    @staticmethod
    def _h(text: str) -> QLabel:
        lab = QLabel(text)
        lab.setObjectName("h2")
        return lab

    # -- background plumbing
    def _request(self, what: str, func, *args) -> None:
        self._token += 1
        token = self._token
        self._pending = what
        self.retry_btn.hide()
        self.use_btn.setEnabled(False)
        if what != "clubs" or not self._clubs:
            self._say(tr("imp_loading"))
        bridge = self._bridge
        su.run_async(func, lambda result, error: bridge.done.emit(token, what, result, error), *args)
        self._watchdog.start(8000 if what == "detail" else self.WATCHDOG_MS)

    def _on_timeout(self) -> None:
        what, self._pending = self._pending, ""
        self._token += 1                      # ignore whatever arrives later
        self._failed(what)

    def _on_done(self, token: int, what: str, result, error) -> None:
        if token != self._token:
            return
        self._watchdog.stop()
        self._pending = ""
        if error is not None or result is None:
            self._failed(what)
            return
        self.status.hide()
        if what == "clubs":
            self._clubs = result
            self._fill_clubs()
        elif what == "games":
            self._games = result
            self._fill_games()
        elif what == "detail":
            self.game = result
            self.accept()

    def _failed(self, what: str) -> None:
        if what == "detail":
            # the list row already has all we really need: use it without logos
            item = self.game_list.currentItem()
            if item is not None:
                self.game = self._games[item.data(Qt.ItemDataRole.UserRole)]
                self.accept()
                return
        if what == "clubs" and self._clubs:
            self.status.hide()                # cached list is good enough
            return
        self._failed_what = what
        self._say(tr("imp_offline"))
        self.retry_btn.show()

    def _retry(self) -> None:
        if getattr(self, "_failed_what", "") == "games" and self.club:
            self._request("games", su.upcoming_games, self.club[0])
        else:
            self._request("clubs", su.clubs, True)

    def _say(self, text: str) -> None:
        self.status.setText(text)
        self.status.show()

    # -- lists
    def _fill_clubs(self) -> None:
        self.club_list.blockSignals(True)
        self.club_list.clear()
        needle = self.search.text().strip().lower()
        select = None
        for club_id, name in self._clubs:
            if needle and needle not in name.lower():
                continue
            item = QListWidgetItem(name)
            item.setData(Qt.ItemDataRole.UserRole, (club_id, name))
            self.club_list.addItem(item)
            if club_id == self._wanted_club:
                select = item
        self.club_list.blockSignals(False)
        if select is not None and self.club is None:
            self.club_list.setCurrentItem(select)
            self.club_list.scrollToItem(select)

    def _filter(self, _text: str) -> None:
        self._fill_clubs()

    def _club_selected(self, item, _prev) -> None:
        if item is None:
            return
        self.club = item.data(Qt.ItemDataRole.UserRole)
        self._wanted_club = self.club[0]
        self.game_list.clear()
        self._games = []
        self._request("games", su.upcoming_games, self.club[0])

    def _fill_games(self) -> None:
        self.game_list.clear()
        for i, g in enumerate(self._games):
            line2 = "  ·  ".join(x for x in (g.league, g.place) if x)
            item = QListWidgetItem(f"{g.date}  {g.time}     {g.home}  –  {g.away}\n{line2}")
            item.setData(Qt.ItemDataRole.UserRole, i)
            self.game_list.addItem(item)
        if not self._games:
            self._say(tr("imp_no_games"))
        else:
            self.game_list.setCurrentRow(0)

    def _use(self) -> None:
        item = self.game_list.currentItem()
        if item is None or self._pending:
            return
        game = self._games[item.data(Qt.ItemDataRole.UserRole)]
        self._request("detail", su.game_with_logos, game)
        self._say(tr("imp_loading"))

    def reject(self) -> None:
        self._token += 1
        self._watchdog.stop()
        super().reject()
