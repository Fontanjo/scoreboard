"""Main (operator) window: top bar, pages, the clock timer and auto-save."""

from __future__ import annotations

import time

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication, QKeySequence, QShortcut
from PySide6.QtWidgets import (QFileDialog, QFrame, QHBoxLayout, QLabel, QMainWindow, QMenu, QMessageBox,
                               QPushButton, QStackedWidget, QVBoxLayout, QWidget)

from .. import APP_NAME, __version__, sound
from ..core import storage
from ..core.engine import FINISHED, PREGAME, Engine
from ..i18n import LANGUAGES, current_language, set_language, tr
from ..report import export, report_base, save_report
from .control_page import ControlPage
from .dialogs import SettingsDialog, ThemeDialog
from .display import DisplayWindow
from .setup_page import SetupPage
from .themes import get_theme

TICK_MS = 50
SAVE_EVERY_S = 5.0


class MainWindow(QMainWindow):
    def __init__(self, settings: storage.Settings):
        super().__init__()
        self.settings = settings
        self.engine: Engine | None = None
        self.control: ControlPage | None = None
        self.display = DisplayWindow()
        self.display.set_theme(get_theme(settings["theme"]))
        self._saved_revision = -1
        self._last_save = 0.0
        self._report_path = None
        self._exported_revision = -1
        self.setWindowTitle(f"{APP_NAME} – {tr('app_subtitle')}")
        self.resize(1280, 800)
        self.setMinimumSize(1040, 680)

        root = QWidget()
        self.root_layout = QVBoxLayout(root)
        self.root_layout.setContentsMargins(0, 0, 0, 0)
        self.root_layout.setSpacing(0)
        self.setCentralWidget(root)
        self.topbar: QFrame | None = None
        self.stack = QStackedWidget()
        self._build_topbar()
        self.root_layout.addWidget(self.stack, 1)

        QShortcut(QKeySequence(Qt.Key.Key_Space), self, activated=self._space)
        QShortcut(QKeySequence("Ctrl+Z"), self, activated=self._undo)
        QShortcut(QKeySequence(Qt.Key.Key_F11), self, activated=self.toggle_display)

        saved = storage.load_game()
        restored = False
        if saved:
            try:
                self.engine = Engine.from_dict(saved)
                restored = self.engine.phase != FINISHED
            except Exception:
                self.engine = None
        if restored:
            self._show_control(tr("msg_restored") if self.engine.phase != PREGAME else "")
        else:
            self.engine = None
            self._show_setup()

        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self._tick)
        self.timer.start(TICK_MS)
        QGuiApplication.instance().screenAdded.connect(lambda _: self._screens_changed())
        QGuiApplication.instance().screenRemoved.connect(lambda _: self._screens_changed())
        if len(QGuiApplication.screens()) > 1:
            QTimer.singleShot(300, lambda: self.set_display(True))

    # --------------------------------------------------------------- top bar
    def _build_topbar(self) -> None:
        if self.topbar is not None:
            self.root_layout.removeWidget(self.topbar)
            self.topbar.deleteLater()
        bar = QFrame()
        bar.setObjectName("topbar")
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(18, 9, 18, 9)
        lay.setSpacing(8)
        brand = QLabel(APP_NAME.upper())
        brand.setObjectName("brand")
        lay.addWidget(brand)
        lay.addStretch(1)

        def top(text: str, slot=None, tip: str = "") -> QPushButton:
            b = QPushButton(text)
            b.setObjectName("top")
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            if tip:
                b.setToolTip(tip)
            if slot:
                b.clicked.connect(slot)
            lay.addWidget(b)
            return b

        top(tr("top_new_game"), self.new_game)
        self.display_btn = top("", self.toggle_display, tr("tip_display"))
        self.display_btn.setCheckable(True)
        self.screen_btn = top(tr("top_screen"))
        self.screen_btn.clicked.connect(self._screen_menu)
        top(tr("top_theme"), self.choose_theme)
        rep = top(tr("top_report") + " ▾")
        rep_menu = QMenu(rep)
        rep_menu.addAction(tr("rep_open"), self.open_report)
        rep_menu.addAction(tr("rep_export"), self.export_events)
        rep_menu.addAction(tr("rep_folder"), self.open_reports_folder)
        rep.setMenu(rep_menu)
        top("⚙  " + tr("top_settings"), self.show_settings)
        lang = top(current_language().upper() + " ▾")
        menu = QMenu(lang)
        for code, name in LANGUAGES.items():
            menu.addAction(name, lambda c=code: self.change_language(c))
        lang.setMenu(menu)
        top("?", self.show_help)
        self.topbar = bar
        self.root_layout.insertWidget(0, bar)
        self._update_topbar()

    def _update_topbar(self) -> None:
        on = self.display.isVisible()
        self.display_btn.setChecked(on)
        self.display_btn.setText(("● " if on else "○ ") + tr("top_display"))

    # ----------------------------------------------------------------- pages
    def _set_page(self, page: QWidget) -> None:
        while self.stack.count():
            old = self.stack.widget(0)
            self.stack.removeWidget(old)
            old.deleteLater()
        self.stack.addWidget(page)

    def _show_setup(self) -> None:
        can_resume = self.engine is not None and self.engine.phase != FINISHED
        page = SetupPage(self.settings, can_resume)
        page.start.connect(self._start_game)
        page.resume.connect(lambda: self._show_control())
        self.control = None
        self._set_page(page)

    def _show_control(self, message: str = "") -> None:
        self.control = ControlPage(self.engine)
        self.control.message = message
        self.control.preview.set_theme(get_theme(self.settings["theme"]))
        self.control.horn.connect(lambda: self._play("horn"))
        self.control.new_game.connect(self.new_game)
        self.control.open_report.connect(self.open_report)
        self.control.export_events.connect(self.export_events)
        self._set_page(self.control)
        self._push()

    def _start_game(self, engine: Engine) -> None:
        self.engine = engine
        self._report_path = None
        self._exported_revision = -1
        self._saved_revision = -1
        self._show_control()

    def new_game(self) -> None:
        if self.control is None:
            return
        eng = self.engine
        in_progress = eng is not None and eng.phase not in (PREGAME, FINISHED)
        if in_progress and not self._confirm(tr("confirm_new_game")):
            return
        if not self._ask_save_events():
            return
        if eng is not None and eng.phase != FINISHED and eng.events:
            save_report(eng)
        if eng is not None and eng.phase in (PREGAME, FINISHED):
            self.engine = None
            storage.clear_game()
        self._show_setup()

    # ------------------------------------------------------------------ tick
    def _tick(self) -> None:
        eng = self.engine
        if eng is None:
            return
        was_finished = eng.phase == FINISHED
        if self.display_btn.isChecked() != self.display.isVisible():
            self._update_topbar()
        for signal in eng.tick(time.monotonic()):
            self._play(signal)
        if self.control is not None:
            if self.control.message and eng.running:
                self.control.message = ""
            self.control.refresh()
        self._push()
        if eng.phase == FINISHED and not was_finished:
            self._finished()
        now = time.monotonic()
        if eng.revision != self._saved_revision or (
                eng.running and now - self._last_save > SAVE_EVERY_S):
            self._saved_revision = eng.revision
            self._last_save = now
            storage.save_game(eng.to_dict())
            if eng.phase == FINISHED:
                self._report_path = save_report(eng)
                if self._report_path:        # the report on disk is up to date
                    self._exported_revision = eng.revision

    def _push(self) -> None:
        if self.engine is None:
            return
        snap = self.engine.snapshot()
        if self.display.isVisible():
            self.display.set_snapshot(snap)
        if self.control is not None:
            self.control.tick(snap)

    def _finished(self) -> None:
        self._report_path = save_report(self.engine)
        if self.control is not None and self._report_path:
            self.control.message = tr("msg_report_saved", path=str(self._report_path.parent))

    def _play(self, name: str) -> None:
        if self.settings["sound"]:
            sound.play(name)

    def _space(self) -> None:
        if self.control is not None and self.engine.primary() in (
                "start", "stop", "start_game", "start_period", "start_overtime"):
            self.control.primary()

    def _undo(self) -> None:
        if self.control is not None:
            self.control.undo()

    # --------------------------------------------------------------- display
    def set_display(self, on: bool) -> None:
        if on:
            self.display.show_on(int(self.settings["display_screen"]))
            if self.engine is not None:
                self.display.set_snapshot(self.engine.snapshot())
            self.activateWindow()
        else:
            self.display.hide()
        self._update_topbar()

    def toggle_display(self) -> None:
        self.set_display(not self.display.isVisible())

    def _screens_changed(self) -> None:
        if self.display.isVisible():
            QTimer.singleShot(500, lambda: self.set_display(True))

    def _screen_menu(self) -> None:
        menu = QMenu(self)
        current = int(self.settings["display_screen"])
        entries = [(-1, tr("screen_auto"))]
        for i, s in enumerate(QGuiApplication.screens()):
            g = s.geometry()
            entries.append((i, f"{tr('screen_n', n=i + 1)}  –  {g.width()}×{g.height()}"))
        for index, text in entries:
            act = menu.addAction(("✓  " if index == current else "     ") + text)
            act.triggered.connect(lambda _=False, i=index: self._choose_screen(i))
        menu.addSeparator()
        hint = menu.addAction(tr("screen_hint"))
        hint.setEnabled(False)
        menu.exec(self.screen_btn.mapToGlobal(self.screen_btn.rect().bottomLeft()))

    def _choose_screen(self, index: int) -> None:
        self.settings["display_screen"] = index
        self.set_display(True)

    def choose_theme(self) -> None:
        snap = self.engine.snapshot() if self.engine is not None else None
        dlg = ThemeDialog(self, self.settings["theme"], snap)
        dlg.chosen.connect(self._apply_theme)
        dlg.exec()

    def _apply_theme(self, theme_id: str) -> None:
        self.settings["theme"] = theme_id
        theme = get_theme(theme_id)
        self.display.set_theme(theme)
        if self.control is not None:
            self.control.preview.set_theme(theme)

    # ------------------------------------------------------------------ misc
    def show_settings(self) -> None:
        SettingsDialog(self, self.settings).exec()

    def open_report(self) -> None:
        path = None
        if self.engine is not None and self.engine.events:
            path = save_report(self.engine)
        target = path if path else storage.reports_dir()
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))

    def open_reports_folder(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(storage.reports_dir())))

    def export_events(self) -> bool:
        """Ask where to save the events (CSV, HTML or JSON). True if saved."""
        eng = self.engine
        if eng is None or not eng.events:
            self._info(tr("exp_nothing"))
            return False
        filters = {".csv": tr("exp_csv"), ".html": tr("exp_html"), ".json": tr("exp_json")}
        path, chosen = QFileDialog.getSaveFileName(
            self, tr("rep_export"), str(report_base(eng).with_suffix(".csv")),
            ";;".join(f"{text} (*{ext})" for ext, text in filters.items()))
        if not path:
            return False
        from pathlib import Path
        target = Path(path)
        if target.suffix.lower() not in filters:
            ext = next((e for e, text in filters.items() if chosen.startswith(text)), ".csv")
            target = target.with_name(target.name + ext)
        if not export(eng, target):
            self._info(tr("exp_failed"))
            return False
        self._exported_revision = eng.revision
        if self.control is not None:
            self.control.message = tr("exp_saved", path=str(target))
        return True

    def _unsaved_events(self) -> bool:
        eng = self.engine
        return (eng is not None and eng.last_undoable() is not None
                and eng.revision != self._exported_revision and bool(self.settings["ask_save"]))

    def _ask_save_events(self) -> bool:
        """Offer to save unsaved events. False means: cancel what you were doing."""
        if not self._unsaved_events():
            return True
        box = QMessageBox(self)
        box.setWindowTitle(APP_NAME)
        box.setText(tr("ask_save_text"))
        save = box.addButton(tr("ask_save_yes"), QMessageBox.ButtonRole.AcceptRole)
        skip = box.addButton(tr("ask_save_no"), QMessageBox.ButtonRole.DestructiveRole)
        box.addButton(tr("cancel"), QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(save)
        box.exec()
        if box.clickedButton() is save:
            return self.export_events()
        return box.clickedButton() is skip

    def _info(self, text: str) -> None:
        box = QMessageBox(self)
        box.setWindowTitle(APP_NAME)
        box.setText(text)
        box.exec()

    def change_language(self, code: str) -> None:
        if code == current_language():
            return
        set_language(code)
        self.settings["language"] = code
        self.setWindowTitle(f"{APP_NAME} – {tr('app_subtitle')}")
        self._build_topbar()
        if self.control is not None:
            self._show_control()
        else:
            self._show_setup()
        self.display.refresh()

    def show_help(self) -> None:
        box = QMessageBox(self)
        box.setWindowTitle(f"{APP_NAME} {__version__}")
        box.setTextFormat(Qt.TextFormat.RichText)
        box.setText(tr("help_text"))
        box.exec()

    def _confirm(self, text: str) -> bool:
        box = QMessageBox(self)
        box.setWindowTitle(APP_NAME)
        box.setText(text)
        yes = box.addButton(tr("yes"), QMessageBox.ButtonRole.AcceptRole)
        box.addButton(tr("no"), QMessageBox.ButtonRole.RejectRole)
        box.exec()
        return box.clickedButton() is yes

    def closeEvent(self, event) -> None:
        eng = self.engine
        if eng is not None and eng.running and eng.phase not in (PREGAME, FINISHED):
            if not self._confirm(tr("confirm_quit")):
                event.ignore()
                return
        if not self._ask_save_events():
            event.ignore()
            return
        if eng is not None:
            eng.stop()
            storage.save_game(eng.to_dict())
        self.display.close()
        event.accept()
