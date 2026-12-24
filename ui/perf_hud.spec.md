---
type: Spec
title: "Spec: Frame-rate readout (PerfHud)"
description: A debug readout of the frame rate, toggled with F3 in any scene and remembered across runs, so a slow place shows itself while the game is tested
sources: [./perf_hud.gd]
tests: [../tests/test_perf_hud.gd]
tags: [ui, debug, performance]
timestamp: 2026-12-24T00:00:00Z
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `perf_hud.game.spec.md` next to it: read that too if it exists; it wins where the two disagree.

# Frame-rate readout (PerfHud)

A game has to keep a high frame rate everywhere, and a big level (thousands of art nodes) can lose it without anyone noticing until they play there. `PerfHud` (`ui/perf_hud.gd`, an autoload) is a one-line readout at the top left of the screen: the frames per second, the mean and worst frame time, the physics step's time, the draw calls and the node count. F3 turns it on or off in any scene of a debug build, and the choice is kept in `user://debug.cfg`, so it stays on across runs while the game is being tested. A game's own top-left readout moves down under it while it shows (`offset()`).

### Definitions

- Reading: one measurement over WINDOW (0.5 s) of frames: `fps`, `mean_ms`, `worst_ms` (the longest frame in it), `physics_ms` (the physics step's time a frame: every `_physics_process` and the physics engine, Godot's `TIME_PHYSICS_PROCESS`; its `TIME_PROCESS` is the whole frame, vsync wait included, so it is left out), `draws` (draw calls) and `nodes`.

## In Scope

- The readout, its toggle and its colours; keeping the toggle across runs; the `--fps` log for scripted runs.

## Out of Scope

- A profiler, graphs, or anything in a release build (F3 does nothing there).

### Functional Requirements

| ID | Requirement |
|----|-------------|
| FR-1 | `PerfHud` is an autoload CanvasLayer (layer 100, always processing) with one label at the top left; it starts hidden unless `user://debug.cfg` has `[debug] fps=true` and the build is a debug build |
| FR-2 | F3 shows or hides it (debug builds only) and writes the choice to `user://debug.cfg` |
| FR-3 | While shown, every 0.5 s of frames it takes a reading and shows "<fps> fps   <mean> ms (worst <worst>)   physics <ms> ms   <d> draws   <n> nodes", green at 55 fps or more, amber from 30, red below 30 |
| FR-4 | `offset()` is the px the line takes (18) while shown, else 0: a game's other top-left readout sits that much lower, so the two never overlap |
| FR-5 | Run with the user argument `--fps` (`godot --path . <scene> -- --fps`) it shows from the start, whatever the file says, and prints every reading to the log as `[fps] <the line>`, so a scripted run can check a place's frame rate |

Per-frame code keeps the rate up by never walking the scene tree: `find_children` / `find_child` from `_process` or `_physics_process` (or what they call) visits every node, and one walk over a level of 17,000 nodes took 8 ms, every frame. Find things by group (`get_tree().get_nodes_in_group`) or keep a reference from `_ready`.

### QA Test Cases

| Test ID | Requirement | Scenario | Expected Outcome |
|---------|-------------|----------|------------------|
| TC-PH1A | FR-1, FR-2 | The autoload is read; it is shown, then hidden | `PerfHud` is a CanvasLayer on layer 100; shown it is visible and `user://debug.cfg` says fps true; hidden, false (the file's first value restored after) |
| TC-PH3R | FR-3 | 30 frames of 1/60 s, then 24 of 1/60 s and one of 0.1 s | The first reading is 60 fps, 16.7 ms, worst 16.7, green; the second 50 fps, worst 100 ms, amber; 20 fps is red |
| TC-PH4O | FR-4 | Shown, then hidden | `offset()` is 18, then 0 |
