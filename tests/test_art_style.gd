extends TestCase
## Spec: docs/art-style.spec.md
## Every rule is checked over whatever props exist: an empty project passes, and each new sheet is checked.

const PALETTE := "res://art/palette.json"
const MANIFEST := "res://props/pixellab.json"
const CATALOG := "res://props/catalog.json"
const MAX_COLOURS := 32


func _json(path: String) -> Variant:
	return JSON.parse_string(FileAccess.get_file_as_string(path))


func _palette() -> Dictionary:
	var d = _json(PALETTE)
	return d.get("colors", {}) if d is Dictionary else {}


## The house style id (art/palette.json "style"). Every prop entry records it.
func _style() -> String:
	var d = _json(PALETTE)
	return String(d.get("style", "")) if d is Dictionary else ""


## Groups whose every entry is in the house style.
func _house_groups() -> Array:
	var m: Dictionary = _json(MANIFEST)
	var style := _style()
	return m.keys().filter(func(k): return m[k].size() > 0 and m[k].all(func(e): return e.get("style", "") == style))


## Opaque colours (RGB hex, lower case) of one frame of a sheet.
func _frame_colours(key: String, frame: int) -> Dictionary:
	var e: Dictionary = (_json(CATALOG) as Dictionary)[key]
	var img: Image = (load(e["sheet"]) as Texture2D).get_image()
	img.decompress()
	var w := int(e["frame_width"])
	var seen := {}
	for y in img.get_height():
		for x in range(frame * w, (frame + 1) * w):
			var c := img.get_pixel(x, y)
			if c.a > 0.5:
				seen["#" + c.to_html(false)] = true
	return seen


## [TC-AS1P] Given art/palette.json, when read, then it names the house style and has named #rrggbb colours including ink
func test_palette() -> void:
	check(_style() != "", "palette names the house style")
	var p := _palette()
	check(p.size() > 0, "palette has colours")
	check(p.has("ink"), "palette has ink")
	var re := RegEx.create_from_string("^#[0-9a-f]{6}$")
	for k in p:
		check(re.search(String(p[k])) != null, "%s = %s" % [k, p[k]])


## [TC-AS7T] Given art/palette.json, when read, then style_prompt and character_prompt are non-blank strings
func test_style_prompts() -> void:
	var d = _json(PALETTE)
	for key in ["style_prompt", "character_prompt"]:
		var v = d.get(key) if d is Dictionary else null
		check(v is String and String(v).strip_edges() != "", "art/palette.json has a non-empty %s (the game's style words for PixelLab prompts, docs/art-style.spec.md)" % key)


## [TC-AS2S] Given props/pixellab.json, when every entry is read, then its style is the house style
func test_style_values() -> void:
	var m: Dictionary = _json(MANIFEST)
	var style := _style()
	for k in m:
		for e in m[k]:
			check(e.get("style", "") == style, "%s style '%s' (house style '%s')" % [k, e.get("style", ""), style])


## [TC-AS3C] Given each house-style sheet, when its opaque pixels are read, then every colour is in the palette
func test_uses_palette() -> void:
	var pal := {}
	for v in _palette().values():
		pal[String(v).to_lower()] = true
	var cat: Dictionary = _json(CATALOG)
	for k in _house_groups():
		var off := []
		for f in int(cat[k]["frames"]):
			for c in _frame_colours(k, f):
				if not pal.has(c) and not off.has(c):
					off.append(c)
		check(off.is_empty(), "%s uses colours outside the palette: %s" % [k, off])


## [TC-AS4N] Given each house-style sheet, when each frame's colours are counted, then there are at most 32
func test_few_colours() -> void:
	var cat: Dictionary = _json(CATALOG)
	for k in _house_groups():
		for f in int(cat[k]["frames"]):
			var n := _frame_colours(k, f).size()
			check(n <= MAX_COLOURS, "%s frame %d has %d colours" % [k, f, n])


## [TC-AS5O] Given each non-floor house-style sheet, when read, then it has ink outline pixels
func test_has_outline() -> void:
	var ink := String(_palette().get("ink", "")).to_lower()
	for k in _house_groups():
		if String(k).get_file().begins_with("floor"):
			continue
		check(_frame_colours(k, 0).has(ink), "%s has ink pixels" % k)


## [TC-AS6R] Given each house-style entry, when read, then its recipe is under props/_source/ and exists
func test_has_recipe() -> void:
	var m: Dictionary = _json(MANIFEST)
	for k in _house_groups():
		for e in m[k]:
			var r: String = e.get("recipe", "")
			check(r.begins_with("props/_source/"), "%s recipe '%s'" % [k, r])
			check(FileAccess.file_exists(ProjectSettings.globalize_path("res://" + r)), "%s recipe exists" % k)


