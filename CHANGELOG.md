# Changelog

Template releases, newest first. Games made from the template update with `./tools/template_sync` ([docs/template-sync.md](docs/template-sync.md)); this file comes along, so a game can read what each release changed. Write what a game has to *do* after syncing (re-run a tool, fix a check that now fails) under **Action**.

## Unreleased

## v3.4.1 (2026-12-26)

- **`deploy_web -AllowArtDebt` is gone: the flag is `-AllowDebt`.** v3.4.0 kept the old name as an alias; there is now one flag for every kind of debt, and `deploy_web -AllowArtDebt` stops with an unknown option.

**Action:** anything that calls `deploy_web -AllowArtDebt` (a script, a doc, a game's own notes) uses `-AllowDebt` instead (`git grep -n AllowArtDebt`).

## v3.4.0 (2026-12-26)

- **`deploy_web -AllowDebt`, and debt of the game's own.** `deploy_web` refused a build with art debt unless given `-AllowArtDebt`. It now refuses any **debt**: art debt, and every kind a game adds with a tool of its own, `tools/py/<kind>_debt.py` (and its launchers), that defines `deploy_debt()` returning one line per item owed ("who (where)"). The refusal lists each kind with its count, its first 12 lines and the tool that has the rest; `-AllowDebt` ships a playtest on purpose (`-AllowArtDebt`, the old name, still works). Grew out of Kpop Dog Walkers, whose people must all have something to say (`tools/py/dialog_debt.py`).

**Action:** none. Scripts that call `deploy_web -AllowArtDebt` keep working; use `-AllowDebt` from now on. A game with checks of its own (a kind of unfinished work it doesn't want shipped) can add them as `tools/py/<kind>_debt.py`.

- **Fix: boxes instead of text in a web build. A project font with fallbacks, and a test that every character has a glyph.** Godot's built-in font has Latin, Greek and Cyrillic and little else; a desktop build borrows missing glyphs from the system's fonts, but a web build has none, so Korean text and symbols such as ▶ ✓ ★ ▼ showed as empty boxes, and only there. The template now ships `ui/fonts/ui_font.tres`, Open Sans SemiBold (the file Godot builds in, so text looks the same) with a 130 KB cut of DejaVu Sans Bold as fallback for symbols, arrows, shapes, currency and more Latin, Greek and Cyrillic, and `project.godot` makes it the project font (`[gui] theme/custom_font`). A game whose text needs another script makes its own font with a fallback for it. New spec `ui/fonts/fonts.spec.md`, test `tests/test_fonts.gd` (`TC-FN1S` the project font is set, `TC-FN2G` every non-ASCII character in the strings of the game's scripts, scenes, resources and JSON has a glyph, `TC-FN3W` the template's font). Found in Kpop Dog Walkers on itch.io, whose tutorial read "the door of 102□".
- **`Controls.names()` leaves out a keypad key beside a main one.** `ui_accept`, and any action bound like it, has Enter and Kp Enter, so a hint read "press Space/Enter/Kp Enter": a key most laptops lack, named the way Godot spells it. A keypad key is now left out of an action's names when the action has a key off the keypad, and on its own is named "Numpad Enter", "Numpad 5" (`Controls.key_name()`, `Controls.is_keypad()`). Spec `ui/controls.spec.md` FR-4, test `TC-CT7K`.

**Action:** `project.godot` is the game's own, so add `[gui]` then `theme/custom_font="res://ui/fonts/ui_font.tres"` (or a font of the game's own), and run the tests. If `TC-FN2G` lists characters, the game's text needs a fallback font for them: make `ui/fonts/game_font.tres` (a FontVariation with `base_font` Open Sans, `fallbacks` the template's DejaVu symbols then a free font for the script, e.g. Noto Sans KR / JP / Hebrew, with its licence beside it), point `theme/custom_font` at it and record it in `ui/fonts/fonts.game.spec.md`. A test that expected "Kp Enter" in a hint now gets the hint without it. Redeploy the web build.

## v3.3.1 (2026-12-26)

