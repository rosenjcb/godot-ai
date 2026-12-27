---
type: Spec
title: "Spec: Sound effects (Sfx)"
description: Sound effects stored as files in sound/effects/, named for what they are, played once each by name on their own bus, several at once
sources: [./sfx.gd]
tests: [../../tests/test_sfx.gd]
tags: [audio, sound-effects]
timestamp: 2026-12-26T22:00:00Z
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's effects, where each plays and its additions go in `sfx.game.spec.md` next to it: read that too if it exists; it wins where the two disagree.

# Sound effects (Sfx)

A game's audio lives in `sound/`: its music in `sound/music/` ([music.spec.md](../music/music.spec.md)), its sound effects here in `sound/effects/`. The `Sfx` autoload (`sound/effects/sfx.gd`) plays an effect once, by its name, wherever the game asks for it (`Sfx.play("open_door")`): a door opening, a dialog's next line, a bark. Effects are short and many may sound at once; anything that loops (a track, an ambience) is music's. How to add an effect: [README.md](./README.md).

### Definitions

- Effect: an audio file in `sound/effects/` (wav, ogg or mp3), named in snake_case for what it is (`open_door.wav`, `dog_bark.ogg`, `ui_next.wav`).
- Effect name: the file's name without its extension (`open_door`), the way code refers to it. One name, one file.
- Voice: one of the autoload's players; each sounds one effect at a time.

## In Scope

- Where effects are kept, how they are named and referred to, the autoload that plays them, its bus, voices and the check that every effect code names exists.

## Out of Scope

- Effects placed in the world (louder near the player, panned), looping ambiences, random variants of one effect, a volume setting in an options menu, music ([music.spec.md](../music/music.spec.md)).

### Functional Requirements

| ID | Requirement |
|----|-------------|
| FR-1 | `Sfx` is an autoload (`Sfx="*res://sound/effects/sfx.gd"` in `project.godot`) with `VOICES` (8) AudioStreamPlayers on the `Effects` bus, which it makes at start and sends to Master; it always processes, so effects sound over the paused game (menus, dialogs) |
| FR-2 | `play(name, volume_db = 0, pitch = 1)` plays an effect once: `name` is an effect name, found as `sound/effects/<name>.wav`, `.ogg` or `.mp3` in that order (`path_of`), or a `res://` path taken as it is. It never loops, whatever its import settings (`once()`), and plays at `VOLUME_DB` (0 dB: the file's own level) plus `volume_db`, at `pitch` |
| FR-3 | Up to `VOICES` effects sound at once; one more cuts the one started longest ago. The same effect asked for again in the same frame plays once, so code that asks for it from several places at one moment makes one sound |
| FR-4 | An effect name with no file plays nothing, returns null and warns once (the game goes on) |
| FR-5 | Every `Sfx.play("<name>")` with a literal name in the game's scripts (outside `tools/`, `tests/`, `addons/`) names an effect that exists: a test reads every script |
| FR-6 | `played` lists the effects started since `reset()` (the last 16, oldest first), so a test checks an effect played by reading it; `reset()` stops every voice and clears it (the test runner calls it between tests) |

A game's effects, where each plays and its own requirements (FR and TC ids of its own) are in `sfx.game.spec.md`.

### QA Test Cases

| Test ID | Requirement | Scenario | Expected Outcome |
|---------|-------------|----------|------------------|
| TC-SX1P | FR-1, FR-2, FR-6 | A fixture wav that loops is played by its path | It plays on a voice on the `Effects` bus, not looping, and is in `played`; the autoload always processes; after `reset()` nothing plays and `played` is empty |
| TC-SX2G | FR-3 | The same effect twice in one frame, and again the next frame; then 9 effects a frame apart | One sound, then a second; then all 8 voices busy and the 9th on the voice the 1st had |
| TC-SX3N | FR-2, FR-4 | An effect name with no file; `path_of` for it and for the fixture's path | `play` returns null and nothing plays; "" and the path |
| TC-SX4L | FR-5 | Every script's `Sfx.play("<name>")` literals are read | Each names an effect that exists |
