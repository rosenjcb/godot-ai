class_name AimInput
extends RefCounted
## Where the player points while holding an aimed move, read from every device at once: the move keys, the left
## stick, the right stick (the optional `aim_*` actions) and the mouse. It is the one place gameplay reads aiming
## from: a hold-to-aim move (a throw's target ring, a bow's turn) makes an AimInput, calls begin() when the hold
## starts and asks it each frame, so every aimed move gets every device and none is forgotten. tests/test_aim_input.gd
## fails on a gameplay script that reads the move keys or the mouse itself, unless the script carries the line
## `## AimInput: exempt - <reason>` (walking, which isn't aiming; a menu opened at the pointer).
##
## Whichever device moved last leads: the keys and the sticks slide or turn the aim; the mouse, once it moves (at
## least MOUSE_WAKE px on screen since the hold started, or since the keys or a stick last took over), puts it on the
## pointer. A mouse resting somewhere when the hold starts changes nothing. Spec: ui/aim_input.spec.md

const MOUSE_WAKE := 3.0   ## px the mouse must move on screen to take over the aim

var steer := Vector2.INF     ## tests: the move input (INF reads the keys and the sticks)
var stick_steer := Vector2.INF   ## tests: the right stick alone (INF reads the `aim_*` actions)
var pointer := Vector2.INF   ## tests: the pointer in world px, as if the mouse had moved there (INF reads the mouse)
var mouse_live := false      ## the mouse leads (it moved since begin, and no key or stick has taken over since)

var _host: CanvasItem
var _screen := Vector2.INF   ## the mouse on screen when it was last looked at


## `host`: the node aiming (its canvas gives the pointer's world position).
func _init(host: CanvasItem) -> void:
	_host = host


## A hold starts: the mouse doesn't lead until it moves.
func begin() -> void:
	mouse_live = false
	_screen = _mouse_screen()


## The move input: the keys, the left stick, and the right stick if the game has `aim_*`; length up to 1 (ZERO at
## rest).
func move() -> Vector2:
	if steer != Vector2.INF:
		return steer
	var v := Input.get_vector("move_left", "move_right", "move_up", "move_down")
	if InputMap.has_action("aim_left"):
		v += Input.get_vector("aim_left", "aim_right", "aim_up", "aim_down")
	return v.limit_length(1.0)


## The right stick alone (the optional `aim_*` actions), length up to 1; ZERO at rest or without them. A move that
## also walks with the left stick (a lock-on that strafes) switches with this, never with move().
func stick() -> Vector2:
	if stick_steer != Vector2.INF:
		return stick_steer
	if not InputMap.has_action("aim_left"):
		return Vector2.ZERO
	return Input.get_vector("aim_left", "aim_right", "aim_up", "aim_down").limit_length(1.0)


## The pointer in world px while the mouse leads, else INF. Call it once a frame.
func pointed() -> Vector2:
	if pointer != Vector2.INF:
		mouse_live = true
		return pointer
	var now := _mouse_screen()
	if _screen != Vector2.INF and now.distance_to(_screen) >= MOUSE_WAKE:
		mouse_live = true
	_screen = now
	if move() != Vector2.ZERO:
		mouse_live = false   # a key or a stick took over
	if not mouse_live or _host == null or not _host.is_inside_tree():
		return Vector2.INF
	return _host.get_global_mouse_position()


## A ground target (a ring) at `aim` (offset from `origin`, world px) after `delta` s: on the pointer while the mouse
## leads, else slid by the move input at `speed` px/s; never farther than `reach` px from `origin`.
func target(aim: Vector2, origin: Vector2, delta: float, speed: float, reach: float) -> Vector2:
	return slide(aim, move(), pointed(), origin, delta, speed, reach)


## The way to turn, from `origin` (world px): toward the pointer while the mouse leads, else the move input (ZERO: no
## turn).
func way(origin: Vector2) -> Vector2:
	var p := pointed()
	return p - origin if p != Vector2.INF else move()


## The rule behind target(): the pointer `at` (world px, INF for none) wins over `input` (length up to 1).
static func slide(aim: Vector2, input: Vector2, at: Vector2, origin: Vector2, delta: float, speed: float,
		reach: float) -> Vector2:
	var out := at - origin if at != Vector2.INF else aim + input.limit_length(1.0) * speed * delta
	return out.limit_length(reach)


func _mouse_screen() -> Vector2:
	if _host == null or not _host.is_inside_tree():
		return Vector2.INF
	return _host.get_viewport().get_mouse_position()
