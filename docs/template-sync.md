# Keeping a game up to date with the template

A game is made from this template with "Use this template" (or `gh repo create --template`). That gives the game a fresh history with no link back, so `git merge` can't bring in template fixes. Instead the template publishes **releases** (git tags `X.Y.Z` or `vX.Y.Z`; the tools accept both, with GitHub release pages and [CHANGELOG.md](../CHANGELOG.md)), and each game pulls them with `tools/template_sync`, which merges file by file.

```mermaid
flowchart LR
    T["template repo<br/>main"] -- "template_release<br/>tag vX.Y.Z + notes" --> R["release vX.Y.Z"]
    R -- "template_sync<br/>fetch into refs/template/*" --> G["game working tree<br/>3-way merge per file"]
    L["template.lock.json<br/>(last synced commit = base)"] --> G
    G --> V["review diff, resolve conflicts,<br/>run tests, commit"]
    V --> L
```

## The files

| File | Where | What |
|---|---|---|
| `template.json` | template (synced to games) | The template's git URL and branch, and `exclude`: game-owned files that are never synced (`README.md`, `project.godot`, `art/palette.json`, the asset manifests, `docs/game.md`…). Every other file the template tracks is template-owned. |
| `template.lock.json` | each game (committed) | The template commit the game last synced to (`commit`, `version`), the repo, the date, and `skip`: the game's own list of paths (wildcards allowed) never to sync, for files it has taken over for good. |
| `CHANGELOG.md` | template (synced) | What each release changed, and under **Action** what a game must do after syncing. |
| `tools/template_sync` | template (synced) | Adopt, check and sync. |
| `tools/template_release` | template only | Cut a release. |

## In a game

```powershell
./tools/template_sync -Check      # current version, newest release, the template commits in between
./tools/template_sync -WhatIf     # what a sync would do, file by file; writes nothing
./tools/template_sync             # sync to the newest release
./tools/template_sync -Version v1.2.0   # or a given release
./tools/template_sync -Ref main         # or the template's main branch, between releases
```

The tree must be clean first (commit or stash; `-Force` overrides), so the sync is a diff of its own. Then, per template-owned file:

| Your copy | Result |
|---|---|
| same as the new version | nothing |
| an unedited copy of *any* earlier template version | replaced by the new one |
| edited by you, the template didn't change it | kept |
| edited by you, the template changed it too | three-way merge (`git merge-file`, base = the locked commit). Overlapping edits are left as `<<<<<<< yours` / `>>>>>>> template vX` markers |
| deleted by the template | deleted, unless you edited it (kept, reported) |
| deleted by you | stays deleted (reported if the template changed it) |
| binary, changed on both sides | yours kept; the template's written next to it as `<file>.template` |

Files the game added itself, and the excluded and skipped ones, are never touched. Nothing is committed. After a sync:

1. Read the new CHANGELOG sections, especially **Action**.
2. Resolve conflicts: `git grep -n '^<<<<<<<'`; delete any `*.template` file once handled.
3. Review `git diff`, run `./tests/run_tests`, `./tools/check_spec_assets` and `./tools/check_brainstorms`.
4. Commit: `Sync with the godot-ai template vX.Y.Z` (the lock is part of it).

The template's commits are fetched into `refs/template/*`, outside the game's branches and tags, so they never get pushed with the game.

### The first time: adopt

A game made before sync existed has no lock and no sync script. Run the template's copy against it once:

```sh
<path to the template clone>/tools/template_sync -Root . -Adopt      # in the game's folder (bash, zsh or PowerShell)
```

`-Adopt` compares the game with every commit on the template's main branch, lists the three closest (files identical / files in that commit), and records the best one in `template.lock.json` without changing anything else. If you know the commit the game was made from, give it: `-Adopt -Base <sha or tag>`. Commit the lock, then sync as above (the first sync brings `tools/template_sync` into the game).

The setup skill adopts a new game right after setup, so new games start with a lock.

### Taking a file over

When a game rewrites a template file completely (a different art style spec, say), add it to `skip` in `template.lock.json` so syncs stop merging into it. Its future template changes are then yours to port by hand; the CHANGELOG says when that matters.

## In the template: releasing

```powershell
./tools/template_release -Version v1.1.0 -WhatIf
./tools/template_release -Version v1.1.0
```

Write the changes under `## Unreleased` in CHANGELOG.md as you go, with an **Action** line for anything a game must do after syncing (a new check that may fail, a tool to re-run, a renamed file). The release script checks the tree is clean and pushed, runs the tests and checks, turns Unreleased into `## vX.Y.Z (date)`, commits, tags, pushes, and creates the GitHub release with `gh` if it is installed (the pushed tag is all a sync needs).

Versioning: **major** when games must change their own files to keep working (a manifest format, a renamed tool or folder), **minor** for new tools, checks and docs, **patch** for fixes.

Rules for template changes that sync well:

- Keep game-specific content out of template-owned files; put it in `docs/game.md` and the excluded files.
- When a template file must be customised per game (CLAUDE.md, the art specs), keep the customisable part in a clearly marked section, so merges touch different lines.
- A new game-owned file goes into `exclude` in `template.json` in the same release that adds it.
