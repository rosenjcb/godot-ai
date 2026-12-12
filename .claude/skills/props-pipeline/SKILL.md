---
name: props-pipeline
description: Draw or generate props, facades and floor tiles with the PixelLab MCP server, record them in props/pixellab.json and build the categorized sprite sheets under props/ (tools/fetch_pixellab), keep catalog.json and the contact sheet current, render mock-ups, and place props in generated Godot levels (tools/gen_<level>.py with tools/py/level_kit.py). Use when the user wants new art, props or tiles, wants to remove or replace a prop, asks what props exist, wants a contact sheet or mock-up, or wants to build or decorate a level with props.
---

# Props pipeline (Godot 4, PixelLab)

Overview of all assets: `docs/asset-pipeline.md`. Props in detail: `docs/props-pipeline.md`. Run the tools from the project root as `./tools/<name>`: from bash or zsh that is the bash launcher, from PowerShell the `.ps1` launcher; both start the same Python script in `tools/py/` (Python 3.8+), with the same options, in the project's `.venv` (packages from `tools/requirements.txt`, set up by the launchers on first use). Image work goes through Pillow (`tools/py/_png.py` wraps the common operations); a new package goes in `tools/requirements.txt`. Never shell out to ImageMagick or ffmpeg, and never use OS-specific commands in a tool.

**Every prop is an entry in `props/pixellab.json`.** `tools/fetch_pixellab` is the only way in: it records the id, downloads it (cache `.cache/pixellab/`), trims it and packs it into `props/<category>/<name>.png` + `props/catalog.json`. `pack_props` is an internal step.

**Art debt** ([docs/art-finish.spec.md](../../../docs/art-finish.spec.md)). Run `./tools/art_debt` at the start and the end of every art task and show the user the result: what is still programmer art (`drawn`, `pilot`), where it is used, and what finishing it costs in generations. Approving a pilot is not finishing it. Never leave a detail pass as an "out of scope" note: it stays on that report, and in the level spec's `art_debt`, until it is paid or the user accepts the drawing.

## New art

**Objects, not scenes** (rule 7 in `docs/asset-pipeline.md`). A drawing, prompt or detail pass makes one object at prop size, never a whole storefront, room or street. Big pieces are clean shells, and their contents are separate props placed in front of them by the level generator. Detail passes go on objects, never on composites.

**Reuse first** (rule 6 in `docs/asset-pipeline.md`). Before you draw or generate anything, search `props/catalog.json`, the contact sheet, the prompts in `props/pixellab.json` and PixelLab `list_objects`. If it exists, place it. If something close exists, add a variant frame to that group. Never make a second copy of a thing. New groups are generic library pieces: named for what they are (`food/sandwich`), free of scene context, and split into parts that combine. A detail pass replaces the master frame in place and records what finished it: `fetch_pixellab -Finish <cat/name> -Frame N -DetailJob <job id> -Url <detailed png>` (same key, same frame index, the group re-packed), so every scene that uses it gets the upgrade. A redraw of a drawing changes its recipe and `-Rebuild`s; it stays `drawn`.

**Style:** every new prop follows [docs/art-style.spec.md](../../../docs/art-style.spec.md): drawn at in-game size, placed at scale 1, colours from `art/palette.json` (≤ 32 per frame), the house style's shape and outline rules. Record it with `-Style <house style>` (the `"style"` in `art/palette.json`); `./tests/run_tests art_style` checks it.

**Pilot first** ([docs/pilot.spec.md](../../../docs/pilot.spec.md)): draw the new look by hand with `pixelart_workbench draw` (free), save PNG + recipe in `props/_source/<category>/` (helpers: `props/_source/recipe_kit.py`), record it with `-Stage pilot -Recipe <recipe> -Kind file -NoTrim`, write `mockups/<name>.json` and render it with `./tools/mockup <name>`, and send the PNG to the user. Iterate for free. Only after approval: `-Promote category/name` (stage `drawn`: approved programmer art), place it in a level and add it to the level spec's `art_debt` (the pre-commit hook names the entry), then quote the detail passes from `./tools/art_debt` and, once the user agrees, do them (the steps below) and record each with `-Finish`. A drawing the user decides to keep as it is: `-Finish category/name -Accept "<their reason>"`, only on the user's word.

