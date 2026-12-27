> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `asset-pipeline.game.md` next to it: read that too if it exists; it wins where the two disagree.

# Asset pipeline: PixelLab → Godot

All of the game's art comes from **PixelLab**, through its MCP server, so Claude can draw, generate, check and import art without anyone downloading or dragging files. Two committed manifests list every asset the game uses, by PixelLab id. Two fetch scripts turn those manifests into what Godot loads.

```mermaid
flowchart LR
    subgraph PixelLab["PixelLab (MCP)"]
        W["pixelart_workbench draw<br/>(free hand drawing)"]
        MO["create_map_object<br/>(props)"]
        TP["create_tiles_pro<br/>(floor tiles)"]
        CC["create_character<br/>+ animate_character"]
    end
    subgraph Repo["Committed manifests"]
        PJ["props/pixellab.json"]
        AJ["anims/pixellab.json"]
    end
    subgraph Out["Generated, committed"]
        SH["props/category/name.png<br/>props/catalog.json<br/>props/_preview/contact_sheet.png"]
        SF["anims/Folder/<br/>frames + sprite_frames.tres"]
    end
    W -- "recipe + PNG in props/_source/" --> PJ
    MO -- id --> PJ
    TP -- url --> PJ
    CC -- id --> AJ
    PJ -- "tools/fetch_pixellab<br/>(download, trim, pack)" --> SH
    AJ -- "tools/fetch_character<br/>(download ZIP, rename, build)" --> SF
    SH --> G["Godot scenes<br/>(levels via tools/gen_*.py)"]
    SF --> G
```

**Pilot first.** New art starts as free hand drawings in an in-game mock-up and is only generated (or placed in a level) after the user approves it: see [pilot.spec.md](pilot.spec.md). In the manifest, a pilot entry has `"stage": "pilot"` and a `"recipe"`; `-Promote cat/name` makes it `drawn`: approved, but still programmer art. A pilot is a sketch that gets about 30–40% of the way; the finished asset is a PixelLab generation prompted from it (Finishing in [pilot.spec.md](pilot.spec.md)), not a polished drawing or a detail pass on one.

**Know what is finished.** Every frame records whether it is PixelLab work (generated, or a detail pass with its `detail_job`), a drawing the user accepted as final, or programmer art (`drawn`, `pilot`). Unfinished art used by the game is **art debt**: its spec lists it under `art_debt`, `./tools/art_debt` prices it in generations, previews tag it, and `deploy_web` refuses to ship it unless told to. Run `./tools/art_debt` at the start and end of every art task. See [art-finish.spec.md](art-finish.spec.md).

## Rules

1. **Every asset goes through a manifest.** Never drop exports into the project by hand: if it's not in a manifest, a fresh clone can't rebuild it. To add an asset, add its id with a fetch script.
2. **The manifests are the source of truth; the outputs are generated.** Sheets, `catalog.json`, `sprite_frames.tres` and frame PNGs are committed so the game runs straight from a clone. Never hand-edit them; change the manifest and re-fetch.
3. **Frame indices are stable.** Packing is incremental, so new prop variants are appended and the frames scenes already use don't move. Character animations are rebuilt from PixelLab on every fetch, so renaming is the only thing that can change an animation's name.
4. **Spend carefully.** Check `get_balance` first. Ask the user before a batch of 25 or more generations. Test 1 direction or 1 variant before queuing the rest. Keep at most about 8 jobs running, and use `wait_for_jobs` instead of polling.
5. **Look before you import.** `pixelart_workbench(argv=["inspect", ...])` shows the frames inline for free. After a fetch, check `props/_preview/contact_sheet.png` or build a contact sheet of the animation (recipe below).
6. **Reuse assets; never make the same thing twice.** Every asset is a library item that any scene can place, not a one-off for the scene that first needed it. A sandwich is drawn once and used wherever a sandwich appears.
   - **Search before you make anything.** Check `props/catalog.json` (and the contact sheet), the prompts in `props/pixellab.json`, `anims/pixellab.json`, and PixelLab's `list_objects` / `list_characters`. If something close exists, use it, or add a variant frame to its group. Don't start a new group.
   - **Make it reusable from the start.** Name it for what it is, not where it's first used (`food/sandwich`, not `cafe_level/cafe_sandwich`). Keep it free of scene context: no baked-in floor, wall, neighbours or lighting. Split kits into pieces that combine: a storefront, its awning and its sign are separate groups.
   - **Upgrade the master, not a copy.** A detail pass or a redraw replaces the frame in its own group (same key, same frame index: point the manifest entry at the new PNG and run `fetch_pixellab -Rebuild <cat/name>`), so every scene that uses it improves at once.
   - **Specs point at the shared asset.** A level's `resource_ids` list `props:<cat/name>` groups from any category, not just its own.
