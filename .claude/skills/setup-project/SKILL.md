---
name: setup-project
description: Turn this template into a new game, or set up a new machine for an existing one. Interviews the user (name, pitch, genre, camera, art style, palette, tone and content rules), writes docs/game.md, renames the Godot project, writes the house style (a preset from styles.md or their own) and palette, records the Godot path, enables the git hooks, checks the PixelLab MCP server and the spec-md skill, runs the tests, and points at the first brainstorm. Use when docs/game.md doesn't exist (a fresh copy of the template), when the user says "set up", "new game", "start a project", "init", or when the tools can't find Godot.
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `SKILL.game.md` next to it: read that too if it exists; it wins where the two disagree.

# Set up a project from the template

**A project is new when `docs/game.md` doesn't exist.** Then nothing about the game is decided yet: no name, no pitch, no art. Don't start building features or art; run this setup first. It is a conversation, not a script: ask, record the answers, and keep every decision in the files below so the next session knows it.

Do the machine checks (step 1) quietly, then the interview. Ask a few questions at a time (AskUserQuestion when available), offer the template defaults as the recommended option, and accept "you decide" (then pick the default and say so).

## 1. Machine checks (every new clone or machine)

| Check | How | If missing |
|---|---|---|
| Template tools | `tools/py/_common.py` exists | A game installs the template's tools instead of committing them: `python3 install_tools.py` (Windows: `python install_tools.py`). Needs Python (below) and the template repo once. |
| Godot 4 | `./tools/godot` prints the path | Ask for the exe path and write it to `.godot-path` (git-ignored). Also set `godotTools.editorPath.godot4` in `.vscode/settings.json` if they use VS Code. |
| Git hooks | `git config core.hooksPath` is `.githooks` | `git config core.hooksPath .githooks` (the pre-commit spec/asset check) |
| PixelLab MCP | a `mcp__pixellab__*` tool exists (e.g. `get_balance`) | Tell the user to add the PixelLab MCP server (https://pixellab.ai, MCP docs) to Claude Code with their API key, and never to commit the key. Art work waits until it is connected; setup can continue. |
| House style | `docs/game.md` exists, `art/palette.json` has `"style_prompt"` and `"character_prompt"`, and `docs/house-style.md` exists | A game made before these: pick the preset that matches its art in [styles.md](styles.md) (or write its own) and add the missing pieces as step 5 of section 3 says; `./tests/run_tests art_style` checks the prompts. |
| PixelLab project | `docs/game.md` exists and `./tools/check_pixellab_project` passes | No `art/pixellab_project.json` in an existing game: do the Backfill in [docs/pixellab-project.spec.md](../../../docs/pixellab-project.spec.md) once the MCP server is connected (free calls; ask the user before tagging anything not in the manifests). Other failures: it prints what to fix. |
| spec-md | the `spec-md` skill is listed, or `npx @rosenjcb/spec-md --help` works | Point at https://github.com/rosenjcb/spec.md (Claude Code plugin + `npx @rosenjcb/spec-md lint .`). Specs still work as plain markdown without it. |
| Python 3.8+ | `python3 --version` (Windows: `python --version`) | The tools are Python scripts on every OS; their packages (`tools/requirements.txt`) go into `.venv` on first use, which needs the network once. Install Python: Windows `winget install Python.Python.3.12` (turn off the Microsoft Store `python` alias if it opens the Store), macOS `xcode-select --install` or `brew install python`, Linux the package manager's `python3`. |
| Import + tests | `./tests/run_tests` | Fix before going on: the template passes on a fresh copy. |

If `docs/game.md` already exists, stop after this table: it's an existing project on a new machine.

## 2. The interview (fresh template only)

Ask, in roughly this order. Each answer goes to the file in the right column.

| Topic | Ask | Template default | Goes to |
|---|---|---|---|
| Name | The game's name (and a short code name for files, if different) | none: must ask | `project.godot` `config/name`, `docs/game.md`, `README.md` title, `CLAUDE.game.md` title |
| Pitch | One or two sentences: what the player does and why it's fun | none: must ask | `docs/game.md` |
| Genre and camera | Top-down free movement, side-scroller, isometric, … | top-down, 3/4 view (`low top-down`) | `docs/perspective.spec.md`, `art/palette.json` `"view"` |
| Art style | Pick a preset from [styles.md](styles.md) (`blocky`, `flat`, …), tune it, or describe their own. Show each preset's "In a line" and, if they have references, compare | none: must ask (no preset is the default) | `art/palette.json` `"style"`, `"style_prompt"`, `"character_prompt"`; `docs/house-style.md`; `docs/game.md` "Art direction" |
| Buildings and interiors | How the inside of buildings is shown ([occlusion.spec.md](../../../levels/occlusion.spec.md)): **room scenes** (the door loads the building's own level), **occlusion** (small buildings open in place, everything fades when the player is behind it), or **both** (small ones open in place, big many-roomed ones load a room scene). Skip for games without buildings | room scenes; suggest both for towns and compounds | `docs/game.md` "Art direction" |
| Palette | Mood, setting colours, any colours they love or hate | the starter palette in `art/palette.json` | `art/palette.json` (named colours, `ink` required; base / `_l` / `_d` tones) |
| Characters | Who the player is; size (128 px default, bosses 256) | 128 px cast | `docs/game.md` (cast), later the character pipeline |
| Setting | Where and when; real or invented places | none | `docs/game.md` |
| Tone and content rules | Humour, violence, real people or brands (parody?), languages | invent businesses and people; no real brands | `docs/game.md` "Content rules" |
| Controls | Keyboard/mouse/gamepad; the core verbs | WASD + arrows move | `project.godot` input map, `docs/game.md` |
| Platforms | Desktop, web (itch.io?) | Web export preset included | `export_presets.cfg`; itch target in `.itch-game` (`<user>/<game>`) for `tools/deploy_web` |
| Budget | PixelLab plan / monthly generations; the batch size that needs a go-ahead | ask before 25+ | `CLAUDE.game.md` rules |

## 3. Write it down

1. **`docs/game.md`** from [game.template.md](game.template.md): fill every section from the answers; write "Undecided" rather than inventing. This file's existence marks the project as set up.
2. **`project.godot`**: `config/name`. Replace the placeholder label in `main.tscn` with an empty world (or the first real scene once there is one). If the game's text will use a script beyond Latin, Greek and Cyrillic (Korean, Japanese, Chinese, Hebrew, Arabic...), give it a font with a fallback for that script now and point `[gui] theme/custom_font` at it ([ui/fonts/fonts.spec.md](../../../ui/fonts/fonts.spec.md) FR-3): a web build has no system fonts and shows that text as boxes.
3. **`CLAUDE.game.md`** (never `CLAUDE.md`: it is the template's base file, installed and git-ignored in a game, and imports this one): the game's name as the title, a one-line pitch pointing at `docs/game.md`, a camera line if the camera changed, and project-specific rules (content rules, budget). Keep it short: the facts live in `docs/game.md`.
4. **`README.md`**: the title and a one-paragraph pitch at the top; keep the stack and workflow sections.
5. **House style** (game-owned files only; the template's art docs are base files and stay as they are): from the chosen preset in [styles.md](styles.md), write `"style"`, `"style_prompt"` and `"character_prompt"` into `art/palette.json`, and write `docs/house-style.md` from the skeleton there with the preset's rules (tuned as agreed). Never put style words into `docs/art-style.spec.md`, `characters/style/style.spec.md`, `docs/pilot.spec.md`, `CLAUDE.md` or the skills: they point at `style_prompt` and `docs/house-style.md`. If the camera changed, set `"view"` and write the game's camera rules into `docs/perspective.game.spec.md` (the extension of the base `docs/perspective.spec.md`, which stays as it is). Any other change to a template rule (a different character canvas, no outline, a different colour budget) goes the same way, into the `.game` extension next to the base doc ([docs/template-sync.md](../../../docs/template-sync.md)); adjust the tests (`tests/test_art_style.gd`, `test_style.gd`, `test_perspective.gd`) only where a shared rule really changed.
6. **Palette**: write the agreed colours to `art/palette.json`, each named; keep `ink`.
7. **PixelLab project** (needs the MCP server; free calls): games can share one PixelLab account, so each files its assets under its own name ([docs/pixellab-project.spec.md](../../../docs/pixellab-project.spec.md)). `list_projects`: if a folder or game project already has the game's name, reuse its id; else `manage_project(action="create_folder", name=<game name>)`. Write `art/pixellab_project.json`: `{ "name": <game name>, "folder_id": <its id>, "tag": <the game's slug, lowercase words joined by "-"> }`. Never copy the git clone URLs `list_projects` prints (they hold a token). If the MCP server isn't connected yet, do this step when it is, before any art.
8. Run `./tests/run_tests`, `./tools/check_spec_assets` and `./tools/check_pixellab_project`. All must pass.
9. **Template lock and engine**: `./tools/template_sync -Adopt` records which template release the game was made from in `template.lock.json`, so later template releases can be synced in (`template-sync` skill, [docs/template-sync.md](../../../docs/template-sync.md)). Then `python3 install_tools.py`: it takes the template's tools and markdown (engine and base) out of git, keeps them on disk and git-ignores them, so the game commits only its own work (with `CLAUDE.game.md` and any `.game` extensions) and the template's code content. Commit both with the setup.
10. Offer to commit ("Initial setup: <name>") but commit only if the user says so.

## 4. First steps after setup

Suggest, don't start:

1. **Brainstorm the first place or the player character** (`brainstorm` skill): references, ideas, the asset plan.
2. **Pilot the look**: hand-draw 3–5 key props and the player's front view, mock them up together (`./tools/mockup`), and get the user's approval before any paid generation.
3. **Specs before code**: each feature gets a `*.spec.md` (spec-md skill) with FR/TC ids, and tests tagged with them (`write-tests` skill).

## Rules

- Never commit `.godot-path`, `.claude/settings.local.json` or any API key.
- Don't spend PixelLab generations during setup.
- Never tag, move or delete PixelLab assets the user hasn't confirmed belong to this game.
- Record decisions as the user's only when they made them; mark your own picks as defaults in `docs/game.md`.
