# Keeping a game up to date with the template

A game is made from this template with "Use this template" (or `gh repo create --template`). That gives the game a fresh history with no link back, so `git merge` can't bring in template fixes. Instead the template publishes **releases** (git tags `X.Y.Z` or `vX.Y.Z`; the tools accept both, with GitHub release pages and [CHANGELOG.md](../CHANGELOG.md)), and each game pulls them with `tools/template_sync`, which merges file by file.

## Engine and content

The template ships two kinds of files, and a game treats them differently:

| | What | In a game |
|---|---|---|
| **Engine** | The tools: `tools/*` (Python in `tools/py/`, the launchers, the mock-up scene) and the test runner (`tests/run_tests*`, `tests/test_case.gd`). The patterns are `engine` in `template.json`. | **Installed, not committed.** `install_tools.py` writes them at the release pinned in `template.lock.json` and lists them in a managed block of `.gitignore`, like packages pinned by a lock file. Never edited in the game: a fix goes upstream into the template, and a game extends the engine with files of its own (`tools/gen_<level>.py`, its own tools), which it commits. |
| **Content** | CLAUDE.md, docs, skills, specs, runtime scripts (`characters/anim_dir.gd`, `art/art_finish.gd`…), the feature tests, `.githooks/`, `install_tools.py` | **Committed, merged on sync.** Games customise these (CLAUDE.md, the art specs), Godot needs the runtime scripts to build, and Claude reads the docs and skills, so they live in the game and syncs three-way merge them. |

**After cloning a game:** `python3 install_tools.py` (Windows: `python install_tools.py`) installs the engine and sets up `.venv`, the tools' Python environment with the packages in `tools/requirements.txt` (git-ignored; the launchers also set it up on first use, and update it when the list changes); the pre-commit hook installs the engine too when it is missing. It needs the template repo once, to fetch the pinned release. `-WhatIf` shows what it would do; engine files edited by hand stop it unless `-Force`.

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
| `template.json` | template (synced to games) | The template's git URL and branch, `engine`: the tools, installed into games and git-ignored there, and `exclude`: game-owned files that are never synced (`README.md`, `project.godot`, `art/palette.json`, `art/pixellab_project.json`, `docs/house-style.md`, the asset manifests, `docs/game.md`…). Every other file the template tracks is template-owned content. |
| `install_tools.py` | template (synced) | Installs the engine at the locked release (standalone: Python and git only, so it works on a fresh clone). |
| `template.lock.json` | each game (committed) | The template commit the game last synced to (`commit`, `version`), the repo, the date, and `skip`: the game's own list of paths (wildcards allowed) never to sync, for files it has taken over for good. |
| `CHANGELOG.md` | template (synced) | What each release changed, and under **Action** what a game must do after syncing. |
| `tools/template_sync` | engine (installed) | Adopt, check and sync. |
| `tools/template_release` | template only | Cut a release. |

## In a game

```powershell
./tools/template_sync -Check      # current version, newest release, the template commits in between
./tools/template_sync -WhatIf     # what a sync would do, file by file; writes nothing
./tools/template_sync             # sync to the newest release
./tools/template_sync -Version v1.2.0   # or a given release
./tools/template_sync -Ref main         # or the template's main branch, between releases
```

The tree must be clean first (commit or stash; `-Force` overrides), so the sync is a diff of its own. The engine is installed from the new release (engine files the game had committed are staged as removed from git and stay on disk, ignored). Then, per content file:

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

`-Adopt` compares the game with every commit on the template's main branch, lists the three closest (files identical / files in that commit), and records the best one in `template.lock.json` without changing anything else. If you know the commit the game was made from, give it: `-Adopt -Base <sha or tag>`. Then sync as above, with `-Force` if the new lock is the only uncommitted file: the first sync brings `install_tools.py`, installs the engine, and takes the engine files the game had committed out of git.

The setup skill adopts a new game right after setup and runs `install_tools.py`, so new games start with a lock and without the engine in their history.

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
