extends TestCase
## Spec: docs/collision.spec.md
## Every collision shape of a prop or a character matches the box its rule (props/collision.json)
## gives over its art. Measured here independently of tools/py/_collision.py, from the PNGs themselves.

const RULES := "res://props/collision.json"
const CATALOG := "res://props/catalog.json"
const LEVELS_DIR := "res://levels"
const TOL := 1.0     # px

static var _images := {}


func _json(path: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(path))


func _rules() -> Dictionary:
	var r := _json(RULES)
	for k in r.keys():
		if String(k).begins_with("_"):
			r.erase(k)
	return r


func _image(path: String) -> Image:
	if not _images.has(path):
		_images[path] = Image.load_from_file(ProjectSettings.globalize_path(path))
	return _images[path]


## Opaque pixels (alpha > 0) of a region of a PNG, in region coordinates.
func _opaque(path: String, region: Rect2i) -> Rect2:
	var img := _image(path)
	var x0 := region.end.x; var y0 := region.end.y; var x1 := -1; var y1 := -1
	for y in range(region.position.y, region.end.y):
		for x in range(region.position.x, region.end.x):
			if img.get_pixel(x, y).a > 0.0:
				x0 = mini(x0, x); x1 = maxi(x1, x); y0 = mini(y0, y); y1 = maxi(y1, y)
	if x1 < 0:
		return Rect2()
	return Rect2(x0 - region.position.x, y0 - region.position.y, x1 - x0 + 1, y1 - y0 + 1)


## The box a rule gives for an opaque rect (already in node coordinates).
static func rule_box(rule: Dictionary, opaque: Rect2) -> Rect2:
	if rule["mode"] == "sprite":
		return opaque
	var d := minf(float(rule["depth"]), opaque.size.y)
	return Rect2(opaque.position.x, opaque.end.y - d, opaque.size.x, d)


## The rect a CollisionShape2D covers, relative to its body.
func _shape_rect(cs: CollisionShape2D) -> Rect2:
	var s := cs.shape
	var size := Vector2.ZERO
	if s is RectangleShape2D:
		size = s.size
	elif s is CapsuleShape2D:
		size = Vector2(s.radius * 2, s.height)
	else:
		check(false, "%s: unsupported shape %s" % [cs.get_path(), s])
	if absf(absf(cs.rotation) - PI / 2) < 0.01:
		size = Vector2(size.y, size.x)
	return Rect2(cs.position - size / 2, size)


func _rect_near(actual: Rect2, expected: Rect2, msg: String) -> void:
	check(actual.position.distance_to(expected.position) <= TOL * 1.5 and actual.size.distance_to(expected.size) <= TOL * 1.5,
		"%s: shape %s, art says %s" % [msg, actual, expected])


## Solid props of a level: [body, sprite, shape].
func _solid_props(root: Node) -> Array:
	var out := []
	var stack := [root]
	while stack:
		var n: Node = stack.pop_back()
		stack.append_array(n.get_children())
		if n is PhysicsBody2D and n.get_node_or_null("Sprite2D") is Sprite2D:
			for c in n.get_children():
				if c is CollisionShape2D:
					out.append([n, n.get_node("Sprite2D"), c])
	return out


## main.tscn and every .tscn under levels/ (subfolders too).
func _levels() -> Array:
	var out := ["res://main.tscn"]
	var dirs := [LEVELS_DIR] if DirAccess.dir_exists_absolute(LEVELS_DIR) else []
	while dirs:
		var d: String = dirs.pop_back()
		for sub in DirAccess.get_directories_at(d):
			dirs.append(d + "/" + sub)
		for f in DirAccess.get_files_at(d):
			if f.ends_with(".tscn"):
				out.append(d + "/" + f)
	return out


func _sheet_keys() -> Dictionary:
	var by_sheet := {}
	var cat := _json(CATALOG)
	for k in cat:
		by_sheet[cat[k]["sheet"]] = k
	return by_sheet


func _character_scenes() -> Array:
	var out := []
	var dirs := ["res://characters"] if DirAccess.dir_exists_absolute("res://characters") else []
	while dirs:
		var d: String = dirs.pop_back()
		for sub in DirAccess.get_directories_at(d):
			dirs.append(d + "/" + sub)
		for f in DirAccess.get_files_at(d):
			if f.ends_with(".tscn"):
				out.append(d + "/" + f)
	return out


## [anims dir, sprite, shape] of a character scene instance, or [] when it isn't one.
func _character_parts(n: Node) -> Array:
	var spr := n.get_node_or_null("AnimatedSprite2D") as AnimatedSprite2D
	if spr == null or spr.sprite_frames == null:
		return []
	var shape: CollisionShape2D = null
	for c in n.get_children():
		if c is CollisionShape2D:
			shape = c
	if shape == null:
		return []
	return [spr.sprite_frames.resource_path.get_base_dir().trim_prefix("res://"), spr, shape]