- **Fix: no sound at all in a web build.** `Music` and `Sfx` made their buses with `AudioServer.add_bus()`. In a web build (Godot 4.7's sample playback, the default without threads) such a bus lands first in the browser's own list of buses, so the send to Master that follows wires Master into it: a loop with no way to the speakers. The game loaded and the music "played", but nothing was heard, in every browser and on phones. Both now grow `AudioServer.bus_count` instead, which appends the bus in both lists. A new rule says every script makes its buses that way (spec `sound/music/music.spec.md` FR-7), and a test reads every script and fails on `AudioServer.add_bus(` (`TC-MU4B`). Found in Kpop Dog Walkers on itch.io, whose rain bus had the same call.

**Action:** if `TC-MU4B` fails, a script of the game's own makes a bus with `add_bus()`: replace `AudioServer.add_bus()` with `AudioServer.bus_count += 1` (the new bus is still `bus_count - 1`). Redeploy the web build. Bus effects (a low-pass) still don't apply in a web build.

## v3.3.0 (2026-12-26)

- **`InputGlyph` draws the d-pad.** A d-pad direction was a key cap with its name in it ("D-pad up"), wide and hard to read beside a hint. It is now an 11 px cross with the direction to press lit (`{"kind": "dpad"}` from `describe()`, the map in `DPAD_MAP` and `dpad_rows()`), the size of a face button. Spec `ui/input_glyph.spec.md` FR-1, FR-2, test `TC-IG4P`. Found in Kpop Dog Walkers' shop amount box (more and fewer on the d-pad).

**Action:** none. A test that expected a d-pad input to describe as `{"kind": "key"}` now gets `{"kind": "dpad"}`.

## v3.2.0 (2026-12-26)

- **One sound for every click on a control.** Set the project setting `sfx/control_click` to an effect's name and `Sfx` plays it for every button pressed (by mouse, key or pad: toggles, check boxes and option buttons too), every list row clicked with the left button and every menu item chosen, in every screen, with no code in them: it hooks each control as it enters the tree. A control that should sound something else gets the meta `sfx` with that effect's name, or `""` for none. Unset (the default) nothing changes. `Sfx.click` holds it at run time. Spec `sound/effects/sfx.spec.md` FR-7, test `TC-SX5C`. Grew out of Kpop Dog Walkers' menus.

**Action:** none needed. To give the game's controls a click, add to `project.godot`: `[sfx]` then `control_click="<effect name>"`, and list it in `sound/effects/sfx.game.spec.md`.

## v3.1.0 (2026-12-26)

- **`Sfx`: sound effects.** `sound/effects/sfx.gd`, an autoload, plays sound effects: an effect is a file in `sound/effects/` named in snake_case for what it is (`open_door.wav`, `dog_bark.ogg`), and code plays it once by that name, `Sfx.play("open_door")` (optional dB and pitch), never looped whatever its import. Up to 8 sound at once on their own `Effects` bus (a 9th cuts the oldest), the same effect twice in one frame sounds once, and they play over the paused game. An unknown name plays nothing and warns once; a test (`TC-SX4L`) reads every script and fails on an `Sfx.play("<name>")` with no file. Tests read `Sfx.played`; the runner resets it between tests. Rules: `sound/effects/sfx.spec.md`; how to add an effect and the outline of a game's `sfx.game.spec.md` (its effects, where each plays): `sound/effects/README.md`.

**Action:** `project.godot` is the game's own, so add the autoload under `[autoload]`: `Sfx="*res://sound/effects/sfx.gd"`. A game with effects of its own lists them in `sound/effects/sfx.game.spec.md` and plays them with `Sfx.play`; one that plays sounds its own way can move them to `Sfx`. The sync removes `sound/effects/.gitkeep`.

## v3.0.0 (2026-12-26)

- **A game's audio lives in `sound/`: music in `sound/music/`, sound effects in `sound/effects/`.** The `Music` autoload and its docs move from `music/` to `sound/music/` (`sound/music/music.gd`, `music.spec.md`, `README.md`), next to the game's tracks, and `sound/effects/` is there for sound effects, so a game keeps all its audio in one place. Nothing in `Music` itself changed.

**Action:** `project.godot` is the game's own, so change the autoload under `[autoload]` to `Music="*res://sound/music/music.gd"`. Move the game's tracks (and their `.import` files) from `music/` to `sound/music/` and update their `res://music/...` paths (`git grep -n 'res://music/'`); move `music/music.game.spec.md` to `sound/music/music.game.spec.md` (its link `./music.spec.md` stays right; fix any `../` paths in it by one level). The sync deletes `music/music.gd` and installs the docs in `sound/music/`; then delete the empty `music/` folder. Run the tests: they load every level that plays a track.

## v2.5.1 (2026-12-26)

- **`InputGlyph` shrinks again.** `refresh()` set the glyph's `size` before its `custom_minimum_size`, and a Control's size can't go below its minimum, so a glyph that changed to a smaller one (a wide key cap to the mouse, or to nothing bound) kept the old, larger size: a hint laid out from its size sat off-centre, and an empty glyph still took room. It sets the minimum first now. Test `TC-IG3Z` (`ui/input_glyph.spec.md` FR-2). Found in Kpop Dog Walkers' tug-of-war prompt.
- **`fetch_character` keeps a direction's `.import` files when several renames map onto one name.** Each rename onto an existing animation cleared the orphaned `.import` files of the whole animation, so a direction that only a later rename brings (`pee_stand` → `pee` brings east, `pee_mm` → `pee` east and west) lost them and Godot gave its frames new uids: git churn on every re-fetch. It now clears them only in the directions that rename replaced; `fetch_character` still clears what is left orphaned at the end.

**Action:** a game that worked around the glyph keeping its size (setting `custom_minimum_size` before `size` in its own subclass) can drop the workaround.

## v2.5.0 (2026-12-25)

- **`Music`: background music.** `music/music.gd`, an autoload, plays one track at a time on its own `Music` bus at -8 dB, looped whatever its format (mp3, ogg, wav: no import setting needed), and fades from one track to the next (1.5 s out, 1.5 s in). It keeps playing over the paused game (dialogs, shops). A level asks for its track with `Music.play(path)` (asking for the one already playing does nothing, so every frame is fine) and stops it in `_exit_tree`; a level with a layout can mark music zones (`"music": [{"track": ..., "rect": [c0, r0, c1, r1]}]`) and play the zone the player is in with `Music.zone_track(zones, cell)`. `reset()` silences it between tests. `music/README.md` says how to add a track; a game lists its tracks and where they play in `music/music.game.spec.md`. Spec: `music/music.spec.md`; test `tests/test_music.gd` (fixture `tests/fixtures/music_loop.wav`). Grew out of Kpop Dog Walkers' park theme.

**Action:** `project.godot` is the game's own, so add the autoload under `[autoload]`: `Music="*res://music/music.gd"`. A game that already plays music its own way can keep it, or move it to `Music`.

## v2.4.0 (2026-12-24)

- **Scenes must cut a prop sheet as the catalog does.** A fetch that appends frames to a sheet changes every frame's width, and a generated level made before it still cuts the sheet by the old `hframes`, so its sprites show slices of other frames (a game's dog wash showed half of another shop's sign and someone else's door). New `art-style.spec.md` FR-8: every `Sprite2D` in a `.tscn` that shows a catalog sheet has `hframes` = the sheet's `frames`, `vframes` 1 and a frame it has. `tests/test_art_style.gd` TC-AS8F reads every scene's text (no instancing, so big levels stay fast) and names each stale sprite; `docs/props-pipeline.md` says to generate the levels again after a fetch grows a sheet.