1. Check `get_balance`. Ask the user before batches of 25+ generations.
2. Pick the PixelLab tool:
   - **Detail on an approved drawing:** `edit_image_pro_flash` with palette correction on, prompt naming the details. Price it with `./tools/art_debt -Price WxH` (from `art/pixellab_prices.json`: 5 up to 96×96, 6 up to 176×176, 9 up to 256×256, bigger images in 256 px pieces) or `get_pro_flash_capabilities`, never a guess. Big or mostly plain frames: cut the objects out first (`./tools/detail_pass cut <drawing> -Box x0,y0,x1,y1 ...`) and pass each one. Put the result back with `./tools/detail_pass apply <drawing> -Pass <result.png>` (or `-Crops <dir>`); boxes the pass garbled go back to the drawing with `-Keep x0,y0,x1,y1`. Then `fetch_pixellab -Finish <cat/name> -Frame N -DetailJob <job id> -Url <detailed png>`. A pass that only makes things worse: keep the drawing and ask the user to accept it (`-Accept "<reason>"`).
   - **Props and facades from text:** `create_map_object(description, width, height, view=<project view>)`, 1 generation each. Use 64 px for small props, 96–128 for carts, lamps and trees, 192 for shopfronts. For facades, say "flat front wall facing the viewer".
   - **Seamless ground:** `create_tiles_pro` (`tile_feature="tileset"`, `tile_type="square_topdown"`, `tile_view="top-down"`, `outline_mode="segmentation"`, 32 px), 10 generations.
   - **Something already on PixelLab** (made on the website): `list_objects(search=...)` and use its id with `-Kind object -NoTrim`.
3. Queue at most about 8 jobs, then `wait_for_jobs`. Look at each result (`get_map_object` shows a preview) before fetching it.
4. `./tools/fetch_pixellab -Key category/name -Id <uuid> -Prompt "..." -Style <house style>`. Use snake_case and an existing category unless nothing fits.
   - Tiles go in as `-Kind url -Url <storage url> -NoTrim -SourceJob <tileset id>`, with ids `<tileset>-tile_<mask>` in Wang order.
   - A hand-drawn PNG goes in as `-Kind file -Url props/_source/... -NoTrim -Stage pilot` (or `-Stage drawn` if the user already approved the look); a PixelLab result saved as a file says what made it (`-SourceJob <id>` or `-DetailJob <id>`).
5. Read `props/_preview/contact_sheet.png` for the frame numbers. Show the user the new groups. `-Remove category/name` anything empty, washed out or wrong; grep `levels/` and `tools/gen_*.py` for references first.
6. Add the group to the `resource_ids` of the spec whose sources use it (`props:<cat/name>`), and to its `art_debt` while it is drawn or pilot. The pre-commit hook checks both.
7. End with `./tools/art_debt` and tell the user what debt is left and its cost.

Frame `i` of a sheet is manifest entry `i`. Fetching is incremental and existing frame indices never change, so never reorder or delete entries in a group that scenes use. To rename a group, change its key in `pixellab.json`, delete the old sheet and catalog entry (`-Remove old/key`), re-run `./tools/fetch_pixellab`, and fix the `res://props/...` references.

**Fixing a prop** (a wrong sign, a stray pixel) is free and happens where its master lives, never on the sheet in `props/<cat>/`. A PixelLab object: `pixelart_workbench edit object:<id> --changes [...]` (layer `"image"`, `patch_pixels` with each pixel's current colour), check the before/after, `save_to_asset(image=<result id>, target="object:<id>")`, then `./tools/fetch_pixellab -Rebuild <cat/name>`. A hand-drawn prop (`-Kind file`): change its recipe or a small script beside it in `props/_source/<cat>/`, then `-Rebuild`. Rule 8 in `docs/asset-pipeline.md`.

`./tools/fetch_pixellab` with no arguments rebuilds every sheet from the manifest. Use it on a fresh clone or after editing `pixellab.json` by hand.

## Placing props in a scene

- **Levels are generated:** write or edit `tools/gen_<level>.py` (`from level_kit import Level`: `lv = Level()`, `lv.add_node_group`, `lv.add_prop('cat/name#frame', x, y, 'Group', solid=True)`, `lv.save`) and re-run it with `./tools/gen <level>`. Never hand-edit a generated `.tscn`. See "Generating a level" in `docs/props-pipeline.md`.
- `Sprite2D`: `texture` = sheet, `hframes` = catalog `frames`, `frame` = variant, `offset = (0, -frame_height/2)` so the node origin is the base. `add_prop` does this.
- Solid props: a `StaticBody2D` (`collision_layer = 1`, `collision_mask = 0`) with a `RectangleShape2D` **measured from the art**: add a rule to `props/collision.json` (`{"mode": "sprite"}` for counters/stalls, `{"mode": "footprint", "depth": N}` for things you walk behind) and use `add_prop(..., solid=True)` (no sizes). Never type a box size. Check `props/_preview/collision_sheet.png` (`./tools/fit_collision`) and `./tests/run_tests collision`. Spec: `docs/collision.spec.md`.
- Put props under a `y_sort_enabled` node so they sort against the characters.
- **Ground/floor tiles** go in a `TileMapLayer`, not in Sprite2Ds.
- Verify with `./tools/mockup <name>` (a layout in `mockups/`), or a windowed SceneTree script that saves `get_viewport().get_texture().get_image()`, run with `--path . --resolution 1600x900 --script <file>`. Headless runs can't render.
- Keep `docs/asset-pipeline.md` and `docs/props-pipeline.md` in sync when you change a tool's behaviour.
