---
type: Spec
title: "Spec: Art style (house style)"
description: The one art style every asset follows (characters, props, architecture, floors) so that every level looks like the same game
sources: [../art/palette.json, ../props/pixellab.json, ../tools/fetch_pixellab]
tests: [../tests/test_art_style.gd]
tags: [art, style, palette, pixellab]
timestamp: 2026-12-09T00:00:00Z
---

# Art style (house style)

> **Template default.** This is the style the template ships with: **blocky shapes with detailed surfaces** (id `blocky` in `art/palette.json`). It is a good default for AI-assisted pixel art because PixelLab keeps hand-drawn rectangles faithfully when it rotates, animates or details them. During project setup the user may keep it, tune it (palette, colour budget, outline) or replace it; then rewrite this spec, change `"style"` in `art/palette.json`, and keep the tests in step.

Every asset (people, animals, furniture, food, buildings, floors) is built from the same blocks with the same outline. **Blocky shapes, detailed surfaces:** the silhouette and the big forms are simple blocks, and the surfaces carry small, deliberate detail drawn with simple lines (the crow's feet on an old face, the grain and nails of a crate, the stitching on a sack, the rivets on a truss). Simple shapes don't mean empty shapes. Nothing should look like it came from another game. Each level's spec owns its setting; this spec owns how anything in any level is drawn.

Read it before drawing or generating any art. Its companions:
- [perspective.spec.md](perspective.spec.md): the camera angle.
- [pilot.spec.md](pilot.spec.md): how new art is made (draw free, mock up, approve, then generate).
- [characters/style/style.spec.md](../characters/style/style.spec.md): how characters are drawn, rotated and animated.

## The rules

| # | Rule | Why |
|---|---|---|
| 1 | **One pixel density.** Draw every sprite at its in-game size and place it at **scale 1** (1 art pixel = 1 world pixel). Size comes from the canvas, never from `Sprite2D.scale`; the camera zoom is the only global scale. | Mixed pixel sizes read as different games pasted together. |
| 2 | **Blocky shapes.** Build the silhouette and big forms from rectangles with few polygons. Round things (fruit, plates, wheels, curved panels) become chunky squares, octagons or steps. | One recognisable look, and shapes PixelLab preserves. |
| 3 | **Detail with simple lines.** Inside the blocks, add the small things that make an object specific: wrinkles, eyebrows, seams, stitching, wood grain, nails, rivets, hinges, labels, cracks, chips, folds, a price tag. Draw them as short 1 px lines, dots and tiny rectangles (2-4 px), in a darker or lighter tone of the surface they sit on (ink only for deep features: a crack, a hole, an eye). Every mark depicts something; there is no random texture. | Fidelity without losing the blocky look: the eye reads the object first, then rewards a closer look. |
| 4 | **Flat tones, one outline.** Each shape gets a 1 px ink outline (`ink` in the palette). A material has up to three flat tones: the base, a lighter **top face** (about 20% toward white) and one darker side or shadow tone. No dithering, gradients, anti-aliasing or noise. | Keeps every object readable and in the same visual language. |
| 5 | **One master palette:** [art/palette.json](../art/palette.json). Use its colours and names in recipes. Add a colour only deliberately, with a name (detail tones included). A level may favour a subset but doesn't bring its own colours. | Everything looks related. |
| 6 | **Colour budget:** at most 32 colours per prop frame (characters up to 96, from PixelLab's rotation). | Detail reuses the material tones; many more colours mean noise crept in. |
| 7 | **One camera** ([perspective.spec.md](perspective.spec.md)): facades face the camera, tabletops and wall tops show their top face, floors are flat. | One camera for everything. |
| 8 | **Hand-drawn pilot, generated finish.** The look is sketched with `pixelart_workbench draw` (recipe committed in `props/_source/<category>/`) for the user's approval: size, silhouette, where the parts sit, palette. A sketch gets about 30–40% of the way. The finished asset is a PixelLab **generation prompted from the approved pilot**: a prompt naming every defining part, the `art/palette.json` colours as its palette, a finished asset of the game as its style image, 2–3 variants ([pilot.spec.md](pilot.spec.md), Finishing). It is checked against these rules and recorded with its job id. Until then the drawing is programmer art (`drawn`, art debt, [art-finish.spec.md](art-finish.spec.md)); polishing it by hand or with a detail pass doesn't finish it. One object per generation, never a composite ([asset-pipeline.md](asset-pipeline.md) rule 7). A text prompt alone can't hold this style; the palette and the style image do. | The sketch fixes size and layout for free; the generation gives the fidelity a hand drawing doesn't reach. A detail pass on a drawing keeps its flatness and smears its parts. |

#### How much detail

- About one detail feature per 8-16 px of surface; big flat areas (a wall, a floor) stay mostly calm.
- Details never change the silhouette or cross the outline, and never use a new colour family.
- At game zoom a detail must still read as a thing (a nail, a seam), not as speckle. If it reads as noise, remove it.
- Floors get the least detail; the things players look at (goods, faces, signs) get the most.

### Floors

- Flat colour with **block lines** (slab or tile joints in a darker tone of the same colour). No outline, no texture noise. Sparse wear is allowed (a chipped corner, a short crack every few tiles), drawn as lines in the joint tone.
- A second floor tone only when it **means** something the player can read: a path, a gutter, a road, a threshold. Never just to break up a big area; props and light do that.

### Indoor spaces (cutaway)

The camera looks down through the ceiling, so covered levels use the cutaway convention:

- No ceiling over the walkable area and no sky anywhere.
- The ceiling shows as **structure at the edges** (beams, trusses, the edge of the glass) drawn above the wall sprites.
- Things hanging from the ceiling (lamps, fans, signs) hang on short cables just below it, never down at the level of people.
- The walkable area stops at walls and fronts, with collision there.

Outdoor levels: a building shows its roof.

### Characters

The same rules, applied as in [style.spec.md](../characters/style/style.spec.md): square heads, flat tones, 1 px ink outline, face and clothing detail in simple lines, hand-drawn front view, then PixelLab rotates and animates. Every character and loose prop stands on a `GroundShadow`.

## How a new asset gets made

1. Read this spec and the level's setting brief. Search for an existing asset first ([asset-pipeline.md](asset-pipeline.md) rule 6).
2. Draw the blocks by hand with palette colours at in-game size ([pilot.spec.md](pilot.spec.md) step 1); record it with `fetch_pixellab ... -Stage pilot -Style blocky -Recipe <recipe>`.
3. Mock it up next to the characters (`./tools/mockup <name>`), get the user's approval, then `-Promote` it (stage `drawn`: approved, still programmer art, listed in the level spec's `art_debt`).
4. Finish it with a PixelLab generation prompted from the approved pilot (rule 8; the steps are in [pilot.spec.md](pilot.spec.md), Finishing): name every defining part, pass the palette and a finished asset as the style image, make 2–3 variants, let the user pick, place the pick on the pilot's canvas on the same ground row and record it with `fetch_pixellab -Finish <cat/name> -Frame N -SourceJob <job id> -Url <png>` (the recipe stays as the pilot). Detail drawn by hand or a detail pass on the drawing doesn't make it final; only the user can accept a drawing as final art (`-Finish ... -Accept "<reason>"`). See [art-finish.spec.md](art-finish.spec.md).
5. Generate whatever else hand drawing can't do (rotations, animations, many variants).
6. Run `./tests/run_tests art_style`.

### Definitions

- House style: The style id in `art/palette.json` (`"style"`). Every prop entry records it in its `style` field.
- House-style prop: A `props/pixellab.json` group whose entries all have the house style.
- Ink: The outline colour, `ink` in the palette.
- Detail pass: A PixelLab edit (`edit_image_pro_flash`) that adds or fixes detail on an existing image without changing its shapes. It fixes generated images; it is not how a drawing is finished (rule 8).
- Floor sheet: A group whose name starts with `floor`.

## In Scope

- The style rules for every asset, the master palette, and the `style` field of props.

## Out of Scope

- The camera angle (perspective.spec.md), the generation workflow (pilot.spec.md), character mechanics (style.spec.md), and each level's setting (the level specs).

### Functional Requirements

| ID   | Requirement |
|------|-------------|
| FR-1 | `art/palette.json` names the house style and has named `#rrggbb` colours, including `ink` |
| FR-2 | Each `props/pixellab.json` entry has the house style as its `style` |
| FR-3 | Each house-style prop sheet uses only palette colours |
| FR-4 | Each frame of a house-style prop sheet has at most 32 colours |
| FR-5 | Each house-style prop sheet that isn't a floor sheet has an ink outline |
| FR-6 | Each house-style prop entry has a hand-drawn recipe under `props/_source/` |

### QA Test Cases

| Test ID | Requirement | Scenario | Expected Outcome |
|---------|-------------|----------|------------------|
| TC-AS1P | FR-1 | Read `art/palette.json` | It has a `style`, colours that are each a `#rrggbb` string, and one named `ink` |
| TC-AS2S | FR-2 | Read every entry of `props/pixellab.json` | Each `style` is the house style |
| TC-AS3C | FR-3 | Read every opaque pixel of each house-style sheet | Every colour is in the palette |
| TC-AS4N | FR-4 | Count the colours of each frame of each house-style sheet | Each frame has 32 colours or fewer |
| TC-AS5O | FR-5 | Read each non-floor house-style sheet | It has ink pixels |
| TC-AS6R | FR-6 | Read each house-style entry | Its `recipe` starts with `props/_source/` and exists |
