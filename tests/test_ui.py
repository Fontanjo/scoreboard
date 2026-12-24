"""End-to-end smoke test of the real windows (runs head-less)."""
import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture
def window(tmp_path, monkeypatch):
    monkeypatch.setenv("UNISCORE_DATA", str(tmp_path))
    from PySide6.QtWidgets import QApplication
    from uniscore import report, sound
    from uniscore.core import storage
    from uniscore.i18n import set_language
    monkeypatch.setattr(report, "reports_dir", lambda: tmp_path)
    monkeypatch.setattr(storage, "reports_dir", lambda: tmp_path)
    monkeypatch.setattr(sound, "play", lambda name: None)
    app = QApplication.instance() or QApplication([])
    set_language("en")
    from uniscore.ui.main_window import MainWindow
    win = MainWindow(storage.Settings())
    win.show()
    yield app, win, tmp_path
    win.engine = None
    win.display.close()
    win.close()


def pump(app, seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(0.01)


def test_full_flow(window):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from uniscore.core import storage
    from uniscore.core.engine import AWAY, FINISHED, HOME, PERIOD, Engine
    from uniscore.ui.setup_page import SetupPage
    app, win, tmp = window

    page = win.stack.widget(0)
    assert isinstance(page, SetupPage)
    page.home.name.setText("Lugano")
    page.away.name.setText("Chur")
    page.start_btn.click()
    eng, ctl = win.engine, win.control
    assert ctl is not None and eng.teams[HOME].name == "Lugano"

    win.activateWindow()
    QTest.qWaitForWindowActive(win, 2000)
    QTest.keyClick(win, Qt.Key.Key_Space)             # space starts the game
    assert eng.phase == PERIOD and eng.running
    pump(app, 0.6)
    assert 0.4 < eng.elapsed < 1.5
    assert ctl.clock.text() == "19:59"
    ctl.panels[HOME].goal_btn.click()
    ctl.panels[AWAY].goal_btn.click()
    ctl.panels[AWAY].minus_btn.click()
    assert ctl.panels[HOME].score.text() == "1" and ctl.panels[AWAY].score.text() == "0"
    eng.add_penalty(AWAY, "2", "9")
    pump(app, 0.2)
    assert len(ctl.panels[AWAY]._pen_labels) == 1
    QTest.keyClick(win, Qt.Key.Key_Space)
    assert not eng.running

    # auto-save: a fresh engine restored from disk matches, clock stopped
    pump(app, 0.2)
    back = Engine.from_dict(storage.load_game())
    assert back.score(HOME) == 1 and len(back.penalties) == 1 and not back.running

    # language switch rebuilds the page without losing the game
    win.change_language("it")
    assert win.engine is eng and win.control.panels[HOME].score.text() == "1"
    assert "GOL" in win.control.panels[HOME].goal_btn.text()

    # themes and public display
    win._apply_theme("arena")
    win.set_display(True)
    pump(app, 0.2)
    assert win.display.isVisible() and not win.display.grab().isNull()

    # unsaved events are noticed; exporting (or the automatic report) clears that
    from uniscore import report
    assert win._unsaved_events()
    assert report.export(eng, tmp / "manual.csv")
    win._exported_revision = eng.revision
    assert not win._unsaved_events()
    eng.goal(HOME)
    assert win._unsaved_events()
    win.settings["ask_save"] = False
    assert not win._unsaved_events()
    win.settings["ask_save"] = True

    eng.finish()
    pump(app, 0.3)
    assert eng.phase == FINISHED
    assert list(tmp.glob("*_Lugano_vs_Chur.html"))
    assert not win._unsaved_events()          # the finished game's report is on disk


def test_restores_a_game_after_a_crash(tmp_path, monkeypatch):
    monkeypatch.setenv("UNISCORE_DATA", str(tmp_path))
    from PySide6.QtWidgets import QApplication
    from uniscore.core import storage
    from uniscore.core.engine import HOME, Engine
    app = QApplication.instance() or QApplication([])
    eng = Engine()
    eng.tick(1.0)
    eng.do_primary()
    eng.tick(400.0)
    eng.goal(HOME)
    storage.save_game(eng.to_dict())          # ... power cut here, clock was running
    from uniscore.ui.main_window import MainWindow
    win = MainWindow(storage.Settings())
    assert win.control is not None
    assert win.engine.score(HOME) == 1 and not win.engine.running
    assert win.control.clock.text() == "13:21"
    assert win.control.message
    win.engine = None
    win.display.close()
    win.close()


def test_clock_is_big_and_in_the_centre_of_the_public_screen():
    """Guards the one thing a scoreboard must never get wrong: a large,
    central clock. Uses the segment theme, which needs no fonts."""
    from PySide6.QtCore import QRectF, QSize
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QApplication
    from uniscore.core.engine import Engine, Team
    from uniscore.ui.dialogs import theme_pixmap
    from uniscore.ui.display import clock_area
    from uniscore.ui.themes import THEMES
    app = QApplication.instance() or QApplication([])
    eng = Engine(None, Team("Ticino Unihockey"), Team("UHC Thun"))
    eng.tick(0.0)
    eng.do_primary()
    eng.tick(531.0)
    theme = THEMES["arena"]
    img = theme_pixmap(theme, QSize(1280, 720), eng.snapshot()).toImage()
    area = clock_area(QRectF(0, 0, 1280, 720)).toAlignedRect()
    assert abs(area.center().x() - 640) <= 2 and area.height() >= 0.2 * 720
    lit = QColor(theme.clock).rgb()

    def count(x0, y0, x1, y1):
        return sum(1 for y in range(y0, y1, 2) for x in range(x0, x1, 2)
                   if img.pixel(x, y) == lit)

    inside = count(area.left(), area.top(), area.right(), area.bottom())
    everywhere = count(0, 0, 1280, 360)
    assert inside > 1500, "the clock is missing or tiny"
    assert inside > 0.9 * everywhere, "the clock is drawn outside its place"
