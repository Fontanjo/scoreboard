"""Build docs/presentation.html: one self-contained file (images embedded)."""
import base64
from pathlib import Path

ROOT = Path(__file__).parent.parent
SHOTS = ROOT / "docs" / "screenshots"


def img(name: str, alt: str) -> str:
    data = base64.b64encode((SHOTS / name).read_bytes()).decode("ascii")
    return f'<img alt="{alt}" src="data:image/png;base64,{data}">'


SLIDES = [
    ("UniScore", "A floorball scoreboard, rebuilt from scratch in Python",
     img("display_classic.png", "Public screen, classic theme"),
     ["One PC runs the game, a second screen shows it to the hall.",
      "A 25 MB zip: unzip, start <code>UniScore.exe</code>. No Python, no internet needed."]),
    ("Three steps to a game", "Teams, format, go",
     img("setup_en.png", "New game page"),
     ["Type two names – colour, short name and logo are optional.",
      "Pick one of 8 swiss unihockey presets, or customise every value.",
      "Optionally load teams, logos and competition from the public swiss unihockey schedule."]),
    ("One big button", "The operator window",
     img("control_en.png", "Operator window"),
     ["The big button (or the Space bar) starts and stops the clock – and always offers the "
      "next sensible step: start period 2, go to overtime, end the game.",
      "Goal is one click. Details such as scorer and assist can be added later in the event list.",
      "Everything can be undone or corrected: clock, goals, penalties, period.",
      "Export the events as a table for Excel, a printable page or complete game data; "
      "the program asks to save them before closing."]),
    ("Floorball rules built in", "Penalties without thinking",
     img("numberpad_en.png", "Number pad for the player number"),
     ["2', 2'+2', 2'+10', technical match and match penalty (2026 rules).",
      "Penalties wait their turn: two run at once on the large field, one on the small field.",
      "A goal ends the 2-minute penalty of the short-handed team – automatically, and undo restores it.",
      "Time-out: 30 seconds counted down on the public screen.",
      "The horn is the recording from the old Unity version; Settings can switch to an "
      "electronic horn or your own WAV file."]),
    ("Any game structure", "Not only 3 × 20",
     img("format_en.png", "Game format dialog"),
     ["1 to 9 periods of any length, breaks, overtime with or without sudden death, penalty shots.",
      "Clock counting down or up, tenths in the last minute, countdown before the game."]),
    ("Italiano e inglese", "Switchable at any moment, also mid-game",
     img("control_it.png", "Operator window in Italian"),
     ["Every text exists in both languages – an automated test guarantees it.",
      "Adding a language means copying one file and translating it."]),
    ("Five looks for the hall", "Plus your own, with a small JSON file",
     img("themes_en.png", "Theme picker"),
     ["Classic, Arena LED, Daylight (bright halls and projectors), Team colours, High contrast.",
      "A click changes the public screen immediately."]),
    ("Built not to fail", "What happens when things go wrong",
     img("display_arena.png", "Public screen, arena theme"),
     ["<b>Crash or power cut:</b> the game is saved continuously; restart and it is back, clock stopped.",
      "<b>No or bad internet:</b> the network is only used for the optional import, in the background, "
      "with hard time limits. The scoreboard itself never waits for it.",
      "<b>Slow PC:</b> the clock is computed from real elapsed time, so it cannot drift. "
      "Measured: about 0.6 s to start, a few percent of one CPU core while running.",
      "53 automated tests cover the rules, the translations and the bad-network cases."]),
    ("Honest limits", "What it does not do (yet)",
     "",
     ["It cannot write into the official swiss unihockey game report: there is no public interface for that. "
      "The match report (HTML + CSV, cumulative match time) is made to be copied by the secretary.",
      "The game import uses the address behind the federation's public web widgets, which is not an "
      "officially documented API and may change.",
      "No Windows installer was built (Inno Setup is not installed here); the script is ready.",
      "Not yet tried in a real hall with a real second screen."]),
]

CSS = """
:root { color-scheme: light; }
* { box-sizing: border-box; }
body { margin: 0; background: #f2efe9; color: #1d2433;
       font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif; line-height: 1.5; }
header { background: #1f3a5f; color: #fff; padding: 18px 32px; letter-spacing: 1px; font-weight: 600; }
section { max-width: 1040px; margin: 28px auto; padding: 30px 34px; background: #fff;
          border: 1px solid #ddd8ce; border-radius: 16px; }
.kicker { color: #a8813a; font-weight: 600; letter-spacing: 1px; text-transform: uppercase; font-size: 14px; }
h2 { font-size: 32px; margin: 2px 0 18px; }
img { display: block; max-width: 100%; max-height: 560px; margin: 0 auto 20px; border-radius: 10px;
      border: 1px solid #ddd8ce; }
ul { margin: 0; padding-left: 22px; font-size: 18px; }
li { margin: 7px 0; }
code { background: #f2efe9; padding: 1px 6px; border-radius: 5px; }
footer { text-align: center; color: #6b7280; padding: 8px 0 36px; font-size: 14px; }
"""

parts = [f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
         f"<meta name='viewport' content='width=device-width, initial-scale=1'>"
         f"<title>UniScore – presentation</title><style>{CSS}</style></head><body>"
         f"<header>UNISCORE &nbsp;·&nbsp; presentation</header>"]
for title, kicker, image, points in SLIDES:
    items = "".join(f"<li>{p}</li>" for p in points)
    parts.append(f"<section><div class='kicker'>{kicker}</div><h2>{title}</h2>{image}<ul>{items}</ul></section>")
parts.append("<footer>UniScore 1.0.0 · MIT licence · not affiliated with swiss unihockey</footer></body></html>")
out = ROOT / "docs" / "presentation.html"
out.write_text("".join(parts), encoding="utf-8")
print(out, out.stat().st_size // 1024, "KB")
