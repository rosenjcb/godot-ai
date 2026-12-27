---
type: Spec
title: "Spec: Art finish and art debt"
description: Every prop frame records whether it is PixelLab work or still programmer art; specs admit the unfinished art they use, priced in generations; checks, the deploy gate and markers keep it visible
sources: [../tools/py/_finish.py, ../tools/py/art_debt.py, ../tools/py/check_spec_assets.py, ../tools/py/fetch_pixellab.py, ../tools/py/pack_props.py, ../tools/py/deploy_web.py, ../art/art_finish.gd, ../tools/mockup_scene/mockup_builder.gd, ../art/pixellab_prices.json]
tests: [../tests/test_art_finish.gd]
tags: [art, pipeline, pixellab, workflow]
timestamp: 2026-12-10T00:00:00Z
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `art-finish.game.spec.md` next to it: read that too if it exists; it wins where the two disagree.

# Art finish and art debt

Hand drawings are free, so every new look starts as one ([pilot.spec.md](pilot.spec.md)). Once the user approves the look, the drawing goes into levels. But an approved drawing is still **programmer art**: a sketch that gets the look about 30–40% of the way, waiting for its finish, a PixelLab generation prompted from it ([pilot.spec.md](pilot.spec.md), Finishing). If nothing records that, approving the look and finishing the art become the same step, the finishing generation sits under "out of scope" with no owner, and the game ships with placeholder art that passes every style test (it was drawn to follow the same rules).

So the pipeline records the **finish** of every frame. Only a recorded PixelLab pass, or the user's explicit decision, makes art final. Unfinished art in the game is **art debt**: it has to be written down in the spec that uses it, it is priced in generations, it is tagged on every preview, and it blocks a release until it is paid or shipped on purpose.

```mermaid
flowchart LR
    P["pilot<br/>hand drawing,<br/>awaiting approval"] -- "user approves<br/>fetch_pixellab -Promote" --> D["drawn<br/>approved programmer art<br/>= ART DEBT"]
    D -- "generated from the pilot<br/>-Finish -SourceJob" --> FG2["final: generated"]
    D -. "detail pass (fixes, not the way to finish)<br/>-Finish -DetailJob" .-> F["final: detailed"]
    D -- "user keeps the drawing<br/>-Finish -Accept reason" --> A["final: accepted"]
    G["PixelLab object / tile<br/>map_object, object,<br/>-SourceJob"] --> FG["final: generated"]
```

## Finishes

| Finish | Recorded as (`props/pixellab.json` entry) | PixelLab work? | Debt? |
|---|---|---|---|
| generated | `kind` `map_object`/`object`, or `"stage": "final"` + `"source_job": "<job id>"` (PixelLab made the whole image, e.g. a tile kept as a url) | yes | no |
| detailed | `"stage": "final"` + `"detail_job": "<job id>"` or a list of ids (a detail pass on the approved drawing) | yes | no |
| accepted | `"stage": "final"` + `"accepted": "<reason>"` (the user decided the drawing is final art: a shadow blob, a 2-tone kerb) | no | no |
| drawn | `"stage": "drawn"` (approved, still programmer art) | no | **yes** |
| pilot | `"stage": "pilot"` (awaiting approval; mock-ups only, never levels) | no | **yes** |

A sheet is as finished as its least finished frame. A hand-made entry (`kind` `file`/`url`) always says its stage; `final` with no `detail_job`, `source_job` or `accepted` is an error, not a shortcut.

## Commands

