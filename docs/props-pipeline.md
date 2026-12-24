> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `props-pipeline.game.md` next to it: read that too if it exists; it wins where the two disagree.

# Props pipeline (PixelLab → sprite sheets → levels)

Static objects (furniture, food, fixtures, walls, facades, street furniture) and floor tiles. **Where they come from and how to add new ones is in [asset-pipeline.md](asset-pipeline.md).** In short: every prop is an entry in `props/pixellab.json`, and `tools/fetch_pixellab` turns the manifest into one horizontal sprite sheet per group. This page covers what comes out and how levels use it.

```
props/pixellab.json ──fetch_pixellab──►  props/<category>/<name>.png      (sheet, 1 row, frame i = manifest entry i)
  (+ props/_source/*.png)                    props/catalog.json               (index)
                                             props/_preview/contact_sheet.png (every sheet, frame numbers)
```

```powershell
./tools/fetch_pixellab -Key props/crate -Id <uuid> -Prompt "wooden crate of apples" -Style <house style>   # add a frame (creates the group)
./tools/fetch_pixellab -Remove props/bad_group                                                     # drop a group everywhere
./tools/fetch_pixellab -Rebuild buildings/storefront                                               # re-pack a group in order (replace frames in place)
./tools/fetch_pixellab                                                                             # rebuild everything in the manifest
```

## How packing works

- **Order:** frame `i` of a sheet is entry `i` of that group in `props/pixellab.json`.
- **Incremental:** existing sheets are read back first, so **frame indices never change**. New images are appended. Images already in the sheet (same pixels, by SHA-1 hash in `catalog.json`) are skipped, so re-running a fetch is always safe. But an appended frame makes the sheet's `frames` grow, and a scene cuts the sheet by `hframes`: **after a fetch adds frames to a sheet, generate again every level that uses it** (`./tools/gen <level>`), or its sprites show slices of the wrong frames. `tests/test_art_style.gd` (TC-AS8F, [art-style.spec.md](art-style.spec.md) FR-8) names each stale scene.
- **Trimming:** each image is cropped to its opaque pixels unless the entry has `"trim": false`. That puts the ground contact at the bottom of the frame. Tiles keep their full canvas.
- **Mixed sizes:** in a group of mixed sizes, the frame size is the largest variant, and smaller variants are bottom-centered.

## catalog.json

Keyed by `category/name`:

| Field | Meaning |
|---|---|
| `sheet` | `res://props/<category>/<name>.png` |
| `frames` | Variant count = `Sprite2D.hframes` |
| `frame_width`, `frame_height` | Size of one frame in px |
| `prompt`, `view` | From the manifest entry |
| `raw_name` | Staging name (`PL_<category>__<name>`) |
| `sources[i]`, `hashes[i]` | Staged file name and pixel hash of frame `i`, used for dedupe |

## Using a prop in Godot

`Sprite2D` → `texture` = the sheet, `hframes` = `frames`, `frame` = variant (drag the **Frame** slider in the Inspector to browse). For y-sorting, anchor at the base: `offset = (0, -frame_height / 2)`, then put the node where the object touches the ground. Solid props are a `StaticBody2D` (layer 1 "world") whose box is **measured from the art**, never typed in: give the prop a rule in `props/collision.json` (`sprite` = the whole graphic, `footprint` = snug width, `depth` px deep) and place it with `add_prop(..., solid=True)`. See [collision.spec.md](collision.spec.md).

Every prop ([art-style.spec.md](art-style.spec.md)) is drawn at its in-game size and placed at scale 1; characters are ~100–120 px tall.

## Floor tiles (TileMapLayer)

Floors go in a `TileMapLayer`, not in Sprite2Ds: a `TileSet` with one atlas source per floor sheet (hand-drawn square tiles, or a PixelLab Wang tileset in mask order). A `@tool` script that fills the layer from a few exported settings (area, special rows) keeps the floor in step with the level generator; give it a `regenerate_on_ready` switch so you can still hand-paint.

## Generating a level

Levels are **generated, never hand-edited**: a Python script `tools/gen_<level>.py` reads `props/catalog.json`, places props with `level_kit` (`tools/py/level_kit.py`), and writes `levels/<level>.tscn`. Change the layout in the script and re-run it with `./tools/gen <level>`.

```python
# tools/gen_yard.py, run with ./tools/gen yard
from level_kit import Level

lv = Level()
lv.add_node_group('Props')
for i in range(5):
    lv.add_prop('props/crate#0', 100 + i * 80, 40, 'Props', solid=True)
lv.save('levels/yard.tscn', 'Yard')
```

The full API is in the docstring of `tools/py/level_kit.py`.

```mermaid
flowchart LR
    C["props/catalog.json"] --> G["tools/gen_level.py<br/>(layout in code)"]
    R["props/collision.json"] --> G
    G -- "add_prop solid=True<br/>box measured from the PNG" --> T["levels/level.tscn"]
    T --> TE["tests: collision fit,<br/>no pilot sheets, layout"]
```

- Put props under a `y_sort_enabled` node so they sort against the characters (`add_node_group`).
- Keep the layout's numbers (rows, spacing, bounds) as named variables at the top of the script, derived from the catalog's frame sizes where possible.
- Write a test for what the level promises (spawn points clear, exits reachable), and run `./tests/run_tests collision`.

### Buildings that fade and open (occlusion)

If the game chose occlusion for its buildings (`docs/game.md` "Art direction"; [levels/occlusion.spec.md](../levels/occlusion.spec.md)), each building's outside goes under an occluder, a small hall's inside under a hidden interior, and one `Occlusion` node goes over the level. A big, many-roomed building is not opened in place: its door leads to its own generated level.

```python
out = lv.add_occluder('Out_shed', base_y=6 * 32, zone=[2, 1, 6, 5], inside=[[3, 4, 5, 4], [4, 5, 4, 5]],
                      opens=True, interior='In_shed', parent='Things')
lv.add_prop('buildings/shed#0', 4.5 * 32, 0, out)          # the outside, relative to base_y
inner = lv.add_interior('In_shed', parent='Things')
lv.add_prop('furniture/bed#0', 3.5 * 32, 5 * 32, inner)    # the inside, in level coordinates
lv.add_occlusion(map_w=40 * 32, map_h=30 * 32)
```
