> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `template-sync.game.md` next to it: read that too if it exists; it wins where the two disagree.

# Keeping a game up to date with the template

A game is made from this template with "Use this template" (or `gh repo create --template`). That gives the game a fresh history with no link back, so `git merge` can't bring in template fixes. Instead the template publishes **releases** (git tags `X.Y.Z` or `vX.Y.Z`; the tools accept both, with GitHub release pages and [CHANGELOG.md](../CHANGELOG.md)), and each game pulls them with `tools/template_sync`, which merges file by file.

## Engine, base and content

The template ships three kinds of files, and a game treats them differently:

| | What | In a game |
|---|---|---|
| **Engine** | The tools: `tools/*` (Python in `tools/py/`, the launchers, the mock-up scene) and the test runner (`tests/run_tests*`, `tests/test_case.gd`). The patterns are `engine` in `template.json`. | **Installed, not committed.** `install_tools.py` writes them at the release pinned in `template.lock.json` and lists them in a managed block of `.gitignore`, like packages pinned by a lock file. Never edited in the game: a fix goes upstream into the template, and a game extends the engine with files of its own (`tools/gen_<level>.py`, its own tools), which it commits. |
| **Base** | The template's markdown: `CLAUDE.md`, `CHANGELOG.md`, `docs/*.md`, the skills (`.claude/skills/*`), the specs (`docs/*.spec.md`, `characters/style/style.spec.md`…). The patterns are `base` in `template.json` (`*.md`, less `exclude`). | **Installed, not committed**, exactly like the engine: same `.gitignore` block, never edited in the game, and a sync installs the new release's copy instead of merging. The game extends each one with its own file next to it (below), so there is never anything to reconcile. Claude reads them from disk; search tools that honour `.gitignore` skip them, so open them by path (`CLAUDE.md` links them all). |
| **Content** | Runtime scripts (`characters/anim_dir.gd`, `art/art_finish.gd`…), the feature tests, `.githooks/`, `install_tools.py` | **Committed, merged on sync.** Godot needs the runtime scripts to build and games may tune the tests, so syncs three-way merge them. |

### Extending a base file: `<name>.game.md`

A game never edits a base file. To add to it or change what it says, the game writes its own file **next to it, with `.game` before the extension**:

| Base file (the template's) | The game's extension |
|---|---|
| `CLAUDE.md` | `CLAUDE.game.md` (imported at the end of `CLAUDE.md`, so Claude always loads it) |
| `docs/art-style.spec.md` | `docs/art-style.game.spec.md` |
| `characters/style/style.spec.md` | `characters/style/style.game.spec.md` |
| `docs/asset-pipeline.md` | `docs/asset-pipeline.game.md` |
| `.claude/skills/props-pipeline/SKILL.md` | `.claude/skills/props-pipeline/SKILL.game.md` |

- Every base file starts with a line saying so and naming its extension; `CLAUDE.md` tells Claude to read a base file's extension whenever it reads the base, and that **the extension wins** where they disagree.
- An extension holds only the game's part: its additions, and its overrides stated as such ("Replaces the Canvas row: 64x64", "Replaces FR-2"). It doesn't copy the base, so the template's later improvements to the rest of the file arrive untouched.
- A `.game.spec.md` is a spec of its own (frontmatter, FR/TC ids that don't clash with the base's, e.g. `FR-G1`, `TC-STG1`), so its test cases are tagged and covered like any other.
- Extensions, `CLAUDE.game.md` and the game-owned starters (`docs/game.md`, `docs/house-style.md`, `art/palette.json`) are in `exclude` (`*.game.md`, `*.game.spec.md`): no sync touches them.
- Game-specific skills and docs that extend nothing are simply the game's own files (`.claude/skills/<game skill>/`, `docs/<topic>.md`).
- An edited engine or base file stops the next install or sync (`-Force` overwrites), naming the extension a markdown edit belongs in. `python3 install_tools.py -Check` lists edited installed files and the game's extensions, and warns about extensions whose base file no longer exists (the template renamed or removed it: the CHANGELOG says where it went).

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
| `template.json` | template (synced to games) | The template's git URL and branch, `engine` (the tools) and `base` (the markdown): installed into games and git-ignored there, and `exclude`: game-owned files that are never synced (`README.md`, `project.godot`, `art/palette.json`, `art/pixellab_project.json`, `docs/house-style.md`, the asset manifests, `docs/game.md`…). Every other file the template tracks is template-owned content. |
| `install_tools.py` | template (synced) | Installs the engine and base files at the locked release (standalone: Python and git only, so it works on a fresh clone). |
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

The tree must be clean first (commit or stash; `-Force` overrides), so the sync is a diff of its own. The engine is installed from the new release (engine files the game had committed are staged as removed from git and stay on disk, ignored). Base files are installed the same way; if the game edited an installed file, the sync stops before writing anything and names the `.game` file each markdown edit belongs in (move the edit there, then sync with `-Force`). Then, per content file:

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

A base file is never taken over or skipped: write its `.game` extension instead, even when it replaces most of the base (a different character style, say), and the template's fixes to the rest still arrive. `skip` in `template.lock.json` is for content files (code, tests) a game has rewritten completely: syncs stop merging into them, and their future template changes are yours to port by hand; the CHANGELOG says when that matters.

### Moving to base files (the first sync to 2.0.0)

Before 2.0.0 the markdown was content, committed and merged on sync, and games edited it. The first sync to 2.0.0 or later stops on every markdown file the game edited. For each one: diff it against the template version it came from (`git diff refs/template/tags/<locked version> HEAD -- <file>` after a `-Check`, which fetches the template), and write the game's part (its additions and overrides, not the template's text) into the extension the sync names. Resolve any leftover `<<<<<<<` markers from earlier syncs on the way (they are the reason for this change). `CLAUDE.md` becomes the template's: the game's title, pitch and rules go to `CLAUDE.game.md`. Then sync with `-Force`: it installs the template's markdown over the edited copies, takes them out of git (staged as removed, git-ignored) and the game's versions stay in its history.

## In the template: releasing

```powershell
./tools/template_release -Version v1.1.0 -WhatIf
./tools/template_release -Version v1.1.0
```

Write the changes under `## Unreleased` in CHANGELOG.md as you go, with an **Action** line for anything a game must do after syncing (a new check that may fail, a tool to re-run, a renamed file). The release script checks the tree is clean and pushed, runs the tests and checks, turns Unreleased into `## vX.Y.Z (date)`, commits, tags, pushes, and creates the GitHub release with `gh` if it is installed (the pushed tag is all a sync needs).

Versioning: **major** when games must change their own files to keep working (a manifest format, a renamed tool or folder), **minor** for new tools, checks and docs, **patch** for fixes.

Rules for template changes that sync well:

- Keep game-specific content out of template files; put it in `docs/game.md`, the excluded files and the `.game` extensions.
- A base file states the rules every game shares and points at where a game's choice lives (`art/palette.json`, `docs/house-style.md`, its `.game` extension). Never write one game's look, sizes or cast into it.
- Renaming or removing a base file orphans games' extensions: say in the CHANGELOG **Action** where they move.
- A new game-owned file goes into `exclude` in `template.json` in the same release that adds it.
