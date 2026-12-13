---
type: Spec
title: "Spec: Pilot first (sketch free, generate the finish when approved)"
description: New art starts as free hand-drawn sketches shown in an in-game mock-up; once the user approves the look, the finished asset is a PixelLab generation prompted from the sketch
sources: [../tools/py/fetch_pixellab.py, ../tools/py/mockup.py, ../tools/mockup_scene/mockup.gd, ../tools/mockup_scene/mockup_builder.gd, ../props/pixellab.json]
tests: [../tests/test_pilot.gd]
tags: [art, pipeline, pixellab, workflow]
timestamp: 2026-12-10T00:00:00Z
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `pilot.game.spec.md` next to it: read that too if it exists; it wins where the two disagree.

# Pilot first (sketch free, generate the finish when approved)

Generations cost money and are slow to redo; hand drawings with `pixelart_workbench draw` are free and exact. So every new look (a level's architecture, a new prop family, a new character) starts as a **pilot**: hand-drawn shapes, placed at scale 1 in an in-game **mock-up** next to the real characters. The user reviews the picture, we iterate for free, and only an approved pilot moves on to paid generations or into a level. The pilot settles the look; it is not the finished art. The finish is a PixelLab generation prompted from it ([Finishing](#finishing-generate-from-the-pilot)).

```mermaid
flowchart TD
    D["1. Draw<br/>pixelart_workbench draw<br/>recipe in props/_source/"] --> R["2. Record<br/>fetch_pixellab -Stage pilot"]
    R --> M["3. Mock up<br/>mockups/name.json<br/>./tools/mockup name"]
    M --> V{"4. User review"}
    V -- "feedback (free)" --> D
    V -- approved --> P["5. Promote<br/>fetch_pixellab -Promote<br/>stage drawn = art debt"]
    P --> B["6. Build<br/>tools/gen_level<br/>art_debt in the spec"]
    P --> G["7. Finish (paid)<br/>generate from the pilot<br/>2-3 seeds, palette, style image<br/>fetch_pixellab -Finish -SourceJob"]
    G --> F["final<br/>debt paid"]
```

## The workflow

| Step | What | Cost | Tool |
|---|---|---|---|
| 1. Draw | Sketch each piece at its in-game size with `pixelart_workbench draw`: the size, silhouette, layout of the parts and palette colours ([art-style.spec.md](art-style.spec.md)). Keep it quick: a pilot gets about 30–40% of the way, and the finish is generated (step 7), so time spent polishing it is wasted. Save the PNG and its `recipe.json` in `props/_source/<category>/`. Recipe scripts share their helpers (rects, lines, pixel grids, walls, a sign font) from `props/_source/recipe_kit.py`. Draw one object per recipe, never a whole scene ([asset-pipeline.md](asset-pipeline.md) rule 7); several objects can be rendered on one sheet and cut apart. For recipes made only of rects and grids, `recipe_kit.render()` draws the frames locally, pixel-identical to the workbench | free | workbench |
| 2. Record | `fetch_pixellab -Key <cat/name> -Id file-<cat>-<name> -Kind file -Url <png> -NoTrim -Stage pilot -Style <house style> -Recipe <recipe>` | free | fetch_pixellab |
| 3. Mock up | Write `mockups/<name>.json` (floor, sprites, lines, characters, images) and run `./tools/mockup <name>`. It renders `mockups/<name>.png` through the game camera | free | mockup |
| 4. Review | Send the PNG to the user. Apply feedback to the recipes or the layout and re-render, as often as needed | free | |
| 5. Promote | On approval: `fetch_pixellab -Promote <cat/name>`. The entries become `drawn`: the look is approved, but it is still **programmer art**, and every spec that uses it lists it under `art_debt` ([art-finish.spec.md](art-finish.spec.md)). Approving the look is not finishing the art | free | fetch_pixellab |
| 6. Build | Place promoted art in a level (`tools/gen_<level>.py`); the level's spec gets `art_debt: [props:<cat/name>, ...]` (the pre-commit hook says what to add). `./tools/art_debt` prices what is left | free | |
| 7. Finish | Generate the finished asset from the approved pilot, as [Finishing](#finishing-generate-from-the-pilot) below says (a prompt naming every part, the palette, a finished asset as the style image, 2–3 seeds, the user picks), and record it with `fetch_pixellab -Finish <cat/name> -Frame N -SourceJob <job id> -Url <png>`. Characters are rotated and animated from their drawing ([style.spec.md](../characters/style/style.spec.md)). A drawing the user decides to keep as it is gets `-Accept "<reason>"`. Quote the cost from `./tools/art_debt`, get the go-ahead (the 25+ batch rule applies), and don't leave the debt for "later" with no owner: it stays on the report until it is paid | paid | PixelLab |

A mock-up is a throwaway composition: it never becomes the level. The level is built from promoted sheets with its real layout, collision and spawns. Mock-ups and the contact sheet tag drawn frames with an orange **D** and pilots with a magenta **P**, so programmer art is visible at a glance.

## Finishing: generate from the pilot

A pilot gets the look about **30–40% of the way**: the size, the silhouette, where the parts sit, the palette. That is all it is for. It is a sketch the user approves, not the art: don't polish it, and don't try to finish it with a detail pass (an edit of the drawing keeps its flatness and tends to smear the defining parts, such as latches, seams and lettering, into blobs). The finished asset is a **PixelLab generation prompted from the approved pilot**, and the work goes into that prompt:

1. **Write the prompt part by part**, from the approved pilot and the brainstorm's observations: what the object is; the camera ("low top-down 3/4 view, front facing the viewer straight on", [perspective.spec.md](perspective.spec.md)); its shape and proportions ("wide and low rectangular box"); **every defining part and where it sits** ("a fold-flat handle on the lid, an aluminium strip along the seam, two butterfly latches near the left and right ends, ball corners"); materials and colours; then end it with the game's `style_prompt` from `art/palette.json`, word for word ([art-style.spec.md](art-style.spec.md)). Never type style words of your own or from another game: the house style is the game's.
2. **Pin the style.** `create_image_pro_flash` at the pilot's canvas size (sides in multiples of 4), with `palette` = the hex colours of `art/palette.json` the pilot uses, and `style_image` = a **finished** asset of the game that fits inside the canvas (a prop already `final`, or a character's south rotation). Never the pilot itself as the style image: it lends its flatness. The first finished assets become the anchors for the rest.
3. **Make 2–3 variants** (seeds 1, 2, 3) in one batch. Price: by the longest side, 5 generations up to 96 px, 6 up to 208, 9 up to 256, per variant (`get_pro_flash_capabilities`, free). Ask the user before 25+.
4. **Pick with the user.** Show the variants side by side with the pilot. Prefer the one that faces the camera straight on, keeps the pilot's silhouette and follows the house style ([house-style.md](house-style.md)). If none is right, sharpen the prompt (name what is missing or wrong) and generate again; don't fix it by hand or with a detail pass.
5. **Put it in.** Place the pick on the pilot's canvas so its bottom sits on the same ground row, save it as `props/_source/<category>/<name>.gen.png`, record it with `./tools/fetch_pixellab -Finish <cat/name> -Frame N -SourceJob <job id> -Url <png>` (same key and frame index, so every scene gets it), set the entry's `prompt` to the generation prompt, re-run the level generators that place it (collision is measured from the new art), and check it in a game screenshot.

A detail pass (`edit_image_pro_flash`) is for fixing or adding one part of a generated image, or when the user asks for one. It is not the way to finish a drawing.

## Motion pilots (new moves before their animations)

A new move (a jump, a dodge, a throw) is also piloted before it costs generations. The mechanic is written for real; only its animation is faked in code:

1. **Code the move against animation names that don't exist yet** (`jump_<dir>`, `fall_<dir>`) through `AnimDir.resolve`, so the real animation takes over with no code change once it is fetched.
2. **Fake it from what exists**: hold or replay an existing animation (the idle frame), and move the sprite node, never the art: lift by height, stretch/squash `scale` around the feet, spin `rotation` around the body's middle, tint `modulate`, lunge `position`. Keep the shadow on the ground. Tag the line that fakes it with `# @motion_pilot <anim>` (e.g. `# @motion_pilot jump`) and list `motion:<anim>` in its spec's `art_debt`: a faked animation is art debt like a drawn prop ([art-finish.spec.md](art-finish.spec.md)), and `./tools/art_debt` lists every tag.
3. **Test both paths**: a test with the animation missing (the fake runs) and one with a stub animation added (the real one plays).
4. **Play it, then decide the art.** The user plays the feel (speeds, timings). When the user wants the real pose, write the animation's brief (pose, frames, directions, generation count) and get the go-ahead; then generate it with the animation pipeline (after the base pose). Remove the fake only for what the real animation covers, and with it the tag and the `motion:` entry.

A motion pilot fakes timing, not a pose: no amount of squash makes legs tuck. When the user's note is about the pose ("curl his legs", "a kick"), the next step is art.

### Definitions

- Pilot: A prop group whose manifest entries have `"stage": "pilot"`: a free hand drawing awaiting the user's approval.
- Drawn: An entry with `"stage": "drawn"`: an approved drawing, still programmer art (art debt).
- Final: A PixelLab object, or an entry with `"stage": "final"` and the proof of what finished it ([art-finish.spec.md](art-finish.spec.md)).
- Mock-up: A JSON layout in `mockups/` that `MockupBuilder` turns into a scene, and the PNG rendered from it.
- Level scene: `main.tscn` or any `.tscn` under `levels/`.

## In Scope

- The `stage` and `recipe` fields of `props/pixellab.json`, and `fetch_pixellab -Stage/-Recipe/-Promote` (what finishes art after promotion: [art-finish.spec.md](art-finish.spec.md)).
- The mock-up layout format, `MockupBuilder`, and `tools/mockup`.

## Out of Scope

- The art style itself ([art-style.spec.md](art-style.spec.md)) and the camera ([perspective.spec.md](perspective.spec.md)).
- Characters: their front view is already a hand drawing ([style.spec.md](../characters/style/style.spec.md)); their mock-up uses the real character scene, or its front drawing as an `images` entry.

### Functional Requirements

| ID   | Requirement |
|------|-------------|
| FR-1 | Each `props/pixellab.json` entry has no `stage`, or `stage` `pilot`, `drawn` or `final` |
| FR-2 | A pilot entry is free art (`kind` `file` or `url`) with a `recipe` file that exists under `props/_source/` |
| FR-3 | No level scene uses a sheet of a pilot group: pilots appear only in mock-ups until promoted |
| FR-4 | Each `mockups/*.json` layout uses only sheets in `props/catalog.json`, character scenes that exist, and image files that exist |
| FR-5 | `MockupBuilder.build` places every sprite at scale 1 in a y-sorted `World`, with a `Camera` at the game zoom (0.8) unless the layout sets one |
| FR-6 | `MockupBuilder.build` disables every camera inside the character scenes, so the mock-up camera is the only one |

### QA Test Cases

| Test ID | Requirement | Scenario | Expected Outcome |
|---------|-------------|----------|------------------|
| TC-PI1S | FR-1 | Read every entry of `props/pixellab.json` | Each `stage` is absent, `pilot`, `drawn` or `final` |
| TC-PI2R | FR-2 | Read every pilot entry | Its kind is `file` or `url`, and its `recipe` path starts with `props/_source/` and exists |
| TC-PI3L | FR-3 | Read `main.tscn` and every `.tscn` under `levels/`, subfolders included | No ext_resource path is the sheet of a pilot group |
| TC-PI4M | FR-4 | Parse every `mockups/*.json` | Each sprite and floor sheet is in the catalog, and each character scene and image file exists |
| TC-PI5B | FR-5 | Build a layout with one sprite, one floor tile and no camera (a stand-in catalog) | The sprite and tile have scale 1, `World` is y-sorted, and `Camera` has zoom 0.8 |
| TC-PI6C | FR-6 | Build a layout with a character scene that has its own `Camera2D` (`tests/fixtures/camera_body.tscn`) | It has the character, and the only enabled Camera2D is `Camera` |
