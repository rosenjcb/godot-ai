---
type: Spec
title: "Spec: Sound effects (Sfx)"
description: Sound effects stored as files in sound/effects/, named for what they are, played once each by name on their own bus, several at once, and one effect a game may give every click on a control
sources: [./sfx.gd]
tests: [../../tests/test_sfx.gd]
tags: [audio, sound-effects]
timestamp: 2026-12-27T06:00:00Z
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's effects, where each plays and its additions go in `sfx.game.spec.md` next to it: read that too if it exists; it wins where the two disagree.

# Sound effects (Sfx)

A game's audio lives in `sound/`: its music in `sound/music/` ([music.spec.md](../music/music.spec.md)), its sound effects here in `sound/effects/`. The `Sfx` autoload (`sound/effects/sfx.gd`) plays an effect once, by its name, wherever the game asks for it (`Sfx.play("open_door")`): a door opening, a dialog's next line, a bark. Effects are short and many may sound at once; anything that loops (a track, an ambience) is music's. How to add an effect: [README.md](./README.md).

### Definitions

- Effect: an audio file in `sound/effects/` (wav, ogg or mp3), named in snake_case for what it is (`open_door.wav`, `dog_bark.ogg`, `ui_next.wav`).
- Effect name: the file's name without its extension (`open_door`), the way code refers to it. One name, one file.
- Voice: one of the autoload's players; each sounds one effect at a time.
- Control click: a button pressed (`BaseButton.pressed`: a click, or the accept key or pad button on a focused one; toggles, check boxes and option buttons too), a row of a list clicked with the left button (`ItemList.item_clicked`; moving through it with the keys is quiet), an item of a menu chosen (`PopupMenu.id_pressed`).

## In Scope

- Where effects are kept, how they are named and referred to, the autoload that plays them, its bus, voices and the check that every effect code names exists, the one effect for every control click.

## Out of Scope

- Effects placed in the world (louder near the player, panned), looping ambiences, random variants of one effect, a volume setting in an options menu, music ([music.spec.md](../music/music.spec.md)).

### Functional Requirements

| ID | Requirement |
|----|-------------|
| FR-1 | `Sfx` is an autoload (`Sfx="*res://sound/effects/sfx.gd"` in `project.godot`) with `VOICES` (8) AudioStreamPlayers on the `Effects` bus, which it makes at start by growing `AudioServer.bus_count`, never `add_bus()` (silent in a web build: [music.spec.md](../music/music.spec.md) FR-7), and sends to Master; it always processes, so effects sound over the paused game (menus, dialogs) |
| FR-2 | `play(name, volume_db = 0, pitch = 1)` plays an effect once: `name` is an effect name, found as `sound/effects/<name>.wav`, `.ogg` or `.mp3` in that order (`path_of`), or a `res://` path taken as it is. It never loops, whatever its import settings (`once()`), and plays at `VOLUME_DB` (0 dB: the file's own level) plus `volume_db`, at `pitch` |
| FR-3 | Up to `VOICES` effects sound at once; one more cuts the one started longest ago. The same effect asked for again in the same frame plays once, so code that asks for it from several places at one moment makes one sound |
| FR-4 | An effect name with no file plays nothing, returns null and warns once (the game goes on) |
| FR-5 | Every `Sfx.play("<name>")` with a literal name in the game's scripts (outside `tools/`, `tests/`, `addons/`) names an effect that exists: a test reads every script |
| FR-6 | `played` lists the effects started since `reset()` (the last 16, oldest first), so a test checks an effect played by reading it; `reset()` stops every voice and clears it (the test runner calls it between tests) |
| FR-7 | A game may give every control click one effect: the project setting `sfx/control_click` (an effect name; none or "" by default: no sound) becomes `Sfx.click` at start. While it is set, every control that enters the tree is hooked once (`node_added`), and each control click plays it; a control with the meta `sfx` plays that effect instead, or nothing when it is "". Setting `click` later hooks the controls made from then on |

A game's effects, where each plays and its own requirements (FR and TC ids of its own) are in `sfx.game.spec.md`.

### QA Test Cases

| Test ID | Requirement | Scenario | Expected Outcome |
|---------|-------------|----------|------------------|
| TC-SX1P | FR-1, FR-2, FR-6 | A fixture wav that loops is played by its path | It plays on a voice on the `Effects` bus, not looping, and is in `played`; the autoload always processes; after `reset()` nothing plays and `played` is empty |
| TC-SX2G | FR-3 | The same effect twice in one frame, and again the next frame; then 9 effects a frame apart | One sound, then a second; then all 8 voices busy and the 9th on the voice the 1st had |
| TC-SX3N | FR-2, FR-4 | An effect name with no file; `path_of` for it and for the fixture's path | `play` returns null and nothing plays; "" and the path |
| TC-SX4L | FR-5 | Every script's `Sfx.play("<name>")` literals are read | Each names an effect that exists |
| TC-SX5C | FR-7 | `click` set to the fixture; a button pressed, one with meta `sfx` = "" pressed, a list's row clicked with the left and the right button, a menu's item chosen; `click` set to "" and a new button pressed | The fixture for the button, the left click and the menu item; nothing for the quiet button, the right click and the button made after it was cleared |