## Every .tscn under res://, skipping hidden folders and addons/.
func _scene_files(dir := "res://") -> Array:
	var out := []
	for d in DirAccess.get_directories_at(dir):
		if not d.begins_with(".") and d != "addons":
			out.append_array(_scene_files(dir.path_join(d)))
	for f in DirAccess.get_files_at(dir):
		if f.ends_with(".tscn"):
			out.append(dir.path_join(f))
	return out


## The Sprite2D nodes of a scene file, read from its text (no instancing: big levels hold thousands of nodes):
## [{node (its path: parent/name), texture (res:// path), hframes, vframes, frame}], region sprites left out.
static func sheet_sprites(tscn: String) -> Array:
	var tex := {}
	var ext := RegEx.create_from_string("(?m)^\\[ext_resource ([^\\]]*)\\]")
	var attr := RegEx.create_from_string("(\\w+)=\"([^\"]*)\"")
	for m in ext.search_all(tscn):
		var a := {}
		for am in attr.search_all(m.get_string(1)):
			a[am.get_string(1)] = am.get_string(2)
		if a.get("type", "") == "Texture2D" and a.has("id"):
			tex[a["id"]] = a.get("path", "")
	var out := []
	var head := RegEx.create_from_string("^node name=\"([^\"]*)\"[^\\]]*type=\"Sprite2D\"")
	var parent := RegEx.create_from_string("^[^\\]\n]*parent=\"([^\"]*)\"")
	var prop := RegEx.create_from_string("(?m)^(texture|hframes|vframes|frame|region_enabled) = (.*)$")
	for sec in ("\n" + tscn).split("\n["):
		var h := head.search(sec)
		if h == null:
			continue
		var p := {}
		for m in prop.search_all(sec):
			p[m.get_string(1)] = m.get_string(2).strip_edges()
		if p.get("region_enabled", "false") == "true" or not p.has("texture"):
			continue
		var id := String(p["texture"]).trim_prefix("ExtResource(\"").trim_suffix("\")")
		if not tex.has(id):
			continue
		var par := parent.search(sec)
		var node := h.get_string(1)
		if par != null and par.get_string(1) != ".":
			node = par.get_string(1).path_join(node)
		out.append({"node": node, "texture": tex[id], "hframes": int(p.get("hframes", "1")),
			"vframes": int(p.get("vframes", "1")), "frame": int(p.get("frame", "0"))})
	return out


## [TC-AS8F] Given every scene and props/catalog.json, when each Sprite2D showing a catalog sheet is read, then it cuts the sheet into the catalog's frames (one row) and shows one of them
func test_scenes_cut_sheets() -> void:
	var cat = _json(CATALOG)
	var frames := {}
	if cat is Dictionary:
		for k in cat:
			if cat[k] is Dictionary and cat[k].has("sheet"):
				frames[cat[k]["sheet"]] = [k, int(cat[k].get("frames", 1))]
	for path in _scene_files():
		for s in sheet_sprites(FileAccess.get_file_as_string(path)):
			if not frames.has(s["texture"]):
				continue
			var key: String = frames[s["texture"]][0]
			var n: int = frames[s["texture"]][1]
			var at := "%s %s (%s)" % [path.trim_prefix("res://"), s["node"], key]
			check(s["hframes"] == n and s["vframes"] == 1,
				"%s: cut %dx%d, the sheet has %d frames: generate the scene again" % [at, s["hframes"], s["vframes"], n])
			check(s["frame"] < n, "%s: frame %d of %d" % [at, s["frame"], n])


## [TC-AS9P] Given scene text with a sheet sprite, a region sprite and a plain sprite, when parsed, then the sheet and plain sprites are read with their cut (hframes 1 by default) and the region sprite is left out
func test_sheet_sprites_parse() -> void:
	var t := "[gd_scene format=3]\n\n[ext_resource type=\"Texture2D\" uid=\"uid://x\" path=\"res://props/a/b.png\" id=\"t1\"]\n" \
		+ "[ext_resource type=\"Script\" path=\"res://x.gd\" id=\"s\"]\n\n[node name=\"Root\" type=\"Node2D\"]\n\n" \
		+ "[node name=\"Sprite2D\" type=\"Sprite2D\" parent=\"b_0\"]\ntexture = ExtResource(\"t1\")\nhframes = 3\nframe = 2\noffset = Vector2(0, -8)\n\n" \
		+ "[node name=\"Cut\" type=\"Sprite2D\" parent=\".\"]\ntexture = ExtResource(\"t1\")\nregion_enabled = true\n\n" \
		+ "[node name=\"Plain\" type=\"Sprite2D\" parent=\".\"]\ntexture = ExtResource(\"t1\")\n"
	var s := sheet_sprites(t)
	eq(s.size(), 2, "two sheet sprites")
	if s.size() == 2:
		eq(s[0], {"node": "b_0/Sprite2D", "texture": "res://props/a/b.png", "hframes": 3, "vframes": 1, "frame": 2})
		eq(s[1]["hframes"], 1, "hframes defaults to 1")
