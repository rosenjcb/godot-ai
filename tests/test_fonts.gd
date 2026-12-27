extends TestCase
## Spec: ui/fonts/fonts.spec.md

const TEMPLATE_FONT := "res://ui/fonts/ui_font.tres"
## Folders whose text the player never reads: the tools, the tests, the art pipeline's manifests and sources, builds.
## A game adds its own (a folder of prompts, say) here.
const SKIP := ["res://.godot", "res://addons", "res://tools", "res://tests", "res://build", "res://props", "res://anims",
	"res://art", "res://mockups"]
const EXTS := ["gd", "json", "tscn", "tres"]
## Characters that draw nothing (byte order mark, zero-width joiners, variation selectors): no glyph needed.
const INVISIBLE := [0xFEFF, 0x200B, 0x200C, 0x200D, 0x2060, 0xFE0E, 0xFE0F]

var _non_ascii := RegEx.create_from_string("[^\\x00-\\x7f]")
var _escape := RegEx.create_from_string("\\\\u([0-9a-fA-F]{4})")


## [TC-FN1S] Given project.godot, when the project font is read, then it is a font of the game's own, and it is the default font of every Control and draw_string
func test_project_font() -> void:
	var path := String(ProjectSettings.get_setting("gui/theme/custom_font", ""))
	check(path.begins_with("res://") and ResourceLoader.exists(path),
		"gui/theme/custom_font names a font in the game (web builds have no system fonts): '%s'" % path)
	check(load(path) is Font if ResourceLoader.exists(path) else false, "it is a Font")
	eq(ThemeDB.fallback_font.resource_path, path, "ThemeDB's fallback font, every Control's default")


## [TC-FN2G] Given every script, scene, resource and JSON file the player reads text from, when each character of their strings is looked up in the project font and its fallbacks, then every one has a glyph
func test_every_character_has_a_glyph() -> void:
	var font := ThemeDB.fallback_font
	var missing := {}   # code point -> the files it is in
	for path: String in _files("res://"):
		for code: int in _text_chars(path):
			if code in INVISIBLE or font.has_char(code):
				continue
			if not missing.has(code):
				missing[code] = []
			if missing[code].size() < 3 and not path in missing[code]:
				missing[code].append(path)
	var lines: Array[String] = []
	for code: int in missing:
		lines.append("U+%04X '%s' in %s" % [code, String.chr(code), ", ".join(missing[code])])
	eq(lines, [] as Array[String], "characters with no glyph in %s or its fallbacks (a web build shows them as boxes: add a fallback font, ui/fonts/fonts.spec.md FR-3)" % font.resource_path)


## [TC-FN3W] Given the template's font, when common UI symbols and accented letters are looked up, then each has a glyph: Open Sans for the letters, its DejaVu fallback for the symbols
func test_template_font() -> void:
	var f := load(TEMPLATE_FONT) as FontVariation
	check(f != null and f.base_font != null and f.base_font.resource_path.ends_with("OpenSans-SemiBold.woff2"), "Open Sans SemiBold, the engine's own default")
	for c in "éñüßç—…·€✓✗★☆▶▼◀▲◇●→←↑↓♥♪₩×−":
		check(f.has_char(c.unicode_at(0)), "has %s (U+%04X)" % [c, c.unicode_at(0)])
	check(not f.base_font.has_char("✓".unicode_at(0)), "the symbols come from the fallback")


## The code points of the text in `path` the player may read: every non-ASCII character of a JSON, scene or resource
## file (they only appear in strings), and of a script's string literals (its comments left out; \uXXXX escapes too).
func _text_chars(path: String) -> Array[int]:
	var out: Array[int] = []
	var text := FileAccess.get_file_as_string(path)
	if _non_ascii.search(text) == null and not (path.ends_with(".gd") and text.contains("\\u")):
		return out
	if not path.ends_with(".gd"):
		for m in _non_ascii.search_all(text):
			out.append(m.get_string().unicode_at(0))
		return out
	for line in text.split("\n"):
		if line.to_utf8_buffer().size() == line.length() and not line.contains("\\u"):
			continue   # plain ASCII
		var s := _gd_strings(line)
		for c in s:
			if c.unicode_at(0) > 0x7f:
				out.append(c.unicode_at(0))
		for m in _escape.search_all(s):
			var code := m.get_string(1).hex_to_int()
			if code > 0x7f:
				out.append(code)
	return out


## The characters inside the string literals of one line of GDScript (its comment left out).
static func _gd_strings(line: String) -> String:
	var out := ""
	var quote := ""
	var esc := false
	for c in line:
		if quote != "":
			if esc:
				esc = false
			elif c == "\\":
				esc = true
			elif c == quote:
				quote = ""
				continue
			out += c
		elif c == "#":
			break
		elif c == "\"" or c == "'":
			quote = c
	return out


## The files under `dir` with the game's text (EXTS), less SKIP.
func _files(dir: String) -> Array:
	var out := []
	var da := DirAccess.open(dir)
	if da == null:
		return out
	for f in da.get_files():
		if f.get_extension() in EXTS:
			out.append(dir.path_join(f))
	for sub in da.get_directories():
		var p := dir.path_join(sub)
		if sub.begins_with(".") or p in SKIP:
			continue
		out.append_array(_files(p))
	return out
