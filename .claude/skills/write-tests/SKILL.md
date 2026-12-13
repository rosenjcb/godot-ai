---
name: write-tests
description: Write, fix or speed up Godot tests in tests/test_*.gd (TestCase, run_tests). Covers where game logic should live so it can be tested without scenes, spawn()/scene() and the scene cache, game-time waits under --fixed-fps, stubs instead of whole levels, TC-XXXX tags from the feature's spec, autoload reset(), and finding slow tests with TEST_TIMES. Use when adding a feature that needs tests, adding tests for a spec's QA cases, when tests are slow, flaky or leak state between tests, or when the user asks how tests are written here.
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `SKILL.game.md` next to it: read that too if it exists; it wins where the two disagree.

# Writing tests

Read [docs/testing.md](../../../docs/testing.md) first. It has the rules and the reasons. In short:

1. **Find the spec cases.** The feature's `*.spec.md` (next to its code) lists `TC-XXXX` cases in its QA table. Each test carries `## [TC-XXXX] Given ..., when ..., then ...` on the line above `func test_...`. New behaviour gets a spec case first (the `spec-md` skill).
2. **Decide the level of the test.**
   - Pure rule (maths, data, conditions, choices): put it in a `static func` / `RefCounted` helper and call it directly. No nodes, no frames.
   - Node behaviour: `spawn(<scene>)` of that one scene, stubs for its neighbours.
   - Level layout or placement: spawn the level, once per property.
3. **Write it** in `tests/test_<feature>.gd` (`extends TestCase`, `## Spec: <path>` at the top). Use `spawn(path)` or `scene(path).instantiate()`, **never `load(path).instantiate()`** (that defeats the per-run scene cache). Wait with `await physics_frames(n)` or `await wait(seconds)`; both are game time under `--fixed-fps 60`. `duplicate()` a shared resource before changing it. Small fixture scenes go in `tests/fixtures/`.
4. **Global state:** a new autoload that keeps state gets a `reset()`; `TestCase.after_each` calls it on every autoload. A UI screen a test may open at the root joins the `free_after_test` group. Other cleanup the game needs, and its own test helpers, go in `tests/game_test_case.gd` (`game_after_each()`; `TestCase` extends it). Never edit `tests/test_case.gd` in a game: it is the template's, installed.
5. **Run it:** `./tests/run_tests <file or TC id>` (`-NoImport` if no art or `class_name` changed). Then check it is fast: `$env:TEST_TIMES=1; ./tests/run_tests <file>`. A test of 0.5 s or more is printed with its time; find out why (docs/testing.md, "When a test is slow").
6. **Run the whole suite** before finishing. If it got noticeably slower, say so and find out which test did it.
7. Report coverage with the `spec-md` skill if the spec changed.

Don't commit unless the user asks.
