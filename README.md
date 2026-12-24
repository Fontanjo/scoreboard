# UniScore – floorball scoreboard

A simple, robust scoreboard for floorball / unihockey matches.
One PC runs the game (clock, goals, penalties, time-outs); a second screen –
projector, TV or monitor – shows the scoreboard to players and spectators.

![Operator window](docs/screenshots/control_en.png)
![Public screen](docs/screenshots/display_classic.png)

*Italiano più sotto.*

## Highlights

- **One big button.** Space bar or one click starts and stops the clock. The same
  button always offers the next sensible step ("Start period 2", "End the game").
- **Any game structure.** 1–9 periods of any length, breaks, overtime with or
  without sudden death, penalty shots, running or counting-down clock, large or
  small field. Presets for the usual swiss unihockey forms; everything is editable.
- **Floorball rules built in.** 2', 2'+2', 2'+10', (technical) match penalties,
  penalty queue (2 at once on the large field, 1 on the small field), a goal ends
  the minor penalty of the short-handed team, one 30-second time-out per team.
- **Never loses a game.** Everything is saved continuously. After a crash or a
  power cut, start the program again: the game is back, clock stopped.
- **Works offline.** The network is only used for the optional game import and can
  never block the scoreboard.
- **Italian and English**, switchable at any time.
- **Five themes** for the public screen, plus your own (see below).
- **Match report** (HTML + CSV) with cumulative match time, for the game secretary.
- Light: plain Qt widgets, no browser engine, no GPU needed.

## Install (Windows)

From the [releases](https://github.com/Fontanjo/scoreboard/releases/latest), either:

- run `UniScore-x.y.z-setup.exe` – installs for the current user, no administrator
  rights needed, adds a Start menu entry and an uninstaller; or
- download `UniScore-x.y.z-windows-portable.zip`, unzip it anywhere and start
  `UniScore.exe`.

Nothing else is needed – no Python, no internet.

## Use

1. **Teams** – type the two names (colour, short name and logo are optional), or
   *Load a game from swiss unihockey* to fill them in.
2. **Game format** – pick a preset or *Customize the format*.
3. **Go to the game** – connect the second screen; the scoreboard appears on it
   automatically (button *Public screen*, or F11).

During the game:

| Action | How |
|---|---|
| Start / stop the clock | big button or **Space bar** |
| Goal | **+ GOAL** of the team (correct with *Remove goal*) |
| Penalty | **2'**, **2'+2'**, **2'+10'**, *More* → type the player number (optional) |
| Time-out | *Time-out* of the team (30 s countdown on the screen) |
| Correct the clock | click the clock, or **−1 s / +1 s** |
| Undo the last action | *Undo* or **Ctrl+Z** |
| Add scorer / assist later | double-click the line in the event list |
| Jump to another period | *Period ▾* |

The match report is written to `Documents\UniScore` when the game ends.
*Report → Export the events* (or *Export* above the event list) saves them
wherever you like as a table for Excel (CSV), a printable web page (HTML) or
the complete game data (JSON). When you close the program or start a new game
with unsaved events, it asks whether to save them.

**Settings** (⚙): sound on/off, the horn – the classic recording, an electronic
one, or your own WAV file – and the save question.

### The game secretary and the swiss unihockey Hub

swiss unihockey offers no public interface to *write* into the official online
game report, so UniScore does not try to. The intended workflow:

- before the game, import teams, logos and competition from the public game
  schedule (read-only, optional);
- during the game the operator only presses the big, fast buttons; scorer, assist
  and penalty details can be added in the event list whenever there is time;
- the event list and the report use cumulative match time (e.g. `43:21`), exactly
  what the secretary types into the official report.

The import uses the endpoint behind the federation's public web widgets. It is
not an officially documented API and may change; if it does, only the import
stops working. Override the address with the `UNISCORE_SU_API` environment variable.

## Your own theme

Create a `.json` file in `%APPDATA%\UniScore\themes` (the folder is created on
first start), for example `club.json`:

```json
{
  "name": "My club",
  "base": "classic",
  "bg_top": "#10231a", "bg_bottom": "#0b1711", "panel": "#173326",
  "accent": "#e8c15a", "clock": "#ffffff", "score": "#ffffff",
  "digits": "font"
}
```

`base` is one of `classic`, `arena`, `light`, `team`, `contrast`; any key of
`Theme` in [`src/uniscore/ui/themes.py`](src/uniscore/ui/themes.py) can be
overridden (`"digits": "segment"` gives LED-style digits). Restart the program.

## Development

```
python -m venv .venv
.venv\Scripts\pip install -e .[dev]
.venv\Scripts\python -m uniscore          # run
.venv\Scripts\python -m pytest            # tests
.\packaging\build.ps1                     # exe + portable zip (+ installer with Inno Setup)
```

Layout:

```
src/uniscore/core      game engine, formats, storage – pure Python, no UI, fully tested
src/uniscore/ui        operator window, public display, themes (PySide6 / Qt widgets)
src/uniscore/net       optional read-only import of the game schedule
src/uniscore/i18n      texts: en.py, it.py (copy one to add a language)
tests                  engine rules, translations, network failure modes, UI smoke test
packaging              PyInstaller spec, build script, Inno Setup script
```

It also runs on Linux and macOS from source (the horn falls back to the system beep).

## History

UniScore replaces an earlier scoreboard built with Unity. That version is kept
under the tag [`unity-archive`](https://github.com/Fontanjo/scoreboard/tree/unity-archive).

## Licence

MIT for the code – see [LICENSE](LICENSE). The bundled horn recording is
CC BY 4.0 (credit: InspectorJ, Freesound.org). Details and the other components
of the packaged build are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Not affiliated with
swiss unihockey.

---

## Italiano

UniScore è un tabellone semplice e robusto per partite di unihockey. Un PC
gestisce la partita (cronometro, gol, penalità, time-out); un secondo schermo
mostra il tabellone a giocatori e pubblico.

- **Un solo grande pulsante** (o la barra spaziatrice) per avviare e fermare il tempo.
- **Qualsiasi formato**: numero e durata dei tempi, pause, supplementare, rigori,
  campo grande o piccolo. Formati predefiniti secondo swiss unihockey, tutti modificabili.
- **Regole dell'unihockey integrate**: 2', 2'+2', 2'+10', penalità di partita,
  penalità in attesa, il gol che termina la penalità minore, time-out di 30 secondi.
- **Non perde mai la partita**: salvataggio continuo, ripristino dopo un blocco.
- **Funziona senza internet**; la rete serve solo per caricare (facoltativamente)
  squadre e loghi dal calendario pubblico di swiss unihockey.
- **Italiano e inglese**, cinque temi per lo schermo pubblico, rapporto di gara
  (HTML + CSV) per il segretario.

Installazione: eseguire `UniScore-x.y.z-setup.exe`, oppure scaricare lo zip, estrarlo e avviare `UniScore.exe`.