**Action:** after the sync, run the tests. If TC-AS8F lists a scene, generate it again (`./tools/gen <level>`); a hand-made scene gets its `hframes` set to the catalog's `frames`.

## v2.3.0 (2026-12-24)

- **`PerfHud`: a frame-rate readout on F3.** A big level can lose its frame rate without anyone noticing until they play there (a game's 17,000-node level fell to 9 fps because per-frame code walked the tree with `find_children`, 8 ms a walk). `ui/perf_hud.gd`, an autoload, shows one line at the top left of any scene in a debug build: fps, mean and worst frame time, physics time, draw calls and nodes, green / amber / red. F3 toggles it and `user://debug.cfg` keeps the choice across runs; run a scene with `-- --fps` and it also prints every reading as `[fps] ...`, so a scripted run can check a place's frame rate. `offset()` tells a game's own top-left readout how far to move down. `CLAUDE.md` adds the rule: per-frame code never walks the tree (find things by group, or keep a reference from `_ready`). Spec: `ui/perf_hud.spec.md`; test `tests/test_perf_hud.gd`.

**Action:** `project.godot` is the game's own, so add the autoload under `[autoload]`: `PerfHud="*res://ui/perf_hud.gd"`. If the game has a readout of its own at the top left, move it down by `PerfHud.offset()` px.

## v2.2.0 (2026-12-24)

- **`InputGlyph`: button icons that follow the device in use.** A prompt to press something ("Talk" over a stall, "Open" at a door) can show the button as a small pixel-art icon instead of a typed name: a mouse with the button to click lit, the controller's face button (Xbox's coloured letters, PlayStation's shapes, Nintendo's letters) or a key cap for keys, shoulders and triggers. `InputGlyph.new()` with `action = "interact"` draws the first input bound to that action on the device in use, in the input map's order, and redraws itself when the player picks up a controller or puts it down. Spec: `ui/input_glyph.spec.md`; test `tests/test_input_glyph.gd`.

- **`AimInput.stick()`: the right stick alone.** A move that walks with the left stick while it aims (a Zelda-style lock-on that strafes, switching targets with a flick of the right stick) can't use `move()`, which mixes the move keys, the left stick and the right stick. `stick()` reads only the optional `aim_*` actions (ZERO without them); tests set `stick_steer`. Spec: `ui/aim_input.spec.md` FR-6.

**Action:** none.

## v2.1.5 (2026-12-18)

- **Skill `fix-bug`: triage and fix a bug the user found.** From their screenshots or description it finds the spec and code that own the behaviour, decides whether it is a bug, a spec mistake, an art or collision problem, a template bug, or an opinion about a design that works as specified (which it doesn't change without the user's say-so), reproduces it in a failing TC-tagged test, fixes the root cause and its siblings, updates the spec's FRs and QA table and `docs/game.md`, and shows a visual fix next to the user's picture. `CLAUDE.md` points at it.

## v2.1.4 (2026-12-18)

