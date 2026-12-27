# Music

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. The game's own tracks and where they play are listed in `music.game.spec.md` next to it.

The game's background music. A game's audio lives in `sound/`: the music here in `sound/music/` (the tracks, this autoload and its specs), the sound effects in `sound/effects/`. Code: [music.gd](./music.gd) (the `Music` autoload). Rules and tests: [music.spec.md](./music.spec.md). **This game's tracks:** `music.game.spec.md` (a table of file, where it plays, length and source, and the game's requirements for them).

## How it works

- One track plays at a time, looped, on the `Music` bus at -8 dB. Switching tracks fades the old one out and the new one in (1.5 s each). It keeps playing over dialogs and shops (the paused game).
- A level picks the track:
  - **A whole level or scene:** `Music.play("res://sound/music/<file>")` in its `_ready`.
  - **Part of a level:** music zones in its layout, `"music": [{"track": "res://sound/music/<file>", "rect": [c0, r0, c1, r1]}]` (grid cells, corners inclusive), and in its `_process`: `Music.play(Music.zone_track(layout.get("music", []), player_cell))`. Asking for the track already playing does nothing, so calling it every frame is cheap; outside every zone it fades out.
  - Either way, `Music.stop()` in the level's `_exit_tree`.
- Tests: the test runner calls `Music.reset()` between tests (every autoload with a `reset()` gets it), so music never leaks from one test into the next. A test that checks a level's music reads `Music.track`.
- **A bus of your own** (an ambience, a sound muffled indoors): `AudioServer.bus_count += 1`, then name the last bus (`bus_count - 1`) and set its send. Never `AudioServer.add_bus()`: a web build plays nothing at all through it (spec FR-7; a test fails on it). Bus effects (a low-pass) are skipped in a web build.

## Adding a track

1. Put the file in `sound/music/` (mp3 or ogg; wav works but is big). Name it for what it is: `<place>_theme.mp3`, `<scene>_<mood>.ogg`. Leave looping off in the import dock: `Music` loops every track itself.
2. Make it play: a music zone in the level's layout, or `Music.play(...)` in the scene (above).
3. Add a row to the track table in `music.game.spec.md` (start the file from the outline below if the game has none), with a requirement and a test for where it plays (in the level's test file, reading `Music.track`).
4. Run `./tests/run_tests`. It imports the new file.

Only use music the game may ship, and write down where each track came from in the Source column.

`music.game.spec.md` outline:

```markdown
---
type: Spec
title: "Spec: <Game>'s music"
description: The game's tracks and where each plays
sources: [./music.gd, ./<track file>, <the level files that play it>]
tests: [<the tests that check it>]
tags: [audio, music]
timestamp: <now>
---

# <Game>'s music

Extends [music.spec.md](./music.spec.md).

| File | Where it plays | Length | Source |
|---|---|---|---|

### Functional Requirements

| ID | Requirement |
|----|-------------|
| FR-G1 | ... |

### QA Test Cases

| Test ID | Requirement | Scenario | Expected Outcome |
|---------|-------------|----------|------------------|
```
