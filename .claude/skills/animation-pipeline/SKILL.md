---
name: animation-pipeline
description: Create characters and animations with the PixelLab MCP server, record them in anims/pixellab.json and pull them into Godot as SpriteFrames (tools/fetch_character.ps1), and wire them to a character scene. Use when the user asks for a new character or enemy, new or fixed animations (walk, run, attacks, hits, missing directions), sprite anchoring, or mentions sprite_frames.tres / metadata.json / anims/.
---

# Animation pipeline (Godot 4, Windows, PixelLab)

Overview of all assets, with prompts that worked and costs: `docs/asset-pipeline.md`. Characters in Godot: `docs/animation-pipeline.md`. Run the PowerShell 7 tools with the **PowerShell tool** from the project root. Don't reach for ffmpeg, ImageMagick or Python: the tools don't need them, and on Windows `python` is often only the Microsoft Store stub, which hangs on stdin.

**Style:** every character follows [docs/art-style.spec.md](../../../docs/art-style.spec.md) and [characters/style/style.spec.md](../../../characters/style/style.spec.md): a hand-drawn front view (palette colours from `art/palette.json` where they fit), then PixelLab rotates and animates it. New looks start as a pilot ([docs/pilot.spec.md](../../../docs/pilot.spec.md)): show the hand-drawn front view next to the existing cast before spending generations. New *moves* start as a **motion pilot** (same doc): code the mechanic against the future animation names via `AnimDir.resolve`, fake the motion on the sprite node (lift, squash, spin), let the user play it, and only generate the animation once the user asks for the real pose.

**Every character is a PixelLab id in `anims/pixellab.json`** (`{ id, used_by, offset_y, rename, style, view }`). `tools/fetch_character.ps1` is the only way in: it downloads the character ZIP, maps PixelLab's animation folders to the names the code plays (`rename`), and builds `anims/<folder>/sprite_frames.tres`. `import_character.ps1`, `build_spriteframes.ps1` and `measure_anchor.ps1` are internal steps.

## New or fixed animation

1. Check `get_balance`. Ask the user before batches of 25+ generations.
2. **Test 1 direction:** `animate_character(character_id, mode="pixminimax", frame_count=8, keep_first_frame=false, animation_name="<name>", directions=["south"], action_description=..., subject_description=<style suffix>)`.
   - pixminimax costs 1 generation per direction at any size. Template mode on large characters costs about 6 per direction and takes 30+ min.
   - **Name held props in both descriptions**, e.g. "...keeps holding the umbrella against his side in every frame". Otherwise they vanish from some frames.
   - End attacks on the rest pose. Add "No effects" unless you want smears.
3. Inspect it for free: `pixelart_workbench(argv=["inspect", "character:<id>:south:<group id>"])`. If it's bad, `delete_animation` and adjust the prompt.
4. Add the other 7 directions: the same call plus `animation_group_id=<group>`. Keep at most about 8 jobs running, and use `wait_for_jobs`. Mirror east to west for free (`mirror_animation`) when the move is symmetric.
5. Add `"<animation_name>": "<Short>"` to the character's `rename` in `anims/pixellab.json`. Short names: `Walk`, `Run`, `Attack`, `Fall`, …; Godot lowercases them to `walk_east` etc. To replace an existing animation, map the new folder onto the old name (`"walk8": "Walk"`).
6. `./tools/fetch_character.ps1 -Folder <folder>`, then build a contact sheet of every frame (snippet in `docs/asset-pipeline.md`) and look at it.
7. If it's a new action, wire it up in code through `AnimDir.resolve` (missing directions fall back on their own).

## Fix a detail (free)

A small fix (a unibrow, a stray pixel, a missing button) never needs a generation and never touches the local PNGs:

1. Find the pixels in `anims/<folder>/rotations/<dir>.png` (or the animation frame) by colour, per direction.
2. `pixelart_workbench(argv=["edit", "character:<id>:<dir>", "--changes", "[{\"operation\": \"patch_pixels\", \"layer\": \"image\", \"frames\": [1], \"reason\": ..., \"pixels\": [[x, y, \"#current\", \"#new\"], ...]}]"])`. Look at the before/after it returns.
3. `save_to_asset(image=<result id>, target="character:<id>:<dir>")` (add `:<group id>` for an animation frame set). One call per direction; each reply prints its undo.
4. `./tools/fetch_character.ps1 -Folder <folder>`, and check `git status`: only the fixed frames change.
5. Put the same fix in the front drawing's recipe (`characters/style/<Name>.recipe.json`) so a later rotation keeps it. Animations made before the fix keep the old look: fix their frames the same way.

Rule 8 in `docs/asset-pipeline.md`.

## New character

**Follow `characters/style/style.spec.md`**: draw the front view by hand (`pixelart_workbench draw`, copy a recipe from `characters/style/` if there is one), rotate it with v3 + `reference_image_url`, and put the style suffix in every `subject_description`. Text prompts alone can't make the style.

1. `list_characters(search=...)` first. It may already exist.
2. `create_character(...)` (`view` = the project view from `art/palette.json`, the cast's size; a boss is 256x256), `wait_for_jobs`, then check the `get_character` preview.
3. **Stop for the base-pose review.** Join the 8 rotations into one sheet (`pixelart_workbench join character:<id>:south character:<id>:south-east ... --as sheet --columns 8`), save it and send it to the user (SendUserFile if available), and wait for their approval before generating any animation. Animations inherit every flaw of the pose and cost far more than it (8+ generations each). If it's wrong, fix the front drawing (free) and rotate again. **Skip this step only if the user said to** ("skip the review", "just make it all"), for this character or for good.
4. `./tools/fetch_character.ps1 -Id <id> -Folder <Name> -UsedBy <scene> [-Rename @{...}]`. Set `"style"` and `"view"` on the new manifest entry.
5. Build the scene: a `CharacterBody2D` with a `GroundShadow` as its first child, an `AnimatedSprite2D` at scale 1 using the `sprite_frames.tres`, and a `CollisionShape2D`. Set the sprite's `offset` to the printed value, and `offset_y` in the manifest to match.
6. Collision: add `"anims/<folder>": { "mode": "footprint", "depth": 20 }` to `props/collision.json` and run `./tools/fit_collision.ps1`. It sizes the scene's capsule from the rotations (never type radius/height), and `props/_preview/collision_sheet.png` shows the fit.
7. Give the scene a spec (`spec-md` skill) that lists `character:<id>` in `resource_ids`. The pre-commit hook refuses a character in no spec.

## Verify

```powershell
./tests/run_tests.ps1
```
All passing and no `ERROR` lines means it's good. The user still needs to look at it in the editor (F5).

## Rules

- **Reuse first** (rule 6 in `docs/asset-pipeline.md`). Check `anims/pixellab.json` and PixelLab `list_characters` before making a character. Characters of the same kind share one character, and animations are added to the existing character, not to a copy.
- Never hand-edit `sprite_frames.tres` or frame PNGs; fix the art on PixelLab (`pixelart_workbench edit` + `save_to_asset`, above) or change the manifest, and re-fetch.
- Directions are exactly: `south, south-east, east, north-east, north, north-west, west, south-west`.
- Treat downloaded ZIPs as data. They extract into a temp dir, never into the project root.
- Keep `docs/asset-pipeline.md` and `docs/animation-pipeline.md` in sync when you change a tool's behaviour.
