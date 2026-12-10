# Godot AI game template

A Godot 4.7 game built with Claude Code. Windows, PowerShell 7 tools in `tools/`. All art comes from the PixelLab MCP server.

## New project? Set it up first

**If `docs/game.md` doesn't exist, this is a fresh copy of the template and nothing about the game is decided yet.** Before any feature, art or code, run the `setup-project` skill ([.claude/skills/setup-project/SKILL.md](.claude/skills/setup-project/SKILL.md)): it checks the machine (Godot path, git hooks, PixelLab MCP, spec-md), interviews the user about the game (name, pitch, camera, art style, palette, content rules), writes `docs/game.md`, and gets the project into a working state with passing tests. Greet the user, say the project isn't set up yet, and offer to start. If `docs/game.md` exists but the tools can't find Godot, run only the skill's machine checks.

Once `docs/game.md` exists, read it before designing anything: it holds the pitch, pillars, setting, cast, yardsticks and content rules.

## The stack

- Godot: found by `tools/godot.ps1` (`$env:GODOT`, else `.godot-path` in the root, else `godot` on PATH). Run `--headless --path . --import` after new art (the test script does it).
- Tests: `./tests/run_tests.ps1` (seconds, plus import; `-NoImport` to skip the import). Every feature has a `*.spec.md` next to its code (FR-N requirements, TC-XXXX test cases); tests carry `## [TC-XXXX]` tags. How to write them, and how to keep them fast (game logic in static helpers, `spawn()`/`scene()` never `load().instantiate()`, game-time waits under `--fixed-fps`): [docs/testing.md](docs/testing.md), skill `write-tests`. Specs follow [spec.md](https://github.com/rosenjcb/spec.md) (skill `spec-md`).
- **Camera perspective:** everything is drawn from one camera, by default the 3/4 view (PixelLab `view="low top-down"`, `"view"` in `art/palette.json`; floors flat from above; outdoor buildings show their roof, indoor levels use the cutaway; props face the camera, never diagonal; characters and loose props get a `GroundShadow`). Rules and reasons: [docs/perspective.spec.md](docs/perspective.spec.md). Check new art against it before placing it.
- **Art style (every asset):** one house style (`"style"` in `art/palette.json`), by default *blocky shapes with detailed surfaces*: drawn at in-game size and placed at scale 1, rectangle silhouettes, flat tones (base, top face, shadow), 1 px ink outline, plus small detail in simple lines (wrinkles, seams, grain, nails, rivets, labels), colours from `art/palette.json`, at most 32 colours per prop. Read [docs/art-style.spec.md](docs/art-style.spec.md) before drawing or generating anything; props are recorded with `-Style <house style>` and checked by `tests/test_art_style.gd`.
- **Character art style:** a distinctive style can't be prompted from text: follow [characters/style/style.spec.md](characters/style/style.spec.md) (hand-drawn front view, then PixelLab rotates it, the user approves the 8-direction base pose, and only then are animations generated; the user may skip that review). Bosses are 256x256 (`"size": "boss"`).
- **Reuse assets:** every asset is a shared library item. Search `props/catalog.json`, `props/pixellab.json`, `anims/pixellab.json` and PixelLab before making anything. Never make the same thing twice (one sandwich, placed everywhere). Name and draw new assets generically, and upgrade the master in place. See rule 6 in [docs/asset-pipeline.md](docs/asset-pipeline.md).
- **Objects, not scenes:** draw or prompt one object at a time (an espresso machine, a pastry case, an empty storefront shell), never a whole scene or composite, and compose scenes from objects in a level generator (`tools/gen_<level>.ps1` with `tools/level_kit.ps1`). Big pieces are clean shells; detail goes on objects at prop size. See rule 7 in [docs/asset-pipeline.md](docs/asset-pipeline.md).
- **Brainstorm first:** a new place, character or prop family starts as `<name>.brainstorm.md` next to its spec, with reference images in `refs/`, ideas, decisions and an asset plan (have / lack / prompts / budget). Format: [docs/brainstorm.md](docs/brainstorm.md); the `brainstorm` skill writes it.
- **Pilot first:** new looks start as free hand drawings (`pixelart_workbench draw`) recorded with `-Stage pilot`, shown in a mock-up (`./tools/mockup.ps1 <name>`, layouts in `mockups/`), and promoted (`fetch_pixellab.ps1 -Promote`) only after the user approves. Spend generations after approval, never before. Levels can't use pilot sheets. See [docs/pilot.spec.md](docs/pilot.spec.md).
- **Collision is measured, never typed:** every solid prop and character has a rule in `props/collision.json` (`sprite` = snug to the whole graphic, `footprint` = snug width, `depth` px at the bottom). Level generators size boxes from the art (`Add-Prop -Solid`); `./tools/fit_collision.ps1` fits character scenes and draws `props/_preview/collision_sheet.png`; `tests/test_collision_fit.gd` fails on any shape that doesn't match its art. [docs/collision.spec.md](docs/collision.spec.md).
- Art pipeline: [docs/asset-pipeline.md](docs/asset-pipeline.md) (props, tiles, icons), [docs/props-pipeline.md](docs/props-pipeline.md) (sheets and levels) and [docs/animation-pipeline.md](docs/animation-pipeline.md) (characters). Skills: `props-pipeline`, `animation-pipeline`. Manifests: `props/pixellab.json`, `anims/pixellab.json`. Never hand-edit generated sheets, `catalog.json` or `sprite_frames.tres`.
- **Fix art on PixelLab, then re-fetch:** a small fix to a PixelLab asset is a free `pixelart_workbench edit` on the stored rotation or frame, saved back with `save_to_asset`, then pulled down with the fetch tool. Never patch downloaded copies (the next fetch undoes it, and copies drift from the master). Hand-drawn props are fixed in their recipe or a script under `props/_source/`. Rule 8 in [docs/asset-pipeline.md](docs/asset-pipeline.md).
- Shared runtime code: `characters/anim_dir.gd` (`AnimDir`, 8-direction animation picking with fallbacks) and `characters/ground_shadow.gd` (`GroundShadow`).
- Web deploy: `./tools/deploy_web.ps1` (tests, Web export, butler push to the itch.io target in `.itch-game` or `$env:ITCH_GAME`).

## Specs carry their asset ids (`resource_ids`)

A spec that describes something with art (a character, enemy, NPC, prop, foliage, tile, icon, level) lists its PixelLab assets in its frontmatter, so the spec alone is enough to fetch them:

```yaml
resource_ids: [character:<uuid>, map_object:<uuid>, props:fixtures/stall]
```

| Entry | Meaning | Fetched by |
|---|---|---|
| `character:<uuid>` | PixelLab character (`anims/pixellab.json`) | `fetch_character.ps1` |
| `map_object:<uuid>` / `object:<uuid>` | one PixelLab object (`props/pixellab.json`) | `fetch_pixellab.ps1` |
| `props:<category/name>` | a whole prop sheet (many objects, or url/file frames) | `fetch_pixellab.ps1` |

- Fetch: `./tools/fetch_spec_assets.ps1 -Spec <file>` (`-WhatIf` to list). Format and helpers: `tools/spec_assets.ps1`.
- When you add art: record it in the manifest (fetch tools), then add its id to the spec whose `sources` use it. A new character gets a spec.
- **Pre-commit hook** `.githooks/pre-commit` runs `tools/check_spec_assets.ps1`. It fails if a spec's sources (`.tscn`/`.tres`/`.gd`) use a character or prop sheet its `resource_ids` don't cover, if an id isn't in a manifest, or if a character in `anims/pixellab.json` is in no spec. It prints the exact entry to add. Enable once per clone: `git config core.hooksPath .githooks`. Don't bypass it with `--no-verify`.

## Rules

- Never commit or print the PixelLab API key. Don't commit `.claude/settings.local.json` or `.godot-path`.
- Commit/push only when asked. Ask before PixelLab batches of 25+ generations.
- Keep the docs, skills and tools in sync: when a tool's behaviour changes, update the doc and skill that describe it.
