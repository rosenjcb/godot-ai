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
| Tooling | Python 3.8+ scripts (packages in `tools/requirements.txt`, installed into `.venv` by the launchers), each with a bash launcher (macOS/Linux) and a `.ps1` launcher (Windows): `./tools/<name>` everywhere | `tools/`, `tools/py/` |
| Specs | [spec.md](https://github.com/rosenjcb/spec.md): `*.spec.md` next to the code, FR-N requirements, TC-XXXX test cases | `**/*.spec.md` |
| Tests | Built-in headless runner, game-time under `--fixed-fps 60`, script errors fail the test | `tests/` |
| Guard rails | Pre-commit hook: every spec lists the PixelLab assets its code uses and the programmer art it still carries (`art_debt`); every brainstorm shows its reference images | `.githooks/`, `tools/check_spec_assets`, `tools/check_brainstorms` (and `tools/save_ref`, which saves pasted reference images before their temp files go) |
| PixelLab project | Every asset a game makes is filed in the game's PixelLab folder and tagged `<game>` + `pilot`/`in-game`/`unused`, so games sharing an account stay apart; manifest entries record the game | `art/pixellab_project.json`, `tools/check_pixellab_project`, [docs/pixellab-project.spec.md](docs/pixellab-project.spec.md) |
| Art debt | Every prop frame records whether it is PixelLab work or still programmer art; `art_debt` reports and prices what is left, previews tag it, deploys refuse it | `tools/art_debt`, [docs/art-finish.spec.md](docs/art-finish.spec.md) |
| Updates | Template releases (tags + CHANGELOG), pulled into games with a per-file three-way merge | `template.json`, `tools/template_sync`, [docs/template-sync.md](docs/template-sync.md) |
| Shipping | Web export + `butler` push to itch.io | `export_presets.cfg`, `tools/deploy_web` |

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
    L --> R["run_tests<br/>+ pre-commit check"]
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
2. **Sketch first, generate the finish.** The look is sketched with PixelLab's free `pixelart_workbench draw` (exact shapes from a committed recipe) and reviewed in an in-game mock-up. A sketch gets about 30–40% of the way, so once it is approved the finished asset is generated by the paid models from a prompt built on it, pinned to the game's palette and a finished asset as style image. Characters are rotated and animated from their drawn front view.

```mermaid
flowchart LR
    subgraph PL["PixelLab (MCP)"]
        WB["pixelart_workbench draw<br/>free, exact"]
        DP["create_image_pro_flash<br/>finish from the pilot"]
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
    PJ -- "fetch_pixellab" --> SH["props/category/name.png<br/>catalog.json<br/>contact_sheet.png"]
    AJ -- "fetch_character" --> SF["anims/Folder/<br/>sprite_frames.tres"]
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
    C->>R: fetch_pixellab -Stage pilot
    C->>R: mockups/name.json → tools/mockup
    C->>U: mock-up PNG
    U-->>C: feedback
    C->>P: redraw (free), re-render
    U-->>C: approved
    C->>R: fetch_pixellab -Promote (stage drawn = art debt)
    C->>R: tools/gen_level places it, spec lists art_debt
    C->>U: tools/art_debt: what is unfinished, priced
    opt finish (ask before 25+)
        C->>P: create_image_pro_flash prompted from the pilot (palette, style image, 2-3 seeds)
        C->>U: variants beside the pilot
        U-->>C: pick
        C->>R: fetch_pixellab -Finish -SourceJob (same frame index)
    end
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
    C->>R: fetch_character → SpriteFrames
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

## Staying up to date with the template

Games made from the template keep getting its fixes and new tools. The template is released as tagged versions with a [CHANGELOG](CHANGELOG.md); a game pulls one with:

```powershell
./tools/template_sync -Check     # whats new since this games version
./tools/template_sync            # merge the newest release in (nothing is committed)
```

The template's markdown (CLAUDE.md, docs, skills, specs) is installed like the tools (git-ignored, never merged): a game extends each file with its own `<name>.game.md` next to it (`CLAUDE.game.md`, `docs/art-style.game.spec.md`…), so there is nothing to reconcile. Code files you never edited are replaced, code files you edited are three-way merged, and game-owned files (`README.md`, `project.godot`, the palette and manifests, `docs/game.md`) are never touched. `template.lock.json` records the version. A game made before this existed adopts once with `-Adopt`. Details: [docs/template-sync.md](docs/template-sync.md).

## Rules that keep it consistent

- **One camera:** everything drawn from the same view (default 3/4 view). [docs/perspective.spec.md](docs/perspective.spec.md)
- **One style, the game's own:** the template carries the machinery (one palette, one outline, art at scale 1, a colour budget, checked by tests: [docs/art-style.spec.md](docs/art-style.spec.md)); each game picks its look at setup from presets or its own words, kept in game-owned files (`docs/house-style.md`, and `style_prompt`, the words every PixelLab prompt ends with, in `art/palette.json`).
- **Reuse assets:** one master per thing, upgraded in place, used everywhere. [docs/asset-pipeline.md](docs/asset-pipeline.md) rule 6
- **Objects, not scenes:** prompt and draw single objects; compose scenes in a level generator. Rule 7
- **Collision is measured, never typed:** every box is derived from the art by a per-asset rule. [docs/collision.spec.md](docs/collision.spec.md)
- **Spend carefully:** ask before 25+ generations, test one direction first, approval before generations.

## Specs and tests

Behaviour lives in `*.spec.md` files next to the code. Each spec has numbered requirements (`FR-1`…) and a QA table of test cases with stable ids (`TC-AB12`). Each test carries its id, so coverage is checkable.

```mermaid
flowchart LR
    SP["feature.spec.md<br/>FR-1..N, TC-XXXX<br/>resource_ids"] --> TS["tests/test_feature.gd<br/>## [TC-XXXX] Given…when…then"]
    TS --> RN["./tests/run_tests<br/>headless, --fixed-fps 60"]
    SP --> HK["pre-commit:<br/>check_spec_assets"]
    RN --> OK{"pass?"}
    HK --> OK
    OK -- yes --> CM["commit"]
```

```powershell
./tests/run_tests             # all tests, headless (exit code 1 on failure)
./tests/run_tests collision   # filter by file, test name, or TC id
./tests/run_tests -NoImport   # skip the import when no art or class_name changed
npx @rosenjcb/spec-md lint .      # validate the specs
```

- **Fast by design:** `--fixed-fps 60` makes `await wait(2.0)` simulate two seconds in milliseconds, and `spawn()`/`scene()` load each scene once per run. Keep the whole suite in seconds. [docs/testing.md](docs/testing.md)
- **Honest:** a script error during a test fails it, a file that doesn't compile fails, a hung test times out.
- **Art is tested too:** palette use, colour budget, outlines, recipes, pilots kept out of levels, every frame's finish and each spec's art debt, character sizes, shadows, and every collision shape against its pixels. The checks loop over the manifests, so an empty project passes and every new asset is covered.

## Layout

```
CLAUDE.md                     how Claude works in this repo (read first; the template's base instructions)
CLAUDE.game.md                this game's own instructions (imported by CLAUDE.md)
docs/                         pipeline docs and the art specs; game.md and house-style.md once set up
.claude/skills/               setup-project (with styles.md, the house style presets), brainstorm, props-pipeline, animation-pipeline, write-tests, template-sync
art/palette.json              master palette + house style id, style_prompt, character_prompt + PixelLab view
art/pixellab_project.json     the game's PixelLab folder and tag (made at setup; game-owned)
art/pixellab_prices.json      detail-pass prices (from get_pro_flash_capabilities), for art_debt
props/                        pixellab.json (manifest), catalog.json, collision.json, sheets, _source/ drawings, _preview/
anims/                        pixellab.json (manifest), one folder per character (generated)
characters/                   AnimDir, GroundShadow, style/ (character style spec, front-view recipes)
mockups/                      mock-up layouts and renders (pilot review)
tools/                        launchers: <name> (bash) and <name>.ps1 (Windows); gen_<level>.py level generators
tools/py/                     the tools themselves (Python 3.8+): fetch, pack, collision, level kit, mock-up, deploy, checks, sync
tests/                        runner, TestCase, art and pipeline tests, fixtures/
.githooks/pre-commit          spec ↔ asset check, brainstorm image check
template.json, CHANGELOG.md   template sync: game-owned files, release notes
```

## Requirements

- Windows, macOS or Linux with **Python 3.8 or newer** and git. The tools are Python scripts in `tools/py/` (their packages, `tools/requirements.txt`, go into the project's `.venv` on first use: the launchers do it; no ImageMagick). Run them as `./tools/<name>` from bash, zsh or PowerShell: the extensionless file is the bash launcher, the `.ps1` is the PowerShell one, and both start the same script. They find Python as `$PYTHON`, `python3`, `python` or `py -3`.
- Godot 4.7. The tools find it through `$GODOT`, a `.godot-path` file in the root (git-ignored), or `godot` on PATH.
- Claude Code, with the PixelLab MCP server connected (your own API key; never commit it).
- Optional: the [spec-md](https://github.com/rosenjcb/spec.md) Claude Code plugin; `butler` for itch.io deploys.
- Once per clone: `git config core.hooksPath .githooks`. In a game made from the template, also `python3 install_tools.py` (Windows: `python install_tools.py`): games don't commit the template's tools, they install them at the release pinned in `template.lock.json` ([docs/template-sync.md](docs/template-sync.md)).
