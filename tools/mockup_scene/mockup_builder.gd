class_name MockupBuilder
extends RefCounted
## Builds a mock-up scene from a JSON layout: prop sheets placed at scale 1, real character
## scenes, and a camera at the game's zoom. It lets a pilot (free hand drawings) be judged in
## context before any generation is spent. Spec: docs/pilot.spec.md
##
## Layout (mockups/<name>.json); every list is optional:
## {
##   "size": [1600, 900], "background": "#2a241f",
##   "camera": {"center": [0, -130], "zoom": 0.8},
##   "floor":  [{"sheet": "floors/slab", "cells": [x0, y0, cols, rows], "cell": 96, "origin": [0, 48]}],
##             (later entries paint over earlier ones)
##   "sprites": [{"sheet": "buildings/storefront", "frame": 0, "at": [x, y], "repeat": [count, dx, dy],
##               "z": 0, "layer": "world" | "overlay", "region": [x, y, w, h], "flip": false,
##               "lift": 0, "alpha": 1.0}],
##             ("at" is where the sprite meets the ground; "world" sprites are y-sorted with the characters.
##              "lift" draws the sprite that many px higher while it still sorts at "at": a roof over a footprint.
##              "alpha" fades it: a building that gets out of the way of the player behind it)
##   "lines":  [{"from": [x, y], "to": [x, y], "color": "#2a2a2a", "width": 1, "z": 5, "repeat": [count, dx, dy]}],
##   "characters": [{"scene": "res://characters/player/player.tscn", "at": [x, y]}],
##   "images": [{"file": "res://characters/style/<folder>.south.png", "at": [x, y], "offset_y": -57}]
##             (a single picture, e.g. a pilot character's hand-drawn front view before it has a scene;
##              centred like a character sprite, so offset_y puts its feet on "at")
##   "tag_unfinished": true   (default: a corner tag on every drawn "D" / pilot "P" sprite and floor,
##                             docs/art-finish.spec.md; false for a clean picture)
## }

const CATALOG := "res://props/catalog.json"
const DEFAULT_ZOOM := 0.8      # the game camera (change it with the camera)
const TAG_COLORS := {"drawn": Color("#e67814"), "pilot": Color("#c828a0")}


static func load_layout(path: String) -> Dictionary:
	var d = JSON.parse_string(FileAccess.get_file_as_string(path))
	return d if d is Dictionary else {}


static func catalog() -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(CATALOG))


static func _v(a: Array) -> Vector2:
	return Vector2(float(a[0]), float(a[1]))


## Positions for an item with an optional "repeat": [count, dx, dy].
static func _spots(item: Dictionary, key := "at") -> Array:
	var rep: Array = item.get("repeat", [1, 0, 0])
	var out := []
	for i in int(rep[0]):
		out.append(Vector2(float(rep[1]) * i, float(rep[2]) * i if rep.size() > 2 else 0.0))
	return out


static func _texture(cat: Dictionary, key: String) -> Texture2D:
	if not cat.has(key):
		push_error("mockup: no catalog sheet %s" % key)
		return null
	return load(cat[key]["sheet"])


