extends Node
## Autoload `Controls`: which device the player is using now (keyboard and mouse, or a game controller), the
## controller's family (Nintendo, PlayStation, Xbox), the names printed on its buttons, the names of the inputs bound
## to an action (for hints and a controls page), and where a move made from the controller is aimed (the right
## stick, actions `aim_left` / `aim_right` / `aim_up` / `aim_down`).
##
## Godot reads every controller through SDL's standard layout, by POSITION: JOY_BUTTON_A is the bottom face button
## (Nintendo B, PlayStation Cross, Xbox A), JOY_BUTTON_B the right one (Nintendo A, PlayStation Circle, Xbox B). So
## one input map serves all of them: bind the good action to the bottom button and the back action to the right
## one. Godot's built-in ui_accept and ui_cancel have no controller buttons, so project.godot overrides them with
## their keys plus the bottom and right buttons (menus and dialogs then work on a pad). Spec: ui/controls.spec.md

signal changed   ## the device in use or the controller's family changed

enum Family { XBOX, PLAYSTATION, NINTENDO }

## Button names by family, for SDL's buttons ("lt"/"rt" are the trigger axes).
const NAMES := {
	Family.XBOX: {JOY_BUTTON_A: "A", JOY_BUTTON_B: "B", JOY_BUTTON_X: "X", JOY_BUTTON_Y: "Y",
		JOY_BUTTON_LEFT_SHOULDER: "LB", JOY_BUTTON_RIGHT_SHOULDER: "RB", "lt": "LT", "rt": "RT",
		JOY_BUTTON_LEFT_STICK: "LS", JOY_BUTTON_RIGHT_STICK: "RS",
		JOY_BUTTON_BACK: "View", JOY_BUTTON_START: "Menu", JOY_BUTTON_GUIDE: "Xbox"},
	Family.PLAYSTATION: {JOY_BUTTON_A: "Cross", JOY_BUTTON_B: "Circle", JOY_BUTTON_X: "Square",
		JOY_BUTTON_Y: "Triangle", JOY_BUTTON_LEFT_SHOULDER: "L1", JOY_BUTTON_RIGHT_SHOULDER: "R1", "lt": "L2",
		"rt": "R2", JOY_BUTTON_LEFT_STICK: "L3", JOY_BUTTON_RIGHT_STICK: "R3",
		JOY_BUTTON_BACK: "Create", JOY_BUTTON_START: "Options", JOY_BUTTON_GUIDE: "PS"},
	Family.NINTENDO: {JOY_BUTTON_A: "B", JOY_BUTTON_B: "A", JOY_BUTTON_X: "Y", JOY_BUTTON_Y: "X",
		JOY_BUTTON_LEFT_SHOULDER: "L", JOY_BUTTON_RIGHT_SHOULDER: "R", "lt": "ZL", "rt": "ZR",
		JOY_BUTTON_LEFT_STICK: "L-stick click", JOY_BUTTON_RIGHT_STICK: "R-stick click",
		JOY_BUTTON_BACK: "-", JOY_BUTTON_START: "+", JOY_BUTTON_GUIDE: "Home"},
}
const DPAD := {JOY_BUTTON_DPAD_UP: "D-pad up", JOY_BUTTON_DPAD_DOWN: "D-pad down",
	JOY_BUTTON_DPAD_LEFT: "D-pad left", JOY_BUTTON_DPAD_RIGHT: "D-pad right"}
const MOUSE := {MOUSE_BUTTON_LEFT: "Left click", MOUSE_BUTTON_RIGHT: "Right click", MOUSE_BUTTON_MIDDLE: "Middle click",
	MOUSE_BUTTON_WHEEL_UP: "Wheel up", MOUSE_BUTTON_WHEEL_DOWN: "Wheel down"}
const STICK_PUSH := 0.5   ## a stick pushed this far (or a trigger) counts as using the controller
const MOUSE_MOVE := 6.0   ## px the mouse must move in one event to switch back to the keyboard and mouse
const AIM_REACH := 64.0   ## px: the length of a right-stick aim (any length works; the way is what counts)

var using_pad := false
var family := Family.XBOX


func reset() -> void:
	using_pad = false
	family = Family.XBOX


## The family a controller's name (Input.get_joy_name) belongs to; anything unknown reads as Xbox.
static func family_of(joy_name: String) -> Family:
	var n := joy_name.to_lower()
	for w in ["nintendo", "switch", "joy-con", "pro controller"]:
		if w in n:
			return Family.NINTENDO
	for w in ["playstation", "dualsense", "dualshock", "ps3", "ps4", "ps5", "sony"]:
		if w in n:
			return Family.PLAYSTATION
	return Family.XBOX


