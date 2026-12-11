extends TestCase
## Spec: docs/art-finish.spec.md
## Every prop frame says whether it is PixelLab work or still programmer art, and every spec admits the
## unfinished art its sources use (art_debt). Checked here from the files themselves, independently of
## tools/py/_finish.py (which the pre-commit hook and ./tools/art_debt use).

const PRICES := "res://art/pixellab_prices.json"
const SKIP := [".godot", ".git", ".cache", "addons", "build", "node_modules"]

static var _sheet_re := RegEx.create_from_string("res://props/([a-z0-9_]+/[a-z0-9_]+)\\.png")
static var _motion_re := RegEx.create_from_string("@motion_pilot\\s+([A-Za-z0-9_]+)")


## Every *.spec.md under res://, as [path, {key: value or Array}].
func _specs() -> Array:
	var out := []
	_walk("res://", out)
	return out


func _walk(dir: String, out: Array) -> void:
	for f in DirAccess.get_files_at(dir):
		if f.ends_with(".spec.md"):
			var p := dir.path_join(f)
			out.append([p, _frontmatter(p)])
	for d in DirAccess.get_directories_at(dir):
		if not d in SKIP:
			_walk(dir.path_join(d), out)


func _frontmatter(path: String) -> Dictionary:
	var lines := FileAccess.get_file_as_string(path).split("\n")
	var fm := {}
	if lines.is_empty() or lines[0].strip_edges() != "---":
		return fm
	for i in range(1, lines.size()):
		var line := lines[i].strip_edges()
		if line == "---":
			break
		var c := line.find(":")
		if c <= 0:
			continue
		var v := line.substr(c + 1).strip_edges()
		if v.begins_with("[") and v.ends_with("]"):
			var items := []
			for x in v.substr(1, v.length() - 2).split(","):
				var t := x.strip_edges().trim_prefix("\"").trim_suffix("\"").trim_prefix("'").trim_suffix("'")
				if t != "":
					items.append(t)
			fm[line.substr(0, c)] = items
		else:
			fm[line.substr(0, c)] = v
	return fm


## The art debt a spec's sources carry: "props:<key>" for unfinished sheets, "motion:<anim>" for tagged fakes.
func _carried(spec: String, fm: Dictionary, unfinished: Dictionary) -> Dictionary:
	var out := {}
	for src in fm.get("sources", []):
		var p := spec.get_base_dir().path_join(src).simplify_path()
		if not (p.ends_with(".tscn") or p.ends_with(".tres") or p.ends_with(".gd")) or not FileAccess.file_exists(p):
			continue
		var text := FileAccess.get_file_as_string(p)
		for m in _sheet_re.search_all(text):
			if unfinished.has(m.get_string(1)):
				out["props:" + m.get_string(1)] = src
		if p.ends_with(".gd"):
			for m in _motion_re.search_all(text):
				out["motion:" + m.get_string(1)] = src
	return out


## [TC-AF1E] Given props/pixellab.json, when every entry is read, then each has a valid finish
func test_every_entry_has_a_finish() -> void:
	var m := ArtFinish.manifest()
	for k in m:
		for e in m[k]:
			var p := ArtFinish.entry_problem(e)
			check(p == "", "%s %s: %s" % [k, e.get("id", "?"), p])


## [TC-AF2F] Given hand-made and PixelLab entries, when their finish is worked out, then only PixelLab work or an acceptance is finished
func test_finish_rules() -> void:
	eq(ArtFinish.entry_finish({"kind": "map_object"}), "generated", "PixelLab object")
	eq(ArtFinish.entry_finish({"kind": "file", "stage": "pilot"}), "pilot")
	eq(ArtFinish.entry_finish({"kind": "file", "stage": "drawn"}), "drawn")
	eq(ArtFinish.entry_finish({"kind": "file", "stage": "final", "detail_job": "j1"}), "detailed")
	eq(ArtFinish.entry_finish({"kind": "file", "stage": "final", "detail_job": ["j1", "j2"]}), "detailed")
	eq(ArtFinish.entry_finish({"kind": "url", "stage": "final", "source_job": "j"}), "generated")
	eq(ArtFinish.entry_finish({"kind": "file", "stage": "final", "accepted": "a 2-colour shadow"}), "accepted")
	eq(ArtFinish.entry_finish({"kind": "file", "stage": "final"}), "drawn", "final without proof is still drawn")
	check(ArtFinish.entry_problem({"kind": "file", "stage": "final"}) != "", "final without proof is a problem")
	check(ArtFinish.entry_problem({"kind": "file"}) != "", "a hand-made entry needs a stage")
	check(ArtFinish.entry_problem({"kind": "map_object", "stage": "drawn"}) != "", "a PixelLab object can't be drawn")
	eq(ArtFinish.group_finish([{"kind": "map_object"}, {"kind": "file", "stage": "drawn"}]), "drawn", "a sheet is as done as its worst frame")


