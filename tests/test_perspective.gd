extends TestCase
## Spec: docs/perspective.spec.md
## Checked over every character in anims/pixellab.json: an empty project passes, each new one is checked.

const MANIFEST := "res://anims/pixellab.json"


func _manifest() -> Dictionary:
	var d = JSON.parse_string(FileAccess.get_file_as_string(MANIFEST))
	return d if d is Dictionary else {}


## The project's PixelLab view for characters and props (art/palette.json "view").
func _view() -> String:
	var d = JSON.parse_string(FileAccess.get_file_as_string("res://art/palette.json"))
	return String(d.get("view", "")) if d is Dictionary else ""


## Scenes that use a character from the manifest (its used_by), when they exist.
func _character_scenes() -> Array:
	var m := _manifest()
	var out := []
	for k in m:
		var used := "res://" + String(m[k].get("used_by", ""))
		if used.ends_with(".tscn") and ResourceLoader.exists(used) and not out.has(used):
			out.append(used)
	return out


## [TC-PV1C] Given anims/pixellab.json, when every entry is read, then each records the project's view
func test_characters_share_one_view() -> void:
	var view := _view()
	check(view != "", "art/palette.json names the view")
	var m := _manifest()
	for k in m:
		eq(m[k].get("view", ""), view, "%s view" % k)


## [TC-PV2S] Given each character scene, when spawned, then its first child is a GroundShadow at the origin
func test_characters_have_shadows() -> void:
	for path in _character_scenes():
		var n: Node = spawn(path)
		var first := n.get_child(0)
		check(first is GroundShadow, "%s first child is a GroundShadow (got %s)" % [path, first.name])
		if first is GroundShadow:
			vnear((first as Node2D).position, Vector2.ZERO, 0.01, "%s shadow at the feet" % path)
