"""The "new game" page: two teams, a game format, start."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
                               QListWidget, QListWidgetItem, QPushButton, QVBoxLayout, QWidget)

from ..core.config import DEFAULT_PRESET, PRESETS, GameConfig, preset_config
from ..core.engine import AWAY, HOME, Engine, Team
from ..core.storage import Settings
from ..i18n import tr
from .dialogs import ColorDialog, ConfigDialog, ImportDialog
from .texts import describe_config


def card() -> QFrame:
    f = QFrame()
    f.setObjectName("card")
    return f


class TeamEditor(QWidget):
    changed = Signal()

    def __init__(self, side: str, defaults: dict):
        super().__init__()
        self.side = side
        self.color = defaults.get("color") or ("#1f4e9c" if side == HOME else "#b3261e")
        self.logo = ""
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        title = QLabel(tr("home_team") if side == HOME else tr("away_team"))
        title.setObjectName("h2")
        lay.addWidget(title)
        self.name = QLineEdit(defaults.get("name", ""))
        self.name.setPlaceholderText(tr("team_name_hint"))
        self.name.setMaxLength(40)
        self.name.setStyleSheet("font-size: 20px; font-weight: 600; padding: 10px;")
        self.name.textChanged.connect(lambda _: self.changed.emit())
        lay.addWidget(self.name)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.short = QLineEdit(defaults.get("short", ""))
        self.short.setPlaceholderText(tr("team_short_hint"))
        self.short.setMaxLength(6)
        self.short.setFixedWidth(150)
        row.addWidget(self.short)
        self.color_btn = QPushButton(tr("team_color"))
        self.color_btn.clicked.connect(self._pick_color)
        row.addWidget(self.color_btn)
        self.logo_btn = QPushButton(tr("team_logo"))
        self.logo_btn.clicked.connect(self._pick_logo)
        row.addWidget(self.logo_btn)
        self.logo_view = QLabel()
        self.logo_view.setFixedSize(44, 44)
        self.logo_view.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row.addWidget(self.logo_view)
        row.addStretch(1)
        lay.addLayout(row)
        self._show_color()
        self.set_logo(defaults.get("logo", ""))

    def _show_color(self) -> None:
        pm = QPixmap(22, 22)
        pm.fill(QColor(self.color))
        self.color_btn.setIcon(QIcon(pm))

    def _pick_color(self) -> None:
        dlg = ColorDialog(self, self.color)
        if dlg.exec():
            self.color = dlg.color
            self._show_color()
            self.changed.emit()

    def _pick_logo(self) -> None:
        if self.logo:
            self.set_logo("")
            return
        path, _ = QFileDialog.getOpenFileName(
            self, tr("team_logo"), "", "Images (*.png *.jpg *.jpeg *.bmp *.gif *.webp *.svg)")
        if path:
            self.set_logo(path)

    def set_logo(self, path: str) -> None:
        pm = QPixmap(path) if path else QPixmap()
        if path and pm.isNull():
            path = ""
        self.logo = path
        if path:
            self.logo_view.setPixmap(pm.scaled(44, 44, Qt.AspectRatioMode.KeepAspectRatio,
                                               Qt.TransformationMode.SmoothTransformation))
            self.logo_btn.setText(tr("team_logo_remove"))
        else:
            self.logo_view.clear()
            self.logo_btn.setText(tr("team_logo"))
        self.changed.emit()

    def team(self) -> Team:
        return Team(name=self.name.text().strip(), short=self.short.text().strip(),
                    color=self.color, logo=self.logo)

    def values(self) -> dict:
        t = self.team()
        return {"name": t.name, "short": t.short, "color": t.color, "logo": t.logo}

    def set_values(self, v: dict) -> None:
        self.name.setText(v.get("name", ""))
        self.short.setText(v.get("short", ""))
        self.color = v.get("color", self.color)
        self._show_color()
        self.set_logo(v.get("logo", ""))


class SetupPage(QWidget):
    start = Signal(object)      # Engine
    resume = Signal()

    def __init__(self, settings: Settings, can_resume: bool = False):
        super().__init__()
        self.setObjectName("page")
        self.settings = settings
        self.config: GameConfig = preset_config(settings["last_preset"] or DEFAULT_PRESET)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 22, 28, 22)
        outer.setSpacing(16)
        head = QHBoxLayout()
        title = QLabel(tr("setup_title"))
        title.setObjectName("h1")
        head.addWidget(title)
        head.addStretch(1)
        if can_resume:
            back = QPushButton(tr("setup_back"))
            back.clicked.connect(self.resume.emit)
            head.addWidget(back)
        outer.addLayout(head)

        cols = QHBoxLayout()
        cols.setSpacing(18)

        # teams
        teams = card()
        tl = QVBoxLayout(teams)
        tl.setContentsMargins(22, 20, 22, 20)
        tl.setSpacing(14)
        step1 = QLabel("1   " + tr("setup_teams"))
        step1.setObjectName("phase")
        tl.addWidget(step1)
        self.home = TeamEditor(HOME, settings["last_home"])
        self.away = TeamEditor(AWAY, settings["last_away"])
        tl.addWidget(self.home)
        swap_row = QHBoxLayout()
        swap = QPushButton("⇅  " + tr("setup_swap"))
        swap.setObjectName("small")
        swap.clicked.connect(self._swap)
        swap_row.addWidget(swap)
        swap_row.addStretch(1)
        tl.addLayout(swap_row)
        tl.addWidget(self.away)
        tl.addStretch(1)
        imp = QPushButton("⤓  " + tr("setup_import"))
        imp.clicked.connect(self._import)
        tl.addWidget(imp)
        imp_hint = QLabel(tr("setup_import_hint"))
        imp_hint.setObjectName("muted")
        imp_hint.setWordWrap(True)
        tl.addWidget(imp_hint)
        cols.addWidget(teams, 1)

        # format
        fmt = card()
        fl = QVBoxLayout(fmt)
        fl.setContentsMargins(22, 20, 22, 20)
        fl.setSpacing(12)
        step2 = QLabel("2   " + tr("setup_format"))
        step2.setObjectName("phase")
        fl.addWidget(step2)
        self.presets = QListWidget()
        self.presets.setWordWrap(True)
        for preset in PRESETS:
            cfg = preset.make()
            item = QListWidgetItem(f"{tr('preset_' + preset.id)}\n{describe_config(cfg)}")
            item.setData(Qt.ItemDataRole.UserRole, preset.id)
            self.presets.addItem(item)
        self.custom_item = QListWidgetItem("")
        self.custom_item.setData(Qt.ItemDataRole.UserRole, "custom")
        self.custom_item.setHidden(True)
        self.presets.addItem(self.custom_item)
        self.presets.currentItemChanged.connect(self._preset_selected)
        fl.addWidget(self.presets, 1)
        custom = QPushButton("⚙  " + tr("setup_customize"))
        custom.clicked.connect(self._customize)
        fl.addWidget(custom)
        self.competition = QLineEdit()
        self.competition.setPlaceholderText(tr("setup_competition_hint"))
        self.competition.setMaxLength(80)
        fl.addWidget(self.competition)
        cols.addWidget(fmt, 1)
        outer.addLayout(cols, 1)

        foot = QHBoxLayout()
        foot.addStretch(1)
        self.start_btn = QPushButton("3   " + tr("setup_start") + "  ▸")
        self.start_btn.setObjectName("primary")
        self.start_btn.setMinimumSize(320, 64)
        self.start_btn.setStyleSheet("font-size: 22px;")
        self.start_btn.clicked.connect(self._start)
        foot.addWidget(self.start_btn)
        outer.addLayout(foot)
        self._select_preset(self.config.preset_id)

    # ---------------------------------------------------------------- slots
    def _select_preset(self, preset_id: str) -> None:
        for i in range(self.presets.count()):
            if self.presets.item(i).data(Qt.ItemDataRole.UserRole) == preset_id:
                self.presets.setCurrentRow(i)
                return
        self.presets.setCurrentRow(0)

    def _preset_selected(self, item, _prev) -> None:
        if item is None:
            return
        pid = item.data(Qt.ItemDataRole.UserRole)
        if pid != "custom":
            self.config = preset_config(pid)

    def _customize(self) -> None:
        dlg = ConfigDialog(self, self.config)
        if dlg.exec():
            self.config = dlg.cfg
            self.custom_item.setText(f"{tr('preset_custom')}\n{describe_config(self.config)}")
            self.custom_item.setHidden(False)
            self.presets.blockSignals(True)
            self.presets.setCurrentItem(self.custom_item)
            self.presets.blockSignals(False)

    def _swap(self) -> None:
        a, b = self.home.values(), self.away.values()
        self.home.set_values(b)
        self.away.set_values(a)

    def _import(self) -> None:
        dlg = ImportDialog(self, int(self.settings["club_id"] or 0))
        if not dlg.exec() or dlg.game is None:
            return
        g = dlg.game
        if dlg.club:
            self.settings["club_id"] = dlg.club[0]
            self.settings["club_name"] = dlg.club[1]
        self.home.name.setText(g.home)
        self.away.name.setText(g.away)
        self.home.short.clear()
        self.away.short.clear()
        self.home.set_logo(g.home_logo if not g.home_logo.startswith("http") else "")
        self.away.set_logo(g.away_logo if not g.away_logo.startswith("http") else "")
        self.competition.setText(g.league)

    def _start(self) -> None:
        cfg = GameConfig.from_dict(self.config.to_dict())
        cfg.competition = self.competition.text().strip()
        self.settings["last_home"] = self.home.values()
        self.settings["last_away"] = self.away.values()
        if cfg.preset_id != "custom":
            self.settings["last_preset"] = cfg.preset_id
        self.start.emit(Engine(cfg, self.home.team(), self.away.team()))
