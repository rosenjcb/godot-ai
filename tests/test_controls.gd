extends TestCase
## Spec: ui/controls.spec.md

const TEST_ACTION := "_test_controls"


func _has(action: String, pred: Callable) -> bool:
	for e in InputMap.action_get_events(action):
		if pred.call(e):
			return true
	return false


func _btn(action: String, b: int) -> bool:
	return _has(action, func(e): return e is InputEventJoypadButton and e.button_index == b)


func _axis(action: String, a: int, sign: float) -> bool:
	return _has(action, func(e): return e is InputEventJoypadMotion and e.axis == a and signf(e.axis_value) == sign)


## [TC-CT1M] Given project.godot, when the input map is read, then ui_accept/ui_cancel have the bottom/right buttons, move_* the left stick and d-pad, aim_* the right stick, and Controls is an autoload
func test_input_map() -> void:
	check(_btn("ui_accept", JOY_BUTTON_A) and _has("ui_accept", func(e): return e is InputEventKey and e.keycode == KEY_ENTER), "ui_accept: Enter, bottom")
	check(_btn("ui_cancel", JOY_BUTTON_B) and _has("ui_cancel", func(e): return e is InputEventKey and e.keycode == KEY_ESCAPE), "ui_cancel: Escape, right")
	check(_axis("move_left", JOY_AXIS_LEFT_X, -1.0) and _btn("move_left", JOY_BUTTON_DPAD_LEFT), "move left")
	check(_axis("move_down", JOY_AXIS_LEFT_Y, 1.0) and _btn("move_down", JOY_BUTTON_DPAD_DOWN), "move down")
	if InputMap.has_action("aim_left"):   # optional: a game whose moves go the way the character faces has none
		check(_axis("aim_right", JOY_AXIS_RIGHT_X, 1.0) and _axis("aim_up", JOY_AXIS_RIGHT_Y, -1.0), "aim: right stick")
	check(ProjectSettings.has_setting("autoload/Controls"), "Controls autoload")


## [TC-CT2F] Given controller names, when family_of() reads them, then Nintendo, PlayStation, PlayStation, Xbox, Xbox
func test_family() -> void:
	var F = Controls.Family
	eq(Controls.family_of("Nintendo Switch Pro Controller"), F.NINTENDO, "pro controller")
	eq(Controls.family_of("PS5 Controller"), F.PLAYSTATION, "ps5")
	eq(Controls.family_of("DualSense Wireless Controller"), F.PLAYSTATION, "dualsense")
	eq(Controls.family_of("Xbox Series Controller"), F.XBOX, "xbox")
	eq(Controls.family_of("Generic USB Joystick"), F.XBOX, "unknown")


## [TC-CT3N] Given each family, when button_name() names the bottom and right buttons and the right trigger, then B/A/ZR, Cross/Circle/R2, A/B/RT
func test_names() -> void:
	var F = Controls.Family
	for row in [[F.NINTENDO, "B/A/ZR"], [F.PLAYSTATION, "Cross/Circle/R2"], [F.XBOX, "A/B/RT"]]:
		var f = row[0]
		eq("%s/%s/%s" % [Controls.button_name(JOY_BUTTON_A, f), Controls.button_name(JOY_BUTTON_B, f),
			Controls.button_name("rt", f)], row[1])


## [TC-CT4L] Given an action on G, left click, the bottom button and the right trigger, when it is named per device, then the keys, then the Switch pad's names
func test_action_names() -> void:
	InputMap.add_action(TEST_ACTION)
	var k := InputEventKey.new()
	k.physical_keycode = KEY_G
	var m := InputEventMouseButton.new()
	m.button_index = MOUSE_BUTTON_LEFT
	var b := InputEventJoypadButton.new()
	b.button_index = JOY_BUTTON_A
	var t := InputEventJoypadMotion.new()
	t.axis = JOY_AXIS_TRIGGER_RIGHT
	t.axis_value = 1.0
	for e in [k, m, b, t]:
		InputMap.action_add_event(TEST_ACTION, e)
	eq(Array(Controls.names(TEST_ACTION, false)), ["G", "Left click"], "keyboard")
	eq(Array(Controls.names(TEST_ACTION, true, Controls.Family.NINTENDO)), ["B", "ZR"], "switch")
	eq(Controls.label(TEST_ACTION), "G/Left click", "label: keyboard")
	Controls.using_pad = true
	Controls.family = Controls.Family.NINTENDO
	eq(Controls.label(TEST_ACTION), "B/ZR", "label: switch")
	InputMap.erase_action(TEST_ACTION)


## [TC-CT5D] Given input events, when pad_event() reads them, then buttons and pushed sticks mean the pad, keys and real mouse moves the keyboard
func test_pad_event() -> void:
	var b := InputEventJoypadButton.new()
	b.pressed = true
	eq(Controls.pad_event(b), true, "button")
	var m := InputEventJoypadMotion.new()
	m.axis_value = 0.2
	eq(Controls.pad_event(m), null, "stick drift")
	m.axis_value = 0.8
	eq(Controls.pad_event(m), true, "stick pushed")
	var k := InputEventKey.new()
	k.pressed = true
	eq(Controls.pad_event(k), false, "key")
	var mm := InputEventMouseMotion.new()
	mm.relative = Vector2(2, 0)
	eq(Controls.pad_event(mm), null, "mouse jitter")
	mm.relative = Vector2(10, 0)
	eq(Controls.pad_event(mm), false, "mouse moved")


## [TC-CT6A] Given the keyboard, then the pad in use with the right stick at rest, when aim() is asked, then the mouse, then ZERO (her facing)
func test_aim() -> void:
	vnear(Controls.aim(Vector2(40, 0)), Vector2(40, 0), 0.001, "keyboard: mouse")
	Controls.using_pad = true
	vnear(Controls.aim(Vector2(40, 0)), Vector2.ZERO, 0.001, "pad at rest: facing")


## [TC-CT7K] Given an action on the left click, Space, Enter and Numpad Enter, and one on Numpad Enter alone, when they are named for the keyboard, then the keypad's twin of Enter is left out, and a keypad key on its own is "Numpad Enter"
func test_keypad_names() -> void:
	InputMap.add_action(TEST_ACTION)
	var m := InputEventMouseButton.new()
	m.button_index = MOUSE_BUTTON_LEFT
	var space := InputEventKey.new()
	space.physical_keycode = KEY_SPACE
	var enter := InputEventKey.new()
	enter.keycode = KEY_ENTER
	var kp := InputEventKey.new()
	kp.keycode = KEY_KP_ENTER
	for e in [m, space, enter, kp]:
		InputMap.action_add_event(TEST_ACTION, e)
	eq(Controls.label(TEST_ACTION), "Left click/Space/Enter", "no Kp Enter beside Enter")
	InputMap.action_erase_events(TEST_ACTION)
	InputMap.action_add_event(TEST_ACTION, kp)
	eq(Controls.label(TEST_ACTION), "Numpad Enter", "a keypad key on its own")
	check(Controls.is_keypad(KEY_KP_5) and not Controls.is_keypad(KEY_5), "Numpad 5 is on the keypad, 5 isn't")
	eq(Controls.key_name(KEY_KP_5), "Numpad 5")
	InputMap.erase_action(TEST_ACTION)
