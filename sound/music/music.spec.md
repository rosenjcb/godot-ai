---
type: Spec
title: "Spec: Background music (Music)"
description: One looping background track at a time, faded in and out on its own bus; a level picks the track, by hand or by music zones in its layout
sources: [./music.gd]
tests: [../../tests/test_music.gd]
tags: [audio, music]
timestamp: 2026-12-27T06:00:00Z
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's tracks, where they play and its additions go in `music.game.spec.md` next to it: read that too if it exists; it wins where the two disagree.

# Background music (Music)

Background music, kept simple: the `Music` autoload (`sound/music/music.gd`) plays one track at a time, looped, on its own `Music` bus, and fades from one track to the next. A level decides which track plays where: a whole level or scene asks for its track when it starts, and a level with a layout can mark parts of itself as music zones (a park's theme in the park, quiet on the street) and ask, every frame, for the track of the zone the player is in. How to add a track: [README.md](./README.md).

### Definitions

- Track: an audio file in `sound/music/` (mp3, ogg or wav), named by its `res://` path. A game's audio lives in `sound/`: its music here in `sound/music/`, its sound effects in `sound/effects/`.
- Music zone: an entry of a level layout's `"music"` list, `{"track": "<res:// path>", "rect": [c0, r0, c1, r1]}`, a rect of grid cells with its corners inclusive.

## In Scope

- The autoload, its bus, looping, fading, and music zones.
- How any script makes an audio bus at run time (FR-7): `Music`, `Sfx` and a game's own (an ambience's, a filtered one).

## Out of Scope

- A volume setting in an options menu, cues timed to a story beat, layered or adaptive music, sound effects (the `Sfx` autoload on its `Effects` bus: [sfx.spec.md](../effects/sfx.spec.md)).

### Functional Requirements

| ID | Requirement |
|----|-------------|
| FR-1 | `Music` is an autoload (`Music="*res://sound/music/music.gd"` in `project.godot`) with one AudioStreamPlayer on the `Music` bus, which it makes at start (FR-7) and sends to Master; every track it plays loops, whatever its format (`looped()`: mp3 and ogg `loop`, wav `LOOP_FORWARD` over the whole sound), so no import setting is needed |
| FR-2 | A track plays at -8 dB (`VOLUME_DB`), under the game's sounds |
| FR-3 | `play(path)` fades the playing track out over 1.5 s (`FADE`), then starts the new one and fades it in over 1.5 s; asking for the track already playing does nothing, so a level may ask every frame; `play("")` is `stop()`, which fades out over 1.5 s and stops. `track` is the path asked for ("" for silence). `reset()` silences it at once, with no fade (the test runner calls it between tests) |
| FR-4 | `zone_track(zones, cell)` is the track of the first music zone holding the cell, or "" when none does |
| FR-5 | It keeps playing while the game is paused (`PROCESS_MODE_ALWAYS`: dialogs, shops and menus that pause the tree) |
| FR-6 | A level that plays music stops it when it leaves the tree (`Music.stop()` in its `_exit_tree`), so the next place starts quiet unless it asks for a track of its own |
| FR-7 | A script that makes an audio bus at run time grows `AudioServer.bus_count` by one and names the new last bus (`bus_count - 1`), then sets its send; it never calls `AudioServer.add_bus()`. In a web build (sample playback, the default without threads; Godot 4.7) a bus from `add_bus()` lands first in the browser's own list of buses, so the following send to Master wires Master into the new bus: a loop with no way to the speakers, and the whole game is silent while it plays and loads normally. Growing the count appends the bus in both lists. A test reads every script (outside `tools/`, `tests/`, `addons/`) |

A game's tracks, where each plays and its own requirements (FR and TC ids of its own) are in `music.game.spec.md`.

### QA Test Cases

| Test ID | Requirement | Scenario | Expected Outcome |
|---------|-------------|----------|------------------|
| TC-MU1Z | FR-4 | Two zones; cells at a corner of the first, its far corner, outside it, and no zones | The first zone's track at both corners, the second zone's outside the first, "" with no zones |
| TC-MU2P | FR-1, FR-3, FR-5 | A track played, asked for again, then stopped; then `play("")` | `track` is its path; asking again starts no new fade; the player plays the looped stream on the `Music` bus and the autoload always processes; stopped, `track` is ""; `play("")` stays silent |
| TC-MU3L | FR-1 | An mp3, an ogg and a wav made to loop | Each loops; the wav over its whole length |
| TC-MU4B | FR-1, FR-7 | Every script is read for `AudioServer.add_bus(`; the `Music` bus is looked up | No script calls it (comments aside); the `Music` bus exists and sends to Master |