7. **Make objects, compose scenes.** A drawing, prompt or detail pass makes one object: an espresso machine, a pastry case, a sign board, an empty storefront shell. It never makes a scene or a composite (a whole café front, a street corner, a room). Scenes are put together from objects in the level generator (`tools/gen_<level>.py`, using `tools/py/level_kit.py`).
   - **Big pieces are shells.** A storefront, facade or room wall is a clean shell with calm surfaces and no contents. Its contents (goods, machines, shelves, signs) are separate props placed in front of it.
   - **Detail goes on objects at prop size** (about 48–128 px), where the model gives each thing its full attention. A generation or detail pass on a big composite spreads that attention thin and only adds specks and grime.
   - **Plan by breaking scenes down.** A brainstorm turns each place into its list of objects, and each object is checked against rule 6 before anything new is planned.
8. **Fix art where its master lives.** Small fixes (a unibrow, a stray pixel, a missing button) are free, exact pixel edits, never a regeneration and never a patch on a downloaded copy, which the next fetch would overwrite.
   - **PixelLab assets** (characters, `map_object`/`object` props): edit the stored asset with `pixelart_workbench(argv=["edit", "character:<id>:<direction>", "--changes", "[...]"])` (layer `"image"`; use `patch_pixels` with each pixel's current colour as `expected`, so a wrong guess fails instead of drifting), check the before/after it returns, then write it back with `save_to_asset(image=<result id>, target="character:<id>:<direction>")` (`:<group id>` for one direction of an animation, `object:<id>` for an object). Save each direction with its own call. Then re-fetch and check `git status`: only the frames you fixed should change. Every `save_to_asset` reply prints its undo call.
   - Find the pixels in the local copy first (it equals PixelLab's): look the feature up by colour, not by eye, and patch only the pixels that must change. Do the fix on every direction that shows the feature; animations made before the fix keep the old look, so fix their frames the same way or animate again.
   - **Hand-drawn props** (`-Kind file`, sources in `props/_source/`): the drawing is the master. Change its recipe or a small script beside it and `fetch_pixellab -Rebuild <cat/name>`.
   - If a character was rotated from a hand-drawn front view (`characters/style/<Name>.recipe.json`), keep that drawing in line with the fix, so a later rotation keeps it.
9. **Every PixelLab asset belongs to its game.** Games can share one PixelLab account, so `art/pixellab_project.json` names the game's PixelLab folder (`folder_id`) and `tag`. Right after any call that makes a stored asset (a character, object, map object, tile set, saved image), file it with `add_to_project(project_id=<folder_id>, asset_id=<id>)` and tag characters and objects `[<tag>, "pilot"]` (`update_character_tags` / `update_object_tags` replace the whole set: keep the asset's other tags). Retag it `in-game` once a fetch tool records it in a manifest, and `unused` when it is replaced or dropped. Never delete. The manifests record `"project": "<tag>"` on every entry; `./tools/check_pixellab_project` checks that, offline (the tools have no API key), and `-List` prints the MCP calls for the assets the manifests use. Backfill for an older game: [pixellab-project.spec.md](pixellab-project.spec.md).

## Files

| Path | Committed | What |
|---|---|---|
| `props/pixellab.json` | yes | `category/name` → list of `{id, kind, prompt, view, url?, trim?, stage?, style, recipe?, detail_job?, source_job?, accepted?, project}`. `project` is the game's tag ([pixellab-project.spec.md](pixellab-project.spec.md)). Hand-made (`file`/`url`) entries always have a `stage`: `pilot`, `drawn`, or `final` with its proof: `detail_job` (the PixelLab detail-pass job(s) behind a `.detail.png`), `source_job` (PixelLab made the whole image) or `accepted` (the user's reason to keep a drawing) ([art-finish.spec.md](art-finish.spec.md)). **List order = frame order.** |
| `props/_source/` | yes | Hand drawings (recipe + PNG) and PNGs that are edited derivatives of PixelLab output (`kind: file`). Shared drawing helpers: `recipe_kit.py`. Godot ignores this folder (`.gdignore`). |
| `props/<category>/<name>.png` | yes, generated | One horizontal sheet per group. |
| `props/catalog.json` | yes, generated | Sheet path, frame count and size, prompt, and pixel hashes per frame. |
| `props/collision.json` | yes | Collision rule per asset ([collision.spec.md](collision.spec.md)). |
| `props/_preview/` | yes, generated | `contact_sheet.png` (every sheet with frame numbers), `collision_sheet.png`. |
| `anims/pixellab.json` | yes | `<folder>` → `{id, used_by, offset_y, rename, style, view, size?, body?, project}`. |
| `art/pixellab_project.json` | yes (game-owned) | The game's PixelLab `name`, `folder_id` and `tag`, written at setup ([pixellab-project.spec.md](pixellab-project.spec.md)). The template has none. |
| `anims/<folder>/` | yes, generated | `rotations/`, `animations/<Anim>/<dir>/frame_NNN.png`, `metadata.json`, `sprite_frames.tres`. |
| `art/palette.json` | yes (game-owned) | The master palette, plus the house `style` id, `style_prompt` (the end of every prop, tile and finishing prompt), `character_prompt` (in every character prompt) and the PixelLab `view` ([art-style.spec.md](art-style.spec.md)). |
| `docs/house-style.md` | yes (game-owned) | The game's look: shape, detail and tone rules for props and characters, written at setup from a preset in `.claude/skills/setup-project/styles.md`. The template has none. |
| `art/pixellab_prices.json` | yes | Detail-pass prices by image size, from `get_pro_flash_capabilities` ([art-finish.spec.md](art-finish.spec.md)). |
| `mockups/` | yes | Mock-up layouts (`<name>.json`) and their renders (`<name>.png`). Godot ignores the folder. |
| `.cache/pixellab/` | no | Download cache. Safe to delete; fetches download again. |