- **`AimInput`: one aim for the keys, the sticks and the mouse.** A hold-to-aim move (a throw's target ring, turning while a bow is drawn) used to read `Input` itself and picked its devices by hand, so a game shipped a ring that slid with the keys and the stick but ignored the mouse. `ui/aim_input.gd` is now the single source of aim: `target()` moves a ground target (onto the pointer once the mouse moves, else slid by the move keys, the left stick or the right stick), `way()` gives a turn, and whichever device moved last leads. `tests/test_aim_input.gd` fails on any gameplay script that reads the move keys, the sticks or the mouse on its own; walking and menus opened at the pointer carry `## AimInput: exempt - <reason>`. Spec: `ui/aim_input.spec.md`; `CLAUDE.md` and `ui/controls.spec.md` FR-6 point at it.

**Action:** after the sync, run the tests. If TC-AI3G lists a script, move its aiming to `AimInput` (`AimInput.new(self)`, `begin()` when the hold starts, `target()` or `way()` each frame), or add the exempt line if it isn't aiming (walking reads the move keys).

## v2.1.3 (2026-12-18)

- **`fetch_character`: animations on a bigger canvas line up with the idle again.** `resize_odd_canvases` fitted animations in name order and measured each against the same direction's idle frames, so an animation named before `idle` (e.g. `bow`) was measured against an idle still on its big canvas, and the idle itself against its own unfitted frames: both landed off the ground (up to 16 px, feet cut off). The idle is now fitted first, against its rotation, and the others against the fitted idle.

## v2.1.2 (2026-12-17)

- **Controls: the right-stick aim actions are optional.** A game whose moves go the way the character faces (no mouse or stick aiming, because the 4- or 8-direction animations can't show any other angle) can leave `aim_*` out of its input map: `tests/test_controls.gd` checks them only when they exist. `ui/controls.spec.md` FR-1 and FR-6 and `CLAUDE.md` say so.

**Action:** none.

## v2.1.1 (2026-12-17)

- **Controllers work in menus: `ui_accept` and `ui_cancel` get the pad buttons.** Godot's built-in `ui_accept` and `ui_cancel` have no controller buttons (only the `ui_` arrows do), so on a pad no button confirmed or closed anything. The template's `project.godot` now overrides them: `ui_accept` = Enter, Kp Enter, Space and the bottom button (Nintendo B, Cross, Xbox A); `ui_cancel` = Escape and the right button (Nintendo A, Circle, Xbox B). The v2.1.0 note said they already had them: they don't. `ui/controls.spec.md` FR-1 and TC-CT1M cover it.

**Action:** in your game's `project.godot`, override `ui_accept` (keycodes Enter 4194309, Kp Enter 4194310, Space 32, plus joypad button 0) and `ui_cancel` (Escape 4194305, plus joypad button 1), or add the two buttons in Project Settings → Input Map (show built-in actions). `tests/test_controls.gd` fails until you do.

## v2.1.0 (2026-12-17)

- **Game controllers: the `Controls` autoload.** `ui/controls.gd` (new shared runtime code, an autoload) makes games playable with a Nintendo Switch Pro Controller, a DualSense/DualShock or an Xbox pad as well as the keyboard and mouse. Godot reads every pad by button position (SDL layout), so one input map serves them all; the template's convention is **the good action on the bottom button** (Nintendo B, PlayStation Cross, Xbox A) and **the back action on the right one** (Nintendo A, Circle, Xbox B), like `ui_accept` / `ui_cancel`. `Controls` tracks the device in use (and emits `changed`), reads the pad's family from its name, names bound inputs as printed on the device (`label(action)`: "Space" or "B"; `names(action, pad, family)` for a controls page), and aims with the right stick (`aim(mouse_vector)`, ZERO = the way the character faces). The template's `project.godot` puts the move actions on the left stick and d-pad and adds `aim_*` on the right stick. `CLAUDE.md` says every action gets a controller binding. Spec: [ui/controls.spec.md](ui/controls.spec.md); tests: `tests/test_controls.gd`. Grew out of Kpop Dog Walkers and Taglit.

**Action:** in your game's `project.godot` (game-owned, not synced): add the autoload `Controls="*res://ui/controls.gd"`; add the left stick (axes 0/1) and d-pad (buttons 11-14) to `move_*`; add `aim_left`/`aim_right`/`aim_up`/`aim_down` on the right stick (axes 2/3, dead zone 0.35); give every action of your own a controller button by position. Aim mouse-aimed moves with `Controls.aim(...)` and replace hand-typed key names in hints with `Controls.label(...)`. Record your bindings in `ui/controls.game.spec.md`.

- **Occlusion: an art-direction option for buildings.** `levels/occlusion.gd` (`Occlusion`, new shared runtime code) makes every building in a generated level get out of the player's way: behind one, or under a gate, it fades; inside a small hall its outside fades to nothing, its hidden interior shows and the rest of the level dims. Big, many-roomed or multi-storey buildings are not opened in place: their door loads their own room scene. `tools/py/level_kit.py` gains `add_occluder`, `add_interior` and `add_occlusion`. The `setup-project` interview asks how buildings show their inside (room scenes, occlusion, or both) and writes it to `docs/game.md` "Art direction". Spec: [levels/occlusion.spec.md](levels/occlusion.spec.md); tests: `tests/test_occlusion.gd`. Grew out of Kpop Dog Walkers' Gyeongbokgung and Taglit's Old City prototype.

**Action:** none. A game that wants it adds a "Buildings and interiors" line to `docs/game.md` "Art direction" and uses the level_kit helpers in its level generator.

## v2.0.0 (2026-12-13)

- **The template's markdown is never merged again: base files and `.game` extensions.** Every sync so far stopped on the docs, skills and specs games had customised (CLAUDE.md, `docs/art-style.spec.md`, `characters/style/style.spec.md`…), and conflict markers ended up committed. Now the template's markdown is **base** (`"base": ["*.md"]` in `template.json`, less `exclude`) and is installed into games exactly like the engine: `install_tools.py` writes it at the pinned release, git-ignored, never committed and never edited there, so `template_sync` installs the new copy and never merges it. A markdown file the game edited stops the install or sync before anything is written, naming where the edit belongs (`-Force` overwrites). A game extends any base file with its own file next to it, `.game` before the extension: `docs/art-style.spec.md` → `docs/art-style.game.spec.md`, `.claude/skills/<skill>/SKILL.md` → `SKILL.game.md`, `CLAUDE.md` → `CLAUDE.game.md`. The extension holds only the game's additions and its overrides (stated as such); where the two disagree, the extension wins. `*.game.md` and `*.game.spec.md` are in `exclude`. [docs/template-sync.md](docs/template-sync.md)
  - `CLAUDE.md` is the template's base instructions, with a new section on base files and extensions, and ends by importing `@CLAUDE.game.md`, the game's own instructions (title, pitch, rules; new game-owned starter, written by `setup-project`).
  - Every base doc, spec and skill starts with a "Template base file" line naming its extension, so Claude reads both wherever it starts.
  - `install_tools.py -Check`: lists installed files that differ from the pinned release (naming the `.game` file each markdown edit belongs in) and the game's extensions, and warns about extensions whose base file is gone.
  - `install_tools.py` no longer overwrites a game's own file that sits where a new release puts an engine file: it stops like an edited engine file (`-Force` overwrites).
  - The `setup-project` skill writes the game's instructions to `CLAUDE.game.md` and a changed camera or rule to the `.game` extension; the `template-sync` skill moves a game's edits into extensions.

**Action (major):** the first sync to this release stops on every markdown file your game customised. For each one the sync lists: diff it against the template version it came from (`git diff refs/template/tags/<locked version> HEAD -- <file>`), write only your game's part into the `.game` extension it names (additions as they are, changed rules as explicit overrides: "Replaces the Canvas row: …", "Replaces FR-2: …"; your own FR/TC ids get a `G`, e.g. `FR-G1`), resolving any leftover `<<<<<<<` markers on the way. Move your title, pitch and game rules from `CLAUDE.md` into `CLAUDE.game.md` (from the template's starter). Then sync with `-Force`: the template's markdown is installed over the old copies and taken out of git (staged as removed). Then `python3 install_tools.py -Check` passes. Steps: "Moving to base files" in [docs/template-sync.md](docs/template-sync.md); the `template-sync` skill does it.

## 1.6.0 (2026-12-12)

- **The house style is the game's, not the template's.** The template's docs used to carry one game's look ("blocky shapes with detailed surfaces", rectangle silhouettes, square heads), and those words went straight into PixelLab prompts: a game with another look got blocky props, and every sync brought the wording back. Now the template keeps only the machinery every look shares (one style id, one palette, scale 1, the 1 px `ink` outline, the colour budget, one camera, pilot then generated finish, the tests), and each game supplies the look in game-owned files that syncs never touch:
  - `art/palette.json` gets `"style_prompt"` (the tail every PixelLab prop, tile and finishing prompt ends with, word for word) and `"character_prompt"` (the style words in every character prompt: `create_character` `description`, `animate_character` `subject_description`).
  - New game-owned `docs/house-style.md` (in `template.json` `exclude`; the template has none): the shape, detail and tone rules for props and characters.
  - New `.claude/skills/setup-project/styles.md`: the presets set-up offers: `blocky` (the old default's wording, rules and character proportions), `flat` (flat colours, one shadow tone, 1 px dark outline, simple soft shapes, for flat chibi casts) and "describe your own", with the `docs/house-style.md` skeleton. No preset is the default: set-up asks.
  - `docs/art-style.spec.md` is style-agnostic: rule 2 "One look" points at the game's definition, rules 2–3 ("Blocky shapes", "Detail with simple lines") and "How much detail" moved to the `blocky` preset, and the floor rule is spelled out (only a group whose name starts with `floor` skips the outline check). New FR-7 / `TC-AS7T` in `tests/test_art_style.gd`: `style_prompt` and `character_prompt` exist and aren't blank. `characters/style/style.spec.md` keeps the method (front drawing, rotation, review, animations), canvas, figure height, outline and top faces; the head, face, hair, body and detail rows moved to the preset, and its prompts use `character_prompt`. `docs/pilot.spec.md` (Finishing step 1), the `props-pipeline`, `brainstorm`, `animation-pipeline` and `setup-project` skills, `CLAUDE.md`, `README.md`, `docs/asset-pipeline.md`, `docs/props-pipeline.md` and `fetch_pixellab`'s usage say "end the prompt with `style_prompt` from `art/palette.json`" and `-Style <house style>`, never literal style words. The template's own `art/palette.json` starter is `"style": "starter"` with neutral prompts.

**Action:** `./tests/run_tests art_style` fails until `art/palette.json` has `style_prompt` and `character_prompt`. Add them, and write `docs/house-style.md` from the skeleton in `.claude/skills/setup-project/styles.md`, with the preset that matches your art (or your own rules). Keep `"style"` as it is (your manifests record it). A game on the old default, such as Taglit, takes the `blocky` preset:

```json
"style_prompt": "blocky clean shapes, 1 px dark outline, flat shading, game prop, no background",
"character_prompt": "flat cut-out cartoon with a perfectly square block head, rectangular body and limbs, flat solid colours, thin black outlines"
```

If you had already put your own style words into `CLAUDE.md`, `docs/art-style.spec.md`, `characters/style/style.spec.md`, `docs/pilot.spec.md` or the `props-pipeline` skill, the sync stops on them as conflicts: move your words into `docs/house-style.md` and `art/palette.json`, and take the template's side of those files.

## 1.5.2 (2026-12-12)

- **Every PixelLab asset belongs to its game.** Games sharing one PixelLab account kept their assets in one unlabeled library. Now each game has a PixelLab identity, `art/pixellab_project.json` (`name`, `folder_id`, `tag`: game-owned, in `template.json` `exclude`, written by the `setup-project` skill, which creates the folder or reuses one with the game's name). Right after any PixelLab call that makes a stored asset, the skills file it in the folder (`add_to_project`) and tag characters and objects `[<game tag>, "pilot"]`, retagged `in-game` when recorded in a manifest and `unused` when replaced or dropped; never deleted. [docs/pixellab-project.spec.md](docs/pixellab-project.spec.md); `CLAUDE.md`, `README.md`, `docs/asset-pipeline.md` (rule 9), `docs/animation-pipeline.md` and the `setup-project`, `animation-pipeline`, `props-pipeline` and `brainstorm` skills follow it.
  - `fetch_character -Id` and `fetch_pixellab -Id` write `"project": "<game tag>"` on the entries they record (and warn when the game has no identity).
  - New `./tools/check_pixellab_project`: checks the identity and that every manifest entry carries the game's tag. Offline: the tools download without an API key and can't see PixelLab folders or tags, so the filing and tagging are MCP calls; `-List` prints them for every asset the manifests use, `-Fix` writes the tag on the entries. `tests/test_pixellab_project.gd` (`art/pixellab_project.gd`) checks the same once a game has an identity. Not in the pre-commit hook.

**Action:** once, with the PixelLab MCP server connected (free calls): do the Backfill in `docs/pixellab-project.spec.md`: create or reuse the game's folder (or its PixelLab game project) and write `art/pixellab_project.json`, `./tools/check_pixellab_project -List` and file and tag those assets `in-game`, then `-Fix`; then review the rest of the account's assets and tag the ones you confirm are this game's `unused`. Until then nothing fails; new fetches warn that there is no identity.

## 1.5.1 (2026-12-12)

- **Pilots are sketches; the finish is generated.** A hand-drawn pilot gets the look about 30–40% of the way (size, silhouette, where the parts sit, palette). Once the user approves it, the finished asset is a PixelLab generation prompted from it: `create_image_pro_flash` at the pilot's canvas, `palette` from `art/palette.json`, a finished asset as `style_image` (never the pilot), a prompt naming every defining part and where it sits, 2–3 variants for the user to pick, ground-aligned on the pilot's canvas and recorded with `fetch_pixellab -Finish -SourceJob -Url`. Detail passes on drawings are no longer the way to finish art (they keep the drawing's flatness and smear latches, seams and lettering into blobs); they are for fixing generated images. New section "Finishing" in `docs/pilot.spec.md`; `docs/art-style.spec.md` rule 8, `docs/art-finish.spec.md`, `docs/asset-pipeline.md`, `docs/brainstorm.md`, `CLAUDE.md`, `README.md` and the `brainstorm` and `props-pipeline` skills follow it. Brainstorm asset plans give every `draw` row a `generate` row for its finish.
- **Pasted reference images are saved at once.** New `tools/save_ref` copies an image (a screenshot pasted into the chat, whose temp file Claude Code clears later, or any file) into a brainstorm's `refs/` as `s<N>_<slug>`, numbered after its sources, with `.gdignore`, skipping duplicates, and prints the Sources row; with no brainstorm yet it goes to the inbox `art/refs/`, and `-Move` takes it into a brainstorm later. `CLAUDE.md`, the `brainstorm` skill and `docs/brainstorm.md` tell Claude to save every pasted reference first thing, in any task.

## 1.5.0 (2026-12-11)

- **The tools can use Python packages.** `tools/requirements.txt` lists them (Pillow for now). The launchers run every tool in the project's `.venv` and set it up with any Python 3.8+ on first use (it needs the network once), and update it when the list changes (`tools/py/_venv.py`); `install_tools.py` does it on install. `.venv/` is git-ignored. `GODOT_AI_NO_VENV=1` runs the tools on your own Python instead.
- `tools/py/_png.py` is a small wrapper over Pillow now, with the same calls (and a new `fill`); the hand-written PNG decoder and encoder are gone. Sheets keep the same pixels and catalog hashes.
- `pack_props` no longer rewrites `props/_preview/.gdignore` on every pack.

**Action:** nothing; the first tool you run after the sync sets up `.venv`. On Debian/Ubuntu, `python3-venv` must be installed.

## 1.4.0 (2026-12-11)

- **`tools/detail_pass`**: puts PixelLab detail passes back onto their drawings. `cut` cuts objects out of a frame for their own passes (and prices them); `apply` pastes the result, keeps the drawing's alpha and ink outline, snaps to the palette, puts back `-Keep` boxes and a `-Border`, and can `-Despeckle`; `keep`, `graft` (carry a pass onto a redrawn frame for free) and `split` (a strip of frames into PNGs). Standard library only, from taglit's PIL scripts; the same pixels.
- `props/_source/recipe_kit.py`: `wall()` takes `tones`, `widths` and `detail`, and by default hand-details each block (chisel marks, chipped corners, hairline cracks), so plain stone needs no paid pass.

## 1.3.0 (2026-12-11)

- **`tests/game_test_case.gd`: the game's part of `TestCase`.** `TestCase` (engine, installed) now extends it and calls its `game_after_each()` after its own cleanup. A game's extra cleanup (data a test edits, worlds to rebuild, screens to free) and its test helpers go there instead of into `tests/test_case.gd`. It is content: committed and yours to edit.
- Mock-ups: sprites take `"lift"` (drawn that many px higher, still sorted at `"at"`: a roof over a footprint) and `"alpha"` (faded: a building out of the player's way).

**Action:** if your `tests/test_case.gd` had game-specific additions, the sync stops on it as an edited engine file: move the additions into `tests/game_test_case.gd` (`game_after_each()` and helpers), then sync with `-Force`.

## 1.2.0 (2026-12-11)

- **Games install the template's tools instead of committing them.** `template.json` has a new `engine` list (`tools/*`, the test runner `tests/run_tests*` and `tests/test_case.gd`). In a game those files come from the release pinned in `template.lock.json`: the new `install_tools.py` (repo root, standalone, Python and git only) writes them and lists them in a managed block of `.gitignore`. Everything else stays content: committed in the game and merged on sync. [docs/template-sync.md](docs/template-sync.md)
  - `template_sync` installs the engine from the new release instead of merging it, takes engine files the game had committed out of git (staged as removed, kept on disk), and stops if an engine file was edited by hand (`-Force` overwrites).
  - The pre-commit hook installs the engine on a fresh clone; the setup skill runs `install_tools.py` after adopting.
  - A game extends the engine with files of its own (`tools/gen_<level>.py`, its own tools), never by editing engine files: those fixes go into the template.

**Action:** sync (with `-Force` if `template.lock.json` is your only uncommitted change), review, and commit: the engine files leave your git history from here on (`git status` shows them as removed; they stay on disk). Every other clone of the game then runs `python3 install_tools.py` once (or lets the pre-commit hook do it). If the sync stops on edited engine files, move the change into a file of your own or into the template, then re-run (or `-Force` to drop it).

## 1.1.1 (2026-12-11)

- `template_sync`: files the template removed are deleted first (and the folders they leave empty), so a new file can replace a removed folder (`tools/mockup/` became the `tools/mockup` launcher; syncing over it used to stop half-way). New executable files (the bash launchers) keep their `+x`, also on Windows, where the sync stages them with `git add --chmod=+x`.
- `tools/art_debt` is executable in git (it wasn't in 1.1.0, so `./tools/art_debt` failed on macOS and Linux).
- Tools exit quietly when their output is piped into `head` and the pipe closes.

**Action:** none; on macOS or Linux, if you synced 1.1.0, this sync fixes `tools/art_debt`'s mode.

## 1.1.0 (2026-12-11)

- **Art finish and art debt** ([docs/art-finish.spec.md](docs/art-finish.spec.md)). Every prop frame now records whether it is PixelLab work or still programmer art, so an approved drawing can no longer pass for finished art.
  - `props/pixellab.json`: hand-made (`file`/`url`) entries always have a `stage`: `pilot`, `drawn` (new: approved, still programmer art), or `final` with its proof: `detail_job` (a detail pass), `source_job` (PixelLab made the whole image) or `accepted` (the user's reason to keep a drawing). PixelLab objects are generated and need no stage.
  - `fetch_pixellab -Promote` now gives `drawn`, not `final`. New `-Finish <cat/name> [-Frame N] -DetailJob <id> | -SourceJob <id> | -Accept "<reason>" [-Url <new png>]` records what finished a frame (and re-packs it in place with `-Url`). Recording a hand-made entry needs `-Stage pilot|drawn` or one of those proofs; every pack refuses a manifest with finish problems.
  - Specs list the unfinished art their sources use: `art_debt: [props:<cat/name>, motion:<anim>]`. Motion pilots are tagged in code with `# @motion_pilot <anim>`. The pre-commit hook (`check_spec_assets`) fails on unlisted or stale debt; `tests/test_art_finish.gd` checks the same and prints each level's debt.
  - `./tools/art_debt`: inventory (PixelLab vs hand), debt per spec, priced in generations from `art/pixellab_prices.json` (recorded from `get_pro_flash_capabilities`); `-Price WxH`, `-All`, `-Strict`, `-Json`, `-Migrate`.
  - `deploy_web` refuses a build with art debt unless given `-AllowArtDebt`. The contact sheet and mock-ups tag drawn (orange D) and pilot (magenta P) frames.
  - Brainstorm and props skills: run `./tools/art_debt` at the start and end of every art task; detail-pass costs come from the price table, never a guess; a deferred detail pass is a priced batch, never an "out of scope" note.
- Releases may be tagged `X.Y.Z` or `vX.Y.Z`: `template_sync` and `template_release` accept both, and `-Version 1.0.0` finds a `v1.0.0` tag and the other way round.

**Action:** run `./tools/art_debt -Migrate -WhatIf`, then `./tools/art_debt -Migrate`: hand-made entries with a `detail_job` become `final`, the rest `drawn` (check any it can't tell, such as a url without a recipe: `-Finish <key> -Frame N -SourceJob <id>` if PixelLab made it), and every spec whose sources use drawn art gets its `art_debt`. Tag each faked animation with `# @motion_pilot <anim>` (`art_debt` lists the untagged "motion pilot" comments) and add `motion:<anim>` to its spec's `art_debt`. Then `./tools/check_spec_assets`, `./tests/run_tests`, and `./tools/art_debt` to see what finishing costs. A drawing that should stay as it is needs the user's word: `-Finish <key> -Accept "<reason>"`.

## 1.0.0 (2026-12-10)

The first release: the baseline that games adopt.

- Template sync: `template.json` (what the template owns), `tools/template_sync` (adopt, check, sync with three-way merges), `template.lock.json` in each game, `tools/template_release` for the template's maintainers. [docs/template-sync.md](docs/template-sync.md)
- Brainstorms show their reference images: each Sources row embeds its image (`<img src="refs/s1_x.png" width="200">`), and `tools/check_brainstorms` (pre-commit) fails on a refs/ image that isn't shown, a broken or web embed, or an image that is only linked. [docs/brainstorm.md](docs/brainstorm.md)
- **Python tools, every OS.** Every tool is now a Python 3.8+ script in `tools/py/` (standard library only: no pip installs, no ImageMagick), and **Python 3.8+ is a requirement**. Each tool has two launchers that only start it with the same options: `tools/<name>` (bash, macOS and Linux) and `tools/<name>.ps1` (Windows). `./tools/<name>` works from bash, zsh and PowerShell. The PNG work (`tools/py/_png.py`) gives the same pixels as before: on 1,504 PNGs the hashes match, a full taglit rebuild repacked 46 sheets with identical pixels and `catalog.json`, and 928 re-imported character frames and 13 `sprite_frames.tres` matched the PowerShell tools. Re-encoded PNGs (repacked sheets, fitted animation frames) differ in bytes, not pixels. `tools/godot` also finds Godot's macOS app bundle; `deploy_web` no longer assumes a Windows butler path.
- **Level generators are Python:** `tools/gen_<level>.py` with `from level_kit import Level`, run with `./tools/gen <level>` (API in `tools/py/level_kit.py`, example in [docs/props-pipeline.md](docs/props-pipeline.md)). The output `.tscn` is the same as the PowerShell kit's for the same calls. `tools/level_kit.ps1`, `collision.ps1`, `spec_assets.ps1` and `image.ps1` are gone.
- `fetch_character -Rename` takes `Long_prompt_folder=Fall,Other=Run` instead of a PowerShell hashtable. Options are case-insensitive and also accepted as `--kebab-case`; `-Help` prints a tool's usage.
- The mock-up scene moved from `tools/mockup/` to `tools/mockup_scene/` (the bash launcher is `tools/mockup`). The pre-commit hook runs the bash launchers, which Git runs on Windows too.
- Docs, skills and diagrams name tools without their extension (`./tools/fetch_pixellab`).
- Everything before: PixelLab asset pipeline, specs with `resource_ids`, fast headless tests, level kit, collision fitting, animation anchoring, skills.

**Action:** install Python 3.8+ if `python3 --version` (Windows: `python --version`) fails. Port any `tools/gen_<level>.ps1` to `tools/gen_<level>.py` (the calls map one to one: `Add-Prop 'k#0' x y 'P' -Solid` becomes `lv.add_prop('k#0', x, y, 'P', solid=True)`) and check that the regenerated `.tscn` matches. Then run `./tools/check_brainstorms` and embed the images it lists in your brainstorms' Sources rows; write not-yet-saved references as code (`` `refs/s9_x.png` ``) with a To do.
