---
type: Spec
title: "Spec: Input glyphs (button icons)"
description: InputGlyph draws the input bound to an action on the device in use as a small pixel-art icon (a mouse with the button to click lit, a controller face button in its family's letter or shape and colours, the d-pad with its direction lit, a key cap) and follows Controls as the player switches devices
sources: [./input_glyph.gd, ./controls.gd]
tests: [../tests/test_input_glyph.gd]
tags: [ui, input, controller, gamepad, hint]
timestamp: 2026-12-27T02:00:00Z
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `input_glyph.game.spec.md` next to it: read that too if it exists; it wins where the two disagree.

# Input glyphs

A hint that names its button in text ("[Left click] Talk", "[Cross] Talk") reads like a manual. Players read a picture faster: a mouse with its left button lit, the PlayStation cross, Xbox's green A. `InputGlyph` (`ui/input_glyph.gd`) is a small `Control` that draws the input bound to one action on the device in use ([controls.spec.md](controls.spec.md)), in pixel art at scale 1 with a 1 px ink outline, so it can sit in the world beside a prompt over a character's head or in a HUD. When the player picks up a controller, puts it down, or plugs in a pad of another family, every glyph changes with them; the hint's code never names a device.

```gdscript
var g := InputGlyph.new()
g.action = "interact"
hint.add_child(g)   # a mouse with the left button lit, or the pad's bottom button
```

### Definitions

- Glyph: what `InputGlyph` draws: a mouse, a face button, the d-pad or a key cap.
- Face button: one of the four by position (SDL `JOY_BUTTON_A` / `B` / `X` / `Y`: bottom, right, left, top).
- D-pad: the controller's four directions (`JOY_BUTTON_DPAD_UP` / `DOWN` / `LEFT` / `RIGHT`).
- Key cap: a rounded box with a name in it, for a key and for any controller input that isn't a face button or the d-pad (shoulders, triggers, sticks, Start).

## In Scope

- Which input of an action is shown, how each kind is drawn, following the device in use.

## Out of Scope

- Where a game puts its glyphs and what its hints say (the game's own specs), drawn or animated button art from PixelLab, rebinding.

### Functional Requirements

| ID   | Requirement |
|------|-------------|
| FR-1 | `InputGlyph.describe(action, pad, family)` picks the first input bound to the action of the device asked for, in the input map's order (a game lists the one to show first): on the keyboard and mouse the left, right or middle click is `{"kind": "mouse", "button"}`, any other key or mouse button `{"kind": "key", "text"}` with its name from `Controls`; on a controller a face button is `{"kind": "face", "button", "text"}` with its printed name, a d-pad direction `{"kind": "dpad", "button", "text"}` ("D-pad up"), any other input `{"kind": "key", "text"}` (the shoulder's, trigger's or stick's name). An action with no input of that device, or no action, gives `{}` |
| FR-2 | A mouse glyph is 9 x 11 px with the button to click lit (left half, right half, or the wheel). A face glyph is an 11 px round button: Xbox's letter in its colour (A green, B red, X blue, Y yellow), PlayStation's shape in its colour (cross blue, circle red, square pink, triangle teal), Nintendo's letter in ink. A d-pad glyph is an 11 px cross with 3 px arms (`DPAD_MAP`), the direction to press lit with an ink arrow pointing out of the pad (`dpad_rows`). A key cap is 11 px tall and as wide as its name (at least 11). All have a 1 px ink outline and one shadow tone; nothing is drawn for `{}` (size zero). The glyph's size is always its own glyph's, also when it changes to a smaller one |
| FR-3 | The glyph shows the device in use (`Controls.using_pad`, `Controls.family`) and redraws itself when either changes, or when its `action` changes, with no call from the hint |

### QA Test Cases

| Test ID | Requirement | Scenario | Expected Outcome |
|---------|-------------|----------|------------------|
| TC-IG1D | FR-1 | A test action bound to the left click, G, the bottom button and the right trigger is described for the keyboard, for Xbox, PlayStation and Nintendo pads; one bound to G then the left click for the keyboard; one with no controller input for a pad | mouse (left); face (bottom) named A, Cross, B; key "G" (G is first); {} |
| TC-IG2S | FR-2, FR-3 | An InputGlyph on that action is added; the controller is put in use (no signal sent); then the action is changed to one bound only to the right shoulder | 9 x 11 (mouse); after a frame 11 x 11 (face); after a frame a key cap 11 px tall, at least 11 wide |
| TC-IG3Z | FR-2, FR-3 | A glyph on an action bound to Space (a wide key cap) has its action changed to one bound to the left click, then to an action that doesn't exist | after a frame 9 x 11 (the mouse, not the cap's width); after a frame size zero |
| TC-IG4P | FR-1, FR-2 | An action bound to the d-pad's down is described for a pad, a glyph on it drawn with the pad in use; the pixel maps of up and right | `{"kind": "dpad"}` with that button and "D-pad down"; 11 x 11; up lights the top arm with an arrow and leaves the others unlit, right the right arm |
