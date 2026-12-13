---
name: template-sync
description: Bring a game made from the godot-ai template up to date with a newer template release (tools/template_sync), adopt the template in a game that has no template.lock.json yet, resolve the merge conflicts a sync leaves, and (in the template repo) cut a release with tools/template_release. Use when the user asks to update, sync or upgrade from the template, asks whether the template has changed, mentions template.lock.json, CHANGELOG.md releases, or wants to publish a template release.
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `SKILL.game.md` next to it: read that too if it exists; it wins where the two disagree.

# Template sync

The how and why: [docs/template-sync.md](../../../docs/template-sync.md). Read it first.

## In a game

The template's **engine** (`tools/*`, the test runner: `engine` in `template.json`) is installed from the locked release by `install_tools.py` and git-ignored, never committed or edited in the game. Its **base** files (every markdown file it ships: `CLAUDE.md`, docs, skills, specs: `base`) are installed the same way (git-ignored, never edited, never merged), and the game's additions and overrides live in its own extension next to each (`docs/art-style.spec.md` → `docs/art-style.game.spec.md`, `SKILL.md` → `SKILL.game.md`, `CLAUDE.md` → `CLAUDE.game.md`). Everything else is **content**, committed and merged. A clone with no `tools/` folder needs `python3 install_tools.py` (Windows `python`) first. A game that needs a tool changed gets the fix in the template (then a release and a sync) or adds a tool file of its own; never edit an installed engine file (the next install refuses, or overwrites with `-Force`).

1. **No `template.lock.json`?** Adopt first: `./tools/template_sync -Adopt` (or, if the game has no sync script yet, run the template clone's copy with `-Root .`). Show the user the three closest commits it lists; if the best match is weak (well under half the files), ask whether they know the commit the game was made from (`-Adopt -Base <sha>`). Commit the lock only if the user agrees.
2. `./tools/template_sync -Check`: tell the user the current and newest versions and summarise the template commits in between.
3. The tree must be clean. If it isn't, ask the user whether to commit or stash their work; never discard it.
4. `-WhatIf`, then the sync. Report the summary: updated, added, removed, merged, conflicts, kept, and the engine install (files installed, engine files taken out of git).
   - **The sync stops on edited installed files** (the first sync to 2.0.0 stops on every markdown file the game customised): for each, read the game's diff against the template version it came from (`git diff refs/template/tags/<locked version> HEAD -- <file>`), write only the game's part into the extension the sync names (additions as they are; changed rules as explicit overrides: "Replaces the Canvas row: …", "Replaces FR-2: …"; a game spec's own FR/TC ids get a `G` so they don't clash), resolving leftover `<<<<<<<` markers from older syncs on the way (keep the game's decisions, in the extension). Game text in `CLAUDE.md` (title, pitch, rules) goes to `CLAUDE.game.md`. Only once every edit has its extension, sync with `-Force`: never use it to skip this, or the game's rules silently drop out of what Claude reads.
   - `python3 install_tools.py -Check` afterwards: every installed file matches, and it lists the extensions.
5. **Conflicts** (`git grep -n '^<<<<<<<'`, content files only: code and tests): resolve each one by reading both sides. Keep the game's own content (names, rules, style decisions from `docs/game.md`) and take the template's new mechanics (tool flags, new steps, new checks). When it's unclear which side the user wants, ask. A `<file>.template` (binary conflict) means: compare, keep one, delete the other.
6. Read the new CHANGELOG sections and do every **Action** (often: a new check now fails on the game's files; fix the game's files, not the check).
7. Run `./tests/run_tests`, `./tools/check_spec_assets`, `./tools/check_brainstorms`. Offer the commit `Sync with the godot-ai template vX.Y.Z`; commit only when the user says so.

## In the template

- Every change a game would notice gets a line under `## Unreleased` in CHANGELOG.md, with an **Action** line when games must do something after syncing.
- A new game-owned file (one each game fills in for itself) goes into `exclude` in `template.json`.
- Base files (the markdown) hold what every game shares; never one game's look, sizes or cast. A new base markdown file starts with the "Template base file" line naming its extension (copy it from any doc). Renaming or removing one orphans games' extensions: the CHANGELOG **Action** says where they move.
- Release only when the user asks: `./tools/template_release -Version vX.Y.Z -WhatIf`, show it, then without `-WhatIf`. It pushes, so it needs the user's go-ahead.
