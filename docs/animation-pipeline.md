> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `animation-pipeline.game.md` next to it: read that too if it exists; it wins where the two disagree.

# Character animation pipeline (PixelLab → SpriteFrames → Godot)

How characters get from PixelLab into a playable `AnimatedSprite2D`. **How to create characters and animations, and which settings and prompts work, is in [asset-pipeline.md](asset-pipeline.md); how they are drawn is in [characters/style/style.spec.md](../characters/style/style.spec.md).** This page covers what comes out and how the game uses it.

```mermaid
flowchart LR
    M["anims/pixellab.json<br/>{ id, rename, offset_y, style, view }"] -- fetch_character --> Z["character ZIP<br/>(PixelLab)"]
    Z -- "import_character<br/>unzip + rename anims" --> F["anims/Folder/<br/>rotations/ + animations/"]
    F -- build_spriteframes --> S["sprite_frames.tres"]
    S --> C["character scene<br/>AnimatedSprite2D + AnimDir"]
    F -- measure_anchor --> O["offset_y<br/>(feet at origin)"]
    F -- fit_collision --> K["CollisionShape2D<br/>(measured capsule)"]
```

```powershell
./tools/fetch_character                                   # re-pull every character after a PixelLab change
./tools/fetch_character -Folder Hero                      # just one
./tools/fetch_character -Id <uuid> -Folder Name -UsedBy characters/x.tscn -Rename Long_prompt_folder=Fall   # a new one
./tools/fetch_spec_assets -Spec characters/x.spec.md      # everything a spec lists in resource_ids
./tools/measure_anchor -Character anims/Hero              # feet offset for AnimatedSprite2D
```

Afterwards, run Godot's import (`./tests/run_tests` does it) or switch back to the editor so it imports the new PNGs. The scenes pick up new animations automatically if they follow the naming rules below.

The tools need Python 3.8+, git and Godot, on Windows, macOS or Linux. The launchers run them in the project's `.venv` with the packages in `tools/requirements.txt` (Pillow for images).

## The characters

`anims/pixellab.json` is the authoritative list of characters, and each one is in the `resource_ids` of its scene's spec (the pre-commit hook checks it). The `rename` map turns PixelLab's animation folder names into the names the code plays. Custom animations are named after `animation_name`, or after the truncated prompt for website-made ones.

