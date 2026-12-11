# Changelog

Template releases, newest first. Games made from the template update with `./tools/template_sync` ([docs/template-sync.md](docs/template-sync.md)); this file comes along, so a game can read what each release changed. Write what a game has to *do* after syncing (re-run a tool, fix a check that now fails) under **Action**.

## Unreleased

The first release: the baseline that games adopt.

- Template sync: `template.json` (what the template owns), `tools/template_sync` (adopt, check, sync with three-way merges), `template.lock.json` in each game, `tools/template_release` for the template's maintainers. [docs/template-sync.md](docs/template-sync.md)
- Brainstorms show their reference images: each Sources row embeds its image (`<img src="refs/s1_x.png" width="200">`), and `tools/check_brainstorms` (pre-commit) fails on a refs/ image that isn't shown, a broken or web embed, or an image that is only linked. [docs/brainstorm.md](docs/brainstorm.md)
- **Python tools, every OS.** Every tool is now a Python 3.8+ script in `tools/py/` (standard library only: no pip installs, no ImageMagick), and **Python 3.8+ is a requirement**. Each tool has two launchers that only start it with the same options: `tools/<name>` (bash, macOS and Linux) and `tools/<name>.ps1` (Windows). `./tools/<name>` works from bash, zsh and PowerShell. The PNG work (`tools/py/_png.py`) gives the same pixels as before: on 1,504 PNGs the hashes match, a full taglit rebuild repacked 46 sheets with identical pixels and `catalog.json`, and 928 re-imported character frames and 13 `sprite_frames.tres` matched the PowerShell tools. Re-encoded PNGs (repacked sheets, fitted animation frames) differ in bytes, not pixels. `tools/godot` also finds Godot's macOS app bundle; `deploy_web` no longer assumes a Windows butler path.
- **Level generators are Python:** `tools/gen_<level>.py` with `from level_kit import Level`, run with `./tools/gen <level>` (API in `tools/py/level_kit.py`, example in [docs/props-pipeline.md](docs/props-pipeline.md)). The output `.tscn` is the same as the PowerShell kit's for the same calls. `tools/level_kit.ps1`, `collision.ps1`, `spec_assets.ps1` and `image.ps1` are gone.
- `fetch_character -Rename` takes `Long_prompt_folder=Fall,Other=Run` instead of a PowerShell hashtable. Options are case-insensitive and also accepted as `--kebab-case`; `-Help` prints a tool's usage.
- The mock-up scene moved from `tools/mockup/` to `tools/mockup_scene/` (the bash launcher is `tools/mockup`). The pre-commit hook runs the bash launchers, which Git runs on Windows too.
- Docs, skills and diagrams name tools without their extension (`./tools/fetch_pixellab`).
- Everything before: PixelLab asset pipeline, specs with `resource_ids`, fast headless tests, level kit, collision fitting, animation anchoring, skills.

**Action:** install Python 3.8+ if `python3 --version` (Windows: `python --version`) fails. Port any `tools/gen_<level>.ps1` to `tools/gen_<level>.py` (the calls map one to one: `Add-Prop 'k#0' x y 'P' -Solid` becomes `lv.add_prop('k#0', x, y, 'P', solid=True)`) and check that the regenerated `.tscn` matches. Then run `./tools/check_brainstorms` and embed the images it lists in your brainstorms' Sources rows; write not-yet-saved references as code (`` `refs/s9_x.png` ``) with a To do.
