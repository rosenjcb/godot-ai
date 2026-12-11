class_name ArtFinish
extends RefCounted
## The finish of each prop frame: PixelLab work, or still programmer art. Spec: docs/art-finish.spec.md
## The same rules as tools/py/_finish.py (the tools' side); keep the two in step.
##
## generated  kind map_object/object, or stage final with source_job
## detailed   stage final with detail_job (a PixelLab detail pass on an approved drawing)
## accepted   stage final with accepted: "<reason>" (a drawing the user kept as final art)
## drawn      stage drawn: approved programmer art (art debt)
## pilot      stage pilot: awaiting approval, mock-ups only (art debt)

const MANIFEST := "res://props/pixellab.json"
const GENERATED_KINDS := ["map_object", "object"]
const STAGES := ["pilot", "drawn", "final"]
const UNFINISHED := ["drawn", "pilot"]
const ORDER := ["pilot", "drawn", "accepted", "detailed", "generated"]   # least finished first


static func manifest() -> Dictionary:
	if not FileAccess.file_exists(MANIFEST):
		return {}
	var m = JSON.parse_string(FileAccess.get_file_as_string(MANIFEST))
	return m if m is Dictionary else {}


static func entry_finish(e: Dictionary) -> String:
	var stage: String = e.get("stage", "")
	if e.get("kind", "") in GENERATED_KINDS:
		return stage if stage in UNFINISHED else "generated"
	if stage in UNFINISHED:
		return stage
	if stage == "final":
		if _has(e, "detail_job"):
			return "detailed"
		if _has(e, "source_job"):
			return "generated"
		if str(e.get("accepted", "")).strip_edges() != "":
			return "accepted"
	return "drawn"


## "" when the entry's finish is valid, else what is wrong.
static func entry_problem(e: Dictionary) -> String:
	var stage: String = e.get("stage", "")
	var kind: String = e.get("kind", "")
	if e.has("stage") and not stage in STAGES:
		return "stage '%s' is not pilot, drawn or final" % stage
	if kind in GENERATED_KINDS:
		return "a PixelLab %s can't be %s" % [kind, stage] if stage in UNFINISHED else ""
	if stage == "":
		return "a %s entry needs a stage (./tools/art_debt -Migrate)" % kind
	if stage == "final" and not (_has(e, "detail_job") or _has(e, "source_job") or str(e.get("accepted", "")).strip_edges() != ""):
		return "final without detail_job, source_job or accepted"
	return ""


static func group_finish(entries: Array) -> String:
	var fs := entries.map(func(e): return entry_finish(e))
	for f in ORDER:
		if f in fs:
			return f
	return "generated"


## Sheet key -> "drawn" / "pilot", for every group that isn't finished.
static func unfinished_sheets(m: Dictionary = {}) -> Dictionary:
	if m.is_empty():
		m = manifest()
	var out := {}
	for k in m:
		var es = m[k]
		var f := group_finish(es if es is Array else [es])
		if f in UNFINISHED:
			out[k] = f
	return out


static func _has(e: Dictionary, key: String) -> bool:
	var v = e.get(key)
	if v is Array:
		return not v.is_empty()
	return v != null and str(v) != ""
