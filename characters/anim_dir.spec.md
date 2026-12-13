---
type: Spec
title: "Spec: Animation direction (AnimDir)"
description: Direction names and animation fallback rules shared by every character
sources: [./anim_dir.gd]
tests: [../tests/test_anim_dir.gd]
tags: [animation, shared]
timestamp: 2026-12-07T19:00:00Z
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `anim_dir.game.spec.md` next to it: read that too if it exists; it wins where the two disagree.

# Animation direction (AnimDir)

`AnimDir` converts a vector to one of 8 direction names. It also selects the best animation for an action and a facing. Characters often have animations for some directions only, so `AnimDir` falls back to the nearest one. The animation names come from `tools/build_spriteframes` (see [docs/animation-pipeline.md](../docs/animation-pipeline.md)).

### Definitions

- Direction name: `east`, `south-east`, `south`, `south-west`, `west`, `north-west`, `north`, `north-east`. Godot +y points down, so `south` is +y.
- Animation name: `<action>_<direction>`, for example `walk_east`.
- Horizontal part: `east` or `west` in a direction name, or empty for `north` and `south`.
- Fallback horizontal: The horizontal facing that the caller gives, for example the last horizontal facing.

## In Scope

- Direction from a vector, the horizontal part, and animation selection.

## Out of Scope

- When a character plays an animation (each character's own spec).

### Functional Requirements

| ID   | Requirement |
|------|-------------|
| FR-1 | Convert a vector to the nearest of the 8 direction names |
| FR-2 | Return the horizontal part of a direction name |
| FR-3 | Select the animation in this order: exact direction, horizontal part, fallback horizontal |
| FR-4 | Return an empty name when no candidate animation exists |
| FR-5 | Convert a direction name to its unit vector (the inverse of FR-1), and an unknown name to (0, 0) |

### QA Test Cases

| Test ID | Requirement | Scenario | Expected Outcome |
|---------|-------------|----------|------------------|
| TC-TVJO | FR-1 | The vector is (1, 0) | The direction is `east` |
| TC-S93B | FR-1 | The vector is (0, 1) | The direction is `south` |
| TC-UALV | FR-1 | The vector is (-1, -1) | The direction is `north-west` |
| TC-B2NJ | FR-1 | The vector is (0.9, 0.3), which is 18° from east | The direction is `east` |
| TC-QTKO | FR-1 | The vector is (-0.5, 0.9), which is 29° from south toward west | The direction is `south-west` |
| TC-016O | FR-2 | The direction is `north-east` | The horizontal part is `east` |
| TC-160W | FR-2 | The direction is `south` | The horizontal part is empty |
| TC-6GG4 | FR-3 | The frames have `walk_east` and `walk_north`, and the facing is `north` | The result is `walk_north` |
| TC-PEW1 | FR-3 | The frames have `walk_east` and `walk_west`, and the facing is `north-west` | The result is `walk_west` |
| TC-BTZC | FR-3 | The frames have `walk_east` and `walk_west`, the facing is `north`, and the fallback is `west` | The result is `walk_west` |
| TC-QVLD | FR-4 | The frames have no `run_` animation, and the action is `run` | The result is empty |
| TC-V3CT | FR-5 | The direction is `north-west`, then `up` | The vector is (-0.707, -0.707), then (0, 0) |
