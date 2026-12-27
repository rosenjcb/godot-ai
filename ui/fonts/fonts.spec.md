---
type: Spec
title: "Spec: Fonts (every character has a glyph, on the web too)"
description: The project font. A game's text is drawn with a font it ships (gui/theme/custom_font), never the system's, because a web build has no system fonts; the template's font is Godot's own Open Sans with a DejaVu fallback for symbols, a game adds fallbacks for its own scripts, and a test fails on any character the game shows that has no glyph
sources: [./ui_font.tres, ../../project.godot]
tests: [../../tests/test_fonts.gd]
tags: [ui, text, font, web]
timestamp: 2026-12-26T00:00:00Z
---

> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides (its own font and fallbacks, folders the test skips) go in `fonts.game.spec.md` next to it: read that too if it exists; it wins where the two disagree.

# Fonts

Godot's built-in font (Open Sans SemiBold) has Latin, Greek and Cyrillic letters and little else: no arrows, check marks, stars, triangles, currency signs beyond the common ones, and no Korean, Japanese, Chinese, Hebrew or Arabic. A desktop build hides that, because Godot borrows a missing glyph from the operating system's fonts. **A web build has no system fonts**, so the same text shows empty boxes ("tofu") where those characters are: a hint's "▶", a tracker's "✓", a Korean place name. Nothing fails in the editor or on desktop, so it is found by players. So every game draws its text with fonts it ships, and a test reads the game's text and fails on any character those fonts can't draw.

### Definitions

- Project font: the font named by `gui/theme/custom_font` in `project.godot`. Godot makes it the default font of every Control and of `ThemeDB.fallback_font` (what `draw_string` code uses), in every build.
- Fallback: a font in the project font's `fallbacks`, asked for a character its base font hasn't got, in order.
- The game's text: the strings of every script (`.gd` string literals, comments left out), scene and resource (`.tscn`, `.tres`) and JSON file (dialog, items, places), less the folders the player never reads (tools, tests, the art pipeline's manifests and sources, builds).

## In Scope

- The project font, the template's font and its fallback, how a game adds fallbacks, and the glyph test.

## Out of Scope

- Pixel fonts and a game's choice of look (a game may make any font its project font, as long as the test passes), right-to-left layout, font sizes and theme styling.

### Functional Requirements

| ID   | Requirement |
|------|-------------|
| FR-1 | `project.godot` sets `gui/theme/custom_font` to a font in the game (`res://`), so every Control and `ThemeDB.fallback_font` use it: never the engine's built-in font, which a web build can't extend from the system |
| FR-2 | The template's font is `ui/fonts/ui_font.tres`: a FontVariation of Open Sans SemiBold (`OpenSans-SemiBold.woff2`, the file Godot builds in, so text looks as it always did), with one fallback, `DejaVuSans-Bold-Symbols.woff2` (DejaVu Sans Bold cut to Latin Extended, Greek, Cyrillic, punctuation, currency, arrows, maths, box drawing, shapes, miscellaneous symbols and dingbats: about 3,000 glyphs, 130 KB). Both are free fonts; their licences are next to them (`LICENSE-*.txt`) |
| FR-3 | A game whose text needs more (Korean, Japanese, Hebrew...) makes its own font, e.g. `ui/fonts/game_font.tres`: a FontVariation with the same base and the template's symbols fallback first, then fonts of its own for its scripts (free ones, such as the Noto family, with their licences beside them), and points `gui/theme/custom_font` at it. It records the font and why in `fonts.game.spec.md` |
| FR-4 | Every character of the game's text has a glyph in the project font or its fallbacks (characters that draw nothing, such as a byte order mark or a variation selector, excepted). The test lists each missing one with up to three files it is in. A folder of text the player never reads can be added to the test's `SKIP` |

### QA Test Cases

| Test ID | Requirement | Scenario | Expected Outcome |
|---------|-------------|----------|------------------|
| TC-FN1S | FR-1 | `project.godot` is read | `gui/theme/custom_font` names a `res://` font that loads, and `ThemeDB.fallback_font` is that font |
| TC-FN2G | FR-3, FR-4 | Every character in the game's text is looked up in the project font and its fallbacks | None is missing (the failure names each one: code point, character, files) |
| TC-FN3W | FR-2 | The template's font is asked for é ñ ü ß ç — … · € ✓ ✗ ★ ☆ ▶ ▼ ◀ ▲ ◇ ● → ← ↑ ↓ ♥ ♪ ₩ × − | Each has a glyph; its base is Open Sans SemiBold, and ✓ comes from the fallback |
