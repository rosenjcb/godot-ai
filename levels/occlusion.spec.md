---
type: Spec
title: "Spec: Occlusion (buildings that fade and open around the player)"
description: An option for games with buildings in the 3/4 view. Every small building in a generated level is drawn whole, roof and front, and gets out of the player's way. Behind it or under a gate, it fades; inside a small hall, its outside lifts off, its inside shows and the rest of the level dims. Big, many-roomed buildings are not opened in place, they load their own room scene
sources: [./occlusion.gd, ../tools/py/level_kit.py]
tests: [../tests/test_occlusion.gd]
resource_ids: []
art_debt: []
tags: [level, rendering, occlusion, buildings, cutaway, interiors]
timestamp: 2026-12-17T23:59:00Z
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `occlusion.game.spec.md` next to it: read that too if it exists; it wins where the two disagree.

# Occlusion

In the 3/4 view ([perspective.spec.md](../docs/perspective.spec.md)) buildings are drawn with their roofs up, so they hide what is behind them. The player must never be lost behind one, and walking into a small building should show its inside. `levels/occlusion.gd` (`Occlusion`) does both, seamlessly: no loading, just a quick fade.

**It is an art-direction choice, made at setup** (`docs/game.md` "Art direction", the `setup-project` skill): a game picks how it shows the inside of buildings.

| Choice | What it is | Good for |
|---|---|---|
| Room scenes | The door changes the scene to the building's own interior level, and its door leads back out | Big, complex, many-roomed or multi-storey buildings: palaces' main halls, a house with several rooms, a station |
| Occlusion | The building opens in place: its outside fades to nothing, its inside (drawn in the same level, hidden) shows, the rest dims | Small buildings of one room, gates, corridors, sheds, outhouses, market stalls |
| Both (recommended for towns) | Small buildings open in place, big ones load their room scene; every building still fades when the player is behind it | Any place with buildings of both sizes |

Opening a big building in place does not work: its inside is too big for the dim box, its rooms crowd into the footprint drawn from outside, and it cannot have more than one floor. Draw those as their own levels.

### Definitions

- Occluder: A `Node2D` in group `occluder`, sorted with the characters at its footprint's south edge, holding one building's outside (its front and roof, or one sprite), with metadata `zone` (Rect2i), `inside` (Array of Rect2i), `opens` (bool), `min_alpha`, and for a hall `interior` (NodePath) and `hole` (Rect2, px).
- Zone: Every cell the outside covers: the footprint and the rows behind it that its roof hides.
- Inside: The cells that count as in the building: a hall's inside and doors, a gate's passes.
- Interior: A hall's inside art: its floor, walls cut down to stubs, its furniture. Hidden until the hall opens.
- States: SHOWN (alpha 1), FADED (alpha `min_alpha`, 0.28 unless the building sets one: a landmark fades less), OPEN (the outside at alpha 0, the interior shown).
- Player cell: The cell (`tile` px squares from the level's origin) holding the first node in group `player_group` (default `player`).

## In Scope

- The state of every building for the player's cell; the fade; interiors; the dim around an open hall; the level_kit helpers that write occluders.

## Out of Scope

- Room scenes and how a door changes the scene (each game's own levels); roofs lifting in pieces; multi-storey buildings opened in place; anyone but the player opening buildings.

### Functional Requirements

| ID   | Requirement |
|------|-------------|
| FR-1 | For the player's cell, a building is OPEN if the cell is in its inside and it opens (a hall); FADED if the cell is in its inside (a gate) or its zone; SHOWN otherwise (`Occlusion.state_for`) |
| FR-2 | When the player's cell changes, `Occlusion` puts every occluder under its parent in its state: SHOWN alpha 1, FADED its `min_alpha`, OPEN 0, easing over 0.18 s (`update(cell, true)` sets them at once); a hall's interior is visible only while it is OPEN |
| FR-3 | While a hall is OPEN, everything in `map_rect` outside its `hole` is dimmed (`holes()` lists the lit boxes); with no hall open nothing is dimmed |
| FR-4 | The player's cell is read from the first node in `player_group`, in `tile` px cells of the Occlusion's parent |
| FR-5 | `level_kit.Level.add_occluder` writes an occluder with its metadata (a hall's `hole` defaults to its zone in px), `add_interior` a hidden y-sorted interior, `add_occlusion` the `Occlusion` node with the level's `map_rect` |

### QA Test Cases

| Test ID | Requirement | Scenario | Expected Outcome |
|---------|-------------|----------|------------------|
| TC-OC1S | FR-1 | `state_for` with a zone (10, 7, 15, 8) and an inside [(11, 11, 13, 3), (17, 14, 1, 1)], opening and not | (17, 12) and (17, 14): OPEN for a hall, FADED for a gate; (12, 8): FADED; (17, 20): SHOWN |
| TC-OC2O | FR-2 | A level with a hall (zone (2, 2, 6, 5), inside (3, 4, 3, 1), an interior) and a gate (zone (10, 2, 3, 4), inside (11, 2, 1, 4)); the player's cell set to (4, 4) | The hall is OPEN at alpha 0, its interior shown; the gate SHOWN at alpha 1 |
| TC-OC2F | FR-2 | The cell set to (4, 2) (behind the hall), then (11, 3) (under the gate), then (20, 20) | The hall FADED at 0.28, its interior hidden; then the gate FADED and the hall SHOWN; then both SHOWN |
| TC-OC3D | FR-3 | The hall open, then the player out in the open | `holes()` is the hall's hole; then empty |
| TC-OC4P | FR-4 | A player node at (4.5, 4.5) cells in group `player`, a frame passes | The hall is OPEN |
| TC-OC5K | FR-5 | `tools/py/level_kit.py`'s helpers | Covered by the game's level tests (the generated level's occluders) |