## Tools

Every tool is `tools/py/<name>.py`, started by `./tools/<name>` (bash launcher on macOS/Linux, `.ps1` launcher on Windows). `-Help` prints its options.

| Tool | Role |
|---|---|
| `tools/fetch_pixellab` | **Entry point for props and tiles.** Records an id in `props/pixellab.json`, downloads, trims and packs. With no arguments it rebuilds everything in the manifest. `-Remove` drops a group, `-Rebuild` re-packs one in place, `-Promote` approves a pilot (stage `drawn`), `-Finish` records what finished a drawn frame (`-DetailJob`, `-SourceJob`, `-Accept`). |
| `tools/fetch_character` | **Entry point for characters.** Records a character in `anims/pixellab.json`, downloads its ZIP, applies the renames, and builds SpriteFrames. With no arguments it re-pulls every character. |
| `tools/fetch_spec_assets` | Pulls everything a spec lists in `resource_ids`. |
| `tools/check_spec_assets` | The pre-commit check: specs list the assets their sources use (`resource_ids`) and the unfinished art they carry (`art_debt`), and every manifest entry has a valid finish. |
| `tools/check_pixellab_project` | Every manifest entry carries this game's `project` tag; `-List` prints the PixelLab assets the manifests use and the MCP calls that file and tag them, `-Fix` writes the tag. |
| `tools/art_debt` | What is still programmer art, where it is used and what finishing it costs; `-Price WxH`, `-Strict`, `-Migrate` for older manifests. |
| `tools/detail_pass` | Detail passes back onto their drawings: `cut` objects out (priced), `apply` the results (drawing alpha and outline, palette snap, `-Keep` boxes, `-Border`, `-Despeckle`), `keep`, `graft` a pass onto a redrawn frame, `split` a strip of frames. |
| `tools/mockup` | Renders `mockups/<name>.json` to `mockups/<name>.png` through the game camera (`MockupBuilder`, `tools/mockup_scene/`). The review step for pilots. |
| `tools/gen` | Runs a level generator, `tools/gen_<level>.py`: `./tools/gen <level>`. |
| `tools/py/level_kit.py` | Helpers for level generators: `Level().add_prop`, `add_box`, `save`. |
| `tools/py/_collision.py` | Measures collision boxes from the art (`prop_box`, `character_box`). |
| `tools/fit_collision` | Fits every character's collision capsule to its art, `-Check` lists drift, and draws `props/_preview/collision_sheet.png`. |
| `tools/measure_anchor` | Prints the `AnimatedSprite2D.offset` that puts the feet at the node origin. |
| `tools/pack_props`, `import_character`, `build_spriteframes` | Internal steps of the two fetch scripts. |
| `tools/deploy_web` | Refuses debt: art debt and the game's own kinds (`tools/py/<kind>_debt.py` with `deploy_debt()`; `-AllowDebt` for a playtest), tests, exports the Web preset and pushes it to itch.io with butler. |
| `tools/godot` | Finds the Godot exe (`$env:GODOT`, `.godot-path`, or PATH). |

