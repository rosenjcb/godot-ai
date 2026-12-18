---
name: fix-bug
description: Triage and fix a bug the user found while playing, from their screenshots, clips or description. Reads the evidence, finds the spec (FR/TC) and code that own the behaviour, decides whether it really is a bug, a spec mistake, an art or collision problem, a template bug, or the user's opinion of a design that works as specified, then reproduces it with a failing TC-tagged test, fixes the root cause, and updates the spec, its QA table and docs/game.md. Use when the user reports a bug, says something is broken, wrong, weird, stuck, glitchy or "shouldn't happen", sends a screenshot of the game looking wrong, or asks why something in the game behaves the way it does.
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `SKILL.game.md` next to it: read that too if it exists; it wins where the two disagree.

# Fix a bug

The user plays the game and reports what they saw. The report is evidence, not a diagnosis: the specs decide what *should* happen, and the job is to find the gap between the game, its spec and the game's intent, then close it in the right place. **Judge before you change anything:** a report can be a real bug, a hole in the spec, an art problem, or a fair opinion about a design that works exactly as written. Each is handled differently.

## 1. Read the evidence

- **Look at every picture first**, and write down what it shows as concrete observations: the level and spot, which characters and props, where each stands and faces, which animation frame, what overlaps what, what the HUD says, any error text. Name what is wrong in the picture in your own words, and what you'd expect there instead.
- **Is the picture about how art looks** (a sprite drawn wrong, a prop with the wrong shape)? Then it is also an art reference: save it with `./tools/save_ref <path> -Slug <what it shows>` (CLAUDE.md). A picture of behaviour (stuck, wrong place, wrong order, error dialog) is not: copy it to the scratchpad so you can compare it with the fixed game later; the temp file is cleared.
- **Restate the report** in one short block before going on: *Seen* (what happens), *Expected* (what the user wanted), *Where/when* (level, action, device: keyboard, mouse or pad), *Steps* (how to make it happen). Fill gaps from the pictures and the code. Ask the user only for what you can't find out yourself, e.g. the steps for something that happens only sometimes, and say what you assumed.
- **Several bugs in one message:** number them, triage each through this skill, and fix them one at a time, each with its own test. Say which you'll do first.

## 2. Find the owner: spec, code, intent

- **Specs first.** Every feature has a `*.spec.md` next to its code. Find the ones that own the behaviour: grep the specs' `title`, `description`, `tags` and FR text for the words of the report (`dog`, `leash`, `throw`, `door`), and grep the code for what the picture shows (a node name, an animation, a prop sheet, a UI label), then find the spec whose `sources:` lists that file. Read each candidate's `.game.spec.md` extension too; it wins.
- **Read the spec whole:** Definitions, In/Out of Scope, every FR and every TC. Note the FR the report touches, the TC that should have caught it, and whether a test with that tag exists (`./tests/run_tests <TC id>`).
- **Read the code** the spec's `sources:` name, along the path the report takes (input → state → movement/animation → drawing). Follow it to where the behaviour is decided, not just where it shows.
- **Read the intent:** `docs/game.md` (pitch, pillars, yardsticks, content rules) and, for art, `docs/house-style.md`, [perspective.spec.md](../../../docs/perspective.spec.md), [collision.spec.md](../../../docs/collision.spec.md).
- **Template code:** if the cause is in an installed file (`tools/*`, `tests/test_case.gd`, a base doc or spec), it is a template bug: fix it in the template repo and bring it back with `./tools/template_sync`, never in the game. A game-only workaround goes in the game's own files and says so.

## 3. Decide what it is

Give one verdict, with the evidence (FR ids quoted, file:line):

