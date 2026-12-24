"""The operator's game screen: one big clock button, two team panels, a log."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel, QListWidget,
                               QListWidgetItem, QMenu, QMessageBox, QPushButton, QSizePolicy,
                               QVBoxLayout, QWidget)

from ..core.engine import (AWAY, BREAK, FINISHED, HOME, OVERTIME, PERIOD, PLAY_PHASES, PREGAME,
                           SHOOTOUT, Engine)
from ..core.timefmt import mmss
from ..i18n import tr
from . import style
from .dialogs import ClockDialog, EventDialog, NumberPad
from .display import ScoreboardView
from .texts import (event_text, penalty_label, penalty_long, phase_text, primary_text,
                    running_scores, seg_text, step_text, team_name)

QUICK_PENALTIES = 3   # penalty buttons shown directly; the rest go in "More"


def _card() -> QFrame:
    f = QFrame()
    f.setObjectName("card")
    return f


class TeamPanel(QFrame):
    def __init__(self, page: "ControlPage", side: str):
        super().__init__()
        self.setObjectName("card")
        self.page, self.side = page, side
        self._pen_labels: dict[int, QLabel] = {}
        eng = page.engine
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 14, 18, 14)
        lay.setSpacing(8)

        self.bar = QFrame()
        self.bar.setFixedHeight(8)
        self.bar.setStyleSheet(f"background: {eng.teams[side].color}; border-radius: 4px;")
        lay.addWidget(self.bar)
        self.name = QLabel(team_name(eng, side))
        self.name.setObjectName("teamname")
        self.name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.name)
        self.score = QLabel("0")
        self.score.setObjectName("score")
        self.score.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.score)

        self.goal_btn = QPushButton("+  " + tr("btn_goal"))
        self.goal_btn.setObjectName("goal")
        self.goal_btn.clicked.connect(lambda: page.goal(side))
        lay.addWidget(self.goal_btn)

        row = QHBoxLayout()
        row.setSpacing(8)
        self.minus_btn = QPushButton("−  " + tr("btn_goal_minus"))
        self.minus_btn.setToolTip(tr("tip_goal_minus"))
        self.minus_btn.clicked.connect(lambda: page.remove_goal(side))
        row.addWidget(self.minus_btn)
        self.timeout_btn = QPushButton(tr("btn_timeout"))
        self.timeout_btn.clicked.connect(lambda: page.timeout(side))
        row.addWidget(self.timeout_btn)
        lay.addLayout(row)

        # penalties
        self.pen_box = QWidget()
        pl = QVBoxLayout(self.pen_box)
        pl.setContentsMargins(0, 6, 0, 0)
        pl.setSpacing(6)
        cap = QLabel(tr("penalties"))
        cap.setObjectName("muted")
        pl.addWidget(cap)
        prow = QHBoxLayout()
        prow.setSpacing(6)
        codes = eng.config.penalty_codes
        for code in codes[:QUICK_PENALTIES]:
            b = QPushButton(penalty_label(code))
            b.setToolTip(penalty_long(code))
            b.clicked.connect(lambda _=False, c=code: page.penalty(side, c))
            prow.addWidget(b)
        if len(codes) > QUICK_PENALTIES:
            more = QPushButton(tr("btn_more"))
            menu = QMenu(more)
            for code in codes[QUICK_PENALTIES:]:
                menu.addAction(penalty_long(code), lambda c=code: page.penalty(side, c))
            more.setMenu(menu)
            prow.addWidget(more)
        pl.addLayout(prow)
        self.pen_rows = QVBoxLayout()
        self.pen_rows.setSpacing(4)
        pl.addLayout(self.pen_rows)
        lay.addWidget(self.pen_box)

        # penalty shoot-out
        self.shot_box = QWidget()
        sl = QVBoxLayout(self.shot_box)
        sl.setContentsMargins(0, 6, 0, 0)
        cap2 = QLabel(tr("phase_shootout"))
        cap2.setObjectName("muted")
        sl.addWidget(cap2)
        srow = QHBoxLayout()
        ok = QPushButton("●  " + tr("btn_shot_goal"))
        ok.clicked.connect(lambda: page.shot(side, True))
        miss = QPushButton("✕  " + tr("btn_shot_miss"))
        miss.clicked.connect(lambda: page.shot(side, False))
        srow.addWidget(ok)
        srow.addWidget(miss)
        sl.addLayout(srow)
        self.shot_label = QLabel("")
        self.shot_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.shot_label.setStyleSheet("font-size: 20px; letter-spacing: 3px;")
        sl.addWidget(self.shot_label)
        lay.addWidget(self.shot_box)
        lay.addStretch(1)

    def rebuild(self) -> None:
        eng = self.page.engine
        self.score.setText(str(eng.score(self.side)))
        left = eng.timeouts_left(self.side)
        self.timeout_btn.setText(f"{tr('btn_timeout')}  ({left})")
        self.timeout_btn.setEnabled(left > 0 and eng.phase in PLAY_PHASES)
        self.minus_btn.setEnabled(eng.score(self.side) > 0)
        shootout = eng.phase == SHOOTOUT
        self.shot_box.setVisible(shootout)
        self.pen_box.setVisible(not shootout)
        self.shot_label.setText(" ".join("●" if s else "✕" for s in eng.shots[self.side]))

        while self.pen_rows.count():
            item = self.pen_rows.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._pen_labels.clear()
        for row in eng.penalty_rows(self.side):
            w = QFrame()
            w.setStyleSheet("QFrame { background: #fbeceb; border-radius: 8px; }"
                            if not row["waiting"] else
                            "QFrame { background: #f0ede7; border-radius: 8px; }")
            h = QHBoxLayout(w)
            h.setContentsMargins(10, 4, 6, 4)
            who = ("#" + row["player"]) if row["player"] else "—"
            tag = QLabel(f"{who}   {penalty_label(row['code'])}"
                         + (f"   {tr('pen_waiting')}" if row["waiting"] else "")
                         + ("   10'" if row["personal"] else ""))
            tag.setStyleSheet("font-weight: 600; background: transparent;")
            h.addWidget(tag, 1)
            t = QLabel(row["time"])
            t.setStyleSheet(f"font-weight: 700; font-size: 18px; color: {style.RED};"
                            " background: transparent;")
            h.addWidget(t)
            self._pen_labels[row["id"]] = t
            edit = QPushButton("✎")
            edit.setObjectName("small")
            edit.setToolTip(tr("tip_pen_edit"))
            edit.clicked.connect(lambda _=False, i=row["id"]: self.page.edit_penalty(i))
            rm = QPushButton("✕")
            rm.setObjectName("small")
            rm.setToolTip(tr("tip_pen_remove"))
            rm.clicked.connect(lambda _=False, i=row["id"]: self.page.remove_penalty(i))
            for b in (edit, rm):
                b.setFixedWidth(38)
                b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                h.addWidget(b)
            self.pen_rows.addWidget(w)

    def tick(self, rows: list[dict]) -> None:
        for row in rows:
            lab = self._pen_labels.get(row["id"])
            if lab is not None and lab.text() != row["time"]:
                lab.setText(row["time"])


class ControlPage(QWidget):
    horn = Signal()
    new_game = Signal()
    open_report = Signal()
    export_events = Signal()

    def __init__(self, engine: Engine):
        super().__init__()
        self.setObjectName("page")
        self.engine = engine
        self._revision = -1
        self._primary = ""
        self.message = ""

        grid = QGridLayout(self)
        grid.setContentsMargins(18, 14, 18, 14)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(14)

        self.panels = {HOME: TeamPanel(self, HOME), AWAY: TeamPanel(self, AWAY)}
        grid.addWidget(self.panels[HOME], 0, 0)
        grid.addWidget(self._centre(), 0, 1)
        grid.addWidget(self.panels[AWAY], 0, 2)
        grid.addWidget(self._log(), 1, 0, 1, 2)
        grid.addWidget(self._preview(), 1, 2)
        for col, stretch in enumerate((3, 4, 3)):
            grid.setColumnStretch(col, stretch)
        grid.setRowStretch(0, 3)
        grid.setRowStretch(1, 2)

        for b in self.findChildren(QPushButton):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh(force=True)

    # ------------------------------------------------------------ building
    def _centre(self) -> QFrame:
        c = _card()
        lay = QVBoxLayout(c)
        lay.setContentsMargins(20, 14, 20, 16)
        lay.setSpacing(8)
        top = QHBoxLayout()
        self.phase = QLabel("")
        self.phase.setObjectName("phase")
        top.addWidget(self.phase)
        top.addStretch(1)
        self.status = QLabel("")
        self.status.setObjectName("status")
        self.status.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        top.addWidget(self.status, 0, Qt.AlignmentFlag.AlignVCenter)
        lay.addLayout(top)

        self.clock = QPushButton("")
        self.clock.setFlat(True)
        self.clock.setToolTip(tr("tip_clock"))
        mono = ", ".join(f'"{name}"' for name in style.MONO_FONTS)
        self.clock.setStyleSheet(
            "QPushButton { border: none; background: transparent; padding: 0;"
            f" font-family: {mono}; font-size: 112px; font-weight: 700; }}"
            " QPushButton:hover { color: #1f3a5f; }")
        self.clock.clicked.connect(self.set_clock)
        lay.addWidget(self.clock, 1)

        self.timeout_row = QLabel("")
        self.timeout_row.setObjectName("banner")
        self.timeout_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.timeout_row)

        self.big = QPushButton("")
        self.big.setObjectName("big")
        self.big.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.big.clicked.connect(self.primary)
        lay.addWidget(self.big)
        hint = QLabel(tr("hint_space"))
        hint.setObjectName("muted")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(hint)

        row = QHBoxLayout()
        row.setSpacing(8)
        for text, delta in (("−1 s", -1), ("+1 s", 1)):
            b = QPushButton(text)
            b.setToolTip(tr("tip_adjust"))
            b.clicked.connect(lambda _=False, d=delta: self.adjust(d))
            row.addWidget(b)
        set_btn = QPushButton(tr("btn_set_time"))
        set_btn.clicked.connect(self.set_clock)
        row.addWidget(set_btn)
        self.phase_btn = QPushButton(tr("btn_phase"))
        self.phase_btn.clicked.connect(self._phase_menu)
        row.addWidget(self.phase_btn)
        horn = QPushButton("🔊  " + tr("btn_horn"))
        horn.clicked.connect(self.horn.emit)
        row.addWidget(horn)
        lay.addLayout(row)

        self.finish_row = QWidget()
        fr = QHBoxLayout(self.finish_row)
        fr.setContentsMargins(0, 4, 0, 0)
        rep = QPushButton(tr("btn_report"))
        rep.setObjectName("primary")
        rep.clicked.connect(self.open_report.emit)
        new = QPushButton(tr("btn_new_game"))
        new.clicked.connect(self.new_game.emit)
        fr.addWidget(rep)
        fr.addWidget(new)
        lay.addWidget(self.finish_row)
        return c

    def _log(self) -> QFrame:
        c = _card()
        lay = QVBoxLayout(c)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(8)
        head = QHBoxLayout()
        title = QLabel(tr("log_title"))
        title.setObjectName("h2")
        head.addWidget(title)
        hint = QLabel(tr("log_hint"))
        hint.setObjectName("muted")
        head.addWidget(hint)
        head.addStretch(1)
        export = QPushButton("⤓  " + tr("btn_export"))
        export.setToolTip(tr("tip_export"))
        export.clicked.connect(self.export_events.emit)
        head.addWidget(export)
        self.edit_btn = QPushButton("✎  " + tr("btn_edit"))
        self.edit_btn.clicked.connect(self.edit_selected)
        head.addWidget(self.edit_btn)
        self.undo_btn = QPushButton("↶  " + tr("btn_undo"))
        self.undo_btn.clicked.connect(self.undo)
        head.addWidget(self.undo_btn)
        lay.addLayout(head)
        self.log = QListWidget()
        self.log.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.log.itemDoubleClicked.connect(lambda _: self.edit_selected())
        self.log.currentItemChanged.connect(lambda *_: self._log_selection())
        lay.addWidget(self.log, 1)
        return c

    def _preview(self) -> QFrame:
        c = _card()
        lay = QVBoxLayout(c)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(6)
        title = QLabel(tr("preview_title"))
        title.setObjectName("h2")
        lay.addWidget(title)
        self.preview = ScoreboardView(keep_ratio=True)
        self.preview.setMinimumSize(256, 144)
        lay.addWidget(self.preview, 1)
        return c

    # ------------------------------------------------------------- actions
    def primary(self) -> None:
        action = self.engine.primary()
        if action == "end_game" and not self._confirm(tr("confirm_end")):
            return
        self.engine.do_primary()
        self.refresh()

    def goal(self, side: str) -> None:
        if self.engine.phase == FINISHED and not self._confirm(tr("confirm_after_end")):
            return
        self.engine.goal(side)
        self.refresh()

    def remove_goal(self, side: str) -> None:
        self.engine.remove_last_goal(side)
        self.refresh()

    def timeout(self, side: str) -> None:
        self.engine.start_timeout(side)
        self.refresh()

    def penalty(self, side: str, code: str) -> None:
        title = f"{penalty_long(code)} – {team_name(self.engine, side)}"
        number = NumberPad.ask(self, title, tr("pad_hint"))
        if number is None:
            return
        self.engine.add_penalty(side, code, number)
        self.refresh()

    def remove_penalty(self, penalty_id: int) -> None:
        if self._confirm(tr("confirm_pen_remove")):
            self.engine.remove_penalty(penalty_id)
            self.refresh()

    def edit_penalty(self, penalty_id: int) -> None:
        pen = next((p for p in self.engine.penalties if p.id == penalty_id), None)
        if pen is None:
            return
        dlg = ClockDialog(self, tr("pen_time_title"), tr("pen_time_hint"), pen.remaining)
        if dlg.exec() and dlg.seconds:
            self.engine.adjust_penalty(penalty_id, dlg.seconds - pen.remaining)
            self.refresh()

    def shot(self, side: str, scored: bool) -> None:
        self.engine.shot(side, scored)
        self.refresh()

    def adjust(self, delta: int) -> None:
        eng = self.engine
        if eng.length <= 0:
            return
        # "+1 s" always adds a second to what the clock shows
        counting_down = eng.config.count_down or eng.phase not in PLAY_PHASES
        eng.adjust_clock(-delta if counting_down else delta)
        self.refresh()

    def set_clock(self) -> None:
        eng = self.engine
        if eng.length <= 0:
            return
        was_running = eng.running
        counting_down = eng.config.count_down or eng.phase not in PLAY_PHASES
        current = eng.remaining if counting_down else eng.elapsed
        dlg = ClockDialog(self, tr("clock_title"),
                          tr("clock_hint", max=mmss(eng.length)), current)
        if dlg.exec() and dlg.seconds is not None:
            value = min(dlg.seconds, eng.length)
            if counting_down:
                eng.set_remaining(value)
            else:
                eng.set_elapsed(value)
            if was_running and not eng.running:
                pass
            self.refresh()

    def undo(self) -> None:
        self.engine.undo_last()
        self.refresh()

    def edit_selected(self) -> None:
        item = self.log.currentItem()
        if item is None:
            return
        ev = self.engine.event(item.data(Qt.ItemDataRole.UserRole))
        if ev is None or ev.kind == "period_end":
            return
        dlg = EventDialog(self, self.engine, ev)
        if dlg.exec():
            if dlg.delete:
                self.engine.delete_event(ev.id)
            else:
                self.engine.edit_event(ev.id, **dlg.changes())
            self.refresh()

    def _phase_menu(self) -> None:
        eng, cfg = self.engine, self.engine.config
        menu = QMenu(self)
        title = menu.addAction(tr("phase_menu_title"))
        title.setEnabled(False)
        menu.addSeparator()
        targets: list[tuple[str, tuple[str, int]]] = [(tr("phase_pregame"), (PREGAME, 0))]
        for n in range(1, cfg.periods + 1):
            targets.append((tr("step_period", n=n), (PERIOD, n)))
            if n < cfg.periods and cfg.break_seconds > 0:
                targets.append(("      " + tr("phase_break") + f" {n}", (BREAK, n)))
        targets.append((tr("phase_overtime"), (OVERTIME, 1)))
        targets.append((tr("phase_shootout"), (SHOOTOUT, 0)))
        targets.append((tr("step_end"), (FINISHED, 0)))
        for text, target in targets:
            if target[0] == OVERTIME and cfg.overtime_seconds <= 0:
                continue
            act = menu.addAction(text)
            act.triggered.connect(lambda _=False, t=target, x=text: self._goto(t, x.strip()))
        menu.exec(self.phase_btn.mapToGlobal(self.phase_btn.rect().topLeft()))

    def _goto(self, target: tuple[str, int], text: str) -> None:
        if self._confirm(tr("confirm_goto", phase=text)):
            self.engine.goto(*target)
            if target[0] == BREAK:
                self.engine.start()
            self.refresh()

    def _confirm(self, text: str) -> bool:
        box = QMessageBox(self)
        box.setWindowTitle("UniScore")
        box.setText(text)
        yes = box.addButton(tr("yes"), QMessageBox.ButtonRole.AcceptRole)
        box.addButton(tr("no"), QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(yes)
        box.exec()
        return box.clickedButton() is yes

    # ------------------------------------------------------------- refresh
    def refresh(self, force: bool = False) -> None:
        """Rebuild everything that depends on the game structure."""
        eng = self.engine
        if not force and eng.revision == self._revision:
            return
        self._revision = eng.revision
        for panel in self.panels.values():
            panel.rebuild()
        self.phase.setText(phase_text(eng).upper())
        self.finish_row.setVisible(eng.phase == FINISHED)
        self._rebuild_log()
        last = eng.last_undoable()
        self.undo_btn.setEnabled(last is not None)
        self.undo_btn.setText("↶  " + tr("btn_undo") + (
            f":  {event_text(eng, last)} ({team_name(eng, last.team, short=True)})" if last else ""))
        self.tick(eng.snapshot())

    def _rebuild_log(self) -> None:
        eng = self.engine
        selected = None
        if self.log.currentItem() is not None:
            selected = self.log.currentItem().data(Qt.ItemDataRole.UserRole)
        scores = running_scores(eng)
        self.log.blockSignals(True)
        self.log.clear()
        for ev in reversed(eng.events):
            who = team_name(eng, ev.team, short=True) if ev.team else ""
            parts = [mmss(ev.game_seconds).rjust(6), seg_text(ev.seg).ljust(3), who,
                     event_text(eng, ev)]
            if ev.id in scores:
                parts.append(f"→  {scores[ev.id]}")
            item = QListWidgetItem("     ".join(p for p in parts if p))
            item.setData(Qt.ItemDataRole.UserRole, ev.id)
            if ev.kind == "period_end":
                item.setForeground(Qt.GlobalColor.gray)
            elif ev.kind == "goal" and not ev.player and not ev.extra.get("shootout"):
                item.setToolTip(tr("log_hint"))
            self.log.addItem(item)
            if ev.id == selected:
                self.log.setCurrentItem(item)
        self.log.blockSignals(False)
        self._log_selection()

    def _log_selection(self) -> None:
        item = self.log.currentItem()
        ev = self.engine.event(item.data(Qt.ItemDataRole.UserRole)) if item else None
        self.edit_btn.setEnabled(ev is not None and ev.kind != "period_end")

    def tick(self, snap: dict) -> None:
        """Cheap update of the things that change while the clock runs."""
        eng = self.engine
        text = snap["clock"] or "–:––"
        if self.clock.text() != text:
            self.clock.setText(text)
        action = eng.primary()
        label = primary_text(eng)
        if (action, label) != self._primary:
            self._primary = (action, label)
            mode = {"start": "start", "stop": "stop", "none": "none"}.get(action, "next")
            if action in ("start_game", "start_period", "start_overtime"):
                mode = "start"
            self.big.setText(label)
            self.big.setProperty("mode", mode)
            self.big.style().unpolish(self.big)
            self.big.style().polish(self.big)
            self.big.setEnabled(action != "none")
        if eng.phase in (SHOOTOUT, FINISHED) or (eng.phase == PREGAME and eng.length <= 0):
            status, colors = "", ""
        elif eng.running:
            status, colors = tr("status_running"), "background: #dff1e6; color: #1e6b40;"
        else:
            status, colors = tr("status_stopped"), "background: #fbe4e2; color: #9b1c1c;"
        if self.status.text() != status:
            self.status.setText(status)
            self.status.setStyleSheet(colors)
            self.status.setVisible(bool(status))
        if snap["timeout_team"]:
            t = f"{tr('ev_timeout')}  {team_name(eng, snap['timeout_team'])}   {snap['timeout']}"
        elif self.message:
            t = self.message
        else:
            t = ""
        if self.timeout_row.text() != t:
            self.timeout_row.setText(t)
        self.timeout_row.setVisible(bool(t))
        for side in (HOME, AWAY):
            self.panels[side].tick(snap[side]["penalties"])
        self.preview.set_snapshot(snap)