## Which PixelLab tool for what

| Asset | PixelLab tool | Settings that worked | Cost | Then |
|---|---|---|---|---|
| Pilot (the look, for approval) | `pixelart_workbench draw` | A quick recipe of rects at in-game size, palette colours: size, silhouette, where the parts go ([pilot.spec.md](pilot.spec.md)) | 0 | `fetch_pixellab -Kind file ... -Stage pilot` |
| Finished prop, from the approved pilot | `create_image_pro_flash` | Canvas = the pilot's; `palette` = its `art/palette.json` hexes; `style_image` = a finished asset of the game (never the pilot); a prompt naming the camera, shape and every defining part and where it sits, then `style_prompt` from `art/palette.json`; seeds 1–3 ([pilot.spec.md](pilot.spec.md), Finishing) | 5 up to 96 px, 6 up to 208, 9 up to 256, per seed | the user picks; ground-align on the pilot's canvas; `fetch_pixellab -Finish cat/name -Frame N -SourceJob <job id> -Url <png>` |
| Detail pass (fixes on a generated image; not a finish for a drawing) | `edit_image_pro_flash` | Palette correction on, prompt naming the details (seams, grain, rivets) | 5–9 per piece up to 256 px (`./tools/art_debt -Price WxH`) | `./tools/detail_pass apply <drawing> -Pass <result>`, then `fetch_pixellab -Finish cat/name -Frame N -DetailJob <job id> -Url <detailed png>` |
| (after every generation) | `add_to_project` + `update_character_tags` / `update_object_tags` | The game's `folder_id`; tags `[<game tag>, "pilot"]` plus the asset's others (rule 9) | 0 | `in-game` once recorded, `unused` when replaced |
| Prop, facade, street furniture | `create_map_object` | `view` = the project view, facing the camera straight on or sideways (say "seen from the front, facing the viewer straight on"; never diagonal), 64 px for small props, 96–128 for carts, lamps and trees, 192 for shopfronts | 1 each | `fetch_pixellab -Key cat/name -Id <id> -Prompt "..."` |
| HUD icon | `create_map_object` | 64×64, `view="side"`, `detail="low detail"`, `shading="basic shading"`; describe a bold, centered subject "filling the frame". `create_ui_asset` makes panels and costs 10+ | 1 each | `-Key ui/<name> -Id <id> -NoTrim` (keep it square) |
| Object made on the PixelLab website | (already exists) | `list_objects(search=...)` finds it | 0 | `fetch_pixellab -Key cat/name -Id <id> -Kind object -NoTrim` |
| Ground tileset (two terrains) | `create_tiles_pro` | `tile_feature="tileset"`, `tile_type="square_topdown"`, `tile_view="top-down"`, `outline_mode="segmentation"`, 32 px | 10 | One `-Kind url -NoTrim -SourceJob <tileset id>` entry per tile, ids `<tileset>-tile_0` … `tile_15` in Wang-mask order |
| New character | `create_character` | Hand-drawn front view + `mode="v3"`, `view` = the project view, 128 px, 256 px for a boss ([style.spec.md](../characters/style/style.spec.md)). The user reviews the rotations before any animation | ~2 (boss 8) | `fetch_character -Id <id> -Folder <Name> -UsedBy <scene>` |
| Character animation (any size) | `animate_character` | **`mode="pixminimax", frame_count=8, keep_first_frame=false`**, your own `action_description` + `subject_description` | **1 per direction** | Add the folder → short name to `rename`, then `fetch_character -Folder <f>` |
| Standard clip on a small character (≤ 92 px) | `animate_character` | `template_animation_id="walking"` etc. | 1 per direction | same |