## [TC-AF3D] Given every spec, when its sources are read, then art_debt lists exactly the unfinished art they use
func test_specs_admit_their_debt() -> void:
	var unfinished := ArtFinish.unfinished_sheets()
	for s in _specs():
		var spec: String = s[0]
		var fm: Dictionary = s[1]
		var listed: Array = fm.get("art_debt", [])
		var carried := _carried(spec, fm, unfinished)
		for d in carried:
			check(d in listed, "%s: %s uses %s; add it to art_debt" % [spec, carried[d], d])
		for d in listed:
			check(carried.has(d), "%s: art_debt %s is finished or no longer used: remove it" % [spec, d])


## [TC-AF4L] Given the level scenes, when their sheets are read, then every unfinished one is in some spec's art_debt (and the debt is printed)
func test_level_debt_is_listed() -> void:
	var unfinished := ArtFinish.unfinished_sheets()
	var listed := {}
	for s in _specs():
		for d in s[1].get("art_debt", []):
			listed[d] = s[0]
	var scenes := ["res://main.tscn"]
	if DirAccess.dir_exists_absolute("res://levels"):
		_scenes_under("res://levels", scenes)
	for scene in scenes:
		if not FileAccess.file_exists(scene):
			continue
		var debt := []
		for m in _sheet_re.search_all(FileAccess.get_file_as_string(scene)):
			var key := m.get_string(1)
			if unfinished.has(key) and not ("props:" + key) in debt:
				debt.append("props:" + key)
		for d in debt:
			check(listed.has(d), "%s uses %s art %s that no spec's art_debt lists" % [scene, unfinished[d.substr(6)], d])
		if not debt.is_empty():
			print("    art debt in %s: %s" % [scene.get_file(), ", ".join(debt)])


func _scenes_under(dir: String, out: Array) -> void:
	for f in DirAccess.get_files_at(dir):
		if f.ends_with(".tscn"):
			out.append(dir + "/" + f)
	for d in DirAccess.get_directories_at(dir):
		_scenes_under(dir + "/" + d, out)


## [TC-AF5P] Given art/pixellab_prices.json, when read, then it has a checked date and rising edit tiers
func test_prices() -> void:
	var p = JSON.parse_string(FileAccess.get_file_as_string(PRICES))
	check(p is Dictionary, "prices parse")
	if not p is Dictionary:
		return
	check(str(p.get("checked", "")).length() == 10, "checked date")
	check(str(p.get("revision", "")) != "", "revision")
	var tiers: Array = p["edit"]["tiers"]
	check(tiers.size() > 0, "tiers")
	for i in range(1, tiers.size()):
		check(float(tiers[i]["max_area"]) > float(tiers[i - 1]["max_area"]), "tier %d area rises" % i)
		check(float(tiers[i]["cost"]) >= float(tiers[i - 1]["cost"]), "tier %d cost rises" % i)


## [TC-AF6M] Given a mock-up with a drawn sprite and a finished one, when built, then only the drawn one is tagged
func test_mockup_tags_unfinished() -> void:
	var tex: Texture2D = load("res://icon.svg")
	var e := {"sheet": "res://icon.svg", "frames": 1, "frame_width": tex.get_width(), "frame_height": tex.get_height()}
	var cat := {"test/drawn": e, "test/done": e}
	var layout := {"sprites": [{"sheet": "test/drawn", "at": [0, 0]}, {"sheet": "test/done", "at": [200, 0]}]}
	var root := MockupBuilder.build(layout, cat, {"test/drawn": "drawn"})
	add(root)
	eq(root.get_node("Tags").get_child_count(), 1, "one tag")
	var off := MockupBuilder.build(layout.merged({"tag_unfinished": false}), cat, {"test/drawn": "drawn"})
	add(off)
	eq(off.get_node("Tags").get_child_count(), 0, "tags off")
