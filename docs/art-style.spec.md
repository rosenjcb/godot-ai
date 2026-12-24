---
type: Spec
title: "Spec: Art style (house style)"
description: The rules every house style shares (scale 1, palette, ink outline, colour budget, camera, pilot then generated finish); the look itself is the game's, in art/palette.json and docs/house-style.md
sources: [../art/palette.json, ../props/pixellab.json, ../props/catalog.json, ../tools/fetch_pixellab, ../tools/py/level_kit.py]
tests: [../tests/test_art_style.gd]
tags: [art, style, palette, pixellab]
timestamp: 2026-12-24T00:00:00Z
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `art-style.game.spec.md` next to it: read that too if it exists; it wins where the two disagree.

# Art style (house style)

Every asset (people, animals, furniture, food, buildings, floors) is drawn in **one house style**, so every level looks like the same game. Nothing should look like it came from another game. Each level's spec owns its setting; this spec owns how anything in any level is drawn.

**The look is the game's; the machinery is the template's.** This spec holds the rules every look shares: one pixel density, one palette, one outline, a colour budget, one camera, a hand-drawn pilot and a generated finish, and the tests. The look itself (shapes, detail, tones, character proportions) comes from the game's own definition, chosen during project setup from the presets in [.claude/skills/setup-project/styles.md](../.claude/skills/setup-project/styles.md) and kept in game-owned files that template syncs never touch:

- `art/palette.json`: `"style"` (the style id), `"style_prompt"` (the tail every PixelLab prop, tile and finishing prompt ends with, word for word) and `"character_prompt"` (the style phrase in every character prompt).
- [house-style.md](house-style.md): the shape, detail and tone rules for props and characters, written at setup (the template itself has none).

Never write style words (shapes, shading, proportions) into a prompt from memory or from another game: end the prompt with `style_prompt` from `art/palette.json`. To change the look, change those two files, not this spec.

Read this spec and the game's house style before drawing or generating any art. Their companions:
- [perspective.spec.md](perspective.spec.md): the camera angle.
- [pilot.spec.md](pilot.spec.md): how new art is made (draw free, mock up, approve, then generate).
- [characters/style/style.spec.md](../characters/style/style.spec.md): how characters are drawn, rotated and animated.

## The rules

| # | Rule | Why |
|---|---|---|
| 1 | **One pixel density.** Draw every sprite at its in-game size and place it at **scale 1** (1 art pixel = 1 world pixel). Size comes from the canvas, never from `Sprite2D.scale`; the camera zoom is the only global scale. | Mixed pixel sizes read as different games pasted together. |
| 2 | **One look:** the game's house style ([house-style.md](house-style.md)): its shapes, its detail and its tones, for every asset. Prompts end with `style_prompt` (characters: `character_prompt`) from `art/palette.json`. | A look a game chose once, applied everywhere. |
| 3 | **One outline.** Each shape gets a 1 px outline in `ink` from the palette (floors excepted, below). No anti-aliased edges. | Keeps every object readable and in the same visual language; the tests can check it. |
| 4 | **One master palette:** [art/palette.json](../art/palette.json). Use its colours and names in recipes. Add a colour only deliberately, with a name (detail tones included). Tones of one material are named base / `_l` (lighter, top face) / `_d` (darker). A level may favour a subset but doesn't bring its own colours. | Everything looks related. |
| 5 | **Colour budget:** at most 32 colours per prop frame (characters up to 96, from PixelLab's rotation). | Many more colours mean noise crept in. |
| 6 | **One camera** ([perspective.spec.md](perspective.spec.md)): facades face the camera, tabletops and wall tops show their top face, floors are flat. | One camera for everything. |
| 7 | **Hand-drawn pilot, generated finish.** The look is sketched with `pixelart_workbench draw` (recipe committed in `props/_source/<category>/`) for the user's approval: size, silhouette, where the parts sit, palette. A sketch gets about 30–40% of the way. The finished asset is a PixelLab **generation prompted from the approved pilot**: a prompt naming every defining part and ending with `style_prompt`, the `art/palette.json` colours as its palette, a finished asset of the game as its style image, 2–3 variants ([pilot.spec.md](pilot.spec.md), Finishing). It is checked against these rules and the house style, and recorded with its job id. Until then the drawing is programmer art (`drawn`, art debt, [art-finish.spec.md](art-finish.spec.md)); polishing it by hand or with a detail pass doesn't finish it. One object per generation, never a composite ([asset-pipeline.md](asset-pipeline.md) rule 7). A text prompt alone can't hold a style; the palette and the style image do. | The sketch fixes size and layout for free; the generation gives the fidelity a hand drawing doesn't reach. A detail pass on a drawing keeps its flatness and smears its parts. |

### Floors

- **No outline.** Floors are the one exception to rule 3. The test knows a floor by its group's name: only a group whose name (the part after the category, as in `ground/floor_tiles`) starts with `floor` skips the outline check. Name every floor sheet that way, and nothing else.
- Flat colour with **joint lines** (slab or tile joints in a darker tone of the same colour), in the house style's tones. No texture noise. Sparse wear is allowed (a chipped corner, a short crack every few tiles), drawn as lines in the joint tone.
- A second floor tone only when it **means** something the player can read: a path, a gutter, a road, a threshold. Never just to break up a big area; props and light do that.

### Indoor spaces (cutaway)

The camera looks down through the ceiling, so covered levels use the cutaway convention:

- No ceiling over the walkable area and no sky anywhere.
- The ceiling shows as **structure at the edges** (beams, trusses, the edge of the glass) drawn above the wall sprites.
- Things hanging from the ceiling (lamps, fans, signs) hang on short cables just below it, never down at the level of people.
- The walkable area stops at walls and fronts, with collision there.

Outdoor levels: a building shows its roof.

### Characters

The same rules, applied as in [style.spec.md](../characters/style/style.spec.md): the house style's character rules ([house-style.md](house-style.md), Characters), palette colours, 1 px ink outline, a hand-drawn front view, then PixelLab rotates and animates it with `character_prompt` in every prompt. Every character and loose prop stands on a `GroundShadow`.

## How a new asset gets made

1. Read this spec, the game's [house-style.md](house-style.md) and the level's setting brief. Search for an existing asset first ([asset-pipeline.md](asset-pipeline.md) rule 6).
2. Sketch it by hand in the house style with palette colours at in-game size ([pilot.spec.md](pilot.spec.md) step 1); record it with `fetch_pixellab ... -Stage pilot -Style <house style> -Recipe <recipe>`.
3. Mock it up next to the characters (`./tools/mockup <name>`), get the user's approval, then `-Promote` it (stage `drawn`: approved, still programmer art, listed in the level spec's `art_debt`).
4. Finish it with a PixelLab generation prompted from the approved pilot, the prompt ending with `style_prompt` (rule 7; the steps are in [pilot.spec.md](pilot.spec.md), Finishing): name every defining part, pass the palette and a finished asset as the style image, make 2–3 variants, let the user pick, place the pick on the pilot's canvas on the same ground row and record it with `fetch_pixellab -Finish <cat/name> -Frame N -SourceJob <job id> -Url <png>` (the recipe stays as the pilot). Detail drawn by hand or a detail pass on the drawing doesn't make it final; only the user can accept a drawing as final art (`-Finish ... -Accept "<reason>"`). See [art-finish.spec.md](art-finish.spec.md).
5. Generate whatever else hand drawing can't do (rotations, animations, many variants).
6. Run `./tests/run_tests art_style`.

