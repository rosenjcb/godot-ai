extends TestCase
## Spec: ui/input_glyph.spec.md

const ACT := "_test_glyph"
const ACT2 := "_test_glyph2"


func _bind(act: String, events: Array) -> void:
	InputMap.add_action(act)
	for e in events:
		InputMap.action_add_event(act, e)


func _key(k: Key) -> InputEventKey:
	var e := InputEventKey.new()
	e.physical_keycode = k
	return e


func _mouse(b: MouseButton) -> InputEventMouseButton:
	var e := InputEventMouseButton.new()
	e.button_index = b
	return e


func _pad(b: JoyButton) -> InputEventJoypadButton:
	var e := InputEventJoypadButton.new()
	e.button_index = b
	return e


func _trigger() -> InputEventJoypadMotion:
	var e := InputEventJoypadMotion.new()
	e.axis = JOY_AXIS_TRIGGER_RIGHT
	e.axis_value = 1.0
	return e


func _erase() -> void:
	for a in [ACT, ACT2]:
		if InputMap.has_action(a):
			InputMap.erase_action(a)


## [TC-IG1D] Given actions on the mouse, keys and pad, when describe() reads each device, then the first input of that device: a lit mouse, the family's face button, a key cap, or nothing
func test_describe() -> void:
	var F = Controls.Family
	_bind(ACT, [_mouse(MOUSE_BUTTON_LEFT), _key(KEY_G), _pad(JOY_BUTTON_A), _trigger()])
	eq(InputGlyph.describe(ACT, false, F.XBOX), {"kind": "mouse", "button": MOUSE_BUTTON_LEFT}, "keyboard: the click")
	eq(InputGlyph.describe(ACT, true, F.XBOX), {"kind": "face", "button": JOY_BUTTON_A, "text": "A"}, "xbox")
	eq(InputGlyph.describe(ACT, true, F.PLAYSTATION)["text"], "Cross", "playstation")
	eq(InputGlyph.describe(ACT, true, F.NINTENDO)["text"], "B", "nintendo")
	_bind(ACT2, [_key(KEY_G), _mouse(MOUSE_BUTTON_LEFT)])
	eq(InputGlyph.describe(ACT2, false, F.XBOX), {"kind": "key", "text": "G"}, "the first input wins")
	eq(InputGlyph.describe(ACT2, true, F.XBOX), {}, "no controller input")
	eq(InputGlyph.describe("_no_such_action", false, F.XBOX), {}, "no action")
	_erase()


## [TC-IG2S] Given a glyph on an action, when the controller comes into use and the action changes, then it redraws as a mouse, a face button, a key cap
func test_follows_device() -> void:
	_bind(ACT, [_mouse(MOUSE_BUTTON_LEFT), _pad(JOY_BUTTON_A)])
	_bind(ACT2, [_pad(JOY_BUTTON_RIGHT_SHOULDER)])
	var g := InputGlyph.new()
	g.action = ACT
	add(g)
	eq(g.size, Vector2(9, 11), "mouse")
	Controls.using_pad = true
	await physics_frames(1)
	eq(g.info.get("kind"), "face", "the pad's bottom button")
	eq(g.size, Vector2(11, 11), "a round button")
	g.action = ACT2
	await physics_frames(1)
	eq(g.info, {"kind": "key", "text": "RB"}, "a shoulder: a key cap")
	check(g.size.y == 11 and g.size.x >= 11, "a cap 11 px tall: %s" % g.size)
	_erase()


## [TC-IG3Z] Given a glyph showing a wide key cap, when its action changes to a click and then to one with nothing on the keyboard, then it shrinks to the mouse and then to nothing
func test_shrinks() -> void:
	_bind(ACT, [_key(KEY_SPACE)])
	_bind(ACT2, [_mouse(MOUSE_BUTTON_LEFT)])
	var g := InputGlyph.new()
	g.action = ACT
	add(g)
	check(g.size.x > 11, "a wide cap first: %s" % g.size)
	g.action = ACT2
	await physics_frames(1)
	eq(g.size, Vector2(9, 11), "the mouse, not the cap's width")
	g.action = "_no_such_action"
	await physics_frames(1)
	eq(g.size, Vector2.ZERO, "nothing bound: size zero")
	_erase()


## [TC-IG4P] Given an action on the d-pad's down, when it is described and drawn for a pad, then a d-pad glyph 11 px square with that direction; up lights and arrows the top arm alone, right the right arm
func test_dpad() -> void:
	_bind(ACT, [_key(KEY_Q), _pad(JOY_BUTTON_DPAD_DOWN)])
	eq(InputGlyph.describe(ACT, true, Controls.Family.XBOX), {"kind": "dpad", "button": JOY_BUTTON_DPAD_DOWN, "text": "D-pad down"}, "the d-pad")
	var g := InputGlyph.new()
	g.action = ACT
	add(g)
	Controls.using_pad = true
	await physics_frames(1)
	eq(g.info.get("kind"), "dpad", "drawn as the d-pad")
	eq(g.size, Vector2(11, 11), "11 px square")
	var up := InputGlyph.dpad_rows(JOY_BUTTON_DPAD_UP)
	eq([up[1], up[2], up[3]], ["...#L#L#...", "...#####...", "####LLL####"], "up: the top arm lit, an arrow")
	eq(up[8], "...#ooo#...", "the bottom arm unlit")
	eq(up[5], "#ooooooooo#", "the side arms unlit")
	var right := InputGlyph.dpad_rows(JOY_BUTTON_DPAD_RIGHT)
	eq([right[4].substr(7, 3), right[5].substr(7, 3), right[6].substr(7, 3)], ["L#L", "L##", "L#L"], "right: the right arm")
	eq(right[1], "...#ooo#...", "the top arm unlit")
	_erase()

