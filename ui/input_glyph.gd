class_name InputGlyph
extends Control
## A small pixel-art icon of the input bound to an action on the device in use: a mouse with the button to click
## lit, a controller face button (its letter, or PlayStation's shape, in the family's colours), the d-pad with the
## direction to press lit and arrowed, or a key cap with the key's or button's name. Put one beside a hint ("[icon] Talk") instead of typing a key name: it follows `Controls`
## as the player switches between the keyboard and mouse and a controller, or picks up a pad of another family.
## Drawn at scale 1 in a 1 px ink outline, so it sits in the world or a HUD like the rest of the art.
## Spec: ui/input_glyph.spec.md

const ControlsScript := preload("res://ui/controls.gd")

const FACE := [JOY_BUTTON_A, JOY_BUTTON_B, JOY_BUTTON_X, JOY_BUTTON_Y]   ## bottom, right, left, top
const DPAD := [JOY_BUTTON_DPAD_UP, JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_RIGHT]
const MOUSE_SIZE := Vector2(9, 11)
const FACE_SIZE := Vector2(11, 11)
const CAP_H := 11.0
const CAP_PAD := 3.0   ## px of key face each side of a key cap's text

## Xbox's letters and PlayStation's shapes by position (bottom, right, left, top); Nintendo's letters are ink.
const XBOX_COLOURS := {JOY_BUTTON_A: Color("#5aa83c"), JOY_BUTTON_B: Color("#d9443a"),
	JOY_BUTTON_X: Color("#3b78d6"), JOY_BUTTON_Y: Color("#e0b028")}
const PS_COLOURS := {JOY_BUTTON_A: Color("#5f84d8"), JOY_BUTTON_B: Color("#e0565b"),
	JOY_BUTTON_X: Color("#cf74bf"), JOY_BUTTON_Y: Color("#3fb59c")}
const PS_SHAPES := {JOY_BUTTON_A: "cross", JOY_BUTTON_B: "circle", JOY_BUTTON_X: "square", JOY_BUTTON_Y: "triangle"}

## Pixel maps: '#' ink, 'o' face, 's' face shadow, 'L' lit, '*' the symbol's colour, '.' clear.
const MOUSE := [
	".#######.",
	"#LLL#ooo#",
	"#LLL#ooo#",
	"#LLL#ooo#",
	"#########",
	"#ooooooo#",
	"#ooooooo#",
	"#ooooooo#",
	"#ooooooo#",
	"#sssssss#",
	".#######.",
]
const BUTTON := [   # an 11 px round button
	"...#####...",
	"..#ooooo#..",
	".#ooooooo#.",
	"#ooooooooo#",
	"#ooooooooo#",
	"#ooooooooo#",
	"#ooooooooo#",
	"#ooooooooo#",
	".#sssssss#.",
	"..#sssss#..",
	"...#####...",
]
const DPAD_MAP := [   # an 11 px d-pad: a cross with 3 px arms, the lower edges shaded
	"...#####...",
	"...#ooo#...",
	"...#ooo#...",
	"####ooo####",
	"#ooooooooo#",
	"#ooooooooo#",
	"#sssooosss#",
	"####ooo####",
	"...#ooo#...",
	"...#sss#...",
	"...#####...",
]
## Each direction's arm: its 3 x 3 inside (top-left cell), lit, with an ink arrow pointing out of the pad.
const DPAD_ARMS := {
	JOY_BUTTON_DPAD_UP: [Vector2i(4, 1), ["L#L", "###", "LLL"]],
	JOY_BUTTON_DPAD_DOWN: [Vector2i(4, 7), ["LLL", "###", "L#L"]],
	JOY_BUTTON_DPAD_LEFT: [Vector2i(1, 4), ["L#L", "##L", "L#L"]],
	JOY_BUTTON_DPAD_RIGHT: [Vector2i(7, 4), ["L#L", "L##", "L#L"]],
}
const SYMBOLS := {   # 5 x 5, drawn at (3, 3) on the button; letters 3 wide, centred
	"A": [".#.", "#.#", "###", "#.#", "#.#"],
	"B": ["##.", "#.#", "##.", "#.#", "##."],
	"X": ["#.#", "#.#", ".#.", "#.#", "#.#"],
	"Y": ["#.#", "#.#", ".#.", ".#.", ".#."],
	"cross": ["#...#", ".#.#.", "..#..", ".#.#.", "#...#"],
	"circle": [".###.", "#...#", "#...#", "#...#", ".###."],
	"square": ["#####", "#...#", "#...#", "#...#", "#####"],
	"triangle": ["..#..", ".#.#.", ".#.#.", "#...#", "#####"],
}

## The action whose input is shown.
@export var action := "ui_accept":
	set(v):
		action = v
		_shown = []
@export var ink := Color("#14110e")     ## outline, key text, Nintendo's letters
@export var face := Color("#f4ead8")    ## a button's or key's face
@export var lit := Color("#f2c14e")     ## the mouse button to click
@export var font_size := 8              ## a key cap's text

var info: Dictionary = {}   ## describe() of `action` on the device in use
var _shown := []            ## [action, using_pad, family] info was made for


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	refresh()


func _process(_delta: float) -> void:
	refresh()


## Re-read the device in use and redraw when it, the family or the action changed.
func refresh() -> void:
	var c := get_node_or_null("/root/Controls")
	var pad: bool = c.using_pad if c else false
	var fam: int = c.family if c else ControlsScript.Family.XBOX
	var key := [action, pad, fam]
	if key == _shown:
		return
	_shown = key
	info = describe(action, pad, fam)
	# the minimum first: a Control's size can't go below its minimum, so a glyph set smaller than the last one kept it
	custom_minimum_size = glyph_size()
	size = custom_minimum_size
	queue_redraw()


