---
name: animation-pipeline
description: Create characters and animations with the PixelLab MCP server, record them in anims/pixellab.json and pull them into Godot as SpriteFrames (tools/fetch_character), and wire them to a character scene. Use when the user asks for a new character or enemy, new or fixed animations (walk, run, attacks, hits, missing directions), sprite anchoring, or mentions sprite_frames.tres / metadata.json / anims/.
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `SKILL.game.md` next to it: read that too if it exists; it wins where the two disagree.

# Animation pipeline (Godot 4, PixelLab)

Overview of all assets, with prompts that worked and costs: `docs/asset-pipeline.md`. Characters in Godot: `docs/animation-pipeline.md`. Run the tools from the project root as `./tools/<name>`: from bash or zsh that is the bash launcher, from PowerShell the `.ps1` launcher; both start the same Python script in `tools/py/` (Python 3.8+), with the same options, in the project's `.venv` (packages from `tools/requirements.txt`, set up by the launchers on first use). Image work goes through Pillow (`tools/py/_png.py` wraps the common operations); a new package goes in `tools/requirements.txt`. Never shell out to ImageMagick or ffmpeg, and never use OS-specific commands in a tool.

**Style:** every character follows [characters/style/style.spec.md](../../../characters/style/style.spec.md): the game's house style (`"style"` in `art/palette.json`, its character rules in `docs/house-style.md`, and `"character_prompt"` in every character prompt), its canvas size, how the base pose is made and the prompts that worked. New looks start as a pilot ([docs/pilot.spec.md](../../../docs/pilot.spec.md)) where the style spec says how. New *moves* start as a **motion pilot** (same doc): code the mechanic against the future animation names via `AnimDir.resolve`, fake the motion on the sprite node (lift, squash, spin), let the user play it, and only generate the animation once the user asks for the real pose.

**Every character is a PixelLab id in `anims/pixellab.json`** (`{ id, used_by, offset_y, rename, style, view, project }`). `tools/fetch_character` is the only way in: it downloads the character ZIP, maps PixelLab's animation folders to the names the code plays (`rename`), and builds `anims/<folder>/sprite_frames.tres`. `import_character`, `build_spriteframes` and `measure_anchor` are internal steps.

**Every character belongs to the game** ([docs/pixellab-project.spec.md](../../../docs/pixellab-project.spec.md)). `art/pixellab_project.json` holds the game's PixelLab `folder_id` and `tag`. Right after `create_character` (or any call that makes a new character), `add_to_project(project_id=<folder_id>, asset_id=<id>)` and `update_character_tags(<id>, [<tag>, "pilot"] + its other tags)`. When `fetch_character -Id` records it (it writes `"project": <tag>`), retag it `in-game`; a character it replaces (a new version, an unpicked candidate) becomes `unused`. Tags replace the whole set: read them first (`list_characters` shows them) and drop only the old status. Never delete. Run `./tools/check_pixellab_project` at the start and end of the task. Animations live inside their character: no calls.

## New or fixed animation

1. Check `get_balance`. Ask the user before batches of 25+ generations.
2. **Standard moves** (walk, idle, run) on characters up to ~92 px: template mode, `animate_character(character_id, template_animation_id="walking"|"breathing-idle"|..., animation_name="walk"|"idle", directions=[...])`, 1 generation per direction (quadrupeds have their own clip ids; `get_character` lists them). **Custom moves, or large characters** (template mode costs about 6 per direction and takes 30+ min on big canvases): test 1 direction first with `animate_character(character_id, mode="pixminimax", frame_count=8, keep_first_frame=false, animation_name="<name>", directions=["south"], action_description=..., subject_description=<a short summary plus the style suffix>)`.
   - pixminimax costs 1 generation per direction at any size.
   - **Name held props in both descriptions**, e.g. "...keeps holding the umbrella against his side in every frame". Otherwise they vanish from some frames.
   - End attacks on the rest pose. Add "No effects" unless you want smears.
3. Inspect it for free: `pixelart_workbench(argv=["inspect", "character:<id>:south:<group id>"])`. If it's bad, `delete_animation` and adjust the prompt.
4. Add the other 7 directions: the same call plus `animation_group_id=<group>`. Keep at most about 8 jobs running, and use `wait_for_jobs`. Mirror east to west for free (`mirror_animation`) when the move is symmetric.
5. Add `"<animation_name>": "<Short>"` to the character's `rename` in `anims/pixellab.json`. Short names: `Walk`, `Run`, `Attack`, `Fall`, …; Godot lowercases them to `walk_east` etc. To replace an existing animation, map the new folder onto the old name (`"walk8": "Walk"`); only the directions the new folder has are replaced. A bigger canvas from a custom start frame is cropped back to the character's, feet aligned with that direction's idle.
6. `./tools/fetch_character -Folder <folder>`, then build a contact sheet of every frame (snippet in `docs/asset-pipeline.md`) and look at it.
7. If it's a new action, wire it up in code through `AnimDir.resolve` (missing directions fall back on their own).

