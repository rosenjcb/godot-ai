> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `brainstorm.game.md` next to it: read that too if it exists; it wins where the two disagree.

# Brainstorms (`*.brainstorm.md`)

A **brainstorm** is the record of thinking that comes *before* a spec: what we looked at, what we considered, what the user decided, and what we plan to make. It sits next to the spec it feeds (`levels/harbour/harbour.brainstorm.md` next to `harbour.spec.md`). The spec stays the contract: what is built and tested. The brainstorm keeps the why: the sources, the options we dropped, and the plan for making the art.

It is a companion document in the [spec.md](https://github.com/rosenjcb/spec.md) family, like `*.review.md` (`type: Review`). Its general part (frontmatter, Goal, Sources, Ideas, Decisions, Open questions, Outcome) is project-neutral. The **Asset plan** section is this template's extension for PixelLab art. The `brainstorm` skill ([.claude/skills/brainstorm/SKILL.md](../.claude/skills/brainstorm/SKILL.md)) writes and updates these files.

```mermaid
flowchart LR
    I["Idea<br/>(place, character,<br/>prop family)"] --> B["name.brainstorm.md<br/>status: open"]
    R["refs/ images<br/>+ observations"] --> B
    B --> P["Asset plan<br/>have / lack / prompts / budget"]
    P --> U{"User approves?"}
    U -- "changes" --> B
    U -- "yes: status approved" --> S["spec-md: name.spec.md"]
    U -- "yes" --> A["props-pipeline /<br/>animation-pipeline"]
```

## When to write one

- A new place, character, enemy, or prop family: anything that needs new art.
- A design with real options, where the user should see what was weighed.
- Not for a bug fix or a small change to something that already exists. Update its spec instead.

## Frontmatter

```yaml
---
type: Brainstorm
title: "Brainstorm: Harbour"
spec: ./harbour.spec.md            # the spec it feeds (may not be written yet)
status: open                       # open | approved | superseded
timestamp: 2026-12-08T12:00:00Z
---
```

The spec links back with `brainstorm: ./harbour.brainstorm.md` in its own frontmatter.

`status` works like a review's: it stays `open` until the user approves the plan in so many words. **Only the user approves.** On approval, set `status: approved`, a new `timestamp`, and fill in **Outcome**. A brainstorm that a newer one replaces becomes `superseded`, with a link to the new one.

## Sections, in this order

Every item gets a short id, so the spec, the plan and the conversation can point at it: `S1` (source), `I1` (idea), `D1` (decision), `Q1` (question), `A1` (asset). Ids are never reused or renumbered; drop an item by marking it, not by deleting it.

1. **Goal.** One paragraph: what we're deciding and for which part of the game.
2. **Sources.** What we looked at, as a table: id, what it is (photo, map, article, existing asset, conversation), where it is, and **what it shows**, written as concrete observations ("kerb painted red and white", "metal shutters painted with portraits").

   **Every image source is bundled with the brainstorm and shown in it**, so opening the file (GitHub, the VS Code preview, any markdown viewer) shows exactly what inspired the art, next to what we wrote about it. Images are committed to a `refs/` folder next to the brainstorm, named `s<N>_<slug>.<png|jpg>` after their source id (`refs/s3_road.png`), with a `.gdignore` in the folder so Godot never imports them.

   - **Embed each image in its own Sources row**, in the *Where* column, with a relative path and a fixed width so a big photo doesn't blow up the table: `<img src="refs/s3_road.png" width="200">`. Small pixel-art references get a whole multiple of their size (a 64 px sprite at `width="192"`).
   - Images that live elsewhere in the repo (an approved pilot, a mock-up, a character's base pose) are embedded the same way by relative path (`<img src="../../mockups/shuk_pilot.png" width="200">`), never just linked.
   - **Images pasted into the chat are saved at once** with `./tools/save_ref <image> -Dest <brainstorm> -Slug <name>`: Claude Code keeps a pasted screenshot in a temp folder (its message shows `[Image: source: <path>]`) that is cleared later, so waiting loses it. The tool numbers the file after the brainstorm's sources, creates `refs/.gdignore`, skips duplicates and prints the Sources row. Images pasted before there is a brainstorm go to the inbox `art/refs/` (no `-Dest`) and are moved into the brainstorm's `refs/` with `-Move` when it is written.
   - A source that isn't saved yet (a pasted image with no file to copy) is written as code, not as an image (`` `refs/s9_gate.png` ``), with a **To do** note, so the page never shows a broken picture; the user saves it or gives a path or URL, and then it becomes an embed.
   - Web images are copied into `refs/`, never embedded from their URL: web copies vanish.
   - With many images, a grid of thumbnails above the table is welcome as an overview, but the row embed is the one that counts.

   `tools/check_brainstorms` (run by the pre-commit hook) enforces this: every image in `refs/` is embedded, no embed is broken or remote, and no image is only linked. Third-party images (street view, photos) are references only: they never go into the game, and we don't trace them.

   ```markdown
   | Id | What | Where | What it shows |
   |---|---|---|---|
   | S2 | Street View on the market's edge (user) | <img src="refs/s2_street.png" width="200"> | Two- and three-storey buildings of honey and cream rough-cut stone blocks… |
   | S4 | The approved pilot | <img src="../../mockups/market_pilot.png" width="200"> | Limestone, steel-blue trusses, 288 × 240 shopfronts |
   | S9 | **To do (user):** the gate from inside | `refs/s9_gate.png` | Not saved yet. From our own knowledge: … |
   ```
3. **Ideas.** The options, as a table: id, idea, verdict (`keep`, `drop`, `later`), and why. Dropped ideas stay, so nobody proposes them again without knowing why they were dropped.
4. **Decisions.** What is settled, as a table: id, decision, who (`user` or `proposed`), and the source or idea ids it rests on. A `proposed` decision is only a recommendation until the user confirms it.
5. **Open questions.** What the user still has to decide, as a list with ids. Each says what changes depending on the answer.
6. **Asset plan.** See below.
7. **Outcome.** Empty until approval. Then: the specs, scenes and manifest entries that came out of it, with links.

## The asset plan

The asset plan turns the ideas into a shopping list, and says what is free and what costs generations.

**Reuse first.** Every asset is a shared library item (rule 6 in [asset-pipeline.md](asset-pipeline.md)): search what exists before planning anything new, never plan a second copy of something that exists, and plan new assets as generic, reusable pieces.

**Have.** What exists and can be reused as is, from any category: sheets from `props/catalog.json` (`props:<cat/name>`), characters from `anims/pixellab.json` (`character:<uuid>`), scenes. Use the same `resource_ids` form the specs use.

**Objects, not scenes.** Break each place into its objects (rule 7 in [asset-pipeline.md](asset-pipeline.md)): a shell (storefront, facade, wall) plus the props that fill it. Each object is its own row; a scene or composite is never one asset.

**Lack.** Everything new, one row per asset:

| Column | Meaning |
|---|---|
| Id | `A1`, `A2`… |
| Asset | What it is, and its key in the manifest it will go into (`street/facade`, `vehicles/car`, a character name) |
| Size | The canvas in px at scale 1, measured against what exists (a figure is about 110 px tall on a 128 px canvas) |
| How | `reuse` (the default), `variant` (redraw an existing recipe as a new frame of the same group), `draw` (a hand-drawn pilot with `pixelart_workbench`, free: it settles size, silhouette, layout and palette for approval and gets about 30–40% of the way; every `draw` row is finished by a `generate`), `generate` (PixelLab: the finish of a drawn pilot, prompted from it, or a new thing with no pilot), `detail` (a detail pass to fix a generated image; never the finish of a drawing), `character` (the character pipeline) |
| Cost | Generations, as a number, priced per frame from `./tools/art_debt -Price WxH` or `get_pro_flash_capabilities`, never guessed. Drawing is 0 |
| Sources | The `S` ids it is drawn from |
| Pass | Which build pass needs it (the first pass, later) |

**Prompts.** For each `draw`, `detail`, `generate` or `character` row, the brief that will be used: for a pilot drawing, the shapes, sizes and palette names (a quick sketch); for its finishing generation, the exact tool, settings and prompt text, naming the camera, the shape and every defining part and where it sits, ending with `style_prompt` from `art/palette.json`, with the palette and the finished asset used as the style image ([pilot.spec.md](pilot.spec.md), Finishing). The prompt is where the effort goes. Prompts follow [art-style.spec.md](art-style.spec.md), the game's [house-style.md](house-style.md) and [perspective.spec.md](perspective.spec.md) and name the details seen in the sources.

**Budget and order.** Total generations, split into batches. Any batch of 25 or more is marked as needing the user's go-ahead. Then the order of work: pilots first ([pilot.spec.md](pilot.spec.md)), then the mock-up, then approval, and only then promotion and the finishing generations (2–3 variants per asset, the user picks).

**Art debt.** A `draw` row is a pilot: programmer art until its finishing generation is done. The budget lists that generation (2–3 variants, priced per variant) as its own batch, with the decision it needs: now, before release, or the user accepts the drawing as final. It is never parked under "out of scope": once placed, it is in the level spec's `art_debt` and on `./tools/art_debt` until it is paid ([art-finish.spec.md](art-finish.spec.md)).

## Rules

- A brainstorm never spends generations. It plans them; the user approves; the pipeline skills spend them.
- Write observations, not adjectives: "honey-coloured rough-cut stone blocks, about 40 × 20 cm" beats "authentic old stone".
- Follow the content rules in [game.md](game.md) (real places, real people, tone).
- When the spec is written, it cites the brainstorm's decision ids where they explain a requirement, and the brainstorm's Outcome links the spec.
