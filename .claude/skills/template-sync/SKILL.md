---
name: template-sync
description: Bring a game made from the godot-ai template up to date with a newer template release (tools/template_sync), adopt the template in a game that has no template.lock.json yet, resolve the merge conflicts a sync leaves, and (in the template repo) cut a release with tools/template_release. Use when the user asks to update, sync or upgrade from the template, asks whether the template has changed, mentions template.lock.json, CHANGELOG.md releases, or wants to publish a template release.
---

# Template sync

The how and why: [docs/template-sync.md](../../../docs/template-sync.md). Read it first.

## In a game

The template's **engine** (`tools/*`, the test runner: `engine` in `template.json`) is installed from the locked release by `install_tools.py` and git-ignored, never committed or edited in the game; everything else is **content**, committed and merged. A clone with no `tools/` folder needs `python3 install_tools.py` (Windows `python`) first. A game that needs a tool changed gets the fix in the template (then a release and a sync) or adds a tool file of its own; never edit an installed engine file (the next install refuses, or overwrites with `-Force`).

1. **No `template.lock.json`?** Adopt first: `./tools/template_sync -Adopt` (or, if the game has no sync script yet, run the template clone's copy with `-Root .`). Show the user the three closest commits it lists; if the best match is weak (well under half the files), ask whether they know the commit the game was made from (`-Adopt -Base <sha>`). Commit the lock only if the user agrees.
2. `./tools/template_sync -Check`: tell the user the current and newest versions and summarise the template commits in between.
3. The tree must be clean. If it isn't, ask the user whether to commit or stash their work; never discard it.
4. `-WhatIf`, then the sync. Report the summary: updated, added, removed, merged, conflicts, kept, and the engine install (files installed, engine files taken out of git).
5. **Conflicts** (`git grep -n '^<<<<<<<'`): resolve each one by reading both sides. Keep the game's own content (names, rules, style decisions from `docs/game.md`) and take the template's new mechanics (tool flags, new steps, new checks). When it's unclear which side the user wants, ask. A `<file>.template` (binary conflict) means: compare, keep one, delete the other.
6. Read the new CHANGELOG sections and do every **Action** (often: a new check now fails on the game's files; fix the game's files, not the check).
7. Run `./tests/run_tests`, `./tools/check_spec_assets`, `./tools/check_brainstorms`. Offer the commit `Sync with the godot-ai template vX.Y.Z`; commit only when the user says so.

## In the template

- Every change a game would notice gets a line under `## Unreleased` in CHANGELOG.md, with an **Action** line when games must do something after syncing.
- A new game-owned file (one each game fills in for itself) goes into `exclude` in `template.json`.
- Release only when the user asks: `./tools/template_release -Version vX.Y.Z -WhatIf`, show it, then without `-WhatIf`. It pushes, so it needs the user's go-ahead.
