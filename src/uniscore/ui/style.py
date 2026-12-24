"""Look of the operator window: calm, large, high-contrast controls."""

INK = "#1d2433"
MUTED = "#6b7280"
BG = "#f2efe9"
CARD = "#ffffff"
LINE = "#ddd8ce"
NAVY = "#1f3a5f"
GREEN = "#2e7d4f"
RED = "#b3261e"
GOLD = "#a8813a"

UI_FONTS = ["Segoe UI", "Helvetica Neue", "Noto Sans", "DejaVu Sans", "Arial"]
MONO_FONTS = ["Cascadia Mono", "Consolas", "Menlo", "DejaVu Sans Mono", "Courier New"]

TEAM_COLORS = ["#1f4e9c", "#b3261e", "#1e7a46", "#e0a800", "#111111", "#f4f4f4",
               "#e8590c", "#6f2da8", "#0b7285", "#c2185b", "#5d4037", "#6b7280"]

QSS = f"""
* {{ font-family: "Segoe UI", "Helvetica Neue", "Noto Sans", "DejaVu Sans", Arial; }}
QWidget {{ color: {INK}; font-size: 15px; }}
QMainWindow, QDialog, #page {{ background: {BG}; }}
QFrame#card {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 14px; }}
QFrame#topbar {{ background: {NAVY}; }}
QFrame#topbar QLabel {{ color: #ffffff; }}
QLabel#brand {{ font-size: 19px; font-weight: 600; letter-spacing: 1px; }}
QLabel#h1 {{ font-size: 26px; font-weight: 600; }}
QLabel#h2 {{ font-size: 17px; font-weight: 600; }}
QLabel#muted {{ color: {MUTED}; }}
QLabel#teamname {{ font-size: 21px; font-weight: 600; }}
QLabel#score {{ font-size: 84px; font-weight: 700; }}
QLabel#phase {{ font-size: 20px; font-weight: 600; color: {GOLD}; letter-spacing: 1px; }}
QLabel#status {{ font-size: 14px; font-weight: 600; border-radius: 11px; padding: 3px 12px; }}
QLabel#banner {{ background: #fff4d6; border: 1px solid #e6c56a; border-radius: 10px;
                 padding: 8px 12px; font-weight: 600; }}

QPushButton {{ background: {CARD}; border: 1px solid #c9c3b6; border-radius: 10px;
               padding: 9px 16px; min-height: 26px; font-weight: 600; }}
QPushButton:hover {{ background: #f7f5f0; border-color: #a9a293; }}
QPushButton:pressed {{ background: #e9e5dc; }}
QPushButton:disabled {{ color: #b3aea3; background: #f0ede7; border-color: #e0dbd0; }}
QPushButton#primary {{ background: {NAVY}; color: white; border: none; font-size: 17px;
                       padding: 12px 22px; }}
QPushButton#primary:hover {{ background: #284a78; }}
QPushButton#primary:disabled {{ background: #a9b4c4; color: #eef1f5; }}
QPushButton#goal {{ background: {NAVY}; color: white; border: none; font-size: 24px;
                    font-weight: 700; min-height: 62px; }}
QPushButton#goal:hover {{ background: #284a78; }}
QPushButton#goal:pressed {{ background: #16293f; }}
QPushButton#big {{ color: white; border: none; font-size: 30px; font-weight: 700;
                   min-height: 104px; border-radius: 16px; }}
QPushButton#big[mode="start"] {{ background: {GREEN}; }}
QPushButton#big[mode="start"]:hover {{ background: #359260; }}
QPushButton#big[mode="stop"] {{ background: {RED}; }}
QPushButton#big[mode="stop"]:hover {{ background: #c93a31; }}
QPushButton#big[mode="next"] {{ background: {NAVY}; }}
QPushButton#big[mode="next"]:hover {{ background: #284a78; }}
QPushButton#big[mode="none"] {{ background: #a9b4c4; }}
QPushButton#top {{ background: transparent; color: white; border: 1px solid rgba(255,255,255,70);
                   padding: 6px 14px; min-height: 22px; }}
QPushButton#top:hover {{ background: rgba(255,255,255,28); }}
QPushButton#top:checked {{ background: rgba(255,255,255,45); }}
QPushButton::menu-indicator {{ image: none; width: 0; }}
QPushButton#small {{ padding: 4px 10px; min-height: 20px; font-size: 13px; }}
QPushButton#danger {{ color: {RED}; }}
QPushButton#pad {{ font-size: 26px; min-height: 58px; min-width: 76px; }}

QLineEdit, QSpinBox, QComboBox {{ background: white; border: 1px solid #c9c3b6;
    border-radius: 8px; padding: 7px 10px; min-height: 24px; selection-background-color: {NAVY}; }}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{ border: 2px solid {NAVY}; padding: 6px 9px; }}
QLineEdit#bigedit {{ font-size: 34px; font-weight: 700; padding: 10px; }}
QListWidget {{ background: white; border: 1px solid {LINE}; border-radius: 10px; outline: none; }}
QListWidget::item {{ padding: 8px 10px; border-bottom: 1px solid #f0ede7; color: {INK}; }}
QListWidget::item:selected {{ background: #dfe8f3; color: {INK}; }}
QListWidget::item:hover {{ background: #f3f6fa; }}
QMenu {{ background: white; border: 1px solid {LINE}; padding: 6px; }}
QMenu::item {{ padding: 8px 26px 8px 16px; border-radius: 6px; }}
QMenu::item:selected {{ background: #dfe8f3; color: {INK}; }}
QCheckBox {{ spacing: 9px; min-height: 28px; }}
QCheckBox::indicator {{ width: 20px; height: 20px; }}
QToolTip {{ background: {INK}; color: white; border: none; padding: 5px 8px; }}
QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ width: 12px; background: transparent; }}
QScrollBar::handle:vertical {{ background: #c9c3b6; border-radius: 6px; min-height: 30px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
"""


def light_palette():
    """A fixed light palette, so the operator window looks the same whether
    Windows is in light or dark mode."""
    from PySide6.QtGui import QColor, QPalette
    pal = QPalette()
    roles = {
        QPalette.ColorRole.Window: BG, QPalette.ColorRole.WindowText: INK,
        QPalette.ColorRole.Base: "#ffffff", QPalette.ColorRole.AlternateBase: "#f7f5f0",
        QPalette.ColorRole.Text: INK, QPalette.ColorRole.Button: CARD,
        QPalette.ColorRole.ButtonText: INK, QPalette.ColorRole.Highlight: NAVY,
        QPalette.ColorRole.HighlightedText: "#ffffff", QPalette.ColorRole.ToolTipBase: INK,
        QPalette.ColorRole.ToolTipText: "#ffffff", QPalette.ColorRole.PlaceholderText: "#9aa0aa",
        QPalette.ColorRole.Mid: LINE, QPalette.ColorRole.Dark: "#a9a293",
        QPalette.ColorRole.Light: "#ffffff", QPalette.ColorRole.Midlight: "#ebe7df",
    }
    for role, color in roles.items():
        pal.setColor(role, QColor(color))
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor("#b3aea3"))
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor("#b3aea3"))
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, QColor("#b3aea3"))
    return pal


def apply(app) -> None:
    from PySide6.QtGui import QFont
    app.setStyle("Fusion")
    app.setPalette(light_palette())
    font = QFont()
    font.setFamilies(UI_FONTS)
    font.setPixelSize(15)
    app.setFont(font)
    app.setStyleSheet(QSS)
