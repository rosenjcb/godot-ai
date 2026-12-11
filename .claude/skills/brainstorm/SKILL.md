---
name: brainstorm
description: Turn an idea for a new place, character, enemy or prop family into a brainstorm record (<name>.brainstorm.md) and an asset plan, before any spec, code or art. Collects reference images into the brainstorm's refs/ folder, writes concrete observations from them, weighs ideas, records the user's decisions, takes stock of the art we already have versus what we lack, decides per asset whether to reuse, redraw, hand-draw, detail-pass, generate or run the character pipeline, writes the drawing briefs and PixelLab prompts, and budgets generations. Hands off to props-pipeline, animation-pipeline and spec-md once the user approves. Use when the user wants to brainstorm, design or plan a new level, area, character, enemy or set of props, sends reference photos or maps, or asks "what art do we need / what do we lack".
---

# Brainstorm → asset plan

The format is [docs/brainstorm.md](../../../docs/brainstorm.md). Read it first. A brainstorm sits next to the spec it feeds (`levels/harbour/harbour.brainstorm.md` next to `harbour.spec.md`), with its reference images in a `refs/` folder beside it.

**This skill never spends generations and never writes game code.** It plans. The user approves. Then the pipeline skills do the work.

## 1. Read before proposing

- [docs/game.md](../../../docs/game.md): the pitch, pillars, setting, tone and content rules.
- The art rules: [art-style.spec.md](../../../docs/art-style.spec.md), [perspective.spec.md](../../../docs/perspective.spec.md), [pilot.spec.md](../../../docs/pilot.spec.md), [style.spec.md](../../../characters/style/style.spec.md) for characters.
- The specs the idea touches, and any existing brainstorm for the same area (extend it, don't start a second one).
- What exists: `props/catalog.json` (sheet, frames, frame size), `props/pixellab.json` (stage, recipe), `anims/pixellab.json` (characters), `props/_preview/contact_sheet.png`, `mockups/`.
- **What is unfinished:** run `./tools/art_debt` and read it before planning ([art-finish.spec.md](../../../docs/art-finish.spec.md)). Drawn art the new area reuses is debt the plan inherits: plan its detail pass, or say it stays drawn and why.

## 2. Collect the sources

- Ask the user for references if there are none: photos, Street View, maps, films, games. For a real place, also use what you know and search the web (`WebSearch`, standard mode) for the facts.
- **Bundle every image** in `<dir>/refs/` as `s<N>_<slug>.png|jpg` (create the folder with an empty `.gdignore`). Copy from a path or URL the user gives. Images pasted into the chat usually don't reach the disk. Claude Code sometimes keeps uploads under `~/.claude/uploads/<session>/`, but those folders also hold images from other conversations, so **read each file and copy it only if it is the reference you mean**. Otherwise list the file name in Sources with a **To do** for the user to save it.
- **Embed every image in its Sources row** (the *Where* column), by relative path with a fixed width: `<img src="refs/s3_road.png" width="200">`. The same goes for images from elsewhere in the repo (pilots, mock-ups, base poses): embed them, don't just link them. A source not saved yet is written as code (`` `refs/s9_gate.png` ``) with a **To do**, never as a broken embed. The point: whoever opens the brainstorm sees each reference next to its observations.
- Write a row per source: **what it shows, as concrete observations** (materials, colours, sizes, signs, who is there), never adjectives. These observations are what the prompts are made of.
- Run `./tools/check_brainstorms` before you hand over (the pre-commit hook runs it too): it fails on a refs/ image that isn't shown, a broken or web embed, or an image that is only linked.
- The user's statements in the conversation are a source too (`S5 | The conversation`), with the date.

## 3. Ideas, decisions, questions

- Ideas: every option, with a verdict (`keep`, `drop`, `later`) and why. Keep dropped rows.
- Decisions: what is settled. `user` only when the user said it; everything you recommend is `proposed`.
- Open questions: only what is the user's call, each saying what changes with the answer. Ask the most important ones in your reply too.
- Check every idea against the content rules in `docs/game.md` (tone, real places and people, no real businesses, brands or artworks unless the user decided otherwise).

## 4. The asset plan

**Reuse first** (rule 6 in [docs/asset-pipeline.md](../../../docs/asset-pipeline.md)): every asset is a shared library item, so before you plan a new one, search `props/catalog.json`, `props/pixellab.json` (prompts), `anims/pixellab.json` and PixelLab `list_objects` for it. Never plan a second copy of something that exists. New assets are planned as generic, reusable pieces: named for what they are rather than where they're first used, free of scene context, and split into kit parts that combine.

**Have.** Everything reusable as is, in `resource_ids` form (`props:<cat/name>`, `character:<uuid>`), and what each is reused for.

**Objects, not scenes** (rule 7 in [docs/asset-pipeline.md](../../../docs/asset-pipeline.md)): break every place into the objects it's made of (an empty storefront shell, then the espresso machine, pastry case, cups and sign in front of it) and plan each object as its own row. Never plan a scene or composite as one asset, and never prompt for one. The level generator composes the objects.

**Lack.** One row per new asset, with an `A` id. Size it against the yardsticks in `docs/game.md` (a person, an animal, a boss, a grid cell; record new ones there as they appear: a storey, a stall, a road lane). Choose **How** in this order of preference, cheapest first:

1. `reuse`: an existing sheet as is, from any category. This is the default; every other row says why nothing existing fits.
2. `variant`: redraw an existing recipe (`props/_source/<cat>/`) with changes, added as a new frame of the same group. Free.
3. `draw`: a new hand drawing with `pixelart_workbench draw`. Free. Blocky things (buildings, kerbs, cars, furniture, floors) are always drawn.
4. `detail`: a PixelLab detail pass (`edit_image_pro_flash`, palette correction on) on an approved drawing, where faces, dense goods or fine texture need it. It replaces the master frame, so every scene that uses it gets the detail; detail the pieces that get reused most. Cost depends on the image area: 5 generations up to 96×96, 6 up to 176×176, 9 up to 256×256 (the limit); bigger images are done in 256 px pieces, each priced (a 288×240 frame is 2 pieces, 18). **Never guess a price:** take it from `./tools/art_debt -Price WxH` (prices in `art/pixellab_prices.json`) or `get_pro_flash_capabilities` (free), per frame.
5. `generate`: text or reference to image, only when a drawing can't do the job.
6. `character`: the character pipeline in `characters/style/style.spec.md` (base pose ~1-2, review by the user, then animations at 1 per direction).

**Prompts.** For each non-reuse row, a brief: canvas, the blocks and their sizes, palette names (propose any new colour with a name), the details to add, all taken from the Sources observations. For PixelLab rows: the exact tool, settings and prompt text, as in [docs/asset-pipeline.md](../../../docs/asset-pipeline.md).

**Budget and order.** Batches with generation counts, every count priced per frame as above. Mark every batch of 25+ as needing the user's go-ahead. Pilots (free) come first, then a mock-up (`mockups/<name>_pilot.json`), then approval, then generations. **Every `draw` row whose look is approved without a detail pass is art debt:** the budget lists its detail pass as a batch, with its price and the decision it needs (do it now, do it before release, or the user accepts the drawing as final). Never park it under "out of scope": the level's spec carries it in `art_debt` and `./tools/art_debt` reports it until it is paid.

## 5. Show it and wait

Give the user a short summary: the key decisions, the cost, and the open questions. Leave `status: open`. Set `status: approved`, with a new `timestamp`, only when the user approves in so many words.

## 6. After approval: hand off

- Pilots, props, tiles, mock-ups, promotion → the **props-pipeline** skill.
- Characters → the **animation-pipeline** skill (base pose first).
- The spec for what gets built → the **spec-md** skill. The spec's frontmatter gets `brainstorm: ./<name>.brainstorm.md`, and its `resource_ids` list what the brainstorm's assets became.
- Fill in the brainstorm's **Outcome** with links to the specs, scenes and manifest keys. When the plan changes later, update the brainstorm (new ids, never renumber) rather than letting it go stale.
