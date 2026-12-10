extends TestCase
## Spec: characters/style/style.spec.md
## Checked over every character in anims/pixellab.json: an empty project passes, each new one is checked.

const MANIFEST := "res://anims/pixellab.json"
const STYLES := ["blocky", "legacy"]


func _manifest() -> Dictionary:
	var d = JSON.parse_string(FileAccess.get_file_as_string(MANIFEST))
	return d if d is Dictionary else {}


## The house style id (art/palette.json "style"), shared by props and characters.
func _style() -> String:
	var d = JSON.parse_string(FileAccess.get_file_as_string("res://art/palette.json"))
	return String(d.get("style", "")) if d is Dictionary else ""


func _house() -> Array:
	var m := _manifest()
	var style := _style()
	return m.keys().filter(func(k): return m[k].get("style", "") == style)


## The canvas side and figure height range for a manifest entry: ordinary, animal or boss.
static func size_rule(entry: Dictionary) -> Dictionary:
	if entry.get("size", "") == "boss":
		return {"canvas": 256, "lo": 220, "hi": 256}
	if entry.get("body", "humanoid") == "quadruped":
		return {"canvas": 128, "lo": 60, "hi": 120}
	return {"canvas": 128, "lo": 95, "hi": 120}


static func fits(entry: Dictionary, canvas: int, h: int) -> bool:
	var r := size_rule(entry)
	return canvas == r["canvas"] and h >= r["lo"] and h <= r["hi"]


func _idle_south(folder: String) -> Image:
	var frames: SpriteFrames = load("res://anims/%s/sprite_frames.tres" % folder)
	return frames.get_frame_texture("idle_south", 0).get_image()


## [TC-ST1S] Given anims/pixellab.json, when every entry is read, then each has the house style or legacy
func test_every_character_has_style() -> void:
	var m := _manifest()
	var ok := [_style(), "legacy"]
	for k in m:
		check(ok.has(m[k].get("style", "")), "%s style '%s'" % [k, m[k].get("style", "")])


## [TC-ST3R] Given each house-style character, when checked, then its recipe and front PNG exist and the recipe canvas fits its size
func test_has_recipe() -> void:
	var m := _manifest()
	for k in _house():
		var recipe := "res://characters/style/%s.recipe.json" % k
		check(FileAccess.file_exists(recipe), "%s recipe" % k)
		check(FileAccess.file_exists("res://characters/style/%s.south.png" % k), "%s front png" % k)
		var r = JSON.parse_string(FileAccess.get_file_as_string(recipe))
		if r is Dictionary:
			var side := float(size_rule(m[k])["canvas"])
			eq(r["job"]["canvas"], [side, side], "%s recipe canvas" % k)


## [TC-ST4F] Given each house-style character, when idle_south loads, then its canvas and figure height fit its size rule
func test_size() -> void:
	var m := _manifest()
	for k in _house():
		var img := _idle_south(k)
		var h := img.get_used_rect().size.y
		check(img.get_width() == img.get_height() and fits(m[k], img.get_width(), h), "%s canvas %s, figure %d px tall" % [k, img.get_size(), h])


## [TC-ST6B] Given a boss entry and an ordinary entry, when the size rules apply, then each accepts only its own size
func test_boss_size_rule() -> void:
	var boss := {"size": "boss"}
	var man := {}
	check(fits(boss, 256, 240), "boss 256 / 240 fits")
	check(not fits(boss, 128, 110), "boss 128 / 110 rejected")
	check(fits(man, 128, 110), "ordinary 128 / 110 fits")
	check(not fits(man, 256, 240), "ordinary 256 / 240 rejected")


## [TC-ST5C] Given each house-style character, when idle_south loads, then it has at most 96 opaque colours
func test_flat_colours() -> void:
	for k in _house():
		var img := _idle_south(k)
		img.decompress()
		var seen := {}
		for y in img.get_height():
			for x in img.get_width():
				var c := img.get_pixel(x, y)
				if c.a > 0.5:
					seen[c.to_rgba32()] = true
		check(seen.size() <= 96, "%s has %d colours" % [k, seen.size()])
