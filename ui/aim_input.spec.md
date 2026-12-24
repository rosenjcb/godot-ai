---
type: Spec
title: "Spec: AimInput (one aim for the keys, the sticks and the mouse)"
description: The one place gameplay reads aiming from. A hold-to-aim move (a throw's target ring, a bow's turn) asks an AimInput, which reads the move keys, the left stick, the right stick and the mouse at once, so no aimed move works on one device and not another; a test fails on gameplay code that reads them itself
sources: [./aim_input.gd]
tests: [../tests/test_aim_input.gd]
tags: [ui, input, controller, mouse, aiming]
timestamp: 2026-12-21T00:00:00Z
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `aim_input.game.spec.md` next to it: read that too if it exists; it wins where the two disagree.

# AimInput

Every game made from this template is played on the keyboard and mouse and on every controller ([controls.spec.md](controls.spec.md)). Bindings alone don't make that true for aimed moves: each one that read the inputs itself picked the devices it thought of, and the others were lost (a throw's ring that slid with the keys and the stick but ignored the mouse). `AimInput` is the single source of aim (single responsibility): a move asks it where the player points, and every device answers. Moves that go the way the character faces still use it to **turn** while a hold lasts.

### Definitions

- Hold: the time an aimed move is held (a throw being aimed, a bow drawn). `begin()` starts one.
- Move input: the move keys and the left stick (`move_*`), plus the right stick when the game has `aim_*`; length up to 1. `steer` replaces it in tests.
- The mouse leads: it moved at least 3 px on screen since the hold began, or since a key or stick last took over. A mouse resting when the hold begins doesn't lead. `pointer` (world px) stands for a moved mouse in tests.
- Exempt line: `## AimInput: exempt - <reason>` in a script that reads the move keys or the mouse for something that isn't aiming (walking, a menu opened at the pointer).

## In Scope

- Reading the aim from every device, for ground targets (`target`) and turns (`way`), and the rule that no gameplay script aims on its own.

## Out of Scope

- What a move does with the aim (the game's own specs), bindings and device names ([controls.spec.md](controls.spec.md)), walking.

### Functional Requirements

| ID   | Requirement |
|------|-------------|
| FR-1 | `AimInput.new(host)` aims for a node (its canvas gives the pointer's world position); `begin()` starts a hold, with the mouse not leading |
| FR-2 | Whichever device moved last leads: once the mouse leads, `pointed()` is the pointer's world position; a move input (any key or stick) takes over and `pointed()` is INF until the mouse moves again |
| FR-3 | `target(aim, origin, delta, speed, reach)` moves a ground target (an offset from `origin`): onto the pointer while the mouse leads, else slid by the move input at `speed` px/s; never farther than `reach` from `origin` (`AimInput.slide` is the rule, without a scene) |
| FR-4 | `way(origin)` is the way to turn: toward the pointer while the mouse leads, else the move input; ZERO means no turn |
| FR-5 | No gameplay script reads the move keys, the sticks or the mouse (`Input.get_vector("move_` / `"aim_`, `is_action_pressed("move_`, `get_global_mouse_position`, `get_mouse_position`) except `aim_input.gd`, `controls.gd` and scripts with the exempt line; `tools/`, `tests/`, `addons/` and folders starting with `.` or `_` are not gameplay |
| FR-6 | `stick()` is the right stick alone (the optional `aim_*` actions), length up to 1, ZERO at rest or without them. A move that walks with the left stick while it aims (a lock-on that strafes) switches targets with `stick()`, never with `move()`, which also holds the move keys and the left stick |

### QA Test Cases

| Test ID | Requirement | Scenario | Expected Outcome |
|---------|-------------|----------|------------------|
| TC-AI1S | FR-3 | `slide` from (160, 0) with input south for 0.1 s at 320 px/s; with the pointer at (40, 90) from origin (100, 100); past a reach of 256 with the keys and with the pointer | (160, 32); (-60, -10); length 256 both times |
| TC-AI2L | FR-1, FR-2, FR-3, FR-4 | An AimInput on a node: the hold begins; the pointer moves to (50, -200); a key west is held; the real `move_down` is pressed and released | A resting mouse doesn't lead and `way` is ZERO; then `way` from (50, 0) is (0, -200) and `target` is on the pointer; then the key takes over (`pointed` INF, `way` west); `move()` reads south, then ZERO |
| TC-AI3G | FR-5 | Every gameplay script is read | None reads the move keys, the sticks or the mouse unless it is the aim itself, Controls, or carries the exempt line |
| TC-AI4R | FR-6 | An AimInput: `stick_steer` set to (0, 1); then unset with no `aim_*` action pressed; then `move_down` pressed | (0, 1); ZERO; still ZERO while `move()` reads south |
