# Godot AI game template

A Godot 4.7 game built with Claude Code. The tools in `tools/` are Python 3.8+ scripts (`tools/py/`) with two launchers each: `tools/<name>` (bash, macOS/Linux) and `tools/<name>.ps1` (Windows). Run them as `./tools/<name>` on any OS. **Python 3.8+ is required**; the launchers run the tools in the project's `.venv`, with the packages in `tools/requirements.txt` (Pillow), and set it up on first use. All art comes from the PixelLab MCP server.

**In a game made from this template, the tools are installed, not committed:** `template.json` `engine` (`tools/*`, the test runner) comes from the release pinned in `template.lock.json` and is git-ignored. If `tools/` is missing (a fresh clone), run `python3 install_tools.py` (Windows: `python install_tools.py`) first. Never edit an installed tool: fix it in the template, or add a tool file of the game's own.

## New project? Set it up first

**If `docs/game.md` doesn't exist, this is a fresh copy of the template and nothing about the game is decided yet.** Before any feature, art or code, run the `setup-project` skill ([.claude/skills/setup-project/SKILL.md](.claude/skills/setup-project/SKILL.md)): it checks the machine (Godot path, git hooks, PixelLab MCP, spec-md), interviews the user about the game (name, pitch, camera, art style, palette, content rules), writes `docs/game.md`, and gets the project into a working state with passing tests. Greet the user, say the project isn't set up yet, and offer to start. If `docs/game.md` exists but the tools can't find Godot, run only the skill's machine checks.

Once `docs/game.md` exists, read it before designing anything: it holds the pitch, pillars, setting, cast, yardsticks and content rules.

## The stack

