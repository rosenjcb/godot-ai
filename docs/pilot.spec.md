---
type: Spec
title: "Spec: Pilot first (draw free, generate when approved)"
description: New art starts as free hand drawings shown in an in-game mock-up; PixelLab generations are spent only after the user approves the look
sources: [../tools/fetch_pixellab.ps1, ../tools/mockup.ps1, ../tools/mockup/mockup.gd, ../tools/mockup/mockup_builder.gd, ../props/pixellab.json]
tests: [../tests/test_pilot.gd]
tags: [art, pipeline, pixellab, workflow]
timestamp: 2026-12-09T00:00:00Z
---

# Pilot first (draw free, generate when approved)

Generations cost money and are slow to redo; hand drawings with `pixelart_workbench draw` are free and exact. So every new look (a level's architecture, a new prop family, a new character) starts as a **pilot**: hand-drawn shapes, placed at scale 1 in an in-game **mock-up** next to the real characters. The user reviews the picture, we iterate for free, and only an approved pilot moves on to paid generations or into a level.

```mermaid
flowchart TD
    D["1. Draw<br/>pixelart_workbench draw<br/>recipe in props/_source/"] --> R["2. Record<br/>fetch_pixellab.ps1 -Stage pilot"]
    R --> M["3. Mock up<br/>mockups/name.json<br/>./tools/mockup.ps1 name"]
    M --> V{"4. User review"}
    V -- "feedback (free)" --> D
    V -- approved --> P["5. Promote<br/>fetch_pixellab.ps1 -Promote"]
    P --> G["6. Generate (paid)<br/>only what drawing can't do:<br/>rotations, animations, detail"]
    G --> B["7. Build<br/>tools/gen_level.ps1"]
```

## The workflow

| Step | What | Cost | Tool |
|---|---|---|---|
| 1. Draw | Hand-draw each piece at its in-game size with `pixelart_workbench draw` (the house style, see [art-style.spec.md](art-style.spec.md); the fine detail can come later in a detail pass). Save the PNG and its `recipe.json` in `props/_source/<category>/`. Recipe scripts share their helpers (rects, lines, pixel grids, walls, a sign font) from `props/_source/recipe_kit.py`. Draw one object per recipe, never a whole scene ([asset-pipeline.md](asset-pipeline.md) rule 7); several objects can be rendered on one sheet and cut apart. For recipes made only of rects and grids, `recipe_kit.render()` draws the frames locally, pixel-identical to the workbench | free | workbench |
| 2. Record | `fetch_pixellab.ps1 -Key <cat/name> -Id file-<cat>-<name> -Kind file -Url <png> -NoTrim -Stage pilot -Style <house style> -Recipe <recipe>` | free | fetch_pixellab |
| 3. Mock up | Write `mockups/<name>.json` (floor, sprites, lines, characters, images) and run `./tools/mockup.ps1 <name>`. It renders `mockups/<name>.png` through the game camera | free | mockup |
| 4. Review | Send the PNG to the user. Apply feedback to the recipes or the layout and re-render, as often as needed | free | |
| 5. Promote | On approval: `fetch_pixellab.ps1 -Promote <cat/name>`. The drawing is now final art; static props usually stay exactly as drawn | free | fetch_pixellab |
| 6. Generate | Only now spend generations where hand drawing can't do the job: rotating and animating characters ([style.spec.md](../characters/style/style.spec.md)), detail passes, or many variants from an approved reference. The 25+ batch rule still applies | paid | PixelLab |
| 7. Build | Place promoted art in a level (`tools/gen_<level>.ps1`) | free | |

A mock-up is a throwaway composition: it never becomes the level. The level is built from promoted sheets with its real layout, collision and spawns.

## Motion pilots (new moves before their animations)

A new move (a jump, a dodge, a throw) is also piloted before it costs generations. The mechanic is written for real; only its animation is faked in code:

1. **Code the move against animation names that don't exist yet** (`jump_<dir>`, `fall_<dir>`) through `AnimDir.resolve`, so the real animation takes over with no code change once it is fetched.
2. **Fake it from what exists**: hold or replay an existing animation (the idle frame), and move the sprite node, never the art: lift by height, stretch/squash `scale` around the feet, spin `rotation` around the body's middle, tint `modulate`, lunge `position`. Keep the shadow on the ground. Mark the fake with a `motion pilot` comment so it is easy to find.
3. **Test both paths**: a test with the animation missing (the fake runs) and one with a stub animation added (the real one plays).
4. **Play it, then decide the art.** The user plays the feel (speeds, timings). When the user wants the real pose, write the animation's brief (pose, frames, directions, generation count) and get the go-ahead; then generate it with the animation pipeline (after the base pose). Remove the fake only for what the real animation covers.

A motion pilot fakes timing, not a pose: no amount of squash makes legs tuck. When the user's note is about the pose ("curl his legs", "a kick"), the next step is art.

### Definitions

- Pilot: A prop group whose manifest entries have `"stage": "pilot"`: a free hand drawing awaiting the user's approval.
- Final: An entry with `"stage": "final"`, or with no `stage`.
- Mock-up: A JSON layout in `mockups/` that `MockupBuilder` turns into a scene, and the PNG rendered from it.
- Level scene: `main.tscn` or any `.tscn` under `levels/`.

## In Scope

- The `stage` and `recipe` fields of `props/pixellab.json`, and `fetch_pixellab.ps1 -Stage/-Recipe/-Promote`.
- The mock-up layout format, `MockupBuilder`, and `tools/mockup.ps1`.

## Out of Scope

- The art style itself ([art-style.spec.md](art-style.spec.md)) and the camera ([perspective.spec.md](perspective.spec.md)).
- Characters: their front view is already a hand drawing ([style.spec.md](../characters/style/style.spec.md)); their mock-up uses the real character scene, or its front drawing as an `images` entry.

### Functional Requirements

| ID   | Requirement |
|------|-------------|
| FR-1 | Each `props/pixellab.json` entry has no `stage`, or `stage` `pilot` or `final` |
| FR-2 | A pilot entry is free art (`kind` `file` or `url`) with a `recipe` file that exists under `props/_source/` |
| FR-3 | No level scene uses a sheet of a pilot group: pilots appear only in mock-ups until promoted |
| FR-4 | Each `mockups/*.json` layout uses only sheets in `props/catalog.json`, character scenes that exist, and image files that exist |
| FR-5 | `MockupBuilder.build` places every sprite at scale 1 in a y-sorted `World`, with a `Camera` at the game zoom (0.8) unless the layout sets one |
| FR-6 | `MockupBuilder.build` disables every camera inside the character scenes, so the mock-up camera is the only one |

### QA Test Cases

| Test ID | Requirement | Scenario | Expected Outcome |
|---------|-------------|----------|------------------|
| TC-PI1S | FR-1 | Read every entry of `props/pixellab.json` | Each `stage` is absent, `pilot` or `final` |
| TC-PI2R | FR-2 | Read every pilot entry | Its kind is `file` or `url`, and its `recipe` path starts with `props/_source/` and exists |
| TC-PI3L | FR-3 | Read `main.tscn` and every `.tscn` under `levels/`, subfolders included | No ext_resource path is the sheet of a pilot group |
| TC-PI4M | FR-4 | Parse every `mockups/*.json` | Each sprite and floor sheet is in the catalog, and each character scene and image file exists |
| TC-PI5B | FR-5 | Build a layout with one sprite, one floor tile and no camera (a stand-in catalog) | The sprite and tile have scale 1, `World` is y-sorted, and `Camera` has zoom 0.8 |
| TC-PI6C | FR-6 | Build a layout with a character scene that has its own `Camera2D` (`tests/fixtures/camera_body.tscn`) | It has the character, and the only enabled Camera2D is `Camera` |
