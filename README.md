# Godot AI game template

A starting point for making a 2D pixel-art game in **Godot 4** together with **Claude Code**, with all art made through **PixelLab**. It carries no game and no art. It carries the workflow: specs and fast tests, an asset pipeline that rebuilds every sprite from committed manifests, art rules that keep a whole game in one style, and Claude Code skills that know how to use all of it.

> **Starting a new game?** Copy the template, open the folder in Claude Code and say hello. Claude sees that `docs/game.md` is missing, runs the `setup-project` skill, checks your machine, interviews you about the game (name, pitch, camera, art style, palette, tone) and leaves the project set up with passing tests.

```powershell
gh repo create my-game --template rosenjcb/godot-ai --private --clone   # or download it
cd my-game
claude                                                                   # "hi, let's set this up"
```

## The stack

| Layer | What | Where |
|---|---|---|
| Engine | Godot 4.7 (GDScript, Forward+, nearest-neighbour filtering for crisp pixels) | `project.godot` |
| AI pair | Claude Code, steered by `CLAUDE.md` and project skills | `CLAUDE.md`, `.claude/skills/` |
| Art | [PixelLab](https://pixellab.ai) through its MCP server: free hand drawing (`pixelart_workbench`), objects, tilesets, characters, animations, detail passes | `props/`, `anims/`, `art/palette.json` |
| Tooling | PowerShell 7 scripts, no Python/ImageMagick/ffmpeg needed (System.Drawing does the image work) | `tools/` |
| Specs | [spec.md](https://github.com/rosenjcb/spec.md): `*.spec.md` next to the code, FR-N requirements, TC-XXXX test cases | `**/*.spec.md` |
| Tests | Built-in headless runner, game-time under `--fixed-fps 60`, script errors fail the test | `tests/` |
| Guard rails | Pre-commit hook: every spec lists the PixelLab assets its code uses | `.githooks/`, `tools/check_spec_assets.ps1` |
| Shipping | Web export + `butler` push to itch.io | `export_presets.cfg`, `tools/deploy_web.ps1` |

## How a game grows here

Every new thing goes the same way: think it through, pilot it for free, get the user's approval, and only then spend generations and write the spec-backed code.

```mermaid
flowchart LR
    I["Idea"] --> B["Brainstorm<br/>refs, ideas, decisions,<br/>asset plan"]
    B --> P["Pilot<br/>free hand drawings<br/>+ mock-up"]
    P --> A{"User<br/>approves?"}
    A -- "iterate (free)" --> P
    A -- yes --> G["Generate<br/>(paid PixelLab)"]
    A -- yes --> S["Spec<br/>FR + TC ids"]
    G --> F["Fetch into manifests<br/>sheets, SpriteFrames"]
    S --> T["Tests tagged TC-XXXX"]
    F --> L["Level generator<br/>composes objects"]
    T --> C["Code"]
    L --> R["run_tests.ps1<br/>+ pre-commit check"]
    C --> R
```

| Step | Skill / tool | Doc |
|---|---|---|
| Set up a new game | `setup-project` | [.claude/skills/setup-project](.claude/skills/setup-project/SKILL.md) |
| Brainstorm a place, character or prop family | `brainstorm` | [docs/brainstorm.md](docs/brainstorm.md) |
| Pilot, props, tiles, mock-ups, levels | `props-pipeline` | [docs/pilot.spec.md](docs/pilot.spec.md), [docs/props-pipeline.md](docs/props-pipeline.md) |
| Characters and animations | `animation-pipeline` | [docs/animation-pipeline.md](docs/animation-pipeline.md), [characters/style/style.spec.md](characters/style/style.spec.md) |
| Specs and coverage | `spec-md` (plugin) | [spec.md](https://github.com/rosenjcb/spec.md) |
| Tests | `write-tests` | [docs/testing.md](docs/testing.md) |

## Art with PixelLab

All art comes from PixelLab's MCP server, so Claude can draw, generate, inspect and import it without anyone dragging files around. Two ideas keep it under control:

1. **Manifests are the source of truth.** Every asset is an id (or a committed hand drawing) in `props/pixellab.json` or `anims/pixellab.json`. The fetch scripts download, trim, pack and build everything Godot loads, so a fresh clone can rebuild every sprite byte for byte.
2. **Draw first, generate later.** Text-to-image can't hold a house style. So the look is hand-drawn with PixelLab's free `pixelart_workbench draw` (exact rectangles from a committed recipe), reviewed in an in-game mock-up, and only then handed to the paid models to rotate, animate or add detail, which keep the drawn shapes.

```mermaid
flowchart LR
    subgraph PL["PixelLab (MCP)"]
        WB["pixelart_workbench draw<br/>free, exact"]
        DP["edit_image_pro_flash<br/>detail pass"]
        MO["create_map_object<br/>create_tiles_pro"]
        CH["create_character<br/>animate_character"]
    end
    subgraph Manifests["Committed manifests"]
        PJ["props/pixellab.json"]
        AJ["anims/pixellab.json"]
    end
    WB -- "recipe + PNG<br/>props/_source/" --> PJ
    WB -- "front view<br/>characters/style/" --> CH
    DP --> PJ
    MO --> PJ
    CH --> AJ
    PJ -- "fetch_pixellab.ps1" --> SH["props/category/name.png<br/>catalog.json<br/>contact_sheet.png"]
    AJ -- "fetch_character.ps1" --> SF["anims/Folder/<br/>sprite_frames.tres"]
    SH --> GD["Godot"]
    SF --> GD
```

### Props: pilot first

A new prop family starts as free drawings placed at scale 1 next to the real characters. The user looks at the picture; feedback costs nothing. Only approved art goes into levels or on to paid generations.

```mermaid
sequenceDiagram
    actor U as User
    participant C as Claude
    participant P as PixelLab
    participant R as Repo
    C->>R: search catalog + manifests (reuse first)
    C->>P: pixelart_workbench draw (free)
    P-->>C: drawing + recipe
    C->>R: fetch_pixellab.ps1 -Stage pilot
    C->>R: mockups/name.json → tools/mockup.ps1
    C->>U: mock-up PNG
    U-->>C: feedback
    C->>P: redraw (free), re-render
    U-->>C: approved
    C->>R: fetch_pixellab.ps1 -Promote
    opt detail or variants
        C->>U: cost estimate (ask before 25+)
        C->>P: detail pass / generate
        C->>R: -Rebuild (same frame index)
    end
    C->>R: tools/gen_level.ps1 places it
```

### Characters: base pose first

A character is a hand-drawn front view that PixelLab rotates into 8 directions. The user approves that base pose before any animation is bought, because every animation inherits the pose's flaws and costs several times more.

```mermaid
sequenceDiagram
    actor U as User
    participant C as Claude
    participant P as PixelLab
    participant R as Repo
    C->>P: draw front view (free)
    C->>U: front view in a mock-up
    U-->>C: ok
    C->>P: create_character v3 from the drawing (~2 gen)
    C->>U: 8-rotation sheet
    U-->>C: approve base pose (or "skip review")
    C->>P: animate 1 direction (1 gen)
    C->>P: inspect (free), then 7 more directions
    C->>R: fetch_character.ps1 → SpriteFrames
    C->>R: anchor, collision fit, spec resource_ids
```

### Fixing art

A stray pixel or a wrong colour is never a regeneration and never a patch on the downloaded PNG (the next fetch would undo it). It's a free exact edit on PixelLab's stored copy, saved back, then re-fetched; hand-drawn props are fixed in their recipe.

```mermaid
flowchart LR
    L["find pixels by colour<br/>in the local copy"] --> E["pixelart_workbench edit<br/>patch_pixels (free)"]
    E --> S["save_to_asset<br/>(PixelLab master)"]
    S --> F["re-fetch"]
    F --> G["git status:<br/>only fixed frames changed"]
```

## Rules that keep it consistent

- **One camera:** everything drawn from the same view (default 3/4 view). [docs/perspective.spec.md](docs/perspective.spec.md)
- **One style:** one palette, one outline, art at scale 1, a colour budget, checked by tests. [docs/art-style.spec.md](docs/art-style.spec.md)
- **Reuse assets:** one master per thing, upgraded in place, used everywhere. [docs/asset-pipeline.md](docs/asset-pipeline.md) rule 6
- **Objects, not scenes:** prompt and draw single objects; compose scenes in a level generator. Rule 7
- **Collision is measured, never typed:** every box is derived from the art by a per-asset rule. [docs/collision.spec.md](docs/collision.spec.md)
- **Spend carefully:** ask before 25+ generations, test one direction first, approval before generations.

## Specs and tests

Behaviour lives in `*.spec.md` files next to the code. Each spec has numbered requirements (`FR-1`…) and a QA table of test cases with stable ids (`TC-AB12`). Each test carries its id, so coverage is checkable.

```mermaid
flowchart LR
    SP["feature.spec.md<br/>FR-1..N, TC-XXXX<br/>resource_ids"] --> TS["tests/test_feature.gd<br/>## [TC-XXXX] Given…when…then"]
    TS --> RN["./tests/run_tests.ps1<br/>headless, --fixed-fps 60"]
    SP --> HK["pre-commit:<br/>check_spec_assets.ps1"]
    RN --> OK{"pass?"}
    HK --> OK
    OK -- yes --> CM["commit"]
```

```powershell
./tests/run_tests.ps1             # all tests, headless (exit code 1 on failure)
./tests/run_tests.ps1 collision   # filter by file, test name, or TC id
./tests/run_tests.ps1 -NoImport   # skip the import when no art or class_name changed
npx @rosenjcb/spec-md lint .      # validate the specs
```

- **Fast by design:** `--fixed-fps 60` makes `await wait(2.0)` simulate two seconds in milliseconds, and `spawn()`/`scene()` load each scene once per run. Keep the whole suite in seconds. [docs/testing.md](docs/testing.md)
- **Honest:** a script error during a test fails it, a file that doesn't compile fails, a hung test times out.
- **Art is tested too:** palette use, colour budget, outlines, recipes, pilots kept out of levels, character sizes, shadows, and every collision shape against its pixels. The checks loop over the manifests, so an empty project passes and every new asset is covered.

## Layout

```
CLAUDE.md                     how Claude works in this repo (read first)
docs/                         pipeline docs and the art specs; game.md once set up
.claude/skills/               setup-project, brainstorm, props-pipeline, animation-pipeline, write-tests
art/palette.json              master palette + house style id + PixelLab view
props/                        pixellab.json (manifest), catalog.json, collision.json, sheets, _source/ drawings, _preview/
anims/                        pixellab.json (manifest), one folder per character (generated)
characters/                   AnimDir, GroundShadow, style/ (character style spec, front-view recipes)
mockups/                      mock-up layouts and renders (pilot review)
tools/                        fetch, pack, collision, level kit, mock-up, deploy, spec asset checks
tests/                        runner, TestCase, art and pipeline tests, fixtures/
.githooks/pre-commit          spec ↔ asset check
```

## Requirements

- Windows with PowerShell 7 (`pwsh`). The image tools use `System.Drawing`.
- Godot 4.7. The tools find it through `$env:GODOT`, a `.godot-path` file in the root (git-ignored), or `godot` on PATH.
- Claude Code, with the PixelLab MCP server connected (your own API key; never commit it).
- Optional: the [spec-md](https://github.com/rosenjcb/spec.md) Claude Code plugin; `butler` for itch.io deploys.
- Once per clone: `git config core.hooksPath .githooks`.
