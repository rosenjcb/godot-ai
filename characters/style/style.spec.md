---
type: Spec
title: "Spec: Character art style"
description: How every character is drawn in the game's house style, and exactly how to make one with PixelLab (hand-drawn front view, rotation, review, animations)
sources: [../../anims/pixellab.json]
tests: [../../tests/test_style.gd]
tags: [art, style, pixellab, characters]
timestamp: 2026-12-12T00:00:00Z
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `style.game.spec.md` next to it: read that too if it exists; it wins where the two disagree.

# Character art style

The character side of the house style in [art-style.spec.md](../../docs/art-style.spec.md). Every character, the player included, uses one style: **the game's**. Its proportions and shapes (head, face, hair, body, detail) are in the game-owned [docs/house-style.md](../../docs/house-style.md) ("Characters"), and its prompt words in `"character_prompt"` in `art/palette.json`, both chosen at setup from the presets in [.claude/skills/setup-project/styles.md](../../.claude/skills/setup-project/styles.md). This spec is the method, which works for any style: hand-drawn front view → PixelLab rotation → user review → animations.

**PixelLab can't make a distinctive style from text.** Describing it in a prompt gives ordinary pixel-art people, whatever the wording or mode (tested with v3, Pro Flash, and standard mode with a 2x head; all failed). The style comes from a **front view drawn by hand with exact shapes** with `pixelart_workbench draw` (free). PixelLab then only rotates and animates that drawing, and it keeps the shapes; `character_prompt` in every prompt keeps the frames from drifting.

```mermaid
flowchart TD
    D["Front view, hand-drawn<br/>pixelart_workbench draw (free)<br/>characters/style/Name.recipe.json"] --> R["Rotate: create_character v3<br/>reference_image_url = the drawing<br/>(~2 generations; boss 8)"]
    R --> S["8-rotation sheet<br/>sent to the user"]
    S --> Q{"Base pose approved?<br/>(user may skip)"}
    Q -- "no: fix the drawing (free)" --> D
    Q -- yes --> A["Animate: pixminimax<br/>test 1 direction, then 7<br/>(1 per direction)"]
    A --> F["fetch_character<br/>anchor, collision, spec resource_ids"]
```

### Definitions

- House-style character: A character whose `style` in `anims/pixellab.json` is the house style (`art/palette.json`).
- Front drawing: The south-facing sprite, drawn with `pixelart_workbench draw` from a recipe of `rect`, `polygon`, `path`, `pixels` and `grid` commands, with no source image.
- Recipe: The drawing's JSON (`job` + `scene`), committed as `characters/style/<folder>.recipe.json`, next to its PNG `<folder>.south.png`. `<folder>` is the character's key in `anims/pixellab.json`.
- Figure: The visible pixels of a sprite (not its canvas).
- Boss: A character with `"size": "boss"` in `anims/pixellab.json`: drawn on the largest canvas PixelLab takes (256x256), about 2.3x the cast.
- Quadruped: A character with `"body": "quadruped"`: an animal, shorter than a person.
- Base pose: The 8 rotations `create_character` makes from the front drawing, before any animation.
- Character prompt: `"character_prompt"` in `art/palette.json`, the game's style words for characters. Every PixelLab description of a character is "<who>, <key clothes and features>, <character_prompt>", word for word; never style words of your own or from another game.

## Style rules (for the front drawing)

