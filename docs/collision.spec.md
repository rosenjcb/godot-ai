---
type: Spec
title: "Spec: Collision boxes fitted to the art"
description: Every prop and character collision shape is measured from its sprite's opaque pixels by a per-asset rule (sprite or footprint), never typed in by hand
sources: [../props/collision.json, ../tools/py/_collision.py, ../tools/py/fit_collision.py, ../tools/py/level_kit.py]
tests: [../tests/test_collision_fit.gd]
tags: [collision, props, characters, tools]
timestamp: 2026-12-09T00:00:00Z
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `collision.game.spec.md` next to it: read that too if it exists; it wins where the two disagree.

# Collision boxes fitted to the art

Collision sizes typed into level generators and character scenes drift from the art: a stall drawn 176 × 120 px blocks a 176 × 28 strip, a character 71 px wide gets a 44 px capsule. Nobody can tell by eye whether a box is right.

So **no collision size is typed in.** Each asset has a **rule** in `props/collision.json`, and its shapes are **measured from the opaque pixels** of its art:

| Mode | The box | Use it for |
|---|---|---|
| `sprite` | the opaque rectangle of the frame: snug to the whole graphic | counters and stalls, anything you can't stand inside or behind (you see the top face) |
| `footprint` | as wide as the opaque pixels, `depth` px deep, ending at their bottom | characters, carts, chairs, posts: things you can walk past and behind, whose upper part may overlap others (the 3/4 view, [perspective.spec.md](perspective.spec.md)) |

```json
"fixtures/stall": { "mode": "sprite" },
"props/cart":     { "mode": "footprint", "depth": 16 },
"anims/Hero":     { "mode": "footprint", "depth": 20 }
```

Keys are `props/catalog.json` keys for props and `anims/<Folder>` for characters. A character's box uses the **median** edges of its 8 idle rotations (`anims/<Folder>/rotations/*.png`), so one shape fits every facing and a wide pose (a held prop) doesn't rule alone. Characters get a `CapsuleShape2D` that fills the box (lying down when wider than tall) so they slide along walls; props get a `RectangleShape2D`.

```mermaid
flowchart LR
    A["art PNG<br/>(sheet frame or rotations)"] --> O["opaque rect<br/>(alpha > 0)"]
    R["props/collision.json<br/>sprite | footprint + depth"] --> B["box"]
    O --> B
    B -- "level_kit add_prop solid=True" --> L["RectangleShape2D in the level"]
    B -- "fit_collision" --> C["CapsuleShape2D in the character scene"]
    L --> T["test_collision_fit.gd<br/>re-measures independently"]
    C --> T
```

## How to use it

```powershell
./tools/gen <level>                 # level props: boxes measured as the level is generated (solid=True)
./tools/fit_collision               # character scenes: rewrite each body's capsule + draw the preview
./tools/fit_collision -Check        # change nothing; list characters whose capsule drifted (exit 1)
./tests/run_tests collision         # the authority: every shape vs its art
```

- **New solid prop:** add its rule to `props/collision.json`, place it with `add_prop(..., solid=True)` in the generator. No sizes.
- **New character:** add `"anims/<Folder>": { "mode": "footprint", "depth": 20 }`, then `./tools/fit_collision`.
- **Art changed** (re-fetched sheet or character): re-run the generator / `fit_collision`; the test fails until you do.
- **Looks wrong?** Open `props/_preview/collision_sheet.png`: every rule's art at 2×, its opaque pixels dashed, its collision box red. Fix the rule (mode or depth), never the box.
- Library: `tools/py/_collision.py` (`prop_box`, `character_box`, `capsule_for`, `opaque_rect`). The test measures the PNGs again on its own, so a bug in the tool can't hide itself.

### Definitions

- Rule: An entry of `props/collision.json`: `mode` (`sprite` or `footprint`) and, for a footprint, `depth` in px.
- Opaque rect: The smallest rectangle around the pixels of a frame with alpha > 0.
- Solid prop: A `PhysicsBody2D` in a level with a `Sprite2D` child and a `CollisionShape2D` child.
- Character scene: A `.tscn` under `characters/` whose root has an `AnimatedSprite2D` and a `CollisionShape2D`.
- Level scene: `main.tscn` or any `.tscn` under `levels/`.

## In Scope

- The size and position of the movement collision shape of solid props and characters.
- The rules file, the measuring library, the fitting tool, its preview and its check.

## Out of Scope

- Hit detection and `Area2D` zones (talk, interact, hitboxes, portals).
- Invisible bounds and walls, which have no sprite.

### Functional Requirements

| ID   | Requirement |
|------|-------------|
| FR-1 | Every rule names an asset that exists (a catalog key, or an `anims/` folder with rotations) and has mode `sprite`, or `footprint` with a depth > 0 |
| FR-2 | Every solid prop in a level scene has a rule, and its shape matches the rule's box over its frame's opaque rect within 1 px |
| FR-3 | Every character scene has a rule, its sprite is at scale 1, and its shape matches the rule's box over the median opaque rect of its idle rotations within 1 px |
| FR-4 | A `sprite` box is the opaque rect; a `footprint` box is as wide as the opaque rect, `depth` deep (at most the art's height), and ends at its bottom |

### QA Test Cases

| Test ID | Requirement | Scenario | Expected Outcome |
|---------|-------------|----------|------------------|
| TC-CF1R | FR-1 | `props/collision.json` is read | Each rule's asset exists; each mode is `sprite`, or `footprint` with depth > 0 |
| TC-CF2P | FR-2 | Every level scene is loaded and every solid prop is read | Each has a rule and its shape matches the rule over its frame's opaque pixels |
| TC-CF3C | FR-3 | Every character scene is loaded | Each has a rule, a sprite at scale 1, and a shape matching the rule over the median of its rotations |
| TC-CF4F | FR-4 | Rules are applied to a 60 × 120 opaque rect | `sprite` gives the rect; footprint depth 20 gives 60 × 20 at its bottom; depth 500 gives the rect |
