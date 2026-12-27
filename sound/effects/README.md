# Sound effects

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. The game's own effects and where they play are listed in `sfx.game.spec.md` next to it.

The game's sound effects. A game's audio lives in `sound/`: the music in `sound/music/` ([README](../music/README.md)), the sound effects here in `sound/effects/`. Code: [sfx.gd](./sfx.gd) (the `Sfx` autoload). Rules and tests: [sfx.spec.md](./sfx.spec.md). **This game's effects:** `sfx.game.spec.md` (a table of name, where it plays, length and source, and the game's requirements for them).

## How it works

- An effect is a file here, named for what it is, and code plays it by that name: `Sfx.play("open_door")`. The name is the file's name without its extension, so the file can change format (wav to ogg) without touching code.
- Each effect plays once, never looped. Up to 8 sound at once on the `Effects` bus; the same effect asked for twice in one frame plays once. Effects play over the paused game (menus, dialogs).
- Softer, louder or higher: `Sfx.play("dog_bark", -6.0, 1.1)` (dB, pitch). A little pitch variety keeps a sound heard often from wearing: `randf_range(0.95, 1.05)`.
- **One click for every control:** set `sfx/control_click` in `project.godot` to an effect's name (`[sfx]` then `control_click="ui_click"`), and every button pressed, list row clicked and menu item chosen plays it, with no code in the screens. A control that should sound something else (a till's ring on "Buy") gets the meta `sfx` with that effect's name (`buy.set_meta("sfx", "till")`), or `""` for none.
- Tests: the test runner calls `Sfx.reset()` between tests. A test checks an effect played by reading `Sfx.played` (the names started since the reset). Another test reads every script and fails on an `Sfx.play("<name>")` whose file isn't here.

## Adding an effect

1. Put the file here: wav for short sounds (they start at once), ogg for longer ones. Name it in snake_case for what it is, the thing first: `door_open.wav`, `dog_bark.ogg`, `ui_next.wav`. Leave looping off in the import dock (`Sfx` plays every effect once anyway).
2. Play it where it happens: `Sfx.play("<name>")`, at the moment the thing happens (a door's `use`, the dialog's next line), not every frame.
3. Add a row to the table in `sfx.game.spec.md` (start the file from the outline below if the game has none), with a requirement and a test for where it plays (in that feature's test file, reading `Sfx.played`).
4. Run `./tests/run_tests`. It imports the new file.

Only use sounds the game may ship, and write down where each came from in the Source column.

`sfx.game.spec.md` outline:

```markdown
---
type: Spec
title: "Spec: <Game>'s sound effects"
description: The game's sound effects and where each plays
sources: [./sfx.gd, ./<effect file>, <the scripts that play it>]
tests: [<the tests that check it>]
tags: [audio, sound-effects]
timestamp: <now>
---

# <Game>'s sound effects

Extends [sfx.spec.md](./sfx.spec.md).

| Name | File | Where it plays | Length | Source |
|---|---|---|---|---|

### Functional Requirements

| ID | Requirement |
|----|-------------|
| FR-G1 | ... |

### QA Test Cases

| Test ID | Requirement | Scenario | Expected Outcome |
|---------|-------------|----------|------------------|
```
