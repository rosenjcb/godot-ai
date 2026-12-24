extends TestCase
## Spec: ui/aim_input.spec.md

const MARK := "## AimInput: exempt"
const OWN := ["res://ui/aim_input.gd", "res://ui/controls.gd"]   ## the aim itself and the device tracking
const READS := ["Input.get_vector(\"move_", "Input.get_vector(\"aim_", "is_action_pressed(\"move_",
	"get_global_mouse_position", "get_mouse_position"]
const SKIP := ["res://tools", "res://tests", "res://addons", "res://.godot"]


## [TC-AI1S] Given the slide rule, when a ring is moved by the keys, by the pointer and past its reach, then the keys slide it at its speed, the pointer puts it on the pointer, and it never goes past the reach
func test_slide() -> void:
	vnear(AimInput.slide(Vector2(160, 0), Vector2.DOWN, Vector2.INF, Vector2.ZERO, 0.1, 320.0, 256.0), Vector2(160, 32), 0.01, "keys: 320 px/s")
	vnear(AimInput.slide(Vector2(160, 0), Vector2.DOWN, Vector2(40, 90), Vector2(100, 100), 0.1, 320.0, 256.0), Vector2(-60, -10), 0.01, "on the pointer, from the origin")
	near(AimInput.slide(Vector2(250, 0), Vector2.RIGHT, Vector2.INF, Vector2.ZERO, 1.0, 320.0, 256.0).length(), 256.0, 0.01, "within reach (keys)")
	near(AimInput.slide(Vector2.ZERO, Vector2.ZERO, Vector2(900, 0), Vector2.ZERO, 0.1, 320.0, 256.0).length(), 256.0, 0.01, "within reach (pointer)")


## [TC-AI2L] Given an AimInput on a node, when the hold begins, the pointer moves, then a key is held, then the real move keys are pressed, then the mouse leads only after it moves, the pointer wins while it leads, a key takes over, and target() and way() follow whichever leads
func test_whichever_moved_last_leads() -> void:
	var n := add(Node2D.new()) as Node2D
	var a := AimInput.new(n)
	a.begin()
	await physics_frames(1)
	eq(a.pointed(), Vector2.INF, "a resting mouse doesn't lead")
	eq(a.way(Vector2.ZERO), Vector2.ZERO, "nothing held: no turn")
	a.pointer = Vector2(50, -200)
	vnear(a.way(Vector2(50, 0)), Vector2(0, -200), 0.01, "toward the pointer")
	vnear(a.target(Vector2(160, 0), Vector2(50, 0), 0.016, 320.0, 256.0), Vector2(0, -200), 0.01, "the ring on the pointer")
	check(a.mouse_live, "the mouse leads")
	a.pointer = Vector2.INF
	a.steer = Vector2.LEFT
	eq(a.pointed(), Vector2.INF, "a key took over")
	check(not a.mouse_live, "the mouse no longer leads")
	vnear(a.way(Vector2.ZERO), Vector2.LEFT, 0.01, "the keys turn")
	a.steer = Vector2.INF
	Input.action_press("move_down")
	vnear(a.move(), Vector2.DOWN, 0.01, "the real move keys are read")
	Input.action_release("move_down")
	eq(a.move(), Vector2.ZERO, "released")


## [TC-AI4R] Given an AimInput, when the right stick alone is read, then it is the right stick (aim_*) only: the move keys and the left stick never show in it
func test_stick_alone() -> void:
	var host := Node2D.new()
	add(host)
	var a := AimInput.new(host)
	a.stick_steer = Vector2(0, 1)
	vnear(a.stick(), Vector2(0, 1), 0.001, "the stick, as a test sets it")
	a.stick_steer = Vector2.INF
	vnear(a.stick(), Vector2.ZERO, 0.001, "at rest")
	Input.action_press("move_down")
	vnear(a.stick(), Vector2.ZERO, 0.001, "the move keys aren't the stick")
	check(a.move().y > 0.5, "they are the move input")
	Input.action_release("move_down")


## [TC-AI3G] Given every gameplay script, when it is read, then none reads the move keys, the sticks or the mouse for itself unless it carries the exempt line: every aimed move goes through AimInput
func test_every_aim_goes_through_aim_input() -> void:
	var bad := []
	for f in _scripts("res://"):
		if f in OWN:
			continue
		var text := FileAccess.get_file_as_string(f)
		if MARK in text:
			continue
		for r in READS:
			if r in text:
				bad.append("%s reads %s" % [f, r])
	eq(bad, [], "aim through AimInput, or add \"%s - <reason>\" to the script" % MARK)


func _scripts(dir: String) -> Array:
	var out := []
	var da := DirAccess.open(dir)
	if da == null:
		return out
	for f in da.get_files():
		if f.ends_with(".gd"):
			out.append(dir.path_join(f))
	for sub in da.get_directories():
		var p := dir.path_join(sub)
		if sub.begins_with(".") or sub.begins_with("_") or p in SKIP:
			continue
		out.append_array(_scripts(p))
	return out