func _median(a: Array) -> float:
	a.sort()
	var n := a.size()
	return float(a[(n - 1) / 2]) if n % 2 else (a[n / 2 - 1] + a[n / 2]) / 2.0


## [TC-CF1R] Given props/collision.json, when each rule is read, then its asset exists and its mode is sprite or footprint with a depth
func test_rules_valid() -> void:
	var cat := _json(CATALOG)
	var rules := _rules()
	for k in rules:
		var r: Dictionary = rules[k]
		check(r.get("mode") in ["sprite", "footprint"], "%s: mode '%s'" % [k, r.get("mode")])
		if r.get("mode") == "footprint":
			check(float(r.get("depth", 0)) > 0, "%s: footprint needs depth > 0" % k)
		if String(k).begins_with("anims/"):
			check(DirAccess.dir_exists_absolute("res://%s/rotations" % k), "%s: no rotations folder" % k)
		else:
			check(cat.has(k), "%s: not in props/catalog.json" % k)


## [TC-CF2P] Given main.tscn and every level under levels/, when every solid prop is read, then it has a rule and its box matches the rule over its frame's opaque pixels
func test_level_props_fit() -> void:
	var rules := _rules()
	var sheets := _sheet_keys()
	var n := 0
	for path in _levels():
		var lvl := scene(path).instantiate()
		for p in _solid_props(lvl):
			var spr: Sprite2D = p[1]
			var key: String = sheets.get(spr.texture.resource_path, spr.texture.resource_path)
			if not check_has_rule(rules, key, "%s %s" % [path.get_file(), lvl.get_path_to(p[0])]):
				continue
			var fw := spr.texture.get_width() / spr.hframes
			var fh := spr.texture.get_height() / spr.vframes
			var op := _opaque(spr.texture.resource_path, Rect2i(spr.frame * fw, 0, fw, fh))
			# frame pixels -> body coordinates: the sprite is centred on position + offset
			op.position += spr.position + spr.offset - Vector2(fw, fh) / 2
			_rect_near(_shape_rect(p[2]), rule_box(rules[key], op), "%s %s (%s#%d)" % [path.get_file(), lvl.get_path_to(p[0]), key, spr.frame])
			n += 1
		lvl.free()


## [TC-CF3C] Given every character scene, when its collision shape is read, then it has a rule and the shape matches the rule over the median of its 8 idle rotations
func test_characters_fit() -> void:
	var rules := _rules()
	var n := 0
	for path in _character_scenes():
		var c := scene(path).instantiate()
		var parts := _character_parts(c)
		if parts:
			var anims: String = parts[0]
			var spr: AnimatedSprite2D = parts[1]
			if check_has_rule(rules, anims, path):
				check(spr.scale == Vector2.ONE, "%s: sprite at scale 1" % path)
				var l := []; var t := []; var r := []; var b := []
				var size := Vector2.ZERO
				for f in DirAccess.get_files_at("res://%s/rotations" % anims):
					if not f.ends_with(".png"):
						continue
					var png := "res://%s/rotations/%s" % [anims, f]
					var img := _image(png)
					size = Vector2(img.get_width(), img.get_height())
					var op := _opaque(png, Rect2i(0, 0, img.get_width(), img.get_height()))
					l.append(op.position.x); t.append(op.position.y); r.append(op.end.x); b.append(op.end.y)
				var op := Rect2(_median(l), _median(t), _median(r) - _median(l), _median(b) - _median(t))
				op.position += spr.position + spr.offset - size / 2
				_rect_near(_shape_rect(parts[2]), rule_box(rules[anims], op), "%s (%s)" % [path, anims])
				n += 1
		c.free()


## [TC-CF4F] Given a footprint rule, when applied to an opaque rect, then the box is as wide as the pixels, depth deep, and ends at their bottom; a sprite rule gives the rect itself
func test_rule_box() -> void:
	var op := Rect2(-30, -120, 60, 120)
	eq(rule_box({"mode": "sprite"}, op), op, "sprite = opaque rect")
	eq(rule_box({"mode": "footprint", "depth": 20}, op), Rect2(-30, -20, 60, 20), "footprint")
	eq(rule_box({"mode": "footprint", "depth": 500}, op), op, "footprint no deeper than the art")


func check_has_rule(rules: Dictionary, key: String, where: String) -> bool:
	check(rules.has(key), "%s: no collision rule for '%s' (add it to props/collision.json)" % [where, key])
	return rules.has(key)