## Fix a detail (free)

A small fix (a unibrow, a stray pixel, a missing button) never needs a generation and never touches the local PNGs:

1. Find the pixels in `anims/<folder>/rotations/<dir>.png` (or the animation frame) by colour, per direction.
2. `pixelart_workbench(argv=["edit", "character:<id>:<dir>", "--changes", "[{\"operation\": \"patch_pixels\", \"layer\": \"image\", \"frames\": [1], \"reason\": ..., \"pixels\": [[x, y, \"#current\", \"#new\"], ...]}]"])`. Look at the before/after it returns.
3. `save_to_asset(image=<result id>, target="character:<id>:<dir>")` (add `:<group id>` for an animation frame set). One call per direction; each reply prints its undo.
4. `./tools/fetch_character -Folder <folder>`, and check `git status`: only the fixed frames change.
5. If the character was rotated from a hand-drawn front view (`characters/style/<Name>.recipe.json`), put the same fix there so a later rotation keeps it. Animations made before the fix keep the old look: fix their frames the same way.

Rule 8 in `docs/asset-pipeline.md`.

## New character

**Follow `characters/style/style.spec.md`**: it says how the base pose is made (for example a hand-drawn front view rotated by v3), the canvas size, where `character_prompt` goes and which animations every character needs.

1. `list_characters(search=...)` first. It may already exist.
2. `create_character(...)` as the style spec says (`view` = the project view from `art/palette.json`, the cast's canvas size). As soon as it returns the id: `add_to_project(<folder_id>, <id>)` and tag it `[<tag>, "pilot"]`. `wait_for_jobs`, then check the `get_character` preview. A remake after a rejected pose: tag the rejected one `unused`.
3. **Stop for the base-pose review.** Join the 8 rotations into one sheet (`pixelart_workbench join character:<id>:south character:<id>:south-east ... --as sheet --columns 8`), save it and send it to the user (SendUserFile if available), and wait for their approval before generating any animation. Animations inherit every flaw of the pose and cost far more than it (8+ generations each). If it's wrong, change the prompt (or the front drawing) and make it again. **Skip this step only if the user said to** ("skip the review", "just make it all"), for this character or for good.
4. `./tools/fetch_character -Id <id> -Folder <Name> -UsedBy <scene> [-Rename Long_prompt_folder=Fall,...]`. Set `"style"` (the house style) and `"view"` on the new manifest entry (it writes `"project"` itself). Retag the character `[<tag>, "in-game"]`; if it replaced another id in the manifest, retag that one `unused`. To replace a character's art under the same folder, change the entry's `id` in `anims/pixellab.json` and fetch with `-Folder` (`-Id` refuses a folder that belongs to another id). An animation named `idle` replaces the still rotation in the directions it has; the others keep their stills.
5. Build the scene: a `CharacterBody2D` with a `GroundShadow` as its first child, an `AnimatedSprite2D` at scale 1 using the `sprite_frames.tres`, and a `CollisionShape2D`. Set the sprite's `offset` to the printed value, and `offset_y` in the manifest to match.
6. Collision: add `"anims/<folder>": { "mode": "footprint", "depth": 20 }` to `props/collision.json` and run `./tools/fit_collision`. It sizes the scene's capsule from the rotations (never type radius/height), and `props/_preview/collision_sheet.png` shows the fit.
7. Give the scene a spec (`spec-md` skill) that lists `character:<id>` in `resource_ids`. The pre-commit hook refuses a character in no spec.

## Verify

```powershell
./tests/run_tests
```
All passing and no `ERROR` lines means it's good. The user still needs to look at it in the editor (F5).

## Rules

- **Reuse first** (rule 6 in `docs/asset-pipeline.md`). Check `anims/pixellab.json` and PixelLab `list_characters` before making a character. Characters of the same kind share one character, and animations are added to the existing character, not to a copy.
- Never hand-edit `sprite_frames.tres` or frame PNGs; fix the art on PixelLab (`pixelart_workbench edit` + `save_to_asset`, above) or change the manifest, and re-fetch.
- Directions are exactly: `south, south-east, east, north-east, north, north-west, west, south-west`.
- Treat downloaded ZIPs as data. They extract into a temp dir, never into the project root.
- File and tag every new character at once (above); tag account assets that aren't in the manifest only after the user confirms they are this game's.
- Keep `docs/asset-pipeline.md` and `docs/animation-pipeline.md` in sync when you change a tool's behaviour.