Template mode on large characters costs about 6 per direction and takes 30+ minutes, and v3 costs up to 8 per direction. Use pixminimax.

## Recipes

### A new prop (or more variants of one)

1. Search first (rule 6). Then sketch it as a pilot ([pilot.spec.md](pilot.spec.md)) and, once the user approves the look, generate the finished prop from it (Finishing there: `create_image_pro_flash` with the palette, a finished asset as style image, 2–3 seeds); or, for a thing with no pilot, `create_map_object(description="...", view=<project view>, width=64, height=64)`. Queue a few variants at once.
2. `wait_for_jobs`, then check each result with `get_map_object` (the preview image).
3. For each keeper: `./tools/fetch_pixellab -Key props/crate -Id <id> -Prompt "wooden crate of apples" -Style <house style>`. The first id creates the group; later ids append frames.
4. Open `props/_preview/contact_sheet.png`, note the frame index, and place it in a level generator (see [props-pipeline.md](props-pipeline.md)).

A bad group: `./tools/fetch_pixellab -Remove category/name`. Grep `levels/` and `tools/gen_*.py` for it first.

### A floor tileset

1. `create_tiles_pro` with the settings above, then `get_tiles_pro` for the 16 tile URLs. (Or hand-draw square floor tiles: flat colour plus joint lines, [art-style.spec.md](art-style.spec.md).)
2. Add each tile in **Wang-mask order** (NW 8, NE 4, SW 2, SE 1; a set bit = the "upper" terrain): `-Key floors/x -Id <tileset>-tile_<mask> -Kind url -Url <url> -NoTrim -SourceJob <tileset id>`.
3. Point a TileSet source at the sheet and paint a `TileMapLayer` (or fill it from a `@tool` script).

### A new character

1. Check whether it already exists: `list_characters(search="...")`.
2. Make the base pose as [style.spec.md](../characters/style/style.spec.md) says, `wait_for_jobs`, then `get_character` and look at the preview.
3. **Base pose first.** A new character is made in two paid stages with the user's review between them: the rotation (the 8-direction base pose), then the animations. Show the user all 8 rotations as one sheet (send it as a file) and wait for their approval before generating any animation; fix a bad pose as the style spec says (change the prompt, or the drawing it was rotated from) and make it again. The user may skip the review ("just make it all"), for one character or from then on.
4. `./tools/fetch_character -Id <character id> -Folder <Name> -UsedBy characters/<x>.tscn`. Put the printed offset in the scene's `AnimatedSprite2D.offset` and in the manifest's `offset_y`; set `style` and `view` on the entry.
5. Wire up the scene. See [animation-pipeline.md](animation-pipeline.md).

### A new animation, or filling missing directions

1. **Test 1 direction** (1 generation):
   ```
   animate_character(character_id=<id>, mode="pixminimax", frame_count=8, keep_first_frame=false,
       animation_name="run", directions=["south"],
       action_description="a fast looping run cycle, body leaning forward, ... the other arm keeps holding the umbrella against his side in every frame",
       subject_description="<who>, <key clothes>, <character_prompt from art/palette.json>, see style.spec.md")
   ```
2. **Inspect** for free: `pixelart_workbench(argv=["inspect", "character:<id>:south:<group id>"])`.
3. **Add the other 7 directions to the same group**: the same call plus `animation_group_id=<group>` and the 7 remaining `directions`. It costs 7.
4. Add `"<PixelLab folder name>": "<Short>"` to that character's `rename` in `anims/pixellab.json`. The folder name is `animation_name` (e.g. `run`), or the truncated prompt for website animations. The short name is what the code plays: `Walk`, `Run`, `Attack`, `Fall` (lowercased in Godot: `run_east`, …).
5. `./tools/fetch_character -Folder <folder>`. Then check every frame with the contact-sheet snippet below.

**Redoing an animation** (e.g. a broken walk): generate it under a new name (`walk8`) and map it onto the old one (`"walk8": "Walk"`). The rename replaces the old folder.

