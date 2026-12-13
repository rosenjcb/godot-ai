class_name PixellabProject
extends RefCounted
## The game's PixelLab identity and the manifest entries that belong to it. Spec: docs/pixellab-project.spec.md
## The same rules as tools/py/_project.py (the tools' side); keep the two in step.
##
## res://art/pixellab_project.json: { "name": "...", "folder_id": "<uuid>", "tag": "<game slug>" }
## Every entry of anims/pixellab.json and props/pixellab.json carries "project": "<tag>".

const PATH := "res://art/pixellab_project.json"
const MANIFESTS := ["res://anims/pixellab.json", "res://props/pixellab.json"]
const STATUS_TAGS := ["pilot", "in-game", "unused"]

static var _uuid := RegEx.create_from_string("^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
static var _slug := RegEx.create_from_string("^[a-z0-9]+(-[a-z0-9]+)*$")


## The identity, or null when the game has none yet.
static func identity() -> Variant:
	if not FileAccess.file_exists(PATH):
		return null
	return JSON.parse_string(FileAccess.get_file_as_string(PATH))


## What is wrong with an identity ([] when it is valid).
static func identity_problems(ident: Variant) -> Array:
	if not ident is Dictionary:
		return ["%s is not a JSON object" % PATH]
	var out := []
	if str(ident.get("name", "")).strip_edges() == "":
		out.append("name is empty")
	if _uuid.search(str(ident.get("folder_id", ""))) == null:
		out.append("folder_id is not a PixelLab project uuid")
	var tag := str(ident.get("tag", ""))
	if _slug.search(tag) == null or tag.length() > 50:
		out.append("tag '%s' is not a slug (lowercase words joined by '-', at most 50 characters)" % tag)
	elif tag in STATUS_TAGS:
		out.append("tag '%s' is a status tag" % tag)
	return out


## Every manifest entry as [label, entry].
static func entries() -> Array:
	var out := []
	for path in MANIFESTS:
		if not FileAccess.file_exists(path):
			continue
		var m = JSON.parse_string(FileAccess.get_file_as_string(path))
		if not m is Dictionary:
			continue
		for k in m:
			var v = m[k]
			var list: Array = v if v is Array else [v]
			for i in list.size():
				if list[i] is Dictionary:
					out.append(["%s %s [%d]" % [path.get_file(), k, i] if v is Array else "%s %s" % [path.get_file(), k], list[i]])
	return out


## "" when the entry belongs to the game tagged tag, else what is wrong.
static func entry_problem(e: Dictionary, tag: String) -> String:
	var p := str(e.get("project", ""))
	if p == "":
		return "no \"project\""
	if p != tag:
		return "\"project\" is \"%s\", not this game's \"%s\"" % [p, tag]
	return ""