- **Mapping a rename onto a name that already exists replaces it, direction by direction.** That's how a redone animation takes over: a redone animation named `walk8` can be renamed to `Walk` and replace the old group, which still comes down in the ZIP. Only the directions the new one has are replaced, so a redone east/west walk keeps the old north/south.
- **Odd canvases are fitted.** An animation drawn from a custom start frame (`animate_character` v3 with `custom_start_frame_url`) comes back on a bigger canvas than the character's. The import crops it back to the character canvas, keeping it centred horizontally and moving it so its feet line up with the same direction's idle (else its rotation). It prints `Fitted <anim>/<dir> from WxH to WxH`.
- **Case-only renames** (`run` → `Run`) are fine.
- **Name new characters with `-Folder`.** v3 characters' ZIPs all call their folder `Idle`; the fetch refuses a folder name another character already has.
- Manifest fields: `id`, `used_by` (the scene), `offset_y`, `rename`, `style` (the house style id, or `legacy`), `view`, `project` (the game's tag, written by `fetch_character -Id`), and optionally `size: "boss"` (256 px canvas) or `body: "quadruped"`.
- **Each character belongs to the game on PixelLab too:** filed in the game's folder and tagged `[<game tag>, "pilot"]` when it is made, `in-game` once recorded here, `unused` when replaced (rule 9 in [asset-pipeline.md](asset-pipeline.md), [pixellab-project.spec.md](pixellab-project.spec.md)).

## Folder layout

The same as PixelLab's character ZIP:

```
anims/<folder>/
  metadata.json                         PixelLab's ZIP manifest (see below)
  rotations/<direction>.png             one still per direction  -> idle_<direction> (an animation named idle replaces it in the directions it has)
  animations/<Anim>/<direction>/
    frame_000.png, frame_001.png, ...   -> <anim>_<direction>   (anim lowercased: Walk -> walk_east)
  sprite_frames.tres                    GENERATED; don't hand-edit, re-fetch
                                        (fix art on PixelLab: rule 8 in asset-pipeline.md)
```

Directions (8): `south, south-east, east, north-east, north, north-west, west, south-west`.

- `build_spriteframes` **scans the folders**. It doesn't read the animation list from `metadata.json`.
- A fetch replaces the PNGs with what PixelLab has now, but keeps Godot's `.import` files for frames that come back, also when several renames map onto one name and a later one brings a direction. Their uids stay put, so a re-fetch doesn't churn git.
- The ZIP has no frame rate, so builds default to 10 fps (`-Fps` on `import_character` overrides it). Speed attacks up in code.
- An optional `frames.json` (`{ "delays_ms": [...] }`) next to a direction's frames sets per-frame timing.

## metadata.json (PixelLab ZIP manifest)

| Field | Meaning |
|---|---|
| `states[].character.id` / `.name` | PixelLab id and display name. The folder name comes from the name, truncated to 20 characters. |
| `.character.prompt` | The prompt used to create the character. Reuse its wording in `subject_description`. |
| `.character.size.width/height` | Canvas size of the rotations (128×128; animation frames are larger, 164–168). The character doesn't fill it; see "Anchor" below. |
| `.character.view` | Camera angle. Keep it the same for every character ([perspective.spec.md](perspective.spec.md)). |
| `.frames.rotations`, `.frames.animations` | Paths of every PNG, before our renames. Old groups replaced by a rename still appear here. |
| `export_date` | When PixelLab built the ZIP. It changes on every fetch, so a diff of only this field is noise. |

## In Godot

- A character scene is a `CharacterBody2D` with a `GroundShadow` first (at the feet), an `AnimatedSprite2D` (using `sprite_frames.tres`, at scale 1), and a `CollisionShape2D`.
- **Anchor:** the node origin must sit at the feet, for Y-sorting and collisions. `offset.y = canvas_height/2 - feet_y`. `measure_anchor` measures it from the frames the game plays, the idle and walk animations (the rotations only when there is no animation yet): PixelLab's template animations are often drawn a few px higher on the canvas than the rotations, so measuring the stills leaves the sprite floating above its shadow. Attacks and falls crouch and would pull it off, so they are skipped. After adding animations, re-run `fetch_character` (it re-measures) and copy the new offset into the scene, and re-measure anything placed relative to the feet (hand and attachment points). Keep the scene's value and `offset_y` in the manifest in sync.
- **Collision:** never typed in. Add the character's rule to `props/collision.json` (a footprint at the feet, `depth` 20) and run `./tools/fit_collision` after the anchor is set: it fits the capsule to the rotations' opaque pixels. See [collision.spec.md](collision.spec.md).
- **Direction picking and fallbacks** live in `characters/anim_dir.gd` (`AnimDir`, [spec](../characters/anim_dir.spec.md)): exact direction → horizontal part (`north-east` → `east`) → the caller's last horizontal facing → empty (the caller falls back to `idle_<dir>`). Partial direction sets (east/west only) still look fine, and adding the missing directions later needs no code changes.
- Every generated animation loops. One-shot actions (`fall_*`, `attack_*`) are switched to non-looping in code, so a rebuild doesn't undo it.
- **Code against animation names before they exist** (a motion pilot, [pilot.spec.md](pilot.spec.md)): when `AnimDir.resolve` finds nothing, fake the move on the sprite node (lift, squash, a tween lunge). The real animation takes over once it is fetched. Tag the faking line `# @motion_pilot <anim>` and list `motion:<anim>` in the spec's `art_debt` ([art-finish.spec.md](art-finish.spec.md)).
- The project uses nearest-neighbor texture filtering (`rendering/textures/canvas_textures/default_texture_filter=0`) so the pixel art stays crisp.

## Gotchas

- Animation names are lowercased (`Walk` → `walk`). Code refers to the lowercase names.
- The first fetch of a new animation creates `.import` files only after Godot imports. Run the headless import before the tests.