- Godot: found by `tools/godot` (`$env:GODOT`, else `.godot-path` in the root, else `godot` on PATH). Run `--headless --path . --import` after new art (the test script does it).
- Tests: `./tests/run_tests` (seconds, plus import; `-NoImport` to skip the import). Every feature has a `*.spec.md` next to its code (FR-N requirements, TC-XXXX test cases); tests carry `## [TC-XXXX]` tags. How to write them, and how to keep them fast (game logic in static helpers, `spawn()`/`scene()` never `load().instantiate()`, game-time waits under `--fixed-fps`): [docs/testing.md](docs/testing.md), skill `write-tests`. Specs follow [spec.md](https://github.com/rosenjcb/spec.md) (skill `spec-md`).
- **Camera perspective:** everything is drawn from one camera, by default the 3/4 view (PixelLab `view="low top-down"`, `"view"` in `art/palette.json`; floors flat from above; outdoor buildings show their roof, indoor levels use the cutaway; props face the camera, never diagonal; characters and loose props get a `GroundShadow`). Rules and reasons: [docs/perspective.spec.md](docs/perspective.spec.md). Check new art against it before placing it.
- **Art style (every asset):** one house style (`"style"` in `art/palette.json`), by default *blocky shapes with detailed surfaces*: drawn at in-game size and placed at scale 1, rectangle silhouettes, flat tones (base, top face, shadow), 1 px ink outline, plus small detail in simple lines (wrinkles, seams, grain, nails, rivets, labels), colours from `art/palette.json`, at most 32 colours per prop. Read [docs/art-style.spec.md](docs/art-style.spec.md) before drawing or generating anything; props are recorded with `-Style <house style>` and checked by `tests/test_art_style.gd`.
- **Character art style:** a distinctive style can't be prompted from text: follow [characters/style/style.spec.md](characters/style/style.spec.md) (hand-drawn front view, then PixelLab rotates it, the user approves the 8-direction base pose, and only then are animations generated; the user may skip that review). Bosses are 256x256 (`"size": "boss"`).
- **Reuse assets:** every asset is a shared library item. Search `props/catalog.json`, `props/pixellab.json`, `anims/pixellab.json` and PixelLab before making anything. Never make the same thing twice (one sandwich, placed everywhere). Name and draw new assets generically, and upgrade the master in place. See rule 6 in [docs/asset-pipeline.md](docs/asset-pipeline.md).
- **Objects, not scenes:** draw or prompt one object at a time (an espresso machine, a pastry case, an empty storefront shell), never a whole scene or composite, and compose scenes from objects in a level generator (`tools/gen_<level>.py` with `tools/py/level_kit.py`, run by `./tools/gen <level>`). Big pieces are clean shells; detail goes on objects at prop size. See rule 7 in [docs/asset-pipeline.md](docs/asset-pipeline.md).
- **Brainstorm first:** a new place, character or prop family starts as `<name>.brainstorm.md` next to its spec, with reference images in `refs/` embedded in its Sources rows (`<img src="refs/s1_x.png" width="200">`, checked by `tools/check_brainstorms`), ideas, decisions and an asset plan (have / lack / prompts / budget). Format: [docs/brainstorm.md](docs/brainstorm.md); the `brainstorm` skill writes it.
- **Save pasted reference images at once, in any task:** when the user pastes a screenshot or picture of art, a place, a character or a look (not a screenshot of an error or the UI), its message carries `[Image: source: <temp path>]`, and that temp file is cleared later. First thing in the reply, run `./tools/save_ref <path> -Slug <what it shows>` with `-Dest <brainstorm>` if one covers it (else it goes to the inbox `art/refs/`), and say in one line where it went. If there's no path to copy, ask the user to save it.
- **Pilot first, then generate the finish:** new looks start as free hand-drawn sketches (`pixelart_workbench draw`) recorded with `-Stage pilot`, shown in a mock-up (`./tools/mockup <name>`, layouts in `mockups/`), and promoted (`fetch_pixellab -Promote`, stage `drawn`) only after the user approves. Spend generations after approval, never before. Levels can't use pilot sheets. A pilot gets the look about 30–40% of the way: keep it quick, and finish it with a **PixelLab generation prompted from it** (`create_image_pro_flash`: a prompt naming every defining part, the palette, a finished asset as style image, 2–3 variants, the user picks), not by polishing the drawing or detail-passing it. See [docs/pilot.spec.md](docs/pilot.spec.md) (Finishing).
- **Approved is not finished (art debt):** a promoted drawing is still programmer art. Only a recorded PixelLab generation (`fetch_pixellab -Finish <cat/name> -SourceJob <job id> -Url <png>`), a detail pass (`-DetailJob`), or the user's explicit acceptance (`-Accept "<reason>"`) makes art final. A spec whose sources use drawn art or a motion pilot (`# @motion_pilot <anim>`) lists it in `art_debt: [props:<cat/name>, motion:<anim>]` (the pre-commit hook checks it). **Run `./tools/art_debt` at the start and end of every art task and show the user the debt and its cost**; price generations with `get_pro_flash_capabilities` (or `./tools/art_debt -Price WxH` for detail passes), never a guess. Previews tag unfinished frames (orange D, magenta P). [docs/art-finish.spec.md](docs/art-finish.spec.md).
- **Collision is measured, never typed:** every solid prop and character has a rule in `props/collision.json` (`sprite` = snug to the whole graphic, `footprint` = snug width, `depth` px at the bottom). Level generators size boxes from the art (`add_prop(..., solid=True)`); `./tools/fit_collision` fits character scenes and draws `props/_preview/collision_sheet.png`; `tests/test_collision_fit.gd` fails on any shape that doesn't match its art. [docs/collision.spec.md](docs/collision.spec.md).
- Art pipeline: [docs/asset-pipeline.md](docs/asset-pipeline.md) (props, tiles, icons), [docs/props-pipeline.md](docs/props-pipeline.md) (sheets and levels) and [docs/animation-pipeline.md](docs/animation-pipeline.md) (characters). Skills: `props-pipeline`, `animation-pipeline`. Manifests: `props/pixellab.json`, `anims/pixellab.json`. Never hand-edit generated sheets, `catalog.json` or `sprite_frames.tres`.
- **Fix art on PixelLab, then re-fetch:** a small fix to a PixelLab asset is a free `pixelart_workbench edit` on the stored rotation or frame, saved back with `save_to_asset`, then pulled down with the fetch tool. Never patch downloaded copies (the next fetch undoes it, and copies drift from the master). Hand-drawn props are fixed in their recipe or a script under `props/_source/`. Rule 8 in [docs/asset-pipeline.md](docs/asset-pipeline.md).
- Shared runtime code: `characters/anim_dir.gd` (`AnimDir`, 8-direction animation picking with fallbacks) and `characters/ground_shadow.gd` (`GroundShadow`).
- **Template sync:** games made from this template pull template releases with `./tools/template_sync` (`-Check`, `-WhatIf`, `-Adopt` the first time); `template.lock.json` records the version, `template.json` lists the engine (installed by `install_tools.py`, git-ignored in games) and the game-owned files it never touches. In the template, record changes under `## Unreleased` in `CHANGELOG.md` and release with `./tools/template_release`. [docs/template-sync.md](docs/template-sync.md), skill `template-sync`.
- Web deploy: `./tools/deploy_web` (refuses art debt unless `-AllowArtDebt`, tests, Web export, butler push to the itch.io target in `.itch-game` or `$env:ITCH_GAME`).

## Specs carry their asset ids (`resource_ids`)

A spec that describes something with art (a character, enemy, NPC, prop, foliage, tile, icon, level) lists its PixelLab assets in its frontmatter, so the spec alone is enough to fetch them:

```yaml
resource_ids: [character:<uuid>, map_object:<uuid>, props:fixtures/stall]
```

| Entry | Meaning | Fetched by |
|---|---|---|
| `character:<uuid>` | PixelLab character (`anims/pixellab.json`) | `fetch_character` |
| `map_object:<uuid>` / `object:<uuid>` | one PixelLab object (`props/pixellab.json`) | `fetch_pixellab` |
| `props:<category/name>` | a whole prop sheet (many objects, or url/file frames) | `fetch_pixellab` |

- Fetch: `./tools/fetch_spec_assets -Spec <file>` (`-WhatIf` to list). Format and helpers: `tools/py/_spec_assets.py`.
- When you add art: record it in the manifest (fetch tools), then add its id to the spec whose `sources` use it. A new character gets a spec.
- **Pre-commit hook** `.githooks/pre-commit` runs `tools/check_spec_assets`. It fails if a spec's sources (`.tscn`/`.tres`/`.gd`) use a character or prop sheet its `resource_ids` don't cover, if an id isn't in a manifest, or if a character in `anims/pixellab.json` is in no spec. It prints the exact entry to add. Enable once per clone: `git config core.hooksPath .githooks`. Don't bypass it with `--no-verify`.

## Rules

- Never commit or print the PixelLab API key. Don't commit `.claude/settings.local.json` or `.godot-path`.
- Commit/push only when asked. Ask before PixelLab batches of 25+ generations.
- Keep the docs, skills and tools in sync: when a tool's behaviour changes, update the doc and skill that describe it.
