---
type: Spec
title: "Spec: Camera perspective (3/4 view)"
description: The one camera angle every sprite is drawn from, why, and how to keep new art consistent
sources: [../anims/pixellab.json, ../props/pixellab.json, ../art/palette.json, ../characters/ground_shadow.gd]
tests: [../tests/test_perspective.gd]
tags: [art, perspective, camera, style]
timestamp: 2026-12-09T00:00:00Z
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `perspective.game.spec.md` next to it: read that too if it exists; it wins where the two disagree.

# Camera perspective (3/4 view)

> **Template default.** The template assumes a top-down game with free 8-direction movement, drawn in the **3/4 view** (PixelLab `view="low top-down"`, recorded as `"view"` in `art/palette.json`). A side-scroller or an isometric game changes this during setup: write its camera rules into `perspective.game.spec.md` (this spec stays as it is), set `"view"` (`side`, `high top-down`, ...) and the tests follow.

**Every sprite is drawn from one camera: the 3/4 view** (also called "high top-down" or oblique; PixelLab calls it `low top-down`, about 20° above the horizon). It's the view of *Zelda: A Link to the Past*, *Stardew Valley* and *Eastward*.

## Why this matters

A sprite is a picture taken by an imaginary camera. When different sprites use different cameras, the eye notices at once: the scene feels "jarring" even if nobody can say why. The usual mix-ups:

| Camera | What you see | Typical mistake |
|---|---|---|
| Top-down | only the tops of things | floor tiles (correct), but props drawn this way look flat |
| 3/4 view | the top **and** the front | the target for everything that stands up |
| Side view (eye level) | only the front or side, no tops | characters that look like cardboard standees on a map |
| Isometric | two sides plus the top, turned 45° | props from a different game on a square grid |

The worst clash is people drawn side-on walking on a floor drawn from straight above. Characters without shadows make it worse: nothing shows where their feet touch the ground.

## Why the 3/4 view

- **Free movement in 8 directions**, which `AnimDir` and the 8-direction character pipeline assume.
- **Hidden places read clearly.** You can see the shape of the street, the gaps between things and the alleys behind buildings.
- **Interiors are easy:** cut to a room scene, or, for a small building, fade its roof and front away and show its inside in place ([occlusion.spec.md](../levels/occlusion.spec.md); big, many-roomed buildings always get a room scene).
- **It's cheap to make.** PixelLab supports it for characters, objects and tilesets. Isometric needs diamond tiles, awkward controls and buildings that hide the player.

### Definitions

- 3/4 view: The camera looks down at about 20°: horizontal surfaces (floor, tabletops, roofs, hat crowns, shoulders) are visible and foreshortened, and vertical surfaces (walls, shopfronts, a person's body) face the viewer.
- Project view: The `"view"` in `art/palette.json`, passed as `view=` to every PixelLab character and object call.
- Ground shadow: A `GroundShadow` node (`characters/ground_shadow.gd`): a flat dark oval drawn under a sprite, at its feet.
- Top face: The lighter strip on a horizontal surface that shows you are looking down at it (the crown of a hat, the top of a shoe, a shoulder).

## Rules

| Thing | Rule |
|---|---|
| Floor tiles, rugs, grates, puddles | Drawn **flat**, straight from above. That is correct in a 3/4 view: only things that stand up show their fronts. |
| Characters | `create_character(view=<project view>)`. The front drawing gets **top faces**: a lighter strip on the hat or hair, the shoulders and the shoe tops ([style.spec.md](../characters/style/style.spec.md)). |
| Props (crates, carts, bins) | `create_map_object(view=<project view>)`. Facing the camera straight on, or sideways. **Never diagonal / isometric.** |
| Buildings | The facade faces the camera. Outdoors, **the roof is visible above it**. Indoors, no roof is drawn over the play area: the ceiling shows as structure along the edges (the cutaway rule in [art-style.spec.md](art-style.spec.md)). |
| Walls you look down on | The top of the wall shows. |
| Shadows | Every character and every loose prop that moves gets a `GroundShadow` as its first child, at the feet. |
| Light | Comes from the top-left in every sprite; PixelLab's default shading already does this. |
| Exceptions | HUD icons (`ui/*`, `view="side"`) aren't in the world. Small thrown objects can be side view: they're in the air and tiny. |

## How to check new art

1. Generate with the project view (characters, objects) or top-down (floor tiles).
2. Put it next to existing props in the contact sheet (`props/_preview/contact_sheet.png`) or a mock-up. Can you see its top? Does it face the camera?
3. In game: is there a shadow under it, and does it look like it stands *on* the floor?

## In Scope

- The camera angle of every sprite in the world, and the ground shadows.

## Out of Scope

- The character art style itself: [style.spec.md](../characters/style/style.spec.md).
- HUD and menu art.

### Functional Requirements

| ID   | Requirement |
|------|-------------|
| FR-1 | `art/palette.json` names the project view, and every character in `anims/pixellab.json` records it as its `view` |
| FR-2 | Every character scene (a manifest entry's `used_by`) has a `GroundShadow` as its first child, at the node origin |

### QA Test Cases

| Test ID | Requirement | Scenario | Expected Outcome |
|---------|-------------|----------|------------------|
| TC-PV1C | FR-1 | `art/palette.json` and every entry in `anims/pixellab.json` are read | The palette has a `view`, and each entry's `view` equals it |
| TC-PV2S | FR-2 | Each character scene is spawned | Its first child is a `GroundShadow` at (0, 0) |
