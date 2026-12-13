> **Template base file:** installed from the template in a game (git-ignored, replaced on every sync), never edited there. This game's additions and overrides go in `styles.game.md` next to it: read that too if it exists; it wins where the two disagree.

# House style presets

The `setup-project` skill offers these looks in the interview (step 2, "Art style"). The template's docs hold only the machinery every look shares ([docs/art-style.spec.md](../../../docs/art-style.spec.md): scale 1, one palette, an ink outline, a colour budget, one camera, pilot then generated finish). The look itself is the game's, and lives in game-owned files that template syncs never touch:

| Where | What | From the preset |
|---|---|---|
| `art/palette.json` `"style"` | the style id, recorded on every prop and character entry | **Id** |
| `art/palette.json` `"style_prompt"` | the tail every PixelLab prop, tile and finish prompt ends with, word for word | **style_prompt** |
| `art/palette.json` `"character_prompt"` | the style phrase in every character prompt (`create_character` `description`, `animate_character` `subject_description`) | **character_prompt** |
| `docs/house-style.md` | the shape, detail and tone rules for props and characters | **Rules**, copied under the headings of the [skeleton](#docshouse-stylemd-skeleton) |
| `docs/game.md` "Art direction" | the style id and one line saying what it looks like | **Id** and **In a line** |

Pick one, tune it with the user (words, proportions, detail level), or write a new one with "Describe your own". Once chosen, the words in `style_prompt` and `character_prompt` go into PixelLab prompts unchanged: keep them short, concrete and about the look only (no subject, no camera: the prompt names those first).

## blocky

- **Id:** `blocky`
- **In a line:** blocky shapes with detailed surfaces: rectangle silhouettes, flat tones, small detail drawn in simple lines.
- **style_prompt:** `blocky clean shapes, 1 px dark outline, flat shading, game prop, no background`
- **character_prompt:** `flat cut-out cartoon with a perfectly square block head, rectangular body and limbs, flat solid colours, thin black outlines`
- **Why pick it:** PixelLab keeps hand-drawn rectangles faithfully when it rotates, animates or details them, so the look survives the whole pipeline.

**Rules**

*Shapes.* Build the silhouette and big forms from rectangles with few polygons. Round things (fruit, plates, wheels, curved panels) become chunky squares, octagons or steps. Simple shapes don't mean empty shapes: the surfaces carry detail.

*Detail.* Inside the blocks, add the small things that make an object specific: wrinkles, eyebrows, seams, stitching, wood grain, nails, rivets, hinges, labels, cracks, chips, folds, a price tag. Draw them as short 1 px lines, dots and tiny rectangles (2-4 px), in a darker or lighter tone of the surface they sit on (ink only for deep features: a crack, a hole, an eye). Every mark depicts something; there is no random texture.
- About one detail feature per 8-16 px of surface; big flat areas (a wall, a floor) stay mostly calm.
- Details never change the silhouette or cross the outline, and never use a new colour family.
- At game zoom a detail must still read as a thing (a nail, a seam), not as speckle. If it reads as noise, remove it.
- Floors get the least detail; the things players look at (goods, faces, signs) get the most.

*Tones.* A material has up to three flat tones: the base, a lighter top face (about 20% toward white) and one darker side or shadow tone. No dithering, gradients, anti-aliasing or noise.

*Characters (front drawing, 128x128 canvas, figure centred at x = 64).*

| Part | Rule |
|---|---|
| Head | A square block, about 42 px wide and 38 px tall (x 43-84, y 26-63), as wide as the shoulders. Ears are small rectangles on the sides. |
| Face | Eyes: white rectangles with a 3x3 or 3x4 black pupil. Eyebrows: 2 px thick bars. Nose: a 3-point line in a darker skin tone. Mouth: one straight 1 px line (a smile bends up 1 px at the ends). Glasses, mustaches and stubble are flat rectangles. |
| Hair and hats | Flat blocks or a jagged polygon on top of the head. Hats are rectangles wider than the head (a brim plus a crown). |
| Body | Torso: one rectangle (about x 40-87, y 62-97). Arms: rectangles hanging straight at the sides, with square "mitten" hands. Legs: two short rectangles; shoes are wide flat rectangles. Stubby proportions: the head is about a third of the figure. |
| Details | Small detail in simple 1 px lines and 2-4 px marks, in a darker tone of the skin or cloth: wrinkles and crow's feet on older faces, laugh lines, beard and hair strands, collar and pocket seams, folds at elbows and knees, buttons, patterns, a chain. The head stays a square block; detail lives inside it. |

## flat

- **Id:** `flat`
- **In a line:** flat colours, one shadow tone, 1 px dark outline, simple soft shapes; suits flat chibi characters.
- **style_prompt:** `flat colours, one shadow tone, 1 px dark outline, simple soft shapes, clean and cute, game prop, no background`
- **character_prompt:** `flat chibi cartoon with a big round head, small simple body, flat colours, one shadow tone, 1 px dark outline`
- **Why pick it:** a clean, friendly look that reads well at small sizes and matches chibi casts.

**Rules**

*Shapes.* Simple, soft shapes: rounded corners and curves are welcome, silhouettes stay clear and a little chunky. Round things stay round. Leave out what doesn't read at game zoom.

*Detail.* Sparse. Only the parts that say what the object is (a handle, a label, a lid line), drawn as clean 1 px lines or small shapes in the shadow tone or ink. No texture, grain or wear unless it means something.

*Tones.* Each material is one flat base colour plus one shadow tone (a lighter top face is allowed where the camera shows a top). No dithering, gradients, anti-aliasing or noise.

*Characters (front drawing, 128x128 canvas, figure centred at x = 64).*

| Part | Rule |
|---|---|
| Head | Big and round, about half the figure's height and wider than the shoulders. |
| Face | Simple: dot or small oval eyes (a 1-2 px white highlight is fine), a short curved mouth, little or no nose, blush marks optional. |
| Hair and hats | Soft rounded masses with a few clean strand lines; hats sit on the big head and follow its curve. |
| Body | Small and simple: short rounded torso, stubby arms and legs, round hands and feet. |
| Details | Few: the outfit's key parts (a collar, a stripe, a logo shape) in the shadow tone or ink. |

## Describe your own

Ask the user for the look in their words, with reference images if they have them (save them with `./tools/save_ref`), and write a preset in this form: an **Id** (one lowercase word), **In a line**, a **style_prompt** (the look only, ending with "game prop, no background"), a **character_prompt** (the look only), and the four rule headings (Shapes, Detail, Tones, Characters). Keep the template's machinery: scale 1, palette colours, the 1 px `ink` outline (or say clearly that the game drops it, and change `tests/test_art_style.gd` with it), the colour budget, the camera. Check the words against one free pilot drawing before writing them down. If it might suit other games, offer to add it to this file in the template.

## docs/house-style.md skeleton

```markdown
# House style: <id>

<In a line.> The machinery every look shares (scale 1, palette, ink outline, colour budget, camera, pilot then
generated finish) is in [art-style.spec.md](art-style.spec.md); this file is the look. It is game-owned: template
syncs never touch it. PixelLab prompts end with `style_prompt` (props, tiles, finishes) or carry
`character_prompt` (characters) from [art/palette.json](../art/palette.json), word for word.

## Shapes
## Detail
## Tones
## Characters (front drawing)
```
