"""Render screenshots of the app without touching the user's settings.

    python tools/screenshots.py [output_folder]
"""
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("UNISCORE_DATA", tempfile.mkdtemp(prefix="uniscore-shots-"))
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from PySide6.QtCore import QSize  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from uniscore.core.config import preset_config  # noqa: E402
from uniscore.core.engine import AWAY, HOME, Engine, Team  # noqa: E402
from uniscore.core.storage import Settings  # noqa: E402
from uniscore.i18n import set_language  # noqa: E402
from uniscore.ui import style  # noqa: E402
from uniscore.ui.dialogs import (ConfigDialog, NumberPad, SettingsDialog, ThemeDialog,
                                 theme_pixmap)  # noqa: E402
from uniscore.ui.main_window import MainWindow  # noqa: E402
from uniscore.ui.themes import THEMES  # noqa: E402


def demo_engine() -> Engine:
    cfg = preset_config("es_3x20")
    cfg.competition = "Herren NLB · Runde 14"
    eng = Engine(cfg, Team("Ticino Unihockey", "TIU", "#1f4e9c"),
                 Team("UHC Thun", "THU", "#b3261e"))
    t = [100.0]

    def run(sec):
        t[0] += sec
        eng.tick(t[0])

    eng.tick(t[0])
    eng.do_primary()
    run(312); eng.goal(HOME, "17", "8")
    run(401); eng.goal(AWAY, "21")
    run(500); run(700)          # period 1 ends, break runs out
    eng.do_primary()
    run(95); eng.goal(HOME, "9", "17")
    run(260); eng.goal(HOME)
    run(120); eng.add_penalty(AWAY, "2", "14", "")
    run(31); eng.add_penalty(HOME, "2+10", "5")
    run(24.4)
    return eng


def main() -> None:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/screenshots")
    out.mkdir(parents=True, exist_ok=True)
    app = QApplication([])
    style.apply(app)

    for lang in ("en", "it"):
        set_language(lang)
        settings = Settings()
        win = MainWindow(settings)
        win.timer.stop()
        win.resize(1366, 768)
        win.show(); app.processEvents()
        win.grab().save(str(out / f"setup_{lang}.png"))
        win._start_game(demo_engine())
        app.processEvents()
        win.grab().save(str(out / f"control_{lang}.png"))
        if lang == "en":
            dlg = ConfigDialog(win, win.engine.config); dlg.show(); app.processEvents()
            dlg.grab().save(str(out / "format_en.png")); dlg.close()
            sd = SettingsDialog(win, settings); sd.show(); app.processEvents()
            sd.grab().save(str(out / "settings_en.png")); sd.close()
            pad = NumberPad(win, "2 minutes – UHC Thun", "Player number. You can leave it empty.")
            pad.show(); app.processEvents()
            pad.grab().save(str(out / "numberpad_en.png")); pad.close()
            td = ThemeDialog(win, "classic", win.engine.snapshot()); td.show(); app.processEvents()
            td.grab().save(str(out / "themes_en.png")); td.close()
            snap = win.engine.snapshot()
            for theme in THEMES.values():
                theme_pixmap(theme, QSize(1280, 720), snap).save(str(out / f"display_{theme.id}.png"))
        win.engine = None
        win.display.close(); win.close()
    print("saved to", out)


if __name__ == "__main__":
    main()
