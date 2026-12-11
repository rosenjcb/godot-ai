extends TestCase
## Spec: docs/pilot.spec.md

const MANIFEST := "res://props/pixellab.json"
const STAGES := ["pilot", "drawn", "final"]


func _json(path: String) -> Variant:
	return JSON.parse_string(FileAccess.get_file_as_string(path))


func _pilot_groups() -> Array:
	var m: Dictionary = _json(MANIFEST)
	return m.keys().filter(func(k): return m[k].any(func(e): return e.get("stage", "") == "pilot"))


func _mockups() -> Array:
	var dir := ProjectSettings.globalize_path("res://mockups")
	var out := []
	for f in DirAccess.get_files_at(dir):
		if f.ends_with(".json"):
			out.append(dir.path_join(f))
	return out


## [TC-PI1S] Given props/pixellab.json, when every entry is read, then its stage is absent, pilot, drawn or final
func test_stage_values() -> void:
	var m = _json(MANIFEST)
	check(m is Dictionary, "manifest read")
	for k in m:
		for e in m[k]:
			if e.has("stage"):
				check(STAGES.has(e["stage"]), "%s %s stage '%s'" % [k, e.get("id", "?"), e["stage"]])


## [TC-PI2R] Given every pilot entry, when read, then it is free art with an existing recipe under props/_source/
func test_pilots_are_free_and_have_recipes() -> void:
	var m: Dictionary = _json(MANIFEST)
	for k in m:
		for e in m[k]:
			if e.get("stage", "") != "pilot":
				continue
			check(e.get("kind", "") in ["file", "url"], "%s kind %s" % [k, e.get("kind", "")])
			var r: String = e.get("recipe", "")
			check(r.begins_with("props/_source/"), "%s recipe path '%s'" % [k, r])
			check(FileAccess.file_exists(ProjectSettings.globalize_path("res://" + r)), "%s recipe exists" % k)


## [TC-PI3L] Given main.tscn and every .tscn under levels/ (subfolders too), when their resources are read, then none uses a pilot sheet
func test_levels_use_no_pilots() -> void:
	var cat: Dictionary = _json("res://props/catalog.json")
	var sheets := _pilot_groups().map(func(k): return cat[k]["sheet"] if cat.has(k) else "")
	var scenes := ["res://main.tscn"]
	if DirAccess.dir_exists_absolute("res://levels"):
		_scenes_under("res://levels", scenes)
	for s in scenes:
		var text := FileAccess.get_file_as_string(s)
		for sheet in sheets:
			if sheet != "":
				check(not text.contains('path="%s"' % sheet), "%s uses pilot sheet %s" % [s, sheet])


func _scenes_under(dir: String, out: Array) -> void:
	for f in DirAccess.get_files_at(dir):
		if f.ends_with(".tscn"):
			out.append(dir + "/" + f)
	for d in DirAccess.get_directories_at(dir):
		_scenes_under(dir + "/" + d, out)


## [TC-PI4M] Given every mockups/*.json, when parsed, then its sheets are in the catalog and its scenes exist
func test_mockups_reference_real_assets() -> void:
	var cat: Dictionary = _json("res://props/catalog.json")
	for p in _mockups():
		var l := MockupBuilder.load_layout(p)
		check(l.size() > 0, "%s parses" % p.get_file())
		for item in l.get("floor", []) + l.get("sprites", []):
			check(cat.has(item["sheet"]), "%s sheet %s in catalog" % [p.get_file(), item["sheet"]])
		for c in l.get("characters", []):
			check(ResourceLoader.exists(c["scene"]), "%s scene %s" % [p.get_file(), c["scene"]])
		for im in l.get("images", []):
			check(ResourceLoader.exists(im["file"]), "%s image %s" % [p.get_file(), im["file"]])


## A stand-in catalog: one 1-frame sheet (the project icon), so the builder is tested without any art.
func _fake_catalog() -> Dictionary:
	var tex: Texture2D = load("res://icon.svg")
	var e := {"sheet": "res://icon.svg", "frames": 1, "frame_width": tex.get_width(), "frame_height": tex.get_height()}
	return {"test/floor": e, "test/prop": e}


## [TC-PI5B] Given a layout with one sprite, one floor tile and no camera, when built, then all is at scale 1 with zoom 0.8
func test_builder_scale_and_camera() -> void:
	var root := MockupBuilder.build({
		"floor": [{"sheet": "test/floor", "cells": [0, 0, 1, 1]}],
		"sprites": [{"sheet": "test/prop", "at": [10, 20]}],
	}, _fake_catalog())
	add(root)
	var floor: Node = root.get_node("Floor")
	var world: Node2D = root.get_node("World")
	eq(floor.get_child_count(), 1, "one floor tile")
	eq(world.get_child_count(), 1, "one sprite")
	check(world.y_sort_enabled, "World is y-sorted")
	for s in floor.get_children() + world.get_children():
		vnear((s as Node2D).scale, Vector2.ONE, 0.001, "%s scale" % s.name)
	vnear((world.get_child(0) as Node2D).position, Vector2(10, 20), 0.01, "sprite at its ground point")
	vnear((root.get_node("Camera") as Camera2D).zoom, Vector2(0.8, 0.8), 0.001, "game zoom")


## [TC-PI6C] Given a layout with a character scene that has its own camera, when built, then only the mock-up camera is enabled
func test_builder_disables_character_cameras() -> void:
	var root := MockupBuilder.build({"characters": [{"scene": "res://tests/fixtures/camera_body.tscn", "at": [0, 0]}]}, _fake_catalog())
	add(root)
	var world: Node = root.get_node("World")
	check(world.get_children().any(func(c): return c is CharacterBody2D), "has the character")
	var enabled := root.find_children("*", "Camera2D", true, false).filter(func(c): return (c as Camera2D).enabled)
	eq(enabled.size(), 1, "one enabled camera")
	if enabled.size() == 1:
		eq(String(enabled[0].name), "Camera")