## What to draw for `action`: the first input bound to it of the device asked for (the controller's if `pad`, else
## the keyboard's and mouse's, in the input map's order). {"kind": "mouse", "button": MouseButton} for the left,
## right or middle click; {"kind": "face", "button": JoyButton, "text": its name} for a face button; {"kind": "dpad",
## "button": JoyButton, "text": its name} for a direction of the d-pad; {"kind": "key", "text": name} for a key,
## another mouse button, or another controller input (shoulders, triggers, sticks); {} when nothing of that device
## is bound.
static func describe(act: String, pad: bool, fam: int) -> Dictionary:
	if not InputMap.has_action(act):
		return {}
	for e in InputMap.action_get_events(act):
		if pad and e is InputEventJoypadButton and e.button_index in FACE:
			return {"kind": "face", "button": e.button_index, "text": ControlsScript.button_name(e.button_index, fam)}
		if pad and e is InputEventJoypadButton and e.button_index in DPAD:
			return {"kind": "dpad", "button": e.button_index, "text": ControlsScript.button_name(e.button_index, fam)}
		if not pad and e is InputEventMouseButton and e.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT, MOUSE_BUTTON_MIDDLE]:
			return {"kind": "mouse", "button": e.button_index}
		var n := ControlsScript.event_name(e, pad, fam)
		if n != "":
			return {"kind": "key", "text": n}
	return {}


## The glyph's size in px: 9 x 11 for a mouse, 11 x 11 for a face button or the d-pad, a key cap as wide as its text.
func glyph_size() -> Vector2:
	match info.get("kind", ""):
		"mouse":
			return MOUSE_SIZE
		"face", "dpad":
			return FACE_SIZE
		"key":
			var w := ceilf(get_theme_default_font().get_string_size(info["text"], HORIZONTAL_ALIGNMENT_LEFT, -1,
				font_size).x)
			return Vector2(maxf(w + CAP_PAD * 2.0 + 2.0, FACE_SIZE.x), CAP_H)
	return Vector2.ZERO


func _draw() -> void:
	match info.get("kind", ""):
		"mouse":
			_draw_mouse(info["button"])
		"face":
			_draw_face(info["button"], _shown[2])
		"dpad":
			_draw_map(InputGlyph.dpad_rows(info["button"]), Vector2i.ZERO, _colours(lit))
		"key":
			_draw_cap(info["text"])


func _draw_map(rows: Array, at: Vector2i, colours: Dictionary) -> void:
	for y in rows.size():
		var row: String = rows[y]
		for x in row.length():
			var c: String = row[x]
			if colours.has(c):
				draw_rect(Rect2(at.x + x, at.y + y, 1, 1), colours[c])


func _colours(symbol: Color) -> Dictionary:
	return {"#": ink, "o": face, "s": face.darkened(0.18), "L": lit, "*": symbol}


func _draw_mouse(button: int) -> void:
	var rows := MOUSE.duplicate()
	if button == MOUSE_BUTTON_RIGHT:   # light the right half instead of the left
		for y in [1, 2, 3]:
			rows[y] = "#ooo#LLL#"
	elif button == MOUSE_BUTTON_MIDDLE:   # a lit wheel on the divider
		for y in [1, 2, 3]:
			rows[y] = "#ooo" + ("L" if y < 3 else "#") + "ooo#"
	_draw_map(rows, Vector2i.ZERO, _colours(lit))


func _draw_face(button: int, fam: int) -> void:
	_draw_map(BUTTON, Vector2i.ZERO, _colours(ink))
	var sym: String
	var col := ink
	if fam == ControlsScript.Family.PLAYSTATION:
		sym = PS_SHAPES.get(button, "")
		col = PS_COLOURS.get(button, ink)
	else:
		sym = String(info.get("text", ""))
		if fam == ControlsScript.Family.XBOX:
			col = XBOX_COLOURS.get(button, ink)
	if not SYMBOLS.has(sym):
		return
	var rows: Array = []
	for r in SYMBOLS[sym]:
		rows.append(String(r).replace("#", "*"))
	var w: int = String(rows[0]).length()
	_draw_map(rows, Vector2i((11 - w) / 2, 3), _colours(col))


## The d-pad's pixel map with direction `button`'s arm lit and arrowed (DPAD_MAP, DPAD_ARMS).
static func dpad_rows(button: int) -> Array:
	var rows := DPAD_MAP.duplicate()
	if not DPAD_ARMS.has(button):
		return rows
	var at: Vector2i = DPAD_ARMS[button][0]
	var arm: Array = DPAD_ARMS[button][1]
	for y in 3:
		var r := String(rows[at.y + y])
		rows[at.y + y] = r.substr(0, at.x) + String(arm[y]) + r.substr(at.x + 3)
	return rows


func _draw_cap(text: String) -> void:
	var w := int(size.x)
	var h := int(CAP_H)
	var shade := face.darkened(0.18)
	draw_rect(Rect2(1, 0, w - 2, h), ink)            # outline, corners cut
	draw_rect(Rect2(0, 1, w, h - 2), ink)
	draw_rect(Rect2(1, 1, w - 2, h - 2), face)       # face
	draw_rect(Rect2(1, h - 3, w - 2, 2), shade)      # the cap's front edge
	var font := get_theme_default_font()
	var tw := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
	var asc := font.get_ascent(font_size)
	draw_string(font, Vector2(roundf((w - tw) / 2.0), roundf((h - 2 - font.get_height(font_size)) / 2.0 + asc)), text,
		HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, ink)