| Step | Command |
|---|---|
| Record a pilot | `./tools/fetch_pixellab -Key <cat/name> -Id file-<cat>-<name> -Kind file -Url <png> -NoTrim -Stage pilot -Style <style> -Recipe <recipe>` |
| Approve it | `./tools/fetch_pixellab -Promote <cat/name>` (pilot → **drawn**, not final) |
| Finish it | generate it from the approved pilot ([pilot.spec.md](pilot.spec.md), Finishing: a prompt naming every part, the palette, a finished asset as style image, 2–3 seeds, the user picks), place the pick on the pilot's canvas on the same ground row, then `./tools/fetch_pixellab -Finish <cat/name> -Frame N -SourceJob <job id> -Url <png>` (the frame is replaced in place, the group re-packed) |
| Detail it (fixes only) | a PixelLab detail pass (`edit_image_pro_flash` on the drawing, or on objects cut out of it with `./tools/detail_pass cut`), `./tools/detail_pass apply` to put it back on the drawing, then `./tools/fetch_pixellab -Finish <cat/name> -Frame N -DetailJob <job id> -Url <detailed png>` (the frame is replaced in place, the group re-packed) |
| Keep the drawing | only when the user says so: `./tools/fetch_pixellab -Finish <cat/name> [-Frame N] -Accept "<why, who, when>"` |
| See the debt | `./tools/art_debt` (`-All` lists every sheet's finish) |
| Price a size | `./tools/art_debt -Price 288x200` |
| Older manifest | `./tools/art_debt -Migrate -WhatIf`, then without `-WhatIf` |

## Art debt in specs

A spec whose `sources` (`.tscn`, `.tres`, `.gd`) use a drawn or pilot sheet, or fake an animation in code, lists it in its frontmatter next to `resource_ids`:

```yaml
art_debt: [props:street/awning, props:street/shop_shell, motion:jump]
```

- `props:<category/name>`: an unfinished sheet the sources use.
- `motion:<anim>`: a motion pilot ([pilot.spec.md](pilot.spec.md)), tagged in the `.gd` file on the line that fakes it: `# @motion_pilot jump`.

The pre-commit hook (`tools/check_spec_assets`) fails when a spec's sources use debt it doesn't list, and when it lists debt that has been paid (the sheet is final now) or is no longer used. So the list is always exact: what the spec admits is what the game carries.

## Pricing

A debt is priced from `art/pixellab_prices.json`: the Pro Flash edit cost by image area, read from PixelLab's free `get_pro_flash_capabilities(operation="edit", width, height)`. Images over 256 px a side are detailed in pieces, each priced. Plans and brainstorms quote these numbers (`./tools/art_debt -Price WxH`, or the capabilities tool itself), never a guess. When the file's `checked` date is over 30 days old, or PixelLab's `revision` has changed, `art_debt` says so: refresh it by asking the capabilities tool for a few sizes per tier.

## Where the debt shows

- `./tools/art_debt`: an inventory of all frames by finish (PixelLab vs hand), then the debt per spec, files using debt no spec covers, untagged motion pilot comments, and the total in generations. The brainstorm and props skills run it at the start and end of every art task and show it to the user.
- The contact sheet (`props/_preview/contact_sheet.png`): unfinished frames have a dashed outline and a corner tag, orange **D** (drawn) or magenta **P** (pilot); each row's label counts them.
- Mock-ups (`./tools/mockup`): the same tags on drawn and pilot sprites and floors (`"tag_unfinished": false` for a clean picture).
- `./tools/deploy_web` refuses to publish while game files use unfinished art or motion pilots, or while any debt of the game's own is owed (a game tool `tools/py/<kind>_debt.py` with `deploy_debt()`); `-AllowDebt` ships a playtest on purpose (`-AllowArtDebt`, its old name, still works).
- The test run prints the debt of each level scene.

### Definitions

- Finish: generated, detailed, accepted, drawn or pilot, worked out from a manifest entry's `kind`, `stage`, `detail_job`, `source_job` and `accepted` (`tools/py/_finish.py`, `art/art_finish.gd`).
- Unfinished: drawn or pilot.
- Art debt: unfinished sheets and motion pilots used by game files.
- Game files: `.tscn`, `.tres` and `.gd` files outside `tests/`, `tools/`, `mockups/`, `build/` and `addons/`.

The tools enforce the rest (not covered by Godot tests): `fetch_pixellab -Promote` turns pilot into drawn, never final, and refuses a hand-made entry without a stage; only `-Finish` with a job id or an acceptance makes one final; every pack refuses a manifest with finish problems; `deploy_web` refuses a build with art debt unless given `-AllowArtDebt`.

## In Scope

- The `stage`, `detail_job`, `source_job` and `accepted` fields of `props/pixellab.json`; `fetch_pixellab -Stage/-Promote/-Finish`.
- The `art_debt` frontmatter, its pre-commit check, `tools/art_debt`, `art/pixellab_prices.json`, the deploy gate and the preview tags.

## Out of Scope

- Characters: they come from PixelLab (`anims/pixellab.json`); their missing animations are motion pilots.
- How a finish is prompted ([pilot.spec.md](pilot.spec.md), Finishing) and what it must look like ([art-style.spec.md](art-style.spec.md) rule 7, and the game's [house-style.md](house-style.md)).

### Functional Requirements

| ID   | Requirement |
|------|-------------|
| FR-1 | Every `props/pixellab.json` entry has a valid finish: PixelLab objects have no unfinished stage; a hand-made entry has a stage, and `final` only with `detail_job`, `source_job` or `accepted` |
| FR-2 | The finish rules give generated, detailed, accepted, drawn or pilot as in the table above, and a sheet is as finished as its least finished frame |
| FR-3 | Every spec's `art_debt` lists exactly the unfinished sheets and tagged motion pilots its sources use |
| FR-4 | Every unfinished sheet a level scene (`main.tscn`, `levels/**.tscn`) uses is in some spec's `art_debt`, and the test run prints each level's debt |
| FR-5 | `art/pixellab_prices.json` has a revision, a checked date and edit tiers rising in area and cost |
| FR-6 | Mock-ups tag drawn and pilot sprites (and only those) unless the layout sets `"tag_unfinished": false` |

### QA Test Cases

| Test ID | Requirement | Scenario | Expected Outcome |
|---------|-------------|----------|------------------|
| TC-AF1E | FR-1 | Read every entry of `props/pixellab.json` | Each has no finish problem |
| TC-AF2F | FR-2 | Work out the finish of a PixelLab object, a pilot, a drawn entry, final entries with a detail job, a source job and an acceptance, a final entry with no proof, and a mixed group | generated, pilot, drawn, detailed, generated, accepted; no proof is drawn and a problem; the group is drawn |
| TC-AF3D | FR-3 | Read every spec's sources and `art_debt` | Each unfinished sheet and motion pilot used is listed, and each listed item is used and unfinished |
| TC-AF4L | FR-4 | Read `main.tscn` and every `.tscn` under `levels/` | Each unfinished sheet used is in some spec's `art_debt`; the debt is printed |
| TC-AF5P | FR-5 | Parse `art/pixellab_prices.json` | It has a checked date and revision, and its tiers rise in area and cost |
| TC-AF6M | FR-6 | Build a mock-up with a drawn sprite and a finished one, then again with `tag_unfinished` false | One tag, then none |