Prompt tips:
- **Name held props in both `action_description` ("...keeps holding the X in every frame") and `subject_description`.** Without that, the prop vanishes in some directions.
- `template_action` (the website's walking/running presets) refuses `subject_description`. Write the motion yourself instead.
- End attack prompts on the rest pose ("...then returns to holding the X at his side"), so the clip ends where idle starts.
- pixminimax adds smear arcs and impact debris on its own; say "No effects" to stop it.
- Every direction is drawn from that direction's rotation, so any differences between rotations show up in every animation.

### Contact sheet of an animation (check every frame)

```python
# .venv/bin/python (Windows: .venv\Scripts\python), from the project root: Pillow is installed there
import os, tempfile
from PIL import Image
dirs = ['south', 'south-east', 'east', 'north-east', 'north', 'north-west', 'west', 'south-west']
root, c = 'anims/Hero/animations/Run', 168
out = Image.new('RGBA', (c * 8, c * 8), (211, 211, 211, 255))
for r, d in enumerate(dirs):
    for f in range(8):
        p = '%s/%s/frame_%03d.png' % (root, d, f)
        if os.path.exists(p):
            b = Image.open(p).convert('RGBA').resize((c, c), Image.NEAREST); out.alpha_composite(b, (f * c, r * c))
out.save(os.path.join(tempfile.gettempdir(), 'run_sheet.png'))
```

The pixel tools' `join` caps sheets at 1024 px a side, so 164–168 px animation frames fit 6 per row. The local snippet is simpler.

### Rebuilding everything (fresh clone, or after deleting outputs)

```powershell
./tools/fetch_pixellab        # all prop sheets + catalog + contact sheet
./tools/fetch_character       # all characters
./tests/run_tests             # imports, then runs every test
```

## Download endpoints (no auth; the id is the key)

| Asset | URL | Returns |
|---|---|---|
| Map object | `https://api.pixellab.ai/mcp/map-objects/<id>/download` | PNG |
| 1-direction object | `https://api.pixellab.ai/mcp/objects/<id>/download` | PNG (a ZIP if it has animations or 8 directions) |
| Character | `https://api.pixellab.ai/mcp/characters/<id>/download` | ZIP: `metadata.json` + `<folder>/rotations/<dir>.png` + `<folder>/animations/<name>/<dir>/frame_NNN.png`. Every animation group, including old ones. |
| Tiles | the storage URLs from `get_tiles_pro` | PNG |
| A drawing's recipe / image | `https://api.pixellab.ai/mcp/pixel-tools/<drawing id>/recipe.json`, `.../assets/south/full.png` | JSON / PNG |

A download that is still generating answers 423 (characters) or returns a non-PNG body. The fetch scripts check for that and fail loudly.

## Pitfalls

- **Rate limit:** more than ~8 concurrent jobs get refused. Queue up to 8, then `wait_for_jobs`.
- **Sign text is gibberish.** Ask for signs without text, and letter them in the recipe (`recipe_kit.py` has a pixel font).
- **Very wide or flat subjects** (a rooftop, a café table) come back mostly empty. Check every result and `-Remove` the bad ones.
- **Facades come out angled** unless described as a "flat front wall facing the viewer".
- **Standalone tiles never match a tileset's edges.** Paint details onto a tileset tile instead (`props/_source/`).
- **A text prompt alone can't hold a house style; a pinned one can.** Pass `palette` (the `art/palette.json` hexes), a `style_image` (a finished asset of the game) and a prompt that names every part. A hand drawing sketches the look but gets only 30–40% of the way: generate the finish from it ([pilot.spec.md](pilot.spec.md), Finishing) instead of polishing it or detail-passing it. Characters are still rotated and animated from their hand-drawn front view ([art-style.spec.md](art-style.spec.md) rule 7).
- **Windows and macOS paths ignore case:** `import_character` handles case-only renames (`run` → `Run`) with a temporary name. Don't "fix" that.
- **Python 3.8+, git and Godot are all the tools need, on any OS.** Python packages are listed in `tools/requirements.txt` (Pillow for images; `tools/py/_png.py` wraps crop, draw, opaque bounds, pixel hash and a pixel font) and installed by the launchers into the project's `.venv` (git-ignored) on first use and whenever the list changes; `GODOT_AI_NO_VENV=1` uses your own Python instead. No ImageMagick or ffmpeg. The `.ps1` and bash launchers only start the Python script, so a fix goes in `tools/py/`, once. On Windows, a `python` that opens the Microsoft Store is the Store alias: install Python (`winget install Python.Python.3.12`) or set `$env:PYTHON`.
