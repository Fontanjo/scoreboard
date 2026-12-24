"""Application entry point."""

from __future__ import annotations

import datetime as _dt
import sys
import traceback

from PySide6.QtCore import QLocale, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QApplication

from . import APP_NAME, __version__, sound
from .core import storage
from .i18n import set_language
from .ui import style
from .ui.themes import load_user_themes


def app_icon(size: int = 256) -> QPixmap:
    """The icon is drawn in code: a small scoreboard, no image files needed."""
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    s = size / 64
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#14233d"))
    p.drawRoundedRect(QRectF(2 * s, 8 * s, 60 * s, 48 * s), 9 * s, 9 * s)
    p.setBrush(QColor("#c9a45c"))
    p.drawRoundedRect(QRectF(22 * s, 14 * s, 20 * s, 7 * s), 2 * s, 2 * s)
    p.setBrush(QColor("#f4efe4"))
    for x in (9, 39):
        p.drawRoundedRect(QRectF(x * s, 27 * s, 16 * s, 22 * s), 3 * s, 3 * s)
    p.setBrush(QColor("#c9a45c"))
    for y in (33, 43):
        p.drawEllipse(QPointF(32 * s, y * s), 2.2 * s, 2.2 * s)
    p.end()
    return pm


def _install_crash_log() -> None:
    """An unexpected error must never take the scoreboard down mid-game."""

    def hook(exc_type, exc, tb):
        try:
            with open(storage.data_dir() / "errors.log", "a", encoding="utf-8") as fh:
                fh.write(f"\n--- {_dt.datetime.now().isoformat()} v{__version__}\n")
                traceback.print_exception(exc_type, exc, tb, file=fh)
        except OSError:
            pass

    sys.excepthook = hook


def _selftest(app: QApplication, window) -> None:
    """Used by the build to prove the packaged program really works: runs a
    game for a few seconds with the public screen open, measures CPU use,
    tries the network import and writes ``selftest.json``."""
    import time

    from .core.engine import Engine, Team
    from .net import swissunihockey as su

    window._start_game(Engine(None, Team("Home", "HOM"), Team("Away", "AWY", "#b3261e")))
    window.engine.do_primary()
    window.engine.set_remaining(600.0)
    window.set_display(True)
    result = {"version": __version__}
    marks = [(time.monotonic(), time.process_time())]

    def net_done(clubs, error):
        result["clubs"] = len(clubs) if clubs else 0
        result["net_error"] = str(error) if error else ""

    su.run_async(su.clubs, net_done, True)

    def cpu(key: str) -> None:
        now = (time.monotonic(), time.process_time())
        result[key] = round(100 * (now[1] - marks[-1][1]) / (now[0] - marks[-1][0]), 1)
        marks.append(now)

    def last_minute():
        cpu("cpu_percent_normal")
        window.engine.set_remaining(50.0)    # tenths of a second: the busiest case

    def finish():
        cpu("cpu_percent_last_minute")
        result["clock"] = window.engine.clock_text()
        result["display_visible"] = window.display.isVisible()
        storage.write_json(storage.data_dir() / "selftest.json", result)
        window.engine.stop()
        storage.clear_game()
        window.engine = None
        app.quit()

    QTimer.singleShot(2000, lambda: cpu("cpu_percent_startup"))
    QTimer.singleShot(6000, last_minute)
    QTimer.singleShot(10000, finish)


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    _install_crash_log()
    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(__version__)
    style.apply(app)
    app.setWindowIcon(QIcon(app_icon()))

    settings = storage.Settings()
    lang = settings["language"]
    if not lang:
        lang = "it" if QLocale.system().name().lower().startswith("it") else "en"
    set_language(lang)
    load_user_themes()
    sound.configure(settings["horn_mode"], settings["horn_file"])
    sound.prepare()

    from .ui.main_window import MainWindow
    window = MainWindow(settings)
    window.show()
    if "--selftest" in argv:
        _selftest(app, window)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