| Verdict | Test | What to do |
|---|---|---|
| **Bug** | The game breaks an FR or TC, or does something nobody could intend (crash, error, softlock, clipping, wrong facing, stuck input, an action with no pad binding) even if no FR covers it | Fix it (steps 4-6). When no FR covered it, the spec has a gap: add the FR too |
| **Spec bug** | The code does what the spec says, but the spec is wrong: it contradicts `docs/game.md`, another spec, or itself, or it gives an outcome the user plainly can't have wanted | Explain the contradiction, propose the corrected FR, and fix spec and code together. If the right behaviour is a design call, ask first |
| **Art / collision** | The behaviour is right but the art is: wrong frame, wrong anchor, a sprite that floats, a box that doesn't match its sprite | Fix it where the pipeline says: on PixelLab then re-fetch (rule 8, [asset-pipeline.md](../../../docs/asset-pipeline.md)), `props/_source/` recipes for drawn props, `props/collision.json` + `./tools/fit_collision` for collision. Never patch a downloaded sheet. Use the `props-pipeline` / `animation-pipeline` skills; ask before spending generations |
| **Opinion** | The game does what the spec says, the spec matches the intent, and the user would like it to work differently | **Don't change it on your own.** Say plainly that it works as designed, quote the FR and the reason it was chosen, and offer the change as a design change: what the FR would become, what else it touches. The game is theirs: if they say yes, it is a decision, and you do it like a bug fix (new FR text, a test, code, `docs/game.md`) |
| **Can't reproduce** | Neither the code nor a test makes it happen | Say what you tried, list the likely causes you ruled in and out, and ask for the missing detail (steps, device, a clip). Don't guess-fix |

A report can be partly each (a real bug plus an opinion about its fix): split it and say which part is which. Tell the user the verdict before a large change; a clear, small bug you can just fix and report.

## 4. Reproduce it in a test first

Follow the `write-tests` skill and [docs/testing.md](../../../docs/testing.md).

- **Pick the TC.** If an existing TC should have caught it, find out why it didn't (wrong setup, too loose an assertion, the case never ran) and tighten it. Otherwise add a new TC row to the spec's QA table, with a fresh id in the spec's format (`spec-md` skill), written as *Given ..., when ..., then ...* from the report's steps.
- **Test the rule, not the screen:** reproduce at the lowest level that shows it, a static helper if the rule is in one (move it into one if it isn't), else `spawn()` of the one scene with stubs. A visual bug still has a rule underneath (a z-index, an anchor offset, an animation name, a facing, a position) and the test asserts that.
- **Run it and see it fail** for the reason the user saw. A test that passes before the fix doesn't reproduce the bug: rethink the cause.

## 5. Fix the cause

- Fix the root cause in the layer that owns it, as small a change as does it. Don't hide a symptom (a clamp, a special case for one level) when the rule itself is wrong; if you must, say so and why.
- **Look for siblings:** grep for the same pattern elsewhere (the same wrong call, the same copied rule in another character or level). Fix them too or list them for the user.
- Don't hand-edit generated files (sheets, `catalog.json`, `sprite_frames.tres`, generated levels): fix their source (recipe, manifest, `tools/gen_<level>.py`) and regenerate.

## 6. Update the spec and docs

Behaviour and its record change together:

- **The spec:** the FR's new or clarified text (or a new FR for a gap), the TC row, `sources:` and `tests:` for any new file, `resource_ids` / `art_debt` for any art change, and `timestamp`. Run the `spec-md` skill's check on it.
- **`docs/game.md`** if the behaviour is described there (a rule of play, a yardstick, a control).
- **Other docs** the fix makes untrue: a skill, a pipeline doc, the controls page.
- **Template-wide lesson:** if the bug came from a template rule, tool or doc that misled you, fix it in the template too (step 2).

## 7. Verify

- The new test passes; the whole suite passes (`./tests/run_tests`), and isn't noticeably slower.
- `./tools/check_spec_assets` passes if specs or art changed.
- **Visual bugs:** show it fixed. Render the spot (`./tools/mockup <layout>` for a layout, or run the scene with the `run` skill and take a screenshot) and put it next to the user's picture. Look at it yourself before you show it.
- If you can't verify something (a device you don't have, a timing that a test can't reach), say so and tell the user how to check it in the game.

## 8. Report

Short and in this order:

1. **Verdict:** bug, spec bug, art, opinion or can't reproduce, in one line, with the FR it concerns.
2. **Cause:** what went wrong and where ([file.gd:42](path)).
3. **Fix:** what changed, and any siblings fixed or left.
4. **Spec:** FR and TC ids added or changed, and other docs updated.
5. **Checked:** the tests run and their result; the before/after picture for a visual bug.
6. **Left:** anything not done and why (needs a design call, needs generations, can't be verified here).

Don't commit unless the user asks.