## `cat` defaults to props/catalog.json, `unfinished` (sheet -> "drawn"/"pilot") to the manifest's
## (tests pass their own).
static func build(layout: Dictionary, cat: Dictionary = {}, unfinished: Variant = null) -> Node2D:
	if cat.is_empty():
		cat = catalog()
	if unfinished == null:
		unfinished = ArtFinish.unfinished_sheets()
	if not layout.get("tag_unfinished", true):
		unfinished = {}
	var root := Node2D.new()
	root.name = "Mockup"
	var bg := ColorRect.new()
	bg.name = "Background"
	bg.color = Color(layout.get("background", "#2a241f"))
	bg.position = Vector2(-4000, -4000)
	bg.size = Vector2(8000, 8000)
	bg.z_index = -100
	root.add_child(bg)

	var floor := Node2D.new(); floor.name = "Floor"; floor.z_index = -10; root.add_child(floor)
	var world := Node2D.new(); world.name = "World"; world.y_sort_enabled = true; root.add_child(world)
	var overlay := Node2D.new(); overlay.name = "Overlay"; root.add_child(overlay)
	var tags := Node2D.new(); tags.name = "Tags"; tags.z_index = 100; root.add_child(tags)

	for f in layout.get("floor", []):
		var tex := _texture(cat, f["sheet"])
		var c: Array = f["cells"]
		var cell := float(f.get("cell", 96))
		var origin := _v(f.get("origin", [0, 0]))
		for gy in range(int(c[1]), int(c[1]) + int(c[3])):
			for gx in range(int(c[0]), int(c[0]) + int(c[2])):
				var t := Sprite2D.new()
				t.texture = tex
				t.centered = false
				t.position = origin + Vector2(gx, gy) * cell
				floor.add_child(t)
		if unfinished.has(f["sheet"]):
			_tag(tags, unfinished[f["sheet"]], origin + Vector2(int(c[0]), int(c[1])) * cell)

	for s in layout.get("sprites", []):
		var tex := _texture(cat, s["sheet"])
		var e: Dictionary = cat.get(s["sheet"], {})
		var frames := int(e.get("frames", 1))
		var h := float(e.get("frame_height", tex.get_height() if tex else 0))
		for d in _spots(s):
			var sp := Sprite2D.new()
			sp.texture = tex
			if frames > 1:
				sp.hframes = frames
				sp.frame = int(s.get("frame", 0))
			if s.has("region"):
				var r: Array = s["region"]
				sp.region_enabled = true
				sp.region_rect = Rect2(float(r[0]), float(r[1]), float(r[2]), float(r[3]))
				h = float(r[3])
			var lift := float(s.get("lift", 0))
			sp.offset = Vector2(0, -h / 2.0 - lift)   # anchored where it meets the ground
			sp.modulate.a = float(s.get("alpha", 1.0))
			sp.flip_h = bool(s.get("flip", false))
			sp.z_index = int(s.get("z", 0))
			sp.position = _v(s["at"]) + d
			(overlay if s.get("layer", "world") == "overlay" else world).add_child(sp)
			if unfinished.has(s["sheet"]):
				var w := float(s["region"][2]) if s.has("region") else float(e.get("frame_width", 0))
				_tag(tags, unfinished[s["sheet"]], sp.position + Vector2(-w / 2.0, -h - lift))

	for l in layout.get("lines", []):
		for d in _spots(l, "from"):
			var line := Line2D.new()
			line.width = float(l.get("width", 1))
			line.default_color = Color(l.get("color", "#2a2a2a"))
			line.z_index = int(l.get("z", 0))
			line.points = PackedVector2Array([_v(l["from"]) + d, _v(l["to"]) + d])
			overlay.add_child(line)

	for c in layout.get("characters", []):
		var n: Node2D = load(c["scene"]).instantiate()
		n.position = _v(c["at"])
		for k in n.find_children("*", "Camera2D", true, false):
			(k as Camera2D).enabled = false              # the mock-up camera is the only one
		world.add_child(n)

	for im in layout.get("images", []):
		var sp := Sprite2D.new()
		sp.texture = load(im["file"])
		sp.offset = Vector2(0, float(im.get("offset_y", -57)))
		sp.position = _v(im["at"])
		world.add_child(sp)

	var cam := Camera2D.new()
	cam.name = "Camera"
	var cd: Dictionary = layout.get("camera", {})
	cam.position = _v(cd.get("center", [0, 0]))
	var z := float(cd.get("zoom", DEFAULT_ZOOM))
	cam.zoom = Vector2(z, z)
	root.add_child(cam)
	return root


## A corner tag on unfinished art: orange "D" (drawn, programmer art) or magenta "P" (pilot).
static func _tag(parent: Node, finish: String, top_left: Vector2) -> void:
	var box := ColorRect.new()
	box.color = TAG_COLORS.get(finish, Color.RED)
	box.size = Vector2(14, 14)
	box.position = top_left
	var l := Label.new()
	l.text = finish.substr(0, 1).to_upper()
	l.add_theme_font_size_override("font_size", 11)
	l.add_theme_color_override("font_color", Color.WHITE)
	l.position = Vector2(3, -2)
	box.add_child(l)
	parent.add_child(box)


## Stop every script under the mock-up, so characters hold still for the picture.
static func freeze(root: Node) -> void:
	for k in root.find_children("*", "", true, false):
		k.set_process(false)
		k.set_physics_process(false)