| Part | Rule (on the 128x128 canvas, figure centred at x = 64) |
|---|---|
| Canvas | 128x128. The extra room lets dives, falls and throws fit in the animations. A boss uses 256x256 (PixelLab's cap) with every measurement here scaled by about 2.3. |
| Figure | About 105-110 px tall: top of hat/hair near y = 10-16, soles at y = 121. A boss is about 240-250 px tall (soles near y = 252). |
| Shapes | Head, face, hair and hats, body and detail as the game's [house-style.md](../../docs/house-style.md) says ("Characters"). Measure from the cast's existing recipes once there are some, so the cast matches. |
| Colour | Colours from `art/palette.json` where they fit, in the house style's tones; no gradients or dithering. About 10-20 colours per character. Every shape has a 1 px outline in `ink`. On black clothes, use a dark grey fill so the outline still reads. |
| Top faces (3/4 view) | The camera looks down a little ([perspective.spec.md](../../docs/perspective.spec.md)), so horizontal surfaces show as a lighter strip, about 20% toward white: the crown of a hat (a 6 px band above its front) and the back of its brim (a wider rectangle behind the crown), the top of the hair, the shoulders (rows 63-67 of torso and arms) and the shoe tops (2-3 rows). Draw them as their own named nodes in the recipe (`hattop`, `brimtop`, `jackettop`, `shoetop`). |

## How to make a character

1. **Draw the front view** with `pixelart_workbench(argv=["draw", "--recipe", <json>])` (free), copying an existing recipe from `characters/style/` once there is one. Set `"source_bookends_exact": false`, `"canvas": [128, 128]`, `"views": [{"id": "south", "offset": [0, 0]}]`. Check it with `scale <id> --by 4`. Show it to the user next to the cast (a mock-up `images` entry) before spending anything.
2. **Save it:** `Invoke-WebRequest https://api.pixellab.ai/mcp/pixel-tools/<drawing id>/recipe.json -OutFile characters/style/<folder>.recipe.json`, plus `assets/south/full.png` as `<folder>.south.png`.
3. **Rotate it** (2 generations at 128x128, 8 for a boss):
   ```
   create_character(mode="v3", view=<project view>,
     reference_image_url="https://api.pixellab.ai/mcp/pixel-tools/<drawing id>/assets/south/full.png",
     name="<Name>",
     description="<who>, <clothes and features>, <character_prompt>")
   ```
   Look at all 8 rotations (`pixelart_workbench join character:<id>:<dir> ... --as sheet --columns 8`). Back views come out roughest; that's fine.
4. **Review the base pose (the user's gate).** Show the user the 8 rotations as one sheet (send it as a file) and **stop**: generate no animation until they approve it. A rotation is cheap next to its animations (a 4-animation set is 32 generations), and animations inherit every flaw of the pose. If it's wrong, fix the front drawing (free) and rotate again. The user may waive this step ("skip the review", "just make it all"), for one character or for good; then go straight on.
5. **Animate** with pixminimax, 1 generation per direction. Test 1 direction, then add the rest to the group:
   ```
   animate_character(character_id, mode="pixminimax", frame_count=8, keep_first_frame=false,
     animation_name="<name>", directions=["east"],
     action_description="<the movement only>",
     subject_description="<who>, <key clothes>, <character_prompt>")
   ```
   Always put `character_prompt` in `subject_description`, or frames drift back to ordinary pixel-art shapes.
6. **Pull it in:** `./tools/fetch_character -Id <id> -Folder <Folder> -UsedBy <scene>`, set `"style"` (the house style) and `"view"` (the project view) on the entry, add the id to the scene's spec `resource_ids`, then import and run the tests.

## Prompts that worked

| Animation | `action_description` |
|---|---|
| Fall | gets knocked backward, falls down to his hands and knees, staying down on all fours |
| Dive / grapple | crouches low and tenses for a moment, then dives forward onto his belly and lands flat on the ground, both arms stretched forward grabbing at something |
| Throw | winds up by pulling his right arm far back over his shoulder, then hurls an object forward overhand with a big step, arm follows through, then returns to standing rest pose |
| Walk (holding a prop) | a relaxed looping walk cycle, legs alternating steps, free arm swinging, the other arm keeps holding the <prop> against his side in every frame |
| Run (holding a prop) | a fast looping run cycle, body leaning forward, legs taking long strides, free arm pumping, the other arm keeps holding the <prop> against his side in every frame |
| Sweep attack | grips the <prop> with both hands and swings it in a wide fast horizontal arc in front of him like a bat, winding up to one side, sweeping across, follow-through, then returns to holding the <prop> at his side |
| Overhead slam | raises the <prop> high overhead with both hands, then slams it down hard in front of him, impact, then lifts it back to holding the <prop> at his side |
| Throw (empty hands, the game draws the thrown thing) | per-direction `direction_prompts`: "facing <side>: raises both empty hands together over his head and back behind his head, leans back, then whips both arms forward over his head toward <side>, ending with both arms stretched toward <side>, then lowers them back to rest. Never throws behind him. No effects" |
| Shove seen from behind (north) | "seen from behind, his back to the viewer: pulls both elbows back, then lunges forward away from the viewer and shoves with both arms straight out in front of him ... His palms never face the viewer" |

Lessons:
- One prompt for all 8 directions gets the side views wrong (west throws backwards, north swings up from behind his back). Write `direction_prompts` (all 8 keys) saying which way is forward on screen.
- A good east animation can be **mirrored** to west for free (`mirror_animation`); prefer that over re-rolling west.
- Motion toward the camera (south) comes out with giant foreshortened hands. Leave that direction out and let the code use the nearest diagonal (`AnimDir`).
- A north (back view) action must say the hands go **away** from the viewer, or it draws palms facing the camera.
- Add "No effects" or it draws swooshes and colour clouds.
- For a character holding a prop, say in every movement prompt that the prop stays in hand ("in every frame"), or it drifts or vanishes.

## In Scope

- The look of every character, and the steps and prompts to make one.

## Out of Scope

- Props, tiles and UI art (see [asset-pipeline.md](../../docs/asset-pipeline.md)).

### Functional Requirements

| ID   | Requirement |
|------|-------------|
| FR-1 | Every character in `anims/pixellab.json` has a `style`: the house style, or `legacy` (old art waiting for a redraw) |
| FR-2 | A house-style character has its recipe and front PNG committed in `characters/style/`, and the recipe is a 128x128 drawing (a boss: 256x256) |
| FR-3 | A house-style character's rotations are 128x128, and its `idle_south` figure is 95-120 px tall; a quadruped is 60-120 px; a boss is 256x256 with a 220-256 px figure |
| FR-4 | A house-style character uses few flat colours: its `idle_south` has at most 96 distinct opaque colours |

### QA Test Cases

| Test ID | Requirement | Scenario | Expected Outcome |
|---------|-------------|----------|------------------|
| TC-ST1S | FR-1 | Every entry in `anims/pixellab.json` is read | Each has a `style` of the house style or `legacy` |
| TC-ST3R | FR-2 | Each house-style character is checked | `characters/style/<folder>.recipe.json` and `<folder>.south.png` exist, and the recipe canvas is [128, 128] ([256, 256] for a boss) |
| TC-ST4F | FR-3 | Each house-style character's `idle_south` frame is loaded | The texture is 128x128 and the figure is 95-120 px tall (60-120 for a quadruped); a boss is 256x256 and 220-256 px |
| TC-ST6B | FR-3 | The size rules are applied to a boss entry and an ordinary entry | The boss accepts 256 / 240 px and rejects 128 / 110 px; the ordinary entry the reverse |
| TC-ST5C | FR-4 | Each house-style character's `idle_south` frame is loaded | It has at most 96 distinct opaque colours |
