"""Match report: a self-contained HTML page and a CSV file.

The report is what the game secretary copies into the federation's official
online game report - times are cumulative match time, as on the official sheet.
"""

from __future__ import annotations

import csv
import datetime as _dt
import html
import re
from pathlib import Path

from . import APP_NAME, __version__
from .core.engine import AWAY, HOME, Engine
from .core.storage import reports_dir
from .core.timefmt import mmss
from .i18n import tr
from .ui.texts import describe_config, event_text, running_scores, seg_text, team_name


def _slug(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-")[:30] or "team"


def report_base(engine: Engine) -> Path:
    first = engine.events[0].wall if engine.events else _dt.datetime.now().isoformat()
    stamp = first[:16].replace(":", "").replace("T", "_")
    name = f"{stamp}_{_slug(team_name(engine, HOME))}_vs_{_slug(team_name(engine, AWAY))}"
    return reports_dir() / name


def period_scores(engine: Engine) -> list[tuple[str, int, int]]:
    out: dict[str, list[int]] = {}
    for ev in engine.events:
        if ev.kind in ("goal", "period_end"):
            out.setdefault(ev.seg, [0, 0])
        if ev.kind == "goal":
            out[ev.seg][0 if ev.team == HOME else 1] += 1
    return [(seg, h, a) for seg, (h, a) in out.items()]


def rows(engine: Engine) -> list[list[str]]:
    scores = running_scores(engine)
    out = []
    for ev in engine.events:
        if ev.kind == "period_end":
            continue
        out.append([mmss(ev.game_seconds), seg_text(ev.seg),
                    team_name(engine, ev.team) if ev.team else "",
                    event_text(engine, ev), scores.get(ev.id, "")])
    return out


def write_csv(engine: Engine, path: Path) -> Path:
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow([tr("rep_time"), tr("rep_period"), tr("rep_team"), tr("rep_event"),
                    tr("rep_score")])
        w.writerows(rows(engine))
    return path


def build_html(engine: Engine) -> str:
    e = html.escape
    home, away = team_name(engine, HOME), team_name(engine, AWAY)
    hs, as_ = engine.score(HOME), engine.score(AWAY)
    date = (engine.events[0].wall if engine.events else _dt.datetime.now().isoformat())[:10]
    parts = ", ".join(f"{h}:{a}" for _, h, a in period_scores(engine))
    body = "".join(
        "<tr>" + "".join(f"<td>{e(c)}</td>" for c in row) + "</tr>" for row in rows(engine))
    comp = f"<p class='comp'>{e(engine.config.competition)}</p>" if engine.config.competition else ""
    return f"""<!DOCTYPE html>
<html lang="{e(tr('lang_code'))}"><head><meta charset="utf-8">
<title>{e(home)} – {e(away)} {hs}:{as_}</title>
<style>
 body {{ font-family: "Segoe UI", Helvetica, Arial, sans-serif; color: #1d2433; max-width: 860px;
        margin: 32px auto; padding: 0 20px; }}
 h1 {{ font-size: 26px; margin: 0 0 4px; }} .comp {{ color: #6b7280; margin: 0 0 18px; }}
 .result {{ font-size: 56px; font-weight: 700; margin: 10px 0 0; }}
 .parts {{ color: #6b7280; margin: 0 0 22px; }}
 table {{ border-collapse: collapse; width: 100%; }}
 th, td {{ text-align: left; padding: 7px 10px; border-bottom: 1px solid #e3dfd6; }}
 th {{ font-size: 12px; text-transform: uppercase; letter-spacing: 1px; color: #6b7280; }}
 td:first-child, td:last-child {{ font-variant-numeric: tabular-nums; font-weight: 600; }}
 footer {{ color: #9aa0aa; font-size: 12px; margin-top: 26px; }}
 @media print {{ body {{ margin: 0; }} }}
</style></head><body>
<h1>{e(home)} – {e(away)}</h1>{comp}
<p class="result">{hs} : {as_}</p>
<p class="parts">({e(parts)}) &nbsp;·&nbsp; {e(date)} &nbsp;·&nbsp; {e(describe_config(engine.config))}</p>
<table><thead><tr><th>{e(tr('rep_time'))}</th><th>{e(tr('rep_period'))}</th>
<th>{e(tr('rep_team'))}</th><th>{e(tr('rep_event'))}</th><th>{e(tr('rep_score'))}</th></tr></thead>
<tbody>{body}</tbody></table>
<footer>{e(tr('rep_footer'))} · {APP_NAME} {__version__}</footer>
</body></html>"""


def save_report(engine: Engine) -> Path | None:
    """Write HTML + CSV next to each other. Returns the HTML path."""
    try:
        base = report_base(engine)
        html_path = base.with_suffix(".html")
        html_path.write_text(build_html(engine), encoding="utf-8")
        write_csv(engine, base.with_suffix(".csv"))
        return html_path
    except OSError:
        return None


EXPORT_FORMATS = (".csv", ".html", ".json")


def export(engine: Engine, path: Path) -> bool:
    """Write the events to ``path``; the format follows the file extension.

    ``.csv`` opens in Excel, ``.html`` is the printable report and ``.json``
    is the complete game (every event with all its details)."""
    import json
    suffix = path.suffix.lower()
    try:
        if suffix == ".html":
            path.write_text(build_html(engine), encoding="utf-8")
        elif suffix == ".json":
            data = {
                "home": team_name(engine, HOME), "away": team_name(engine, AWAY),
                "score": [engine.score(HOME), engine.score(AWAY)],
                "periods": [list(p) for p in period_scores(engine)],
                "events": [dict(zip(("time", "period", "team", "event", "score"), r))
                           for r in rows(engine)],
                "game": engine.to_dict(),
            }
            path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        else:
            write_csv(engine, path)
        return True
    except OSError:
        return False
