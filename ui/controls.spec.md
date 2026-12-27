---
type: Spec
title: "Spec: Controls (keyboard and mouse, game controllers)"
description: The Controls autoload. One input map serves the keyboard and mouse and every game controller (Nintendo, PlayStation, Xbox) by button position; Controls knows the device in use and the controller's family, names the inputs bound to an action as the player reads them, and aims with the right stick
sources: [./controls.gd, ../project.godot]
tests: [../tests/test_controls.gd]
tags: [ui, input, controller, gamepad]
timestamp: 2026-12-26T00:00:00Z
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides (its own bindings, hints and controls page) go in `controls.game.spec.md` next to it: read that too if it exists; it wins where the two disagree.

# Controls

Every game made from the template plays with the keyboard and mouse or with any game controller. Godot reads controllers through SDL's standard layout, **by position**, so one input map serves a Nintendo Switch Pro Controller, a DualSense or DualShock and an Xbox pad alike: `JOY_BUTTON_A` is the **bottom** face button (Nintendo **B**, PlayStation **Cross**, Xbox **A**), `JOY_BUTTON_B` the **right** one (Nintendo **A**, PlayStation **Circle**, Xbox **B**), `JOY_BUTTON_X` the left, `JOY_BUTTON_Y` the top. The convention every game keeps: **the bottom button is the good action** (confirm, the main verb) and **the right button is the back action** (cancel, undo, put down). Godot's built-in `ui_accept` and `ui_cancel` have **no** controller buttons out of the box (only `ui_up`/`down`/`left`/`right` do), so the template's `project.godot` overrides them: `ui_accept` = Enter, Kp Enter, Space and the bottom button; `ui_cancel` = Escape and the right button. Every menu, button and list that reads them then works on a pad.

The `Controls` autoload (`ui/controls.gd`) remembers the device the player last touched and the controller's family (from its name), names the inputs bound to an action the way they are printed on the device (`Controls.label("jump")` → "Space", or "B" on a Switch pad), and turns the right stick into an aim. Hints and controls pages use it so they always show the device in use.

### Definitions

- Bottom / right / left / top: the four face buttons by position (SDL `JOY_BUTTON_A` / `B` / `X` / `Y`).
- Device in use: the last of the keyboard and mouse or a controller to be used: a controller button press or a stick or trigger pushed half way; a key press, a mouse click or a mouse move of 6 px or more in one event.

## In Scope

- The device and family detection, the button and input names, the right-stick aim, the template's own bindings (the move actions on the left stick and d-pad, `aim_*` on the right stick).

## Out of Scope

- A game's own actions and hints (its `controls.game.spec.md`), rebinding, button icons (`InputGlyph` draws them from the device in use: [input_glyph.spec.md](input_glyph.spec.md)), vibration, several players.

### Functional Requirements

| ID   | Requirement |
|------|-------------|
| FR-1 | `ui_accept` is Enter, Kp Enter, Space and the bottom button; `ui_cancel` is Escape and the right button. `move_left` / `move_right` / `move_up` / `move_down` have the left stick and the d-pad besides their keys; `aim_left` / `aim_right` / `aim_up` / `aim_down` are the right stick (dead zone 0.35); they are optional, and a game whose moves go the way the character faces (no aiming) leaves them out. `Controls` is an autoload. A game binds its own actions by position: the good action on the bottom button, the back action on the right one |
| FR-2 | `Controls.family_of(name)` reads a controller's name: Nintendo / Switch / Joy-Con / Pro Controller is Nintendo; PlayStation / DualSense / DualShock / PS3-5 / Sony is PlayStation; anything else Xbox |
| FR-3 | `Controls.button_name(button, family)` gives the name printed on each position (bottom/right: Nintendo B/A, PlayStation Cross/Circle, Xbox A/B; shoulders L/R, L1/R1, LB/RB; triggers ZL/ZR, L2/R2, LT/RT; Back and Start -/+, Create/Options, View/Menu); the d-pad is "D-pad up" etc. on every family |
| FR-4 | `Controls.names(action, pad, family)` lists the inputs bound to an action, each once: keys by their key names (the keypad's as "Numpad Enter", "Numpad 5"), mouse buttons as "Left click" / "Right click" / "Middle click", or, with `pad`, buttons by FR-3, the sticks as "L-stick" / "R-stick" and the triggers by FR-3. A keypad key is left out when the action has a key off the keypad: it is the same input to the player (`ui_accept`'s Enter and Kp Enter read "Enter"), and most laptops have no keypad. `label(action)` joins those of the device in use with "/" |
| FR-5 | The device in use switches as Definitions says; a change of device or family emits `changed` |
| FR-6 | For games that aim: `Controls.aim(mouse)` is `mouse` on the keyboard and mouse; on a controller it is the right stick (64 px long), or ZERO when it rests, which callers read as "the way the character faces". A move aimed while a button is held (a target ring, a turn while drawing) reads its aim from `AimInput` instead, which takes every device at once ([aim_input.spec.md](aim_input.spec.md)) |
| FR-7 | `Controls.reset()` returns to the keyboard and mouse and the Xbox family (tests) |

### QA Test Cases

| Test ID | Requirement | Scenario | Expected Outcome |
|---------|-------------|----------|------------------|
| TC-CT1M | FR-1 | The input map is read | ui_accept has Enter and the bottom button, ui_cancel Escape and the right button; move_left has the left stick left and d-pad left, move_down the stick down and d-pad down; aim_right is the right stick right, aim_up the right stick up (when the game has them); Controls is an autoload |
| TC-CT2F | FR-2 | family_of is given "Nintendo Switch Pro Controller", "PS5 Controller", "DualSense Wireless Controller", "Xbox Series Controller" and "Generic USB Joystick" | Nintendo, PlayStation, PlayStation, Xbox, Xbox |
| TC-CT3N | FR-3 | button_name for the bottom and right buttons, and the right trigger, in each family | Nintendo B / A / ZR, PlayStation Cross / Circle / R2, Xbox A / B / RT |
| TC-CT4L | FR-4 | A test action bound to G, the left click, the bottom button and the right trigger is named for the keyboard, for a Switch pad, and with label() on each device | "G", "Left click"; "B", "ZR"; "G/Left click" and "B/ZR" |
| TC-CT5D | FR-5 | pad_event is given a button press, a stick at 0.2 and at 0.8, a key press, a 2 px and a 10 px mouse move | true, null, true, false, null, false |
| TC-CT6A | FR-6, FR-7 | aim() of (40, 0) with the keyboard, then with the controller in use and the right stick at rest | (40, 0), then ZERO |
| TC-CT7K | FR-4 | An action bound to the left click, Space, Enter and Kp Enter is named for the keyboard; then one bound to Kp Enter alone | "Left click/Space/Enter" (no Kp Enter); "Numpad Enter" |