### Definitions

- House style: The game's look: the style id in `art/palette.json` (`"style"`), which every prop entry records in its `style` field, with its prompts (`"style_prompt"`, `"character_prompt"`) and its rules in `docs/house-style.md`. Game-owned; chosen at setup from the presets in `.claude/skills/setup-project/styles.md`.
- Style prompt: `"style_prompt"` in `art/palette.json`, the words every PixelLab prop, tile and finishing prompt ends with. `"character_prompt"` is its counterpart for characters.
- House-style prop: A `props/pixellab.json` group whose entries all have the house style.
- Ink: The outline colour, `ink` in the palette.
- Detail pass: A PixelLab edit (`edit_image_pro_flash`) that adds or fixes detail on an existing image without changing its shapes. It fixes generated images; it is not how a drawing is finished (rule 7).
- Floor sheet: A group whose name (the part after the category) starts with `floor`. The only kind of sheet the outline check skips.

## In Scope

- The rules every house style shares, the master palette, the `style`, `style_prompt` and `character_prompt` fields of `art/palette.json`, and the `style` field of props.

## Out of Scope

- The look itself (the game's `docs/house-style.md`), the camera angle (perspective.spec.md), the generation workflow (pilot.spec.md), character mechanics (style.spec.md), and each level's setting (the level specs).

### Functional Requirements

| ID   | Requirement |
|------|-------------|
| FR-1 | `art/palette.json` names the house style and has named `#rrggbb` colours, including `ink` |
| FR-2 | Each `props/pixellab.json` entry has the house style as its `style` |
| FR-3 | Each house-style prop sheet uses only palette colours |
| FR-4 | Each frame of a house-style prop sheet has at most 32 colours |
| FR-5 | Each house-style prop sheet that isn't a floor sheet (its group name starts with `floor`) has an ink outline |
| FR-6 | Each house-style prop entry has a hand-drawn recipe under `props/_source/` |
| FR-7 | `art/palette.json` has a non-empty `style_prompt` and `character_prompt`: the game's style words for PixelLab prompts |
| FR-8 | Every `Sprite2D` in a scene (`.tscn`) that shows a catalog sheet cuts it as the catalog does (`hframes` = the sheet's `frames`, `vframes` 1) and shows a frame it has. A sheet that gains frames changes every frame's width, so each scene that uses it is generated again (`./tools/gen <level>`); until then it shows slices of the wrong frames |

### QA Test Cases

| Test ID | Requirement | Scenario | Expected Outcome |
|---------|-------------|----------|------------------|
| TC-AS1P | FR-1 | Read `art/palette.json` | It has a `style`, colours that are each a `#rrggbb` string, and one named `ink` |
| TC-AS2S | FR-2 | Read every entry of `props/pixellab.json` | Each `style` is the house style |
| TC-AS3C | FR-3 | Read every opaque pixel of each house-style sheet | Every colour is in the palette |
| TC-AS4N | FR-4 | Count the colours of each frame of each house-style sheet | Each frame has 32 colours or fewer |
| TC-AS5O | FR-5 | Read each non-floor house-style sheet | It has ink pixels |
| TC-AS6R | FR-6 | Read each house-style entry | Its `recipe` starts with `props/_source/` and exists |
| TC-AS7T | FR-7 | Read `art/palette.json` | `style_prompt` and `character_prompt` are strings that aren't blank |
| TC-AS8F | FR-8 | Read every `Sprite2D` of every scene whose texture is a catalog sheet (from the scene's text, region sprites left out) | Its `hframes` is the sheet's `frames`, `vframes` 1, `frame` below `frames` |
| TC-AS9P | FR-8 | Parse scene text with a sheet sprite, a region sprite and a plain sprite | The sheet and plain sprites are read with their texture, cut and frame (`hframes` 1 when unset); the region sprite is left out |
