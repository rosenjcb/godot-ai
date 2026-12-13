---
type: Spec
title: "Spec: Every PixelLab asset belongs to its game"
description: Games that share a PixelLab account keep their assets apart; each game has a PixelLab folder and a tag, every asset it makes is filed and tagged pilot, in-game or unused, and the manifests record the game on every entry
sources: [../tools/py/_project.py, ../tools/py/check_pixellab_project.py, ../tools/py/fetch_character.py, ../tools/py/fetch_pixellab.py, ../art/pixellab_project.gd]
tests: [../tests/test_pixellab_project.gd]
tags: [art, pipeline, pixellab, workflow]
timestamp: 2026-12-12T00:00:00Z
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `pixellab-project.game.spec.md` next to it: read that too if it exists; it wins where the two disagree.

# Every PixelLab asset belongs to its game

Several games made from this template can share one PixelLab account. Everything they generate lands in one flat library, so without labels nobody can tell which game a character or object belongs to, or whether it is in use, a discarded pilot or an old version. So every game has a PixelLab identity, and every asset it makes is filed under it and tagged with its status, at the moment it is made.

## The identity: `art/pixellab_project.json`

```json
{ "name": "Kpop Dog Walkers", "folder_id": "41dcd56d-a9dc-4f96-9854-7da9eae8df46", "tag": "kpop-dog-walkers" }
```

- `name`: the game's name, as its PixelLab folder is called.
- `folder_id`: the PixelLab project the game's assets are filed in (`add_to_project`). A folder (`manage_project(action="create_folder")`), or the game's PixelLab *game* project if it has one (`list_projects` shows both).
- `tag`: the game's slug (lowercase words joined by `-`, at most 50 characters), put on every character and object it makes.

The file is game-owned (`template.json` `exclude`): `template_sync` never touches it, and the template itself has none. The `setup-project` skill writes it.

## Why both a folder and tags

A folder groups assets on the PixelLab website. The MCP list calls can't filter by folder, only by tag (`list_characters(tags=...)`, `list_objects(tags=...)`), so Claude needs the tags; people browsing the website need the folder. A folder holds an asset once: filing it again is harmless.

## Status tags

Every character and object the game makes carries `[<game tag>, <status>]`, plus any tags it had:

| Status | When |
|---|---|
| `pilot` | Right after it is made: a candidate, a test direction, a variant the user hasn't picked. |
| `in-game` | It is recorded in `anims/pixellab.json` or `props/pixellab.json` (by `fetch_character` / `fetch_pixellab`). |
| `unused` | It was replaced (a new version, a variant not picked) or dropped (`fetch_pixellab -Remove`, an entry's id changed). Never deleted. |

`update_character_tags` and `update_object_tags` **replace** the whole set: read the asset's tags first (`list_characters` / `list_objects` show them), keep the others, drop the old status, add the new one. Images, tiles and other assets without tags are only filed in the folder.

## Every generation, every time

Right after any PixelLab call that makes a stored asset (`create_character`, `create_map_object`, `create_1_direction_object`, `create_object_pro_flash`, `create_tiles_pro`, `create_topdown_tileset`, Pro Flash or other image jobs that save a gallery image, `import_object`, ...), once its id is known:

1. `add_to_project(project_id=<folder_id>, asset_id=<id>)`.
2. Characters and objects: tag them `[<tag>, "pilot"]` (with any tags they had).

When it is recorded in a manifest, retag it `in-game`; when it is replaced or dropped, retag it `unused`. Animations, states and edits live inside their character or object: no extra calls. Free hand drawings (`pixelart_workbench draw`) are not library assets until saved as one.

## The manifests

`fetch_character -Id` and `fetch_pixellab -Id` write `"project": "<tag>"` on each entry they record (and warn, writing none, when the game has no identity). `./tools/check_pixellab_project` checks the identity and that every manifest entry carries this game's tag. **The tools can't see PixelLab folders or tags:** they download with the public download URLs and have no API key, so the check is offline and the filing and tagging are MCP calls the skills make. `-List` prints the PixelLab assets the manifests use (characters, objects, and the jobs behind generated files) and the calls that file and tag them; `-Fix` writes the tag on every entry once that is done.

The check runs at the start and end of every art task (the pipeline skills), not in the pre-commit hook; `tests/test_pixellab_project.gd` fails on a manifest entry without the tag once the game has an identity.

## Backfill (an existing game)

Once per game made before this rule, or whose assets were never filed. Free calls only; nothing is deleted.

1. **Identity.** `list_projects`: reuse the game's folder or game project if one has its name, else `manage_project(action="create_folder", name=<game name>)`. Write `art/pixellab_project.json`.
2. **What the game uses.** `./tools/check_pixellab_project -List`. File each asset in the folder and tag each character and object `[<tag>, "in-game"]` (keeping its other tags). Then `./tools/check_pixellab_project -Fix` and run it again with no option: it must pass.
3. **The rest of the account.** Page through `list_characters` and `list_objects` (50 at a time), skipping what is already tagged with this game's tag or another game's. Propose which belong to this game by name and description (older versions, pilots, test directions of its characters and props), as a list with ids, and **ask the user**. Tag only those the user confirms as `[<tag>, "unused"]` and file them in the folder. Never touch an asset the user didn't confirm, and never delete one.

### Definitions

- Identity: `art/pixellab_project.json`, the game's PixelLab name, project id and tag.
- Game tag: the identity's `tag`, the game's slug.
- Status tag: `pilot`, `in-game` or `unused`.
- Manifest entry: a character in `anims/pixellab.json`, or one frame of a group in `props/pixellab.json`.

## In Scope

- The identity file, the `project` field of manifest entries, `tools/check_pixellab_project`, and the filing and tagging steps the skills take.

## Out of Scope

- Moving or deleting assets on PixelLab; sharing one asset between games (it keeps its first folder; add the second game's tag beside the first).

### Functional Requirements

| ID   | Requirement |
|------|-------------|
| FR-1 | A valid identity has a non-empty `name`, a uuid `folder_id`, and a `tag` that is a slug of at most 50 characters and not a status tag |
| FR-2 | A manifest entry belongs to the game when its `project` is the game tag |
| FR-3 | When the game has an identity, every entry of `anims/pixellab.json` and `props/pixellab.json` belongs to the game |
| FR-4 | `fetch_character -Id` and `fetch_pixellab -Id` write the game tag as `project` on the entries they record |
| FR-5 | `check_pixellab_project` fails on an invalid identity, on manifest entries without the identity, and on entries that don't belong to the game; `-Fix` sets `project` on every entry |

### QA Test Cases

| Test ID | Requirement | Scenario | Expected Outcome |
|---------|-------------|----------|------------------|
| TC-PP1I | FR-1 | Check a good identity, and ones with an empty name, a bad folder id, a non-slug tag, a status tag, and a non-object | Only the good one has no problems |
| TC-PP2E | FR-2 | Check entries with this game's tag, none, and another game's tag | Only the first has no problem |
| TC-PP3M | FR-3 | Read this project's identity and manifests | With an identity, it is valid and every entry has its tag; with none, nothing is checked |
| TC-PP4F | FR-4, FR-5 | In a copy of the project with an identity, record a prop with `fetch_pixellab -Id`, remove the entry's `project`, run `check_pixellab_project`, then `-Fix` | The recorded entry had the tag; the check fails without it and passes after `-Fix` (manual) |
