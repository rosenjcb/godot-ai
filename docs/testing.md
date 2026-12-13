> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `testing.game.md` next to it: read that too if it exists; it wins where the two disagree.

# Writing tests

The test runner is built in (no addon): `tests/run_tests.gd` runs every `tests/test_*.gd` headless, and each suite extends `TestCase` (`tests/test_case.gd`). Keep the whole suite **in seconds**, not minutes: a test that takes 0.5 s or more is printed with its time, and that is a smell. (The project this template came from ran 360+ tests in about 6 s.)

```powershell
./tests/run_tests                 # everything (imports first)
./tests/run_tests player          # filter by file, test name or TC id
./tests/run_tests -NoImport       # skip the import pass when no art or class_name changed
$env:TEST_TIMES=1; ./tests/run_tests player   # every test's time
```

Each feature's `*.spec.md` sits next to its code; its QA table's `TC-XXXX` ids tag the tests (`## [TC-XXXX] Given ..., when ..., then ...` on the line above `func test_...`). Format and coverage: the `spec-md` skill.

```mermaid
flowchart LR
    S["feature.spec.md<br/>FR-N requirements<br/>TC-XXXX cases"] --> T["tests/test_feature.gd<br/>## [TC-XXXX] above each test"]
    T --> R["run_tests<br/>headless, --fixed-fps 60"]
    R --> C["spec-md coverage<br/>every TC has a test"]
    C -.-> S
```

## Why it is fast (don't undo these)

1. **Game time, not wall time.** The runner starts Godot with `--fixed-fps 60`: every frame is exactly 1/60 s of game time and the engine never waits for the clock. `await wait(2.0)` simulates 2 s in a few milliseconds, with the same physics steps as a real run. So timing tests (`when 4 s pass, then the enemy is removed`) stay exact and cost nothing. Never measure game behaviour with `Time.get_ticks_msec()` in tests or game code; use `delta`, timers or frame counts.
2. **Scenes load once per run.** `TestCase.spawn(path)` and `TestCase.scene(path)` keep each `PackedScene` in a static cache. Without it, freeing the last instance drops the scene from Godot's resource cache, and the next test reloads it with its textures and SpriteFrames from disk (0.3 s per test for a character with many frames). **Never write `load(path).instantiate()` in a test**; use `spawn(path)` or `scene(path).instantiate()`.

## What the runner catches

- A test fails when it reports a failure, when a **script error** happens while it runs (a broken script would otherwise just end the test early and pass), or when it runs longer than 30 s (an error inside an awaited call never returns).
- A test file that doesn't compile fails as a whole, with the parse errors.
- The exit code is 1 on any failure, so `run_tests` works in hooks and CI.

## Rules for new tests

1. **Test logic as logic.** Rules that don't need the tree (directions, conditions, item data, damage maths, dialog branching, save formats) live in a script with `static func`s or a plain `RefCounted` class, and the test calls it directly. No scene, no frames. Example: `characters/anim_dir.gd` and `tests/test_anim_dir.gd`. When a node script grows a rule worth testing (pathing choice, aggro decision, price maths), pull the rule into a static helper and keep the node a thin caller.
2. **Spawn the smallest thing.** Test a character with `spawn(<its scene>)` and stub neighbours (a `Node2D` in the right group with the one method it calls), not the main scene. Load a whole level only when the test is *about* the level (its layout, portals, spawn points, what's placed in it).
3. **Simulate only as long as the behaviour needs.** `await physics_frames(2)` for one step of movement; `await wait(s)` only for timed behaviour, with `s` just past the threshold the spec names.
4. **Don't change shared resources.** Cached scenes share their sub-resources (SpriteFrames, materials, tile sets) across tests. To change one in a test, `duplicate()` it first, or a later test sees your change.
5. **Leave global state for `after_each`.** It releases every input action, frees spawned nodes, unpauses, calls `reset()` on every autoload that has one, and frees nodes in the `free_after_test` group (UI screens opened at the root). A new autoload with state gets a `reset()`; a screen a test may open gets the group. Anything else the game needs after each test (reloading edited data, rebuilding a world) and the game's own test helpers go in **`tests/game_test_case.gd`**: `TestCase` extends it and calls its `game_after_each()` last. `tests/test_case.gd` is the template's (installed in games, never edited there); `game_test_case.gd` is the game's.
6. **Don't test the engine or the pipeline twice.** Asset loading, import and SpriteFrames building are covered by the fetch tools and by the art checks (`test_style.gd`, `test_art_style.gd`, `test_perspective.gd`, `test_collision_fit.gd`, `test_pilot.gd`). A gameplay test assumes the art loads.
7. **One behaviour per test**, named for its spec case, with `eq`/`near`/`vnear`/`cnear`/`check` messages that say what was measured.
8. **Rules over data are data-driven.** The art tests loop over whatever the manifests hold, so an empty project passes and every new asset is checked without a new test.

## When a test is slow

Run `$env:TEST_TIMES=1; ./tests/run_tests <file>` and look at the times:

- **Every test in a file takes about the same time:** a per-test fixed cost. Usually a `load()` that bypasses the cache, or a big scene spawned in `before_each`.
- **One test is slow:** it loads a level or many scenes (fine if it is about the level), or it loops over every registered scene. Keep those to one test per property.
- **The file is slow before its first test:** a `const`/`preload` of something heavy at the top of the test script.
