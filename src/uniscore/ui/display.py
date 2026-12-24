"""The public (player/spectator facing) scoreboard.

``paint_scoreboard`` draws a snapshot of the game into any rectangle, so the
same code renders the full-screen window, the small preview in the control
window and the theme thumbnails. Everything scales with the rectangle.
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QColor, QFont, QFontMetricsF, QGuiApplication, QLinearGradient,
                           QPainter, QPainterPath, QPixmap, QPolygonF)
from PySide6.QtWidgets import QWidget

from ..core.engine import AWAY, BREAK, FINISHED, HOME, OVERTIME, PERIOD, PREGAME, SHOOTOUT
from ..i18n import tr
from .themes import Theme, get_theme

# ------------------------------------------------------------------ helpers
_pixmaps: dict[str, QPixmap] = {}


def logo_pixmap(path: str) -> QPixmap | None:
    if not path:
        return None
    if path not in _pixmaps:
        _pixmaps[path] = QPixmap(path)
        if len(_pixmaps) > 64:
            _pixmaps.pop(next(iter(_pixmaps)))
    pm = _pixmaps[path]
    return None if pm.isNull() else pm


def _font(families: list[str], px: float, bold: bool = False, spacing: float = 0.0) -> QFont:
    f = QFont()
    f.setFamilies(families)
    f.setPixelSize(max(4, int(px)))
    f.setBold(bold)
    if spacing:
        f.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 100 + spacing)
    return f


def draw_fit(p: QPainter, rect: QRectF, text: str, families: list[str], color: str,
             align=Qt.AlignmentFlag.AlignCenter, bold: bool = False, spacing: float = 0.0,
             scale: float = 0.8, max_px: float = 0.0) -> None:
    """Draw one line of text as large as fits into ``rect``."""
    if not text or rect.width() <= 2 or rect.height() <= 2:
        return
    px = fit_px(rect, text, families, bold, spacing, scale)
    if max_px:
        px = min(px, max_px)
    font = _font(families, px, bold, spacing)
    p.setFont(font)
    p.setPen(QColor(color))
    p.drawText(rect, int(align | Qt.AlignmentFlag.AlignVCenter) if not (
        align & (Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignBottom)) else int(align), text)


def fit_px(rect: QRectF, text: str, families: list[str], bold: bool = False,
           spacing: float = 0.0, scale: float = 0.8) -> float:
    """Largest pixel size at which ``text`` fits into ``rect``."""
    px = rect.height() * scale
    width = QFontMetricsF(_font(families, px, bold, spacing)).horizontalAdvance(text)
    if width > rect.width() and width > 0:
        px *= rect.width() / width * 0.98
    return px


# seven-segment patterns: a b c d e f g
_SEG = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc",
        "5": "afgcd", "6": "afgecd", "7": "abc", "8": "abcdefg", "9": "abcdfg", "-": "g"}
_NARROW = ":."


def _segment_polys(x: float, y: float, w: float, h: float) -> dict[str, QPolygonF]:
    t = min(w, h) * 0.17          # segment thickness
    g = t * 0.14                  # gap between segments
    half = h / 2

    def hbar(cy: float) -> QPolygonF:
        l, r = x + t / 2 + g, x + w - t / 2 - g
        return QPolygonF([QPointF(l, cy), QPointF(l + t / 2, cy - t / 2), QPointF(r - t / 2, cy - t / 2),
                          QPointF(r, cy), QPointF(r - t / 2, cy + t / 2), QPointF(l + t / 2, cy + t / 2)])

    def vbar(cx: float, top: float, bottom: float) -> QPolygonF:
        a, b = top + g, bottom - g
        return QPolygonF([QPointF(cx, a), QPointF(cx + t / 2, a + t / 2), QPointF(cx + t / 2, b - t / 2),
                          QPointF(cx, b), QPointF(cx - t / 2, b - t / 2), QPointF(cx - t / 2, a + t / 2)])

    top, mid, bot = y + t / 2, y + half, y + h - t / 2
    left, right = x + t / 2, x + w - t / 2
    return {"a": hbar(top), "g": hbar(mid), "d": hbar(bot),
            "f": vbar(left, top, mid), "b": vbar(right, top, mid),
            "e": vbar(left, mid, bot), "c": vbar(right, mid, bot)}


def draw_digits(p: QPainter, rect: QRectF, text: str, theme: Theme, color: str,
                align=Qt.AlignmentFlag.AlignHCenter) -> None:
    """Draw a number/clock in fixed-width cells so it never jitters."""
    if not text or rect.width() <= 2 or rect.height() <= 2:
        return
    segment = theme.digits == "segment"
    h = rect.height()
    if segment:
        cell, gap = h * 0.52, h * 0.13
    else:
        font = _font(theme.digit_fonts, h / 0.74, theme.bold_digits)
        fm = QFontMetricsF(font)
        cell = max(fm.horizontalAdvance(d) for d in "0123456789") * 1.03
        gap = 0.0
    widths = [cell * 0.42 if ch in _NARROW else cell for ch in text]
    total = sum(widths) + gap * (len(text) - 1)
    if total > rect.width():
        k = rect.width() / total
        h, cell, gap, total = h * k, cell * k, gap * k, rect.width()
        widths = [w * k for w in widths]
        if not segment:
            font = _font(theme.digit_fonts, h / 0.74, theme.bold_digits)
            fm = QFontMetricsF(font)
    if align & Qt.AlignmentFlag.AlignLeft:
        x = rect.left()
    elif align & Qt.AlignmentFlag.AlignRight:
        x = rect.right() - total
    else:
        x = rect.center().x() - total / 2
    y = rect.center().y() - h / 2
    col = QColor(color)
    p.setPen(Qt.PenStyle.NoPen)
    if segment:
        off = QColor(theme.segment_off) if theme.segment_off else None
        for ch, w in zip(text, widths):
            if ch in _NARROW:
                r = cell * 0.09
                p.setBrush(col)
                cx = x + w / 2
                ys = (y + h * 0.33, y + h * 0.67) if ch == ":" else (y + h - r,)
                for cy in ys:
                    p.drawRect(QRectF(cx - r, cy - r, 2 * r, 2 * r))
            else:
                lit = _SEG.get(ch, "")
                for name, poly in _segment_polys(x, y, w, h).items():
                    if name in lit:
                        p.setBrush(col)
                        p.drawPolygon(poly)
                    elif off is not None:
                        p.setBrush(off)
                        p.drawPolygon(poly)
            x += w + gap
        return
    p.setFont(font)
    p.setPen(col)
    tight = fm.tightBoundingRect("0")
    baseline = y + h / 2 - (tight.top() + tight.height() / 2)
    for ch, w in zip(text, widths):
        adv = fm.horizontalAdvance(ch)
        dy = -h * 0.06 if ch == ":" else 0.0
        p.drawText(QPointF(x + (w - adv) / 2, baseline + dy), ch)
        x += w


def _readable_on(color: str) -> str:
    c = QColor(color)
    lum = 0.299 * c.red() + 0.587 * c.green() + 0.114 * c.blue()
    return "#111111" if lum > 165 else "#ffffff"


def _rounded(p: QPainter, rect: QRectF, color: str, radius: float) -> None:
    if not color:
        return
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    p.drawRoundedRect(rect, radius, radius)


def _name_layout(rect: QRectF, name: str, theme: Theme) -> tuple[list[str], float]:
    """One line if it stays readable, otherwise two balanced lines."""
    one = fit_px(rect, name, theme.name_fonts, True, 4, 0.66)
    words = name.split()
    if one >= rect.height() * 0.42 or len(words) < 2:
        return [name], one
    best, best_px = [name], one
    half = QRectF(0, 0, rect.width(), rect.height() / 2)
    for i in range(1, len(words)):
        pair = [" ".join(words[:i]), " ".join(words[i:])]
        px = min(fit_px(half, line, theme.name_fonts, True, 4, 0.9) for line in pair)
        if px > best_px:
            best, best_px = pair, px
    return best, best_px


# -------------------------------------------------------------- phase label
def phase_label(snap: dict) -> str:
    phase = snap["phase"]
    if phase == PERIOD:
        return tr("disp_period", n=snap["period"])
    if phase == BREAK:
        return tr("disp_break")
    if phase == OVERTIME:
        return tr("disp_overtime")
    if phase == SHOOTOUT:
        return tr("disp_shootout")
    if phase == FINISHED:
        return tr("disp_final")
    if phase == PREGAME and snap["clock"]:
        return tr("disp_starts_in")
    return ""


MARGIN = 0.025   # outer margin, as a fraction of the width
SIDE = 0.26      # width of one team column; the rest belongs to the clock


def clock_area(rect: QRectF) -> QRectF:
    """Where the main clock is drawn (also used for cheap partial repaints)."""
    W, H = rect.width(), rect.height()
    centre_x = W * (2 * MARGIN + SIDE)
    return QRectF(rect.left() + centre_x, rect.top() + H * 0.215, W - 2 * centre_x, H * 0.31)


# ---------------------------------------------------------------- painting
def paint_scoreboard(p: QPainter, rect: QRectF, snap: dict, theme: Theme) -> None:
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    p.setClipRect(rect, Qt.ClipOperation.IntersectClip)

    grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    grad.setColorAt(0, QColor(theme.bg_top))
    grad.setColorAt(1, QColor(theme.bg_bottom))
    p.fillRect(rect, grad)

    W, H = rect.width(), rect.height()
    X, Y = rect.left(), rect.top()
    m = W * MARGIN                    # outer margin
    side = W * SIDE                   # width of a team column
    radius = H * 0.025

    def box(x: float, y: float, w: float, h: float) -> QRectF:
        return QRectF(X + x, Y + y, w, h)

    columns = {HOME: m, AWAY: W - m - side}
    centre_x = m + side + m
    centre_w = W - 2 * centre_x

    # --- teams ------------------------------------------------------------
    # first pass: both names get the same letter size (the smaller of the two)
    names, name_rects = {}, {}
    for team in (HOME, AWAY):
        data = snap[team]
        cx = columns[team]
        name = data["name"] or tr("home" if team == HOME else "away")
        names[team] = name.upper() if theme.uppercase else name
        band = box(cx, H * 0.045, side, H * 0.13)
        logo = logo_pixmap(data["logo"])
        text_rect = QRectF(band)
        if logo is not None:
            size = band.height()
            lx = band.left() if team == HOME else band.right() - size
            scaled = logo.scaled(int(size), int(size), Qt.AspectRatioMode.KeepAspectRatio,
                                 Qt.TransformationMode.SmoothTransformation)
            p.drawPixmap(QPointF(lx + (size - scaled.width()) / 2,
                                 band.top() + (size - scaled.height()) / 2), scaled)
            if team == HOME:
                text_rect.setLeft(band.left() + size + W * 0.012)
            else:
                text_rect.setRight(band.right() - size - W * 0.012)
        name_rects[team] = text_rect
    lines, sizes = {}, {}
    for team in (HOME, AWAY):
        lines[team], sizes[team] = _name_layout(name_rects[team], names[team], theme)
    smallest = min(sizes.values())

    for team in (HOME, AWAY):
        data = snap[team]
        cx = columns[team]
        name_rect = name_rects[team]
        px = min(sizes[team], smallest * 1.35)
        n = len(lines[team])
        for i, line in enumerate(lines[team]):
            part = QRectF(name_rect.left(), name_rect.top() + i * name_rect.height() / n,
                          name_rect.width(), name_rect.height() / n)
            draw_fit(p, part, line, theme.name_fonts, theme.text, bold=True, spacing=4,
                     scale=0.66 if n == 1 else 0.9, max_px=px)

        if theme.team_bars:
            _rounded(p, box(cx, H * 0.185, side, H * 0.012), data["color"], H * 0.006)

        # score card
        card = box(cx, H * 0.225, side, H * 0.46)
        if theme.team_panels:
            _rounded(p, card, data["color"], radius)
            score_color = _readable_on(data["color"])
        else:
            _rounded(p, card, theme.panel, radius)
            score_color = theme.score
        pad = card.height() * 0.13
        draw_digits(p, card.adjusted(pad, pad, -pad, -pad), str(data["score"]), theme, score_color)

        # penalties, or shoot-out marks
        area = box(cx, H * 0.715, side, H * 0.25)
        if snap["phase"] == SHOOTOUT or data["shots"]:
            _paint_shots(p, area, data["shots"], theme)
        else:
            _paint_penalties(p, area, data["penalties"], theme, radius)

    # --- centre -----------------------------------------------------------
    label = phase_label(snap)
    draw_fit(p, box(centre_x, H * 0.05, centre_w, H * 0.085), label, theme.digit_fonts,
             theme.accent, bold=True, spacing=12, scale=0.8)

    # period dots
    if snap["phase"] in (PERIOD, BREAK) and snap["periods"] > 1:
        n, r = snap["periods"], H * 0.011
        step = r * 4.2
        x0 = X + W / 2 - step * (n - 1) / 2
        done = snap["period"]
        for i in range(n):
            c = QColor(theme.accent if i < done else theme.line)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c)
            p.drawEllipse(QPointF(x0 + i * step, Y + H * 0.165), r, r)

    clock_rect = clock_area(rect)
    if snap["clock"]:
        draw_digits(p, clock_rect, snap["clock"], theme,
                    theme.muted if snap["phase"] == BREAK else theme.clock)
    elif snap["phase"] == PREGAME:
        draw_fit(p, clock_rect, "–", theme.digit_fonts, theme.line, scale=0.6)

    # thin rule under the clock
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(theme.line))
    p.drawRect(box(centre_x + centre_w * 0.2, H * 0.535, centre_w * 0.6, max(1.0, H * 0.003)))

    # time-out banner / competition name
    info = box(centre_x, H * 0.565, centre_w, H * 0.12)
    if snap["timeout_team"]:
        tname = snap[snap["timeout_team"]]["short"] or snap[snap["timeout_team"]]["name"]
        draw_fit(p, QRectF(info.left(), info.top(), info.width(), info.height() * 0.42),
                 f"{tr('disp_timeout')}  {tname}".strip().upper(), theme.digit_fonts, theme.accent,
                 bold=True, spacing=8)
        draw_digits(p, QRectF(info.left(), info.top() + info.height() * 0.48, info.width(),
                              info.height() * 0.52), snap["timeout"], theme, theme.accent)
    if snap["competition"]:
        draw_fit(p, box(centre_x, H * 0.885, centre_w, H * 0.055), snap["competition"],
                 theme.name_fonts, theme.muted, spacing=4)
    p.restore()


def _paint_penalties(p: QPainter, area: QRectF, rows: list[dict], theme: Theme, radius: float) -> None:
    if not rows:
        return
    shown = rows[:3]
    row_h = area.height() / max(2, len(shown))
    for i, row in enumerate(shown):
        r = QRectF(area.left(), area.top() + i * row_h, area.width(), row_h * 0.86)
        dim = row["waiting"]
        _rounded(p, r, theme.panel, radius * 0.6)
        p.save()
        if dim:
            p.setOpacity(0.38)
        pad = r.height() * 0.16
        inner = r.adjusted(pad * 1.6, pad, -pad * 1.6, -pad)
        left = QRectF(inner.left(), inner.top(), inner.width() * 0.45, inner.height())
        right = QRectF(inner.left() + inner.width() * 0.5, inner.top(), inner.width() * 0.5,
                       inner.height())
        tag = ("#" + row["player"]) if row["player"] else tr("disp_penalty")
        if row["personal"]:
            tag += "  10'"
        draw_fit(p, left, tag, theme.digit_fonts, theme.text if row["player"] else theme.muted,
                 align=Qt.AlignmentFlag.AlignLeft, bold=True, scale=1.0)
        draw_digits(p, right, row["time"], theme,
                    theme.muted if row["personal"] else theme.penalty,
                    align=Qt.AlignmentFlag.AlignRight)
        p.restore()


def _paint_shots(p: QPainter, area: QRectF, shots: list[bool], theme: Theme) -> None:
    if not shots:
        return
    per_row = 8
    r = min(area.width() / (per_row * 2.6), area.height() / 5.5)
    step = r * 2.6
    rows = [shots[i:i + per_row] for i in range(0, len(shots), per_row)][:2]
    for j, row in enumerate(rows):
        x0 = area.center().x() - step * (len(row) - 1) / 2
        cy = area.top() + r * 1.6 + j * step
        for i, scored in enumerate(row):
            c = QPointF(x0 + i * step, cy)
            if scored:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(theme.accent))
                p.drawEllipse(c, r, r)
            else:
                pen = p.pen()
                pen.setStyle(Qt.PenStyle.SolidLine)
                pen.setColor(QColor(theme.muted))
                pen.setWidthF(max(1.5, r * 0.18))
                p.setPen(pen)
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(c, r * 0.9, r * 0.9)
                d = r * 0.42
                p.drawLine(QPointF(c.x() - d, c.y() - d), QPointF(c.x() + d, c.y() + d))
                p.drawLine(QPointF(c.x() - d, c.y() + d), QPointF(c.x() + d, c.y() - d))


# ------------------------------------------------------------------ widgets
class ScoreboardView(QWidget):
    """Paints a snapshot; repaints only when what is shown actually changes."""

    def __init__(self, parent=None, keep_ratio: bool = False):
        super().__init__(parent)
        self._snap: dict | None = None
        self._theme = get_theme("")
        self._keep_ratio = keep_ratio
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)

    def set_theme(self, theme: Theme) -> None:
        self._theme = theme
        self.update()

    def set_snapshot(self, snap: dict) -> None:
        old = self._snap
        if snap == old:
            return
        self._snap = snap
        # When only the clock digits changed (ten times a second in the last
        # minute) repaint just that rectangle: this keeps slow PCs cool.
        if old is not None and all(snap[k] == old[k] for k in snap if k != "clock"):
            self.update(clock_area(self._target()).toAlignedRect().adjusted(-2, -2, 2, 2))
        else:
            self.update()

    def _target(self) -> QRectF:
        full = QRectF(self.rect())
        if not self._keep_ratio:
            return full
        w = min(full.width(), full.height() * 16 / 9)
        h = w * 9 / 16
        return QRectF(full.center().x() - w / 2, full.center().y() - h / 2, w, h)

    def refresh(self) -> None:
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        full = QRectF(self.rect())
        target = self._target()
        if self._keep_ratio:
            p.fillRect(full, QColor("#ffffff"))
            path = QPainterPath()
            path.addRoundedRect(target, 8, 8)
            p.setClipPath(path, Qt.ClipOperation.IntersectClip)
        if self._snap is None:
            p.fillRect(target, QColor(self._theme.bg_top))
        else:
            paint_scoreboard(p, target, self._snap, self._theme)
        p.end()


class DisplayWindow(ScoreboardView):
    """Borderless window for the second screen (projector / TV)."""

    def __init__(self):
        super().__init__(None)
        self.setWindowTitle("UniScore – Display")
        self.setCursor(Qt.CursorShape.BlankCursor)
        self.resize(960, 540)

    def show_on(self, screen_index: int) -> None:
        screens = QGuiApplication.screens()
        if not screens:
            return
        if screen_index < 0 or screen_index >= len(screens):
            primary = QGuiApplication.primaryScreen()
            others = [s for s in screens if s is not primary]
            screen = others[0] if others else None
        else:
            screen = screens[screen_index]
        if screen is None:
            # single screen: a normal, resizable window the operator can move
            self.setWindowFlags(Qt.WindowType.Window)
            self.setCursor(Qt.CursorShape.ArrowCursor)
            self.showNormal()
            return
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.setCursor(Qt.CursorShape.BlankCursor)
        self.setGeometry(screen.geometry())
        self.show()
        if self.windowHandle():
            self.windowHandle().setScreen(screen)
        self.setGeometry(screen.geometry())
        self.showFullScreen()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape and self.isFullScreen():
            self.setWindowFlags(Qt.WindowType.Window)
            self.setCursor(Qt.CursorShape.ArrowCursor)
            self.showNormal()
        elif event.key() in (Qt.Key.Key_F11, Qt.Key.Key_F):
            if self.isFullScreen():
                self.showNormal()
            else:
                self.showFullScreen()
        else:
            super().keyPressEvent(event)

    def mouseDoubleClickEvent(self, _event) -> None:
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()