## The name printed on SDL button `b` (a JoyButton, or "lt"/"rt") on a controller of `fam`.
static func button_name(b: Variant, fam: Family) -> String:
	if DPAD.has(b):
		return DPAD[b]
	return NAMES[fam].get(b, "Button %s" % b)


## The name of one bound input as the player reads it ("G", "Left click", "B", "L-stick", "ZR"), or "" for an event
## that isn't of the kind asked for (`pad`: controller inputs; else keys and mouse buttons).
static func event_name(e: InputEvent, pad: bool, fam: Family) -> String:
	if pad:
		if e is InputEventJoypadButton:
			return button_name(e.button_index, fam)
		if e is InputEventJoypadMotion:
			match e.axis:
				JOY_AXIS_LEFT_X, JOY_AXIS_LEFT_Y:
					return "L-stick"
				JOY_AXIS_RIGHT_X, JOY_AXIS_RIGHT_Y:
					return "R-stick"
				JOY_AXIS_TRIGGER_LEFT:
					return button_name("lt", fam)
				JOY_AXIS_TRIGGER_RIGHT:
					return button_name("rt", fam)
		return ""
	if e is InputEventKey:
		return key_name(key_code(e))
	if e is InputEventMouseButton:
		return MOUSE.get(e.button_index, "Mouse %d" % e.button_index)
	return ""


## The key an event is bound to: its physical key (the same place on every layout), else its key.
static func key_code(e: InputEventKey) -> Key:
	return e.physical_keycode if e.physical_keycode != KEY_NONE else e.keycode


## Whether `code` is on the numeric keypad: most laptops have none, and on a full keyboard it doubles a main key.
static func is_keypad(code: Key) -> bool:
	return code == KEY_KP_ENTER or (code >= KEY_KP_MULTIPLY and code <= KEY_KP_9)


## A key's name as the player reads it: Godot's ("Space", "Enter", "Shift"), the keypad's as "Numpad Enter",
## "Numpad 5" (Godot says "Kp Enter").
static func key_name(code: Key) -> String:
	var n := OS.get_keycode_string(code)
	return "Numpad " + n.substr(3) if is_keypad(code) and n.begins_with("Kp ") else n


## The names of the inputs bound to `action` (each once, in the input map's order): the controller's if `pad`,
## else the keyboard's and mouse's. A keypad key is left out when the action has a key off the keypad (Enter and
## Numpad Enter name one input: "Enter").
static func names(action: String, pad: bool, fam := Family.XBOX) -> PackedStringArray:
	var out := PackedStringArray()
	if not InputMap.has_action(action):
		return out
	var events := InputMap.action_get_events(action)
	var main_key := not pad and events.any(func(e: InputEvent) -> bool:
		return e is InputEventKey and not is_keypad(key_code(e)))
	for e in events:
		if main_key and e is InputEventKey and is_keypad(key_code(e)):
			continue
		var n := event_name(e, pad, fam)
		if n != "" and not n in out:
			out.append(n)
	return out


## The inputs bound to `action` on the device in use, joined with "/" (for a hint: "[%s] jump" % label("jump")).
func label(action: String) -> String:
	return "/".join(names(action, using_pad, family))


## Whether `e` means the player picked up the controller (true), the keyboard or mouse (false), or neither (null).
static func pad_event(e: InputEvent) -> Variant:
	var pad: Variant = null
	if e is InputEventJoypadButton and e.pressed:
		pad = true
	elif e is InputEventJoypadMotion and absf(e.axis_value) >= STICK_PUSH:
		pad = true
	elif (e is InputEventKey or e is InputEventMouseButton) and e.pressed:
		pad = false
	elif e is InputEventMouseMotion and e.relative.length() >= MOUSE_MOVE:
		pad = false
	return pad

func _input(e: InputEvent) -> void:
	var pad: Variant = pad_event(e)
	if pad == null:
		return
	var fam := family_of(Input.get_joy_name(e.device)) if pad else family
	if pad != using_pad or fam != family:
		using_pad = pad
		family = fam
		changed.emit()


## The right stick, as an aim (px, AIM_REACH long), or ZERO when it rests (or there are no aim_* actions).
func stick_aim() -> Vector2:
	if not InputMap.has_action("aim_left"):
		return Vector2.ZERO
	var v := Input.get_vector("aim_left", "aim_right", "aim_up", "aim_down")
	return v.normalized() * AIM_REACH if v.length() > 0.0 else Vector2.ZERO


## Where a move made now is aimed: `mouse` (px from the character) on the keyboard and mouse; on the controller the
## right stick, else ZERO (the caller's fallback: the way the character faces, which the left stick turns).
func aim(mouse: Vector2) -> Vector2:
	return stick_aim() if using_pad else mouse
