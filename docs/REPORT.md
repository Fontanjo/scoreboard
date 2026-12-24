# UniScore – build report

*23 December 2026 · version 1.0.0*

## What was built

A from-scratch Python replacement for the Unity scoreboard: **UniScore**, a
desktop program with an operator window and a separate public display.
Nothing was taken from the old repository.

| Requirement | Status | How |
|---|---|---|
| All needed functions | done | Clock, periods, breaks, overtime, penalty shots, goals, penalties with queue, time-outs, horn, event log, undo, match report |
| Very easy to use | done | One big button that always offers the next step; Space bar; large touch-size buttons; number pad for player numbers; no dialogs on a goal |
| Any game structure | done | 1–9 periods, any length, breaks, overtime ± sudden death, shoot-out, count up/down, warm-up countdown, large/small field |
| Presets (swiss unihockey) | done | 8 presets based on the 2026 rules and the "Spielzeit" directive; all editable |
| Light and efficient | done | Measured on the packaged exe: starts in about 0.6 s, uses about 100 MB RAM and a few percent of one CPU core while the clock runs |
| Italian / English | done | Switchable at runtime; a test guarantees every text exists in both |
| Elegant UI, themes | done | 5 built-in themes for the public screen plus user themes via a JSON file |
| Publishable on GitHub | done | MIT licence for the code; the only third-party asset is the horn recording (CC BY 4.0, credited); no fonts, images or federation branding |
| Works offline / bad connection | done | Network only for the optional import, always in a background thread with a socket timeout, a hard deadline and a UI watchdog |
| Executable | done | `dist\UniScore\UniScore.exe` and a 25 MB portable zip |
| Installer | prepared, not built | The Inno Setup script is ready; Inno Setup is not installed on this PC |
| swiss unihockey connection | partly | Read-only import of teams, logos and competition works. Writing to the official game report is not possible (no public interface) |

## How it was verified

- **53 automated tests**, all passing: every engine rule (clock accuracy,
  period/break/overtime flow, penalty queue, goal ending a minor penalty,
  2'+10', time-outs, undo, save/restore), translations, the import parsers, two
  bad-network simulations (a server that never answers; a server that trickles
  data forever) and an end-to-end test that drives the real windows.
- **The packaged exe was run** in a self-test mode: it plays a game with the
  public screen open, measures CPU use and fetches the club list.
- **The import was tried live**: 338 clubs, a club's next games, and a game
  with both logos were loaded from the federation's server.
- Every screen was rendered and looked at in both languages (see `docs/screenshots`).

Not verified: behaviour on a real second monitor during a real match, the
horn's loudness through hall speakers, and Linux/macOS (the code is portable
but only Windows was run).

## Design decisions worth knowing

- **Qt widgets (PySide6), not a web view or a game engine.** It is the lightest
  option that still gives a polished full-screen display on a second monitor.
- **The engine is pure Python with no clock inside.** Time is fed in, so rules
  are tested deterministically, and the clock is computed from elapsed real
  time – it cannot drift, however slow the PC is.
- **Crash safety.** The game is written to disk on every change and every 5 s
  while running, with atomic file replacement. On restart the game comes back
  with the clock stopped.
- **Penalties changed in the 2026 rules.** There is no 5-minute penalty any more;
  the buttons are 2', 2'+2', 2'+10', technical match and match penalty. The old
  5' can be switched back on in the format dialog.
- **The game secretary.** swiss unihockey's Hub (the Online Game Report) has no
  public write interface, so the scoreboard cannot feed it. Instead the operator
  works with fast buttons, details (scorer, assist, reason) can be added later in
  the event list, and the report uses cumulative match time so it can be copied
  straight into the official report.

## Things to check before publishing

1. **The data endpoint is unofficial.** The documented API now requires a key;
   the import uses the address behind the federation's public web widgets
   (`wc.swissunihockey.ch`). It works today but may change, and it would be
   polite to ask the federation before promoting the feature. If it breaks,
   only the import stops.
2. **Preset details.** Which league plays which form was not fully confirmed
   from the regulations; junior D/E and seniors values come from the directives
   but overtime rules for those categories were not checked.
3. **Licence holder.** `LICENSE` carries the same name as the licence of the
   Unity version.
4. **Simplifications in the rules:** coincident penalties given at the same
   stoppage are not treated specially (the operator can remove/adjust any
   penalty by hand); "running time, last 3 minutes effective" is left to the
   operator, who simply stops the clock.

## Added on 24 December

- **Horn.** The default horn is now the recording from the Unity version
  (`horn_3_5_sec.wav`). *Settings* lets the operator switch to the electronic
  horn or to any WAV file, and test it. The recording appears to be a cut of a
  Freesound clip by InspectorJ (CC BY 4.0), so it is credited in
  `THIRD_PARTY_NOTICES.md`; that origin is inferred from the old repository, not proven.
- **Export.** *Report → Export the events* (and an *Export* button above the
  event list) saves CSV, HTML or JSON anywhere. Closing the program or starting
  a new game with unsaved events asks whether to save them (can be switched off).
- The sound on/off switch moved from the top bar into *Settings*.

## Ideas for later

Installer and auto-update, German and French, shots-on-goal counters, a
remote control from a phone, and – if the federation ever opens it – sending
events to the official game report.
